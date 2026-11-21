import { useState, useMemo } from "react";
import {
  Activity,
  FolderOpen,
  Terminal,
  BarChart3,
  ChevronRight,
  ChevronDown,
  Clock,
  Cpu,
  HardDrive,
  Zap,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Loader2,
} from "lucide-react";
import type { InspectorTab, Message, ToolCall, HelloData } from "../theme";
import { formatDuration, formatTokenCount } from "../lib/utils";

interface Props {
  isOpen: boolean;
  activeTab: InspectorTab;
  onTabChange: (tab: InspectorTab) => void;
  messages: Message[];
  state: string;
  hello: HelloData | null;
  sessionStart: number;
}

interface TimelineEvent {
  id: string;
  type: "tool_start" | "tool_result" | "error" | "state";
  tool?: string;
  args?: string;
  result?: string;
  ok?: boolean;
  duration?: number;
  ts: number;
}

interface FileOperation {
  path: string;
  operation: "created" | "modified" | "deleted" | "moved";
  ts: number;
}

interface TerminalEntry {
  command: string;
  duration?: number;
  exitCode?: number;
  stdout?: string;
  stderr?: string;
  ts: number;
}

export function Inspector({
  isOpen,
  activeTab,
  onTabChange,
  messages,
  state,
  hello,
  sessionStart,
}: Props) {
  const [expandedEntries, setExpandedEntries] = useState<Set<string>>(new Set());

  const toggleEntry = (id: string) => {
    setExpandedEntries((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const timeline = useMemo(() => {
    const events: TimelineEvent[] = [];
    (messages ?? []).forEach((msg) => {
      const safeMsg = msg && typeof msg === "object" ? msg : { id: "", role: "", text: "", toolCalls: [], ts: 0 };
      if (safeMsg.toolCalls) {
        safeMsg.toolCalls.forEach((tc) => {
          events.push({
            id: tc.id,
            type: "tool_start",
            tool: tc.name,
            args: tc.args,
            ts: safeMsg.ts,
          });
          if (tc.status !== "running") {
            events.push({
              id: tc.id + "_result",
              type: "tool_result",
              tool: tc.name,
              result: tc.result,
              ok: tc.status === "ok",
              duration: tc.duration,
              ts: safeMsg.ts + 1,
            });
          }
        });
      }
      if (safeMsg.role === "system") {
        events.push({
          id: safeMsg.id,
          type: "state",
          result: safeMsg.text ?? "",
          ts: safeMsg.ts,
        });
      }
    });
    return events.slice(-20).reverse();
  }, [messages]);

  const fileOps = useMemo(() => {
    const ops: FileOperation[] = [];
    (messages ?? []).forEach((msg) => {
      const safeMsg = msg && typeof msg === "object" ? msg : { id: "", role: "", text: "", toolCalls: [], ts: 0 };
      if (safeMsg.toolCalls) {
        safeMsg.toolCalls.forEach((tc) => {
          const args = (tc.args ?? "").toLowerCase();
          let path = "";
          let operation: FileOperation["operation"] = "modified";

          const tcName = (tc.name ?? "").toLowerCase();
          if (tcName.includes("write") || tcName.includes("create")) {
            operation = "created";
            path = extractPath(args);
          } else if (tcName.includes("edit") || tcName.includes("update")) {
            operation = "modified";
            path = extractPath(args);
          } else if (tcName.includes("delete") || tcName.includes("remove")) {
            operation = "deleted";
            path = extractPath(args);
          } else if (tcName.includes("move") || tcName.includes("rename")) {
            operation = "moved";
            path = extractPath(args);
          }

          if (path) {
            ops.push({ path, operation, ts: safeMsg.ts });
          }
        });
      }
    });
    return ops.reverse();
  }, [messages]);

  const terminalEntries = useMemo(() => {
    const entries: TerminalEntry[] = [];
    (messages ?? []).forEach((msg) => {
      const safeMsg = msg && typeof msg === "object" ? msg : { id: "", role: "", text: "", toolCalls: [], ts: 0 };
      if (safeMsg.toolCalls) {
        safeMsg.toolCalls.forEach((tc) => {
          const tcName = (tc.name ?? "").toLowerCase();
          if (tcName.includes("shell") || tcName.includes("bash") || tcName.includes("run_")) {
            entries.push({
              command: tc.args,
              duration: tc.duration,
              exitCode: tc.status === "ok" ? 0 : 1,
              stdout: tc.result,
              stderr: tc.status === "error" ? tc.result : undefined,
              ts: safeMsg.ts,
            });
          }
        });
      }
    });
    return entries.reverse();
  }, [messages]);

  const tokenStats = useMemo(() => {
    let input = 0;
    let output = 0;
    (messages ?? []).forEach((msg) => {
      const safeMsg = msg && typeof msg === "object" ? msg : { id: "", role: "", text: "", toolCalls: [], ts: 0 };
      if (safeMsg.role === "assistant") {
        output += Math.ceil((safeMsg.text ?? "").length / 4);
      } else if (safeMsg.role === "user") {
        input += Math.ceil((safeMsg.text ?? "").length / 4);
      }
    });
    return { input, output, total: input + output };
  }, [messages]);

  const sessionDuration = Math.floor((Date.now() - sessionStart) / 1000);

  if (!isOpen) return null;

  return (
    <aside className="w-[320px] h-full border-l border-border bg-panel flex flex-col transition-all duration-200">
      <div className="flex h-10 border-b border-border">
        {(["activity", "files", "terminal", "usage"] as InspectorTab[]).map((tab) => (
          <button
            key={tab}
            onClick={() => onTabChange(tab)}
            className={`flex-1 flex items-center justify-center gap-1.5 text-xs font-medium transition-colors ${
              activeTab === tab
                ? "text-accent border-b-2 border-accent"
                : "text-muted hover:text-foreground"
            }`}
          >
            {tab === "activity" && <Activity size={14} />}
            {tab === "files" && <FolderOpen size={14} />}
            {tab === "terminal" && <Terminal size={14} />}
            {tab === "usage" && <BarChart3 size={14} />}
            <span className="capitalize">{tab}</span>
          </button>
        ))}
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {activeTab === "activity" && (
          <div className="space-y-3">
            <div className="tuff-card p-3">
              <div className="flex items-center gap-2 mb-2">
                <Loader2 size={14} className={`text-accent ${state !== "idle" ? "animate-spin" : ""}`} />
                <span className="text-xs font-medium">Current step</span>
              </div>
              <p className="text-sm font-mono text-foreground capitalize">{state || "idle"}</p>
            </div>

            <div className="space-y-1">
              <h4 className="text-xs font-semibold text-muted/70 uppercase tracking-wider">Timeline</h4>
              {timeline.length === 0 ? (
                <p className="text-xs text-muted/50 py-4 text-center">No activity yet</p>
              ) : (
                timeline.map((event) => (
                  <div key={event.id} className="tuff-card p-2">
                    <div className="flex items-center gap-2">
                      {event.type === "tool_start" && <Zap size={12} className="text-accent" />}
                      {event.type === "tool_result" && (event.ok ? <CheckCircle2 size={12} className="text-ok" /> : <XCircle size={12} className="text-danger" />)}
                      {event.type === "error" && <AlertTriangle size={12} className="text-danger" />}
                      {event.type === "state" && <Activity size={12} className="text-muted" />}
                      <span className="text-xs font-mono text-foreground">{event.tool || event.type}</span>
                      <span className="ml-auto text-xs text-muted/60">{formatDuration(event.duration || 0)}</span>
                    </div>
                    {event.args && (
                      <p className="mt-1 text-xs text-muted/70 font-mono truncate">{event.args}</p>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
        )}

        {activeTab === "files" && (
          <div className="space-y-3">
            <div className="tuff-card p-3">
              <div className="flex items-center gap-2 mb-1">
                <HardDrive size={14} className="text-muted" />
                <span className="text-xs font-medium">Workspace</span>
              </div>
              <p className="text-xs font-mono text-muted truncate">{hello?.tools?.folders?.[0] ?? "unknown"}</p>
            </div>

            <div className="space-y-1">
              <h4 className="text-xs font-semibold text-muted/70 uppercase tracking-wider">Touched files</h4>
              {fileOps.length === 0 ? (
                <p className="text-xs text-muted/50 py-4 text-center">No files touched yet</p>
              ) : (
                fileOps.map((op, i) => (
                  <div key={i} className="tuff-card p-2">
                    <div className="flex items-center gap-2">
                      <span className={`text-xs font-mono ${op.operation === "created" ? "text-ok" : op.operation === "deleted" ? "text-danger" : "text-accent"}`}>
                        {op.operation}
                      </span>
                      <span className="text-xs text-muted/60 ml-auto">{formatDuration(Date.now() - op.ts)}</span>
                    </div>
                    <p className="mt-1 text-xs font-mono text-foreground truncate">{op.path}</p>
                  </div>
                ))
              )}
            </div>
          </div>
        )}

        {activeTab === "terminal" && (
          <div className="space-y-3">
            <h4 className="text-xs font-semibold text-muted/70 uppercase tracking-wider">Commands</h4>
            {terminalEntries.length === 0 ? (
              <p className="text-xs text-muted/50 py-4 text-center">No commands run yet</p>
            ) : (
              terminalEntries.map((entry, i) => (
                <div key={i} className="tuff-card">
                  <button
                    onClick={() => toggleEntry(`term-${i}`)}
                    className="w-full flex items-center gap-2 p-2 text-left hover:bg-white/5 transition-colors"
                  >
                    {expandedEntries.has(`term-${i}`) ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                    <span className="text-xs font-mono text-foreground truncate flex-1">{entry.command}</span>
                    <span className={`text-xs font-mono ${entry.exitCode === 0 ? "text-ok" : "text-danger"}`}>
                      {entry.exitCode === 0 ? "0" : "1"}
                    </span>
                  </button>
                  {expandedEntries.has(`term-${i}`) && (
                    <div className="border-t border-border p-2 space-y-1">
                      <div className="text-xs font-mono text-muted/70">
                        Duration: {formatDuration(entry.duration || 0)}
                      </div>
                      {entry.stdout && (
                        <pre className="text-xs font-mono text-foreground bg-surface p-2 rounded overflow-x-auto max-h-40">
                          {entry.stdout}
                        </pre>
                      )}
                      {entry.stderr && (
                        <pre className="text-xs font-mono text-danger bg-surface p-2 rounded overflow-x-auto max-h-40">
                          {entry.stderr}
                        </pre>
                      )}
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        )}

        {activeTab === "usage" && (
          <div className="space-y-3">
            <div className="tuff-card p-3">
              <div className="flex items-center gap-2 mb-2">
                <Cpu size={14} className="text-muted" />
                <span className="text-xs font-medium">Model</span>
              </div>
              <p className="text-sm font-mono text-foreground">{hello?.model ?? "unknown"}</p>
            </div>

            <div className="tuff-card p-3">
              <div className="flex items-center gap-2 mb-2">
                <Zap size={14} className="text-muted" />
                <span className="text-xs font-medium">Tokens</span>
              </div>
              <div className="space-y-1">
                <div className="flex justify-between text-xs">
                  <span className="text-muted">Input</span>
                  <span className="font-mono text-foreground">{formatTokenCount(tokenStats.input)}</span>
                </div>
                <div className="flex justify-between text-xs">
                  <span className="text-muted">Output</span>
                  <span className="font-mono text-foreground">{formatTokenCount(tokenStats.output)}</span>
                </div>
                <div className="flex justify-between text-xs">
                  <span className="text-muted">Total</span>
                  <span className="font-mono text-foreground">{formatTokenCount(tokenStats.total)}</span>
                </div>
              </div>
            </div>

            <div className="tuff-card p-3">
              <div className="flex items-center gap-2 mb-2">
                <HardDrive size={14} className="text-muted" />
                <span className="text-xs font-medium">Context</span>
              </div>
              <div className="h-2 bg-surface rounded-full overflow-hidden">
                <div
                  className="h-full bg-accent transition-all duration-300"
                  style={{ width: "0%" }}
                />
              </div>
              <p className="mt-1 text-xs text-muted/60">unavailable</p>
            </div>

            <div className="tuff-card p-3">
              <div className="flex items-center gap-2 mb-2">
                <Clock size={14} className="text-muted" />
                <span className="text-xs font-medium">Session duration</span>
              </div>
              <p className="text-sm font-mono text-foreground">{formatDuration(sessionDuration * 1000)}</p>
            </div>
          </div>
        )}
      </div>
    </aside>
  );
}

function extractPath(args: string): string {
  const match = args.match(/["']?([^"'\s]+)["']?/);
  return match ? match[1] : args.slice(0, 50);
}