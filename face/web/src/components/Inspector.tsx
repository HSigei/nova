import { useMemo, useRef, useState, useCallback, useEffect } from "react";
import {
  Activity,
  FolderOpen,
  Terminal,
  BarChart3,
  Wrench,
  Brain,
  FileCode2,
  CheckCircle2,
  Circle,
  Loader2,
  Globe,
} from "lucide-react";
import type { InspectorTab, Message, HelloData, MemoryItem, TurnUsage, SubAgentInfo } from "../theme";
import { ContextWindowMeter } from "@/components/ui/context-window-meter";
import { UsageSummary } from "@/components/ui/usage-summary";
import { RateLimits, type RateLimitsProps } from "@/components/ui/rate-limits";
import { CheckpointTimeline } from "@/components/ui/checkpoint-timeline";
import { BackgroundAgents } from "@/components/ui/background-agents";
import { ArtifactPanel, type ArtifactVersion } from "@/components/ui/artifact-panel";
import { FileChanges } from "@/components/ui/file-changes";
import { TerminalOutput } from "@/components/ui/terminal-output";
import { GlobeView } from "@/components/ui/globe-view";
import { McpServers } from "@/components/ui/mcp-servers";
import { cn } from "@/lib/utils";
import { MemoryPanel } from "@/components/ui/memory-panel";
import { EmptyState } from "@/components/ui/empty-state";
import {
  agentCards,
  checkpoints,
  contextSegments,
  fileChanges,
  latestTodo,
  memoriesToPanel,
  parseArgs,
  type TodoItem,
  type TurnOutcome,
  terminalRuns,
  toolServers,
  usageDays,
} from "../lib/inspector-data";

interface Props {
  isOpen: boolean;
  activeTab: InspectorTab;
  onTabChange: (tab: InspectorTab) => void;
  messages: Message[];
  state: string;
  active: boolean;
  hello: HelloData | null;
  sessionStart: number;
  turnStartedAt: number;
  turnEndedAt?: number | null;
  turnOutcome?: TurnOutcome;
  memories: MemoryItem[];
  usage: TurnUsage[];
  rateLimits?: RateLimitsProps["data"] | null;
  onMemoryEdit: (id: number, text: string) => void;
  onMemoryForget: (id: number) => void;
  onStop: () => void;
  onNotify: (message: string) => void;
  subAgents?: SubAgentInfo[];
  route?: RouteInfo | null;
  onRestoreCheckpoint?: (steps: number) => void;
  /** Switch tools on/off. Keys: built-in tool names, "server/tool" for MCP tools. */
  onToggleTools?: (keys: string[], enabled: boolean) => void;
  /** Restart an MCP server by its name (as in mcp.json). */
  onReconnectServer?: (server: string) => void;
  /** Send a request to Nova as if typed in the chat box. */
  onAsk?: (text: string) => void;
}

const TABS: { id: InspectorTab; label: string; icon: typeof Activity }[] = [
  { id: "activity", label: "Activity", icon: Activity },
  { id: "files", label: "Files", icon: FolderOpen },
  { id: "terminal", label: "Terminal", icon: Terminal },
  { id: "artifacts", label: "Artifacts", icon: FileCode2 },
  { id: "usage", label: "Usage", icon: BarChart3 },
  { id: "tools", label: "Tools", icon: Wrench },
  { id: "memory", label: "Memory", icon: Brain },
  { id: "globe", label: "Globe", icon: Globe },
];

// Rough blended $ per 1M tokens, used only for the "est." usage chart.
const PRICE_PER_M: [RegExp, number][] = [
  [/deepseek/i, 0.7],
  [/openai|gpt/i, 2.5],
  [/anthropic|claude/i, 6],
  [/gemini|google/i, 1],
  [/groq|mistral|openrouter/i, 0.6],
];

const WIDTH_KEY = "nova.inspector.width";

export function Inspector(props: Props) {
  const { isOpen, activeTab, onTabChange } = props;
  const [globeSeen, setGlobeSeen] = useState(activeTab === "globe");
  useEffect(() => {
    if (activeTab === "globe") setGlobeSeen(true);
  }, [activeTab]);
  const [width, setWidth] = useState(() => {
    try {
      return Number(localStorage.getItem(WIDTH_KEY)) || 440;
    } catch {
      return 440;
    }
  });
  const dragging = useRef(false);

  const onPointerDown = useCallback((e: React.PointerEvent) => {
    dragging.current = true;
    (e.target as HTMLElement).setPointerCapture(e.pointerId);
  }, []);
  const onPointerMove = useCallback((e: React.PointerEvent) => {
    if (!dragging.current) return;
    setWidth(Math.min(760, Math.max(360, window.innerWidth - e.clientX)));
  }, []);
  const onPointerUp = useCallback(() => {
    dragging.current = false;
    try {
      localStorage.setItem(WIDTH_KEY, String(width));
    } catch {
      /* storage unavailable */
    }
  }, [width]);

  if (!isOpen) return null;

  return (
    <aside
      style={{ width }}
      className="relative h-full shrink-0 border-l border-border bg-background flex flex-col"
    >
      <div
        role="separator"
        aria-orientation="vertical"
        aria-label="Resize inspector"
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        className="absolute inset-y-0 -left-1 z-10 w-2 cursor-col-resize hover:bg-foreground/[0.06] active:bg-brand/40"
      />

      <div role="tablist" aria-label="Inspector" className="flex gap-0.5 border-b border-border px-2 py-1.5">
        {TABS.map(({ id, label, icon: Icon }) => {
          const selected = activeTab === id;
          return (
            <button
              key={id}
              role="tab"
              aria-selected={selected}
              title={label}
              onClick={() => onTabChange(id)}
              className={`flex h-8 flex-1 items-center justify-center gap-1.5 rounded-lg text-[0.8125rem] font-medium transition-colors ${
                selected
                  ? "bg-surface-raised text-foreground"
                  : "text-muted-foreground hover:bg-foreground/[0.04] hover:text-foreground"
              }`}
            >
              <Icon size={15} />
              {width >= 620 && <span>{label}</span>}
            </button>
          );
        })}
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-3 [&>*]:max-w-none">
        {props.activeTab !== "globe" && <TabBody {...props} />}
        {/* the globe stays loaded once opened, so switching tabs doesn't restart it */}
        {globeSeen && (
          <div className={props.activeTab === "globe" ? "h-full" : "hidden"}>
            <GlobeView active={props.activeTab === "globe" && props.isOpen} />
          </div>
        )}
      </div>
    </aside>
  );
}

function TabBody(props: Props) {
  switch (props.activeTab) {
    case "activity":
      return <ActivityTab {...props} />;
    case "files":
      return <FilesTab {...props} />;
    case "terminal":
      return <TerminalTab {...props} />;
    case "artifacts":
      return <ArtifactsTab {...props} />;
    case "usage":
      return <UsageTab {...props} />;
    case "tools":
      return <ToolsTab {...props} />;
    case "memory":
      return <MemoryTab {...props} />;
    default:
      return null;
  }
}

function useTicker(on: boolean) {
  const [, setN] = useState(0);
  useEffect(() => {
    if (!on) return;
    const t = setInterval(() => setN((n) => n + 1), 1000);
    return () => clearInterval(t);
  }, [on]);
}

export type RouteInfo = {
  label: string; role: string; tier: string; provider: string | null; model: string | null;
  why: string; dial: string; escalated: boolean; step: number;
};

function RouteLine({ route, active }: { route: RouteInfo; active: boolean }) {
  return (
    <div className="mx-1 mt-2 flex flex-wrap items-center gap-x-2 gap-y-1 rounded-lg border border-border bg-surface px-3 py-2 text-xs">
      <span className="font-medium">{route.label}</span>
      <span className="text-muted-foreground">·</span>
      <span className="font-mono text-[0.75rem] break-all">{route.model || route.provider || "?"}</span>
      <span className={"rounded px-1.5 py-0.5 text-[0.6875rem] " + (route.tier === "frontier" ? "bg-violet-500/15 text-violet-300" : "bg-emerald-500/15 text-emerald-300")}>
        {route.tier}
      </span>
      <span className="ml-auto text-muted-foreground">dial: {route.dial}{active ? "" : " · last turn"}</span>
      {route.escalated && <span className="w-full text-amber-300">Moved up to a stronger model after failed checks.</span>}
    </div>
  );
}

const ROLE_TONE: Record<string, string> = {
  researcher: "bg-sky-500/15 text-sky-300",
  builder: "bg-amber-500/15 text-amber-300",
  operator: "bg-fuchsia-500/15 text-fuchsia-300",
  critic: "bg-rose-500/15 text-rose-300",
};
const STATUS_DOT: Record<string, string> = {
  running: "bg-sky-400 animate-pulse", done: "bg-emerald-400", failed: "bg-rose-400", cancelled: "bg-zinc-500",
};

/** One lane per sub-agent: its role, what it is doing now and which model is doing it. */
function AgentLanes({ agents }: { agents: SubAgentInfo[] }) {
  if (!agents.length) return null;
  const verdictOf = (a: SubAgentInfo) => {
    const m = /VERDICT:\s*\**\s*(PASS|FAIL)/i.exec(a.result || "");
    return m ? m[1].toUpperCase() : null;
  };
  return (
    <section aria-label="Agent lanes" className="mx-3 mt-3 rounded-xl border border-border/60 bg-card/40 p-2">
      <h3 className="px-1 pb-1 text-[0.6875rem] font-medium uppercase tracking-wide text-muted-foreground">Agent lanes</h3>
      <ol className="flex flex-col gap-1.5">
        {agents.map((a) => {
          const verdict = a.role === "critic" ? verdictOf(a) : null;
          return (
            <li key={a.id} className="rounded-lg bg-background/50 px-2 py-1.5 text-xs">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className={"h-2 w-2 rounded-full " + (STATUS_DOT[a.status] ?? "bg-zinc-500")} aria-hidden />
                <span className={"rounded px-1.5 py-0.5 text-[0.6875rem] font-medium " + (ROLE_TONE[a.role ?? ""] ?? "bg-muted text-muted-foreground")}>
                  {a.roleLabel ?? "Agent"}
                </span>
                <span className="min-w-0 flex-1 truncate font-medium" title={a.task}>{a.name}</span>
                {verdict && (
                  <span className={"rounded px-1.5 py-0.5 text-[0.6875rem] font-semibold " + (verdict === "PASS" ? "bg-emerald-500/15 text-emerald-300" : "bg-rose-500/15 text-rose-300")}>
                    {verdict}
                  </span>
                )}
                <span className="tabular-nums text-muted-foreground">{Math.round(a.elapsedMs / 1000)}s</span>
              </div>
              <div className="mt-1 flex flex-wrap items-center gap-1.5 text-muted-foreground">
                <span className="min-w-0 flex-1 truncate font-mono text-[0.6875rem]" title={a.action}>{a.action || a.status}</span>
                {(a.model || a.provider) && (
                  <span className="truncate font-mono text-[0.6875rem]" title={`${a.provider ?? ""} ${a.model ?? ""}`}>{a.model || a.provider}</span>
                )}
                {a.tier && (
                  <span className={"rounded px-1 text-[0.625rem] " + (a.tier === "frontier" ? "bg-violet-500/15 text-violet-300" : "bg-emerald-500/15 text-emerald-300")}>{a.tier}</span>
                )}
              </div>
            </li>
          );
        })}
      </ol>
    </section>
  );
}

function ActivityTab({ messages, state, active, hello, turnStartedAt, turnEndedAt, turnOutcome, onStop, subAgents, onRestoreCheckpoint, route }: Props) {
  useTicker(active);
  const agents = [
    ...agentCards(messages, state, active, hello, turnStartedAt, turnEndedAt ?? null, turnOutcome ?? null),
    ...(subAgents ?? []).map((a) => ({
      id: a.id,
      name: a.name,
      task: a.task,
      status: a.status,
      progress: a.progress,
      action: a.action,
      elapsedMs: a.elapsedMs,
    })),
  ];
  const points = useMemo(() => checkpoints(messages), [messages]);
  const todo = useMemo(() => latestTodo(messages), [messages]);
  if (!agents.length) {
    return (
      <EmptyState
        compact
        title="No activity yet"
        description="Send a message and Nova's progress, tool calls and checkpoints show up here."
      />
    );
  }
  return (
    <>
      <BackgroundAgents data={agents} layout="dock" onCancel={active ? onStop : undefined} />
      {route && <RouteLine route={route} active={active} />}
      <AgentLanes agents={subAgents ?? []} />
      {todo.length > 0 && <TodoCard items={todo} />}
      {points.length > 0 && (
        <CheckpointTimeline
          data={points}
          variant="compact"
          onRestore={
            onRestoreCheckpoint
              ? (cp) => {
                  const at = points.findIndex((x) => x.id === cp.id);
                  onRestoreCheckpoint(points.slice(at + 1).filter((x) => x.files.length > 0).length);
                }
              : undefined
          }
        />
      )}
    </>
  );
}

function TodoCard({ items }: { items: TodoItem[] }) {
  const done = items.filter((t) => t.status === "done").length;
  return (
    <div className="rounded-xl border border-border bg-card p-3 text-sm">
      <div className="mb-2 flex items-center justify-between">
        <span className="font-medium text-foreground">Task list</span>
        <span className="font-mono text-xs text-muted-foreground">
          {done}/{items.length}
        </span>
      </div>
      <div className="mb-3 h-1 overflow-hidden rounded-full bg-muted">
        <div className="h-full rounded-full bg-primary transition-all" style={{ width: `${(done / items.length) * 100}%` }} />
      </div>
      <ul className="space-y-1.5">
        {items.map((t, i) => (
          <li key={i} className="flex items-start gap-2">
            {t.status === "done" ? (
              <CheckCircle2 size={14} className="mt-0.5 shrink-0 text-emerald-400" />
            ) : t.status === "in_progress" ? (
              <Loader2 size={14} className="mt-0.5 shrink-0 animate-spin text-sky-400" />
            ) : (
              <Circle size={14} className="mt-0.5 shrink-0 text-muted-foreground" />
            )}
            <span className={t.status === "done" ? "text-muted-foreground line-through" : "text-foreground"}>{t.text}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function FilesTab({ messages, onNotify, onAsk, active }: Props) {
  const changes = useMemo(() => fileChanges(messages), [messages]);
  if (!changes.length) {
    return (
      <EmptyState
        compact
        title="No file changes"
        description="Files Nova writes, edits or deletes this session appear here as diffs."
      />
    );
  }
  return (
    <FileChanges
      data={changes}
      view="stacked"
      onApply={(selection) => {
        // the files are already written; hunks the user set to "Revert" are undone by asking Nova
        const parts: string[] = [];
        for (const f of changes) {
          const keep = new Set(selection[f.id] ?? []);
          for (const h of f.hunks) {
            if (keep.has(h.id)) continue;
            const diff = h.lines
              .map((l) => (l.type === "add" ? "+" : l.type === "remove" ? "-" : " ") + l.text)
              .join(String.fromCharCode(10));
            parts.push(`In ${f.path} (around line ${h.newStart}), undo this change:` + String.fromCharCode(10) + "```diff" + String.fromCharCode(10) + diff + String.fromCharCode(10) + "```");
          }
        }
        if (!parts.length) return onNotify("All changes kept.");
        if (active || !onAsk) return onNotify("Wait for Nova to finish, then apply again.");
        onAsk(`Revert only these hunks and leave everything else as it is:` + String.fromCharCode(10, 10) + parts.join(String.fromCharCode(10, 10)));
      }}
    />
  );
}

function TerminalTab({ messages, hello, onStop }: Props) {
  const runs = useMemo(() => terminalRuns(messages, hello?.tools?.folders?.[0]), [messages, hello]);
  if (!runs.length) {
    return (
      <EmptyState
        compact
        title="No commands yet"
        description="Shell commands Nova runs show here with their output and exit code."
      />
    );
  }
  return (
    <>
      {runs.slice(0, 8).map((run, i) => (
        <TerminalOutput
          key={i}
          data={run}
          maxHeight={240}
          onStop={run.status === "running" ? onStop : undefined}
          onCopy={(text) => navigator.clipboard?.writeText(text)}
        />
      ))}
    </>
  );
}

const FENCE = /```([\w+-]*)\n([\s\S]*?)```/g;
const EXT: Record<string, string> = {
  python: "py", py: "py", typescript: "ts", ts: "ts", tsx: "tsx", javascript: "js", js: "js",
  html: "html", css: "css", json: "json", bash: "sh", sh: "sh", powershell: "ps1", sql: "sql",
};

function ArtifactsTab({ messages }: Props) {
  const versions = useMemo(() => {
    const out: ArtifactVersion[] = [];
    for (const m of messages ?? []) {
      if (m?.role !== "assistant" || m.streaming) continue;
      for (const match of (m.text ?? "").matchAll(FENCE)) {
        const lang = (match[1] || "text").toLowerCase();
        const source = match[2].replace(/\n$/, "");
        if (source.split("\n").length < 3) continue;
        const n = out.length + 1;
        out.push({
          id: `${m.id}-${n}`,
          label: `v${n}`,
          createdAt: new Date(m.ts).toISOString(),
          note: `${lang} · ${source.split("\n").length} lines`,
          filename: `artifact-${n}.${EXT[lang] ?? "txt"}`,
          source,
          preview:
            lang === "html" ? (
              <iframe title={`Preview v${n}`} sandbox="allow-scripts" srcDoc={source} className="h-80 w-full rounded-lg bg-white" />
            ) : (
              <pre className="max-h-80 overflow-auto p-4 font-mono text-xs leading-relaxed text-foreground">{source}</pre>
            ),
        });
      }
      // files Nova wrote are artifacts too (it usually writes code to disk, not into the reply)
      for (const call of m.toolCalls ?? []) {
        if (call.status === "error" || !["write_file", "create_file"].includes(call.name)) continue;
        const a = parseArgs(call.args);
        const path = typeof a.path === "string" ? a.path : "";
        const source = typeof a.content === "string" ? a.content : "";
        if (!path || !source) continue;
        const ext = (path.split(".").pop() || "txt").toLowerCase();
        const n = out.length + 1;
        out.push({
          id: `${m.id}-${call.id}`,
          label: `v${n}`,
          createdAt: new Date(m.ts).toISOString(),
          note: `${ext} · ${source.split("\n").length} lines · ${path}`,
          filename: path.split(/[\\/]/).pop() || `artifact-${n}.${ext}`,
          source,
          preview:
            ext === "html" || ext === "htm" ? (
              <iframe title={`Preview v${n}`} sandbox="allow-scripts" srcDoc={source} className="h-80 w-full rounded-lg bg-white" />
            ) : (
              <pre className="max-h-80 overflow-auto p-4 font-mono text-xs leading-relaxed text-foreground">{source}</pre>
            ),
        });
      }
    }
    return out;
  }, [messages]);
  if (!versions.length) {
    return (
      <EmptyState
        compact
        title="No artifacts"
        description="Code blocks from Nova's replies are collected here as versions you can copy or download."
      />
    );
  }
  const latest = versions[versions.length - 1];
  return (
    <ArtifactPanel
      data={{ title: latest.filename ?? "Artifact", kind: latest.note.split(" · ")[0], versions }}
      onCopy={(s) => navigator.clipboard?.writeText(s)}
      onDownload={(v) => {
        const url = URL.createObjectURL(new Blob([v.source], { type: "text/plain" }));
        const a = document.createElement("a");
        a.href = url;
        a.download = v.filename ?? "artifact.txt";
        a.click();
        URL.revokeObjectURL(url);
      }}
    />
  );
}

function UsageTab({ messages, hello, memories, usage, rateLimits }: Props) {
  const segments = useMemo(() => contextSegments(messages, hello, memories), [messages, hello, memories]);
  const limit = Number((hello?.settings as Record<string, unknown> | undefined)?.["context_window"]) || 64000;
  const { days, models } = useMemo(() => {
    const grouped = usageDays(usage);
    // Pad to the last 7 days so the chart always has a week of bars.
    const have = new Set(grouped.days.map((d) => d.date));
    for (let i = 6; i >= 0; i--) {
      const date = new Date(Date.now() - i * 864e5).toISOString().slice(0, 10);
      if (!have.has(date)) grouped.days.push({ date, byModel: {} });
    }
    grouped.days.sort((a, b) => a.date.localeCompare(b.date));
    for (const d of grouped.days) {
      for (const [id, slot] of Object.entries(d.byModel)) {
        const rate = PRICE_PER_M.find(([re]) => re.test(id))?.[1] ?? 0;
        slot.cost = (slot.tokens / 1e6) * rate;
      }
    }
    return grouped;
  }, [usage]);

  return (
    <>
      <ContextWindowMeter data={{ limit, segments, model: hello?.model }} />
      <UsageSummary data={{ days, models }} title="Usage (est.)" />
      {rateLimits && rateLimits.limits.length > 0 && <RateLimits data={rateLimits} />}
    </>
  );
}

function ToolsTab({ hello, onToggleTools, onReconnectServer }: Props) {
  const [view, setView] = useState<"servers" | "tools">("servers");
  const servers = useMemo(
    () => toolServers(hello, new Set(hello?.tools?.disabled ?? [])),
    [hello],
  );
  if (!servers.length) {
    return <EmptyState compact title="Not connected" description="Waiting for the brain to say hello." />;
  }
  // the brain names MCP tools "server/tool"; built-in tools by their own name
  const keyOf = (serverId: string, tool: string) =>
    serverId.startsWith("mcp:") ? `${serverId.slice(4)}/${tool}` : tool;
  return (
    <div className="flex flex-col gap-2">
      <div role="tablist" aria-label="Tools view" className="flex gap-1 self-start rounded-xl bg-surface-inset p-1 text-xs">
        {(["servers", "tools"] as const).map((v) => (
          <button
            key={v}
            role="tab"
            aria-selected={view === v}
            onClick={() => setView(v)}
            className={cn(
              "rounded-lg px-3 py-1",
              view === v ? "bg-surface-raised text-foreground" : "text-muted-foreground hover:text-foreground",
            )}
          >
            {v === "servers" ? "By server" : "Search all tools"}
          </button>
        ))}
      </div>
      <McpServers
        data={servers}
        view={view}
        onToggleTool={(serverId, tool, enabled) => onToggleTools?.([keyOf(serverId, tool)], enabled)}
        onToggleServer={(serverId, enabled) => {
          const server = servers.find((s) => s.id === serverId);
          if (server) onToggleTools?.(server.tools.map((t) => keyOf(serverId, t.name)), enabled);
        }}
        onReconnect={(server) => {
          if (server.id.startsWith("mcp:")) onReconnectServer?.(server.id.slice(4));
        }}
      />
    </div>
  );
}

function MemoryTab({ memories, sessionStart, onMemoryEdit, onMemoryForget }: Props) {
  const data = useMemo(() => memoriesToPanel(memories, sessionStart), [memories, sessionStart]);
  return (
    <MemoryPanel
      data={data}
      onEdit={(m, text) => onMemoryEdit(Number(m.id), text)}
      onForget={(m) => onMemoryForget(Number(m.id))}
    />
  );
}
