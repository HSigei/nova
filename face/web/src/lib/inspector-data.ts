// Adapters from Nova's chat/tool stream to the TuffUI panel data shapes.
import type { Message, ToolCall, MemoryItem, TurnUsage, HelloData } from "../theme";
import type { FileChange, DiffLine } from "@/components/ui/file-changes";
import type { TerminalRun } from "@/components/ui/terminal-output";
import type { Checkpoint } from "@/components/ui/checkpoint-timeline";
import type { BackgroundAgent, AgentStatus } from "@/components/ui/background-agents";
import type { McpServer } from "@/components/ui/mcp-servers";
import type { Memory, MemoryScope } from "@/components/ui/memory-panel";
import type { ContextSegment } from "@/components/ui/context-window-meter";
import type { UsageDay, UsageModel } from "@/components/ui/usage-summary";

const SHELL_TOOLS = new Set(["run_shell", "bash_tool", "powershell", "shell", "run_tests", "run_code"]);
const WRITE_TOOLS = new Set(["write_file", "create_file"]);
const EDIT_TOOLS = new Set(["edit_file", "str_replace"]);
const DELETE_TOOLS = new Set(["delete_file"]);
const MOVE_TOOLS = new Set(["move_file", "rename_file"]);

export function parseArgs(raw: unknown): Record<string, unknown> {
  if (!raw) return {};
  if (typeof raw === "object") return raw as Record<string, unknown>;
  const text = String(raw);
  try {
    const v = JSON.parse(text);
    return v && typeof v === "object" ? v : {};
  } catch {
    // cut-off JSON (chats saved before the fix): still recover the simple fields so the tabs aren't empty
    const out: Record<string, unknown> = {};
    for (const k of ["path", "command", "code", "content", "cwd"]) {
      const m = new RegExp(`"${k}"\\s*:\\s*"((?:[^"\\\\]|\\\\.)*)`).exec(text);
      if (!m) continue;
      const body = m[1].replace(/\\$/, "");
      try { out[k] = JSON.parse(`"${body}"`); } catch { out[k] = body; }
    }
    return out;
  }
}

const str = (v: unknown) => (typeof v === "string" ? v : v == null ? "" : String(v));

export function allToolCalls(messages: Message[]): { call: ToolCall; ts: number; turn: number }[] {
  const out: { call: ToolCall; ts: number; turn: number }[] = [];
  let turn = 0;
  for (const m of messages ?? []) {
    if (!m || typeof m !== "object") continue;
    if (m.role === "user") turn += 1;
    for (const call of m.toolCalls ?? []) out.push({ call, ts: m.ts, turn });
  }
  return out;
}

const lines = (text: string, type: DiffLine["type"]): DiffLine[] =>
  text.split(/\r?\n/).map((t) => ({ type, text: t }));

type PatchFile = { path: string; status: FileChange["status"]; from?: string; hunks: FileChange["hunks"] };

/** Split a unified diff (apply_patch) into per-file hunks. */
export function parsePatch(patch: string, key: string): PatchFile[] {
  const out: PatchFile[] = [];
  let cur: PatchFile | null = null;
  let oldName = "";
  const strip = (n: string) => n.split("\t")[0].trim().replace(/^[ab]\//, "");
  for (const line of patch.split(/\r?\n/)) {
    if (line.startsWith("--- ")) oldName = strip(line.slice(4));
    else if (line.startsWith("+++ ")) {
      const newName = strip(line.slice(4));
      const path = newName === "/dev/null" ? oldName : newName;
      const status: FileChange["status"] =
        oldName === "/dev/null" ? "added" : newName === "/dev/null" ? "deleted" : oldName !== newName ? "renamed" : "modified";
      cur = { path, status, from: status === "renamed" ? oldName : undefined, hunks: [] };
      out.push(cur);
    } else if (line.startsWith("@@") && cur) {
      const m = /@@ -(\d+)(?:,\d+)? \+(\d+)/.exec(line);
      cur.hunks.push({ id: `${key}:${cur.path}#${cur.hunks.length}`, oldStart: m ? +m[1] : 1, newStart: m ? +m[2] : 1, lines: [] });
    } else if (cur && cur.hunks.length && /^[ +-]/.test(line)) {
      const type: DiffLine["type"] = line[0] === "+" ? "add" : line[0] === "-" ? "remove" : "context";
      cur.hunks[cur.hunks.length - 1].lines.push({ type, text: line.slice(1) });
    }
  }
  return out;
}

export type TodoItem = { text: string; status: "pending" | "in_progress" | "done" };

/** The latest task list the agent wrote with the todo tool. */
export function latestTodo(messages: Message[]): TodoItem[] {
  const calls = allToolCalls(messages).filter(({ call }) => call.name === "todo" && call.status !== "error");
  for (let i = calls.length - 1; i >= 0; i--) {
    const items = parseArgs(calls[i].call.args).items;
    if (Array.isArray(items)) {
      return items
        .map((it) => (typeof it === "string" ? { text: it } : (it as Record<string, unknown>)))
        .map((it) => ({
          text: str(it.text ?? it.content),
          status: (["pending", "in_progress", "done"].includes(str(it.status)) ? str(it.status) : "pending") as TodoItem["status"],
        }))
        .filter((t) => t.text);
    }
  }
  return [];
}

export function fileChanges(messages: Message[]): FileChange[] {
  const byPath = new Map<string, FileChange>();
  allToolCalls(messages).forEach(({ call }, i) => {
    const name = call.name;
    if (call.status === "error") return;
    const a = parseArgs(call.args);
    if (name === "apply_patch") {
      for (const f of parsePatch(str(a.patch), String(i))) {
        const prev = byPath.get(f.path);
        byPath.set(
          f.path,
          prev && f.status === "modified"
            ? { ...prev, hunks: [...prev.hunks, ...f.hunks] }
            : { id: f.path, path: f.path, from: f.from, status: f.status, hunks: f.hunks },
        );
      }
      return;
    }
    const path = str(a.path);
    if (!path) return;
    let change = byPath.get(path);
    if (WRITE_TOOLS.has(name)) {
      const content = str(a.content ?? a.file_text);
      const body = lines(content, "add").slice(0, 400);
      change = {
        id: path,
        path,
        status: change ? "modified" : "added",
        hunks: [{ id: `${path}#${i}`, oldStart: 0, newStart: 1, lines: body }],
      };
    } else if (EDIT_TOOLS.has(name)) {
      const hunk = {
        id: `${path}#${i}`,
        oldStart: 1,
        newStart: 1,
        lines: [
          ...lines(str(a.old_string ?? a.old_str), "remove"),
          ...lines(str(a.new_string ?? a.new_str), "add"),
        ],
      };
      change = change
        ? { ...change, hunks: [...change.hunks, hunk] }
        : { id: path, path, status: "modified", hunks: [hunk] };
    } else if (DELETE_TOOLS.has(name)) {
      change = { id: path, path, status: "deleted", hunks: [] };
    } else if (MOVE_TOOLS.has(name)) {
      const dest = str(a.destination ?? a.dest ?? a.new_path ?? a.to);
      change = { id: dest || path, path: dest || path, from: path, status: "renamed", hunks: [] };
    } else {
      return;
    }
    byPath.set(path, change);
  });
  return Array.from(byPath.values()).reverse();
}

export function terminalRuns(messages: Message[], cwd?: string): TerminalRun[] {
  return allToolCalls(messages)
    .filter(({ call }) => SHELL_TOOLS.has(call.name) || (call.name === "process" && parseArgs(call.args).action === "start"))
    .map(({ call }) => {
      const a = parseArgs(call.args);
      if (call.name === "run_tests") a.command = `run tests${a.target ? ` -k ${str(a.target)}` : ""}`;
      if (call.name === "run_code") a.command = `python: ${str(a.code).trim().split("\n").slice(0, 8).join("\n")}`;
      const failed = call.status === "error";
      const exit = /exit(?:ed with)?(?: code)?[:\s]+(-?\d+)/i.exec(call.result ?? "");
      return {
        command: str(a.command) || call.args || call.name,
        cwd: str(a.cwd) || cwd,
        lines: (call.result ?? "")
          .split(/\r?\n/)
          .filter((t, i, arr) => t.length > 0 || i < arr.length - 1)
          .map((text) => ({ text, stream: failed ? ("stderr" as const) : ("stdout" as const) })),
        status: call.status === "running" ? "running" : failed ? "failed" : "success",
        exitCode: exit ? Number(exit[1]) : call.status === "running" ? undefined : failed ? 1 : 0,
        durationMs: call.duration,
      } satisfies TerminalRun;
    })
    .reverse();
}

const iso = (ts: number) => new Date(ts || Date.now()).toISOString();

/** One checkpoint per user turn, listing the files that turn touched. */
export function checkpoints(messages: Message[]): Checkpoint[] {
  const out: Checkpoint[] = [];
  let current: Checkpoint | null = null;
  for (const m of messages ?? []) {
    if (!m) continue;
    if (m.role === "user") {
      current = { id: m.id, label: (m.text || "Turn").split("\n")[0].slice(0, 60), at: iso(m.ts), files: [] };
      out.push(current);
      continue;
    }
    if (!current) continue;
    for (const call of m.toolCalls ?? []) {
      if (call.status === "error") continue;
      const a = parseArgs(call.args);
      if (call.name === "apply_patch") {
        for (const f of parsePatch(str(a.patch), call.id)) {
          const count = (t: DiffLine["type"]) => f.hunks.reduce((n, h) => n + h.lines.filter((l) => l.type === t).length, 0);
          const existing = current.files.find((x) => x.path === f.path);
          if (existing) {
            existing.additions += count("add");
            existing.deletions += count("remove");
          } else current.files.push({ path: f.path, additions: count("add"), deletions: count("remove") });
        }
        continue;
      }
      const path = str(a.path);
      if (!path) continue;
      let additions = 0;
      let deletions = 0;
      if (WRITE_TOOLS.has(call.name)) additions = str(a.content ?? a.file_text).split("\n").length;
      else if (EDIT_TOOLS.has(call.name)) {
        additions = str(a.new_string ?? a.new_str).split("\n").length;
        deletions = str(a.old_string ?? a.old_str).split("\n").length;
      } else if (DELETE_TOOLS.has(call.name)) deletions = 1;
      else continue;
      const existing = current.files.find((f) => f.path === path);
      if (existing) {
        existing.additions += additions;
        existing.deletions += deletions;
      } else current.files.push({ path, additions, deletions });
    }
  }
  return out;
}

const STATE_TO_STATUS: Record<string, AgentStatus> = {
  idle: "done",
  thinking: "running",
  running_command: "running",
  deleting: "running",
  transcribing: "running",
  starting: "queued",
  speaking: "running",
};

const STATE_LABEL: Record<string, string> = {
  thinking: "Thinking…",
  running_command: "Running command…",
  deleting: "Deleting…",
  transcribing: "Transcribing…",
  starting: "Starting…",
  speaking: "Speaking…",
};

export type TurnOutcome = "done" | "failed" | "cancelled" | null;

/**
 * Nova's current turn shown as a background-agent card.
 *
 * Status comes from how the turn actually ended (the brain's done/error events), not from whether
 * any single tool call errored: the agent routinely retries after a failed call and still succeeds.
 * Progress is indeterminate while running, because the number of steps is not known up front;
 * the card shows the number of finished steps instead of an invented percentage.
 */
export function agentCards(
  messages: Message[],
  state: string,
  active: boolean,
  hello: HelloData | null,
  turnStartedAt: number,
  turnEndedAt: number | null = null,
  outcome: TurnOutcome = null,
): BackgroundAgent[] {
  const list = messages ?? [];
  let lastUserIdx = -1;
  for (let i = list.length - 1; i >= 0; i--) {
    if (list[i]?.role === "user") {
      lastUserIdx = i;
      break;
    }
  }
  if (lastUserIdx < 0) return [];
  const lastUser = list[lastUserIdx];
  // only this turn's calls: everything after the latest user message
  const turnCalls = list.slice(lastUserIdx + 1).flatMap((m) => m?.toolCalls ?? []);
  const running = turnCalls.find((c) => c.status === "running");
  const finished = turnCalls.filter((c) => c.status !== "running").length;
  const status: AgentStatus = active
    ? STATE_TO_STATUS[state] ?? "running"
    : outcome === "failed"
      ? "failed"
      : outcome === "cancelled"
        ? "cancelled"
        : "done";
  const stepsText = `${finished} step${finished === 1 ? "" : "s"}`;
  // a restored chat has no live timing; fall back to the message timestamps
  const start = active || turnEndedAt ? turnStartedAt : lastUser.ts;
  const end = active ? Date.now() : turnEndedAt ?? lastActivity(list);
  return [
    {
      id: "nova",
      name: hello?.agent_name || "Nova",
      task: lastUser.text.split(/\r?\n/)[0].slice(0, 120),
      status,
      progress: active ? null : 1,
      steps: finished,
      action: running
        ? `${running.name} ${summarizeArgs(running.args)}`.trim()
        : active
          ? STATE_LABEL[state] ?? state
          : status === "failed"
            ? `Stopped with an error after ${stepsText}`
            : status === "cancelled"
              ? `Cancelled after ${stepsText}`
              : finished
                ? `Finished in ${stepsText}`
                : "Finished",
      elapsedMs: Math.max(0, end - start),
    },
  ];
}

function lastActivity(messages: Message[]): number {
  const last = messages?.[messages.length - 1];
  return last?.ts ?? Date.now();
}

export function summarizeArgs(raw: string): string {
  const a = parseArgs(raw);
  const v = a.path ?? a.command ?? a.query ?? a.pattern ?? a.url ?? a.target;
  return v ? str(v).slice(0, 80) : "";
}

/** Nova's built-in tool registry presented as one server. */
export function toolServers(hello: HelloData | null, disabled: Set<string>): McpServer[] {
  const names = hello?.tools?.names ?? [];
  if (!hello) return [];
  return [
    {
      id: "nova",
      name: `${hello.agent_name || "Nova"} built-in`,
      transport: "stdio",
      status: hello.brain_ok === false ? "error" : "connected",
      error: hello.brain_ok === false ? "Brain is not responding" : undefined,
      tools: names.map((name) => ({ name, enabled: !disabled.has(name) })),
    },
    ...(hello.tools?.mcp ?? []).map((s) => ({
      id: `mcp:${s.id}`,
      name: s.name,
      transport: s.transport,
      status: (["connected", "connecting"].includes(s.status) ? s.status : "error") as McpServer["status"],
      error: s.error ?? undefined,
      tools: s.tools.map((name) => ({ name, enabled: !disabled.has(name) })),
    })),
  ];
}

const KIND_TO_SCOPE: Record<string, MemoryScope> = {
  fact: "user",
  preference: "user",
  project: "project",
  note: "session",
};

export function memoriesToPanel(items: MemoryItem[], since: number): Memory[] {
  return items.map((m) => ({
    id: String(m.id),
    text: m.text,
    scope: KIND_TO_SCOPE[m.kind] ?? "session",
    source: m.source === "you" ? "Added by you" : m.source ? `From ${m.source}` : undefined,
    pinned: m.pinned,
    isNew: m.created * 1000 > since,
  }));
}

/** Rough token estimate of what is in the model's context this session. */
export function contextSegments(messages: Message[], hello: HelloData | null, memories: MemoryItem[]): ContextSegment[] {
  const est = (s: string) => Math.ceil((s || "").length / 4);
  let user = 0;
  let assistant = 0;
  let tools = 0;
  for (const m of messages ?? []) {
    if (!m) continue;
    if (m.role === "user") user += est(m.text);
    else if (m.role === "assistant") assistant += est(m.text);
    for (const c of m.toolCalls ?? []) tools += est(c.args) + est(c.result ?? "");
  }
  const toolDefs = (hello?.tools?.names?.length ?? 0) * 60;
  const mem = memories.reduce((n, m) => n + est(m.text), 0);
  return [
    { id: "system", label: "System + tool definitions", tokens: 900 + toolDefs, pinned: true },
    { id: "memory", label: "Memories", tokens: Math.min(mem, 600), detail: `${memories.length} stored` },
    { id: "user", label: "Your messages", tokens: user },
    { id: "assistant", label: "Replies", tokens: assistant },
    { id: "tools", label: "Tool calls + results", tokens: tools },
  ].filter((s) => s.tokens > 0);
}

/** Per-day token use grouped by provider (cost is 0: Nova does not price calls). */
export function usageDays(usage: TurnUsage[]): { days: UsageDay[]; models: UsageModel[] } {
  const byDay = new Map<string, UsageDay>();
  const models = new Map<string, UsageModel>();
  for (const u of usage) {
    const date = new Date(u.ts).toISOString().slice(0, 10);
    const day = byDay.get(date) ?? { date, byModel: {} };
    const slot = day.byModel[u.provider] ?? { tokens: 0, cost: 0 };
    slot.tokens += u.tokens;
    day.byModel[u.provider] = slot;
    byDay.set(date, day);
    if (!models.has(u.provider)) models.set(u.provider, { id: u.provider, name: u.provider });
  }
  return {
    days: Array.from(byDay.values()).sort((a, b) => a.date.localeCompare(b.date)),
    models: Array.from(models.values()),
  };
}
