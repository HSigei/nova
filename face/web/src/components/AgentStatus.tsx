import { useState, useEffect } from "react";
import { Wifi, WifiOff, Cpu, Zap, Loader2, Square, Code2 } from "lucide-react";

interface Props {
  state: string;
  active: boolean;
  onStop: () => void;
  online: boolean;
  model: string;
  tokenCount: number;
  /** Whether code mode is on (null: not known yet). */
  codeMode?: { on: boolean; tools?: number } | null;
}

const LABEL: Record<string, string> = {
  starting: "Starting…",
  thinking: "Thinking…",
  working: "Working…",
  running_command: "Running command…",
  deleting: "Deleting…",
  idle: "Ready",
};

export function AgentStatus({ state, active, onStop, online, model, tokenCount, codeMode }: Props) {
  const [animatedDots, setAnimatedDots] = useState("");

  useEffect(() => {
    if (!active) {
      setAnimatedDots("");
      return;
    }
    let dots = "";
    const interval = setInterval(() => {
      dots = dots.length >= 3 ? "." : dots + ".";
      setAnimatedDots(dots);
    }, 400);
    return () => clearInterval(interval);
  }, [active]);

  return (
    <div className="border-t border-border bg-panel px-4 py-2 shrink-0">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5">
            <span
              className={`tuff-status-dot ${online ? "ok" : ""}`}
              style={{
                background: online ? "var(--ok)" : "var(--danger)",
              }}
            />
            <span className="text-xs text-muted font-mono">
              {online ? "Connected" : "Disconnected"}
            </span>
          </div>

          <div className="flex items-center gap-1.5">
            {active ? (
              <>
                <Loader2 size={12} className="text-accent animate-spin" />
                <span className="text-xs text-muted">
                  {LABEL[state] || state}{animatedDots}
                </span>
              </>
            ) : (
              <>
                <span
                  className="tuff-status-dot ok"
                  style={{ background: "var(--ok)" }}
                />
                <span className="text-xs text-muted">Ready</span>
              </>
            )}
          </div>

          {tokenCount > 0 && (
            <div className="flex items-center gap-1.5">
              <Zap size={12} className="text-violet" />
              <span className="text-xs font-mono text-violet">
                ~{tokenCount} tokens
              </span>
            </div>
          )}
        </div>

        <div className="flex items-center gap-2">
          {codeMode && (
            <span
              className={`tuff-pill flex items-center gap-1 font-mono text-xs ${codeMode.on ? "bg-ok/10 text-ok" : "bg-white/5 text-muted"}`}
              title={
                codeMode.on
                  ? `Code mode on: the model gets one run_code tool and a short index instead of every tool schema${codeMode.tools ? ` (${codeMode.tools} tools reachable)` : ""}`
                  : "Code mode off: tool schemas are sent directly (local model, or turned off in config.json code_mode)"
              }
            >
              <Code2 size={12} />
              code {codeMode.on ? "on" : "off"}
            </span>
          )}
          {model && (
            <span className="tuff-pill bg-white/5 text-muted font-mono text-xs">
              {model}
            </span>
          )}
          {active && (
            <button
              onClick={onStop}
              className="tuff-btn-danger text-xs"
            >
              <Square size={12} />
              Stop
            </button>
          )}
        </div>
      </div>
    </div>
  );
}