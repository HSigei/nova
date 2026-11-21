import { useEffect, useState, useRef } from "react";
import { AlertTriangle, X, Check } from "lucide-react";
import type { PendingApproval } from "../theme";

interface Props {
  req: PendingApproval;
  onRespond: (allow: boolean) => void;
}

export function ApprovalDialog({ req, onRespond }: Props) {
  const [countdown, setCountdown] = useState(req.timeout);
  const dialogRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const timer = setInterval(() => {
      setCountdown((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          onRespond(false);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, [req.timeout, onRespond]);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onRespond(false);
      } else if (e.key === "Enter") {
        onRespond(true);
      }
    };

    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [onRespond]);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (dialogRef.current && !dialogRef.current.contains(e.target as Node)) {
        onRespond(false);
      }
    };

    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [onRespond]);

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/60 backdrop-blur-sm p-4">
      <div
        ref={dialogRef}
        className="w-full max-w-[640px] tuff-card shadow-2xl overflow-hidden"
        style={{ boxShadow: "0 20px 40px rgba(0,0,0,0.5)" }}
      >
        <div className="flex items-center gap-3 border-b border-border px-4 py-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-warn/10">
            <AlertTriangle size={16} className="text-warn" />
          </div>
          <div>
            <h3 className="text-sm font-semibold">Nova wants to run a tool</h3>
            <p className="text-xs text-muted font-mono">{req.tool}</p>
          </div>
        </div>

        <div className="p-4">
          <div className="text-xs font-medium text-muted mb-1">Summary</div>
          <pre className="text-xs font-mono bg-surface p-3 rounded border border-border overflow-x-auto whitespace-pre-wrap max-h-48">
            {req.summary}
          </pre>
        </div>

        <div className="flex items-center justify-between border-t border-border px-4 py-3">
          <div className="text-xs text-muted">
            Auto-deny in <span className="font-mono text-warn">{countdown}s</span>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => onRespond(false)}
              className="tuff-btn-ghost"
            >
              <X size={14} />
              Deny
            </button>
            <button
              onClick={() => onRespond(true)}
              className="tuff-btn-primary"
            >
              <Check size={14} />
              Allow
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}