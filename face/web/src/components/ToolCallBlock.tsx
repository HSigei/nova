import { useState, useEffect, useRef } from "react";
import {
  ChevronDown,
  CheckCircle2,
  XCircle,
  Loader2,
  Copy,
  Check,
  Terminal,
  FileText,
  Search,
  Globe,
  FolderOpen,
  Trash2,
  ArrowRightLeft,
  Wrench,
  Recycle,
} from "lucide-react";
import type { ToolCall } from "../theme";
import { getToolIcon } from "../lib/icons";

interface Props {
  call: ToolCall;
}

const TOOL_ICONS: Record<string, React.ReactNode> = {
  run_shell: <Terminal size={14} />,
  bash_tool: <Terminal size={14} />,
  read_file: <FileText size={14} />,
  write_file: <FileText size={14} />,
  edit_file: <FileText size={14} />,
  find: <Search size={14} />,
  grep: <Search size={14} />,
  glob: <Search size={14} />,
  web_search: <Globe size={14} />,
  web_fetch: <Globe size={14} />,
  open_path: <FolderOpen size={14} />,
  delete_file: <Trash2 size={14} />,
  move_file: <ArrowRightLeft size={14} />,
};

function getToolIconComponent(name: string) {
  const lower = (name ?? "").toLowerCase();
  if (lower.includes("shell") || lower.includes("bash") || lower.includes("run_") || lower.includes("command")) {
    return <Terminal size={14} />;
  }
  if (lower.includes("read") || lower.includes("write") || lower.includes("edit") || lower.includes("file")) {
    return <FileText size={14} />;
  }
  if (lower.includes("find") || lower.includes("grep") || lower.includes("glob") || lower.includes("search")) {
    return <Search size={14} />;
  }
  if (lower.includes("web") || lower.includes("fetch") || lower.includes("http")) {
    return <Globe size={14} />;
  }
  if (lower.includes("open") || lower.includes("path")) {
    return <FolderOpen size={14} />;
  }
  if (lower.includes("delete") || lower.includes("remove") || lower.includes("rm")) {
    return <Trash2 size={14} />;
  }
  if (lower.includes("move") || lower.includes("rename")) {
    return <ArrowRightLeft size={14} />;
  }
  return <Wrench size={14} />;
}

function formatArgs(args: string): string {
  const safeArgs = args ?? "";
  try {
    const parsed = JSON.parse(safeArgs);
    return JSON.stringify(parsed, null, 2);
  } catch {
    return safeArgs;
  }
}

export function ToolCallBlock({ call }: Props) {
  const [open, setOpen] = useState(false);
  const [copied, setCopied] = useState(false);
  const autoExpanded = useRef(false);

  useEffect(() => {
    if (call.status === "error" && !autoExpanded.current) {
      setOpen(true);
      autoExpanded.current = true;
    }
  }, [call.status]);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(call.result ?? call.args ?? "");
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Ignore
    }
  };

  const safeName = call.name ?? "";
  const safeArgs = call.args ?? "";
  const safeResult = call.result ?? "";
  const icon = TOOL_ICONS[safeName] || getToolIconComponent(safeName);
  const argsPreview = safeArgs.length > 80 ? safeArgs.slice(0, 80) + "…" : safeArgs;

  return (
    <div className="my-2 rounded-md border border-border bg-panel/70 text-sm overflow-hidden">
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-center gap-2 px-3 py-2 hover:bg-white/5 transition-colors text-left"
      >
        <ChevronDown
          size={14}
          className={`text-muted transition-transform duration-150 ${open ? "rotate-0" : "-rotate-90"}`}
        />
        <span className="text-accent">{icon}</span>
        <span className="font-mono text-accent text-xs">{safeName}</span>
        <span className="flex-1 text-xs text-muted truncate font-mono">{argsPreview ?? ""}</span>
        {safeName === "delete_file" && (
          <span className="tuff-pill bg-warn/10 text-warn text-xs">
            <Recycle size={10} />
            Recycle Bin
          </span>
        )}
        <span className="shrink-0">
          {call.status === "running" && (
            <span className="tuff-pill bg-white/5 text-muted">
              <Loader2 size={12} className="animate-spin" />
              Running
            </span>
          )}
          {call.status === "ok" && (
            <span className="tuff-pill bg-ok/10 text-ok">
              <CheckCircle2 size={12} />
              Done
            </span>
          )}
          {call.status === "error" && (
            <span className="tuff-pill bg-danger/10 text-danger">
              <XCircle size={12} />
              Error
            </span>
          )}
        </span>
        {call.duration !== undefined && (
          <span className="text-xs text-muted/60 font-mono shrink-0">
            {(call.duration / 1000).toFixed(1)}s
          </span>
        )}
      </button>

      {open && (
        <div className="border-t border-border p-3 space-y-2">
          <div>
            <div className="text-xs font-medium text-muted mb-1">Arguments</div>
            <pre className="text-xs font-mono bg-surface p-2 rounded border border-border overflow-x-auto max-h-40">
              {formatArgs(safeArgs)}
            </pre>
          </div>
          {call.result && (
            <div>
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs font-medium text-muted">Result</span>
                <button
                  onClick={handleCopy}
                  className="tuff-btn-ghost p-1 h-6 w-6"
                  title="Copy result"
                >
                  {copied ? <Check size={12} className="text-ok" /> : <Copy size={12} />}
                </button>
              </div>
              <pre className="text-xs font-mono bg-surface p-2 rounded border border-border overflow-x-auto max-h-60 whitespace-pre-wrap">
                {safeResult}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}