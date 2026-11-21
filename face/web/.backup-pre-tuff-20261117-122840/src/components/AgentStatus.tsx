import { useState, useEffect } from "react";
import { Wifi, WifiOff, Cpu, Zap, Loader2, Square } from "lucide-react";

interface Props {
  state: string;
  active: boolean;
  onStop: () => void;
  online: boolean;
  model: string;
  tokenCount: number;
}

const LABEL: Record<string, string> = {
  starting: "Starting…",
  thinking: "Thinking…",
  working: "Working…",
  running_command: "Running command…",
  deleting: "Deleting…",
  idle: "Ready",
};

export function AgentStatus({ state, active, onStop, online, model, tokenCount }: Props) {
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