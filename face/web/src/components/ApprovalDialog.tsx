import { useEffect, useMemo, useState } from "react";
import type { PendingApproval } from "../theme";
import {
  ToolApprovalQueue,
  type ToolApprovalRequest,
  type ToolRisk,
} from "@/components/ui/tool-approval-queue";

interface Props {
  req: PendingApproval;
  agentName?: string;
  onRespond: (allow: boolean, scope?: "once" | "session" | "always") => void;
}

const SHELL = /^(run_shell|bash_tool|powershell|shell)$/;

function riskOf(tool: string): ToolRisk {
  if (SHELL.test(tool) || /delete|remove|kill|format|registry/i.test(tool)) return "high";
  if (/write|edit|create|move|rename|replace|send|email|install/i.test(tool)) return "medium";
  return "low";
}

function toRequest(req: PendingApproval, agent?: string): ToolApprovalRequest {
  const summary = req.summary || "";
  const firstLine = summary.split("\n")[0] || req.tool;
  if (SHELL.test(req.tool)) {
    const command = summary.replace(/^Run this command:\s*/i, "").trim();
    return {
      id: req.id,
      tool: req.tool,
      title: "Run a shell command",
      risk: "high",
      agent,
      payload: { kind: "shell", command },
    };
  }
  return {
    id: req.id,
    tool: req.tool,
    title: firstLine.slice(0, 120),
    risk: riskOf(req.tool),
    agent,
    payload: { kind: "json", args: { summary } },
  };
}

export function ApprovalDialog({ req, agentName, onRespond }: Props) {
  const [countdown, setCountdown] = useState(Math.round(req.timeout));
  const data = useMemo(() => [toRequest(req, agentName)], [req, agentName]);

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
  }, [req.id, onRespond]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onRespond(false);
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onRespond]);

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/75 p-4 pb-24">
      <div className="w-full max-w-xl">
        <ToolApprovalQueue
          data={data}
          layout="flat"
          defaultExpanded={req.id}
          onDecide={(_requests, decision, scope) => onRespond(decision === "approved", scope)}
        />
        <p className="mt-2 text-center text-xs text-muted-foreground tabular-nums">
          Auto-deny in <span className="text-warning">{countdown}s</span> · Esc to deny
        </p>
      </div>
    </div>
  );
}
