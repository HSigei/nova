import { useState, useRef, useEffect, useMemo } from "react";
import { Send, Square, Paperclip, X, FileText, Code, Folder, AtSign, Slash } from "lucide-react";
import { Segmented } from "@/components/ui/segmented-control";
import type { AgentMode } from "../theme";

interface Props {
  busy: boolean;
  model: string;
  mode: AgentMode;
  onModeChange: (mode: AgentMode) => void;
  onSend: (text: string) => void;
  onStop: () => void;
  /** Ask the server for workspace paths matching `q`; results arrive as `fileItems`. */
  onQueryFiles: (q: string) => void;
  fileItems: string[];
  /** Save a dropped/pasted file in the workspace; resolves with its path. */
  onUpload: (file: File) => Promise<{ path?: string; error?: string }>;
}

type Attachment = { name: string; path?: string; error?: string; preview?: string };

const IMAGE_RE = /\.(png|jpe?g|gif|bmp|webp)$/i;

const MODES: { value: AgentMode; label: string; hint: string }[] = [
  { value: "ask", label: "Ask", hint: "Checks with you before any change or command" },
  { value: "smart", label: "Smart", hint: "Reads freely; changes follow your permission settings" },
  { value: "auto", label: "Auto", hint: "Runs everything allowed without asking; risky commands still ask" },
  { value: "plan", label: "Plan", hint: "Looks around and proposes a plan; changes nothing" },
];

const COMMANDS: { cmd: string; hint: string }[] = [
  { cmd: "/plan", hint: "Plan first, change nothing until approved" },
  { cmd: "/undo", hint: "Revert every file the last request changed" },
  { cmd: "/checkpoints", hint: "List requests that changed files" },
  { cmd: "/mode", hint: "ask · smart · auto · plan" },
  { cmd: "/cd", hint: "Set the project folder" },
  { cmd: "/init", hint: "Study the project and write NOVA.md" },
  { cmd: "/compact", hint: "Summarise the chat to free context" },
  { cmd: "/clear", hint: "Start a fresh conversation" },
  { cmd: "/mcp", hint: "MCP servers and their tools" },
  { cmd: "/tools", hint: "What Nova can use" },
  { cmd: "/allowed", hint: "Tools allowed for this session" },
  { cmd: "/help", hint: "All commands" },
];

type Popup =
  | { kind: "file"; start: number; end: number; query: string }
  | { kind: "command"; query: string }
  | null;

/** The @mention being typed at the caret, if any. */
function mentionAt(text: string, caret: number) {
  const before = text.slice(0, caret);
  const m = /(^|[\s(])@("[^"]*|[^\s@"]*)$/.exec(before);
  if (!m) return null;
  const start = caret - m[2].length - 1;
  let end = caret;
  while (end < text.length && !/\s/.test(text[end])) end++;
  return { start, end, query: m[2].replace(/^"/, "") };
}

export function Composer({ busy, model, mode, onModeChange, onSend, onStop, onQueryFiles, fileItems, onUpload }: Props) {
  const [text, setText] = useState("");
  const [attachments, setAttachments] = useState<Attachment[]>([]);
  const [dragging, setDragging] = useState(false);

  // a file dropped anywhere in the window must not make the page navigate to it
  useEffect(() => {
    const stop = (e: DragEvent) => {
      if (e.dataTransfer?.types?.includes("Files")) e.preventDefault();
    };
    window.addEventListener("dragover", stop);
    window.addEventListener("drop", stop);
    return () => {
      window.removeEventListener("dragover", stop);
      window.removeEventListener("drop", stop);
    };
  }, []);
  const [showDropZone, setShowDropZone] = useState(false);
  const [popup, setPopup] = useState<Popup>(null);
  const [highlight, setHighlight] = useState(0);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const adjustHeight = () => {
    const textarea = textareaRef.current;
    if (!textarea) return;
    textarea.style.height = "auto";
    // an empty box stays one line: Chromium counts a wrapped placeholder in scrollHeight
    if (!textarea.value) return;
    const newHeight = Math.min(textarea.scrollHeight, 8 * 24);
    textarea.style.height = `${newHeight}px`;
  };

  useEffect(() => {
    adjustHeight();
  }, [text, busy, mode]);

  useEffect(() => {
    window.addEventListener("resize", adjustHeight);
    return () => window.removeEventListener("resize", adjustHeight);
  }, []);

  const commandItems = useMemo(
    () => (popup?.kind === "command" ? COMMANDS.filter((c) => c.cmd.startsWith("/" + popup.query.toLowerCase())) : []),
    [popup],
  );
  const items: string[] = popup?.kind === "file" ? fileItems : commandItems.map((c) => c.cmd);
  const open = popup !== null && items.length > 0;

  const refreshPopup = (value: string, caret: number) => {
    const slash = /^\/(\w*)$/.exec(value);
    if (slash) {
      setPopup({ kind: "command", query: slash[1] });
      setHighlight(0);
      return;
    }
    const m = mentionAt(value, caret);
    if (m) {
      setPopup({ kind: "file", ...m });
      setHighlight(0);
      onQueryFiles(m.query);
      return;
    }
    setPopup(null);
  };

  const choose = (item: string) => {
    if (!popup) return;
    if (popup.kind === "command") {
      setText(item + " ");
    } else {
      const quoted = /\s/.test(item) ? `"${item}"` : item;
      const next = text.slice(0, popup.start) + "@" + quoted + (item.endsWith("/") ? "" : " ") + text.slice(popup.end);
      setText(next);
      const caret = popup.start + 1 + quoted.length + (item.endsWith("/") ? 0 : 1);
      requestAnimationFrame(() => {
        const ta = textareaRef.current;
        if (!ta) return;
        ta.focus();
        ta.setSelectionRange(caret, caret);
        if (item.endsWith("/")) refreshPopup(next, caret);
      });
    }
    if (popup.kind === "command" || !item.endsWith("/")) setPopup(null);
    requestAnimationFrame(() => textareaRef.current?.focus());
  };

  const handleSubmit = () => {
    const trimmed = (text ?? "").trim();
    const ready = attachments.filter((a) => a.path);
    if (attachments.some((a) => !a.path && !a.error)) return; // still uploading
    if (!trimmed && ready.length === 0) return;

    let finalText = trimmed || (ready.some((a) => IMAGE_RE.test(a.name)) ? "Look at this." : "Have a look at this.");
    if (ready.length > 0) {
      // @"path" mentions: the brain attaches text and documents, and points the agent at images
      finalText += "\n\n" + ready.map((a) => `@"${a.path}"`).join(" ");
    }

    onSend(finalText);
    setText("");
    setAttachments([]);
    setPopup(null);
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (open) {
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        const step = e.key === "ArrowDown" ? 1 : -1;
        setHighlight((h) => (h + step + items.length) % items.length);
        return;
      }
      if (e.key === "Tab" || (e.key === "Enter" && !e.shiftKey && popup?.kind === "file")) {
        e.preventDefault();
        choose(items[Math.min(highlight, items.length - 1)]);
        return;
      }
      if (e.key === "Escape") {
        e.preventDefault();
        setPopup(null);
        return;
      }
    }
    if (e.key === "Tab" && e.shiftKey) {
      e.preventDefault();
      const i = MODES.findIndex((m) => m.value === mode);
      onModeChange(MODES[(i + 1) % MODES.length].value);
      return;
    }
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    } else if (e.key === "Escape" && busy) {
      onStop();
    }
  };

  const handleFileSelect = (files: FileList | File[] | null) => {
    setShowDropZone(false);
    setDragging(false);
    for (const raw of Array.from(files || [])) {
      // pasted screenshots arrive nameless as "image.png"
      const name = raw.name && raw.name !== "image.png" ? raw.name : `pasted-${Date.now()}.${(raw.type.split("/")[1] || "png").replace("jpeg", "jpg")}`;
      const file = raw.name === name ? raw : new File([raw], name, { type: raw.type });
      const preview = raw.type.startsWith("image/") ? URL.createObjectURL(raw) : undefined;
      setAttachments((prev) => [...prev, { name, preview }]);
      onUpload(file).then((r) =>
        setAttachments((prev) => prev.map((a) => (a.name === name && !a.path && !a.error ? { ...a, ...r } : a))),
      );
    }
    requestAnimationFrame(() => textareaRef.current?.focus());
  };

  const handlePaste = (e: React.ClipboardEvent<HTMLTextAreaElement>) => {
    const files = Array.from(e.clipboardData.files || []);
    if (files.length === 0) return; // plain text paste
    e.preventDefault();
    handleFileSelect(files);
  };

  const removeAttachment = (index: number) => {
    setAttachments((prev) => {
      const gone = prev[index];
      if (gone?.preview) URL.revokeObjectURL(gone.preview);
      return prev.filter((_, i) => i !== index);
    });
  };

  const uploading = attachments.some((a) => !a.path && !a.error);

  const modeHint = MODES.find((m) => m.value === mode)?.hint;

  return (
    <div
      className="relative border-t border-border bg-panel p-3 space-y-2"
      onDragEnter={(e) => {
        if (e.dataTransfer.types.includes("Files")) setDragging(true);
      }}
      onDragOver={(e) => {
        if (e.dataTransfer.types.includes("Files")) e.preventDefault();
      }}
      onDragLeave={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget as Node)) setDragging(false);
      }}
      onDrop={(e) => {
        e.preventDefault();
        handleFileSelect(e.dataTransfer.files);
      }}
    >
      {dragging && (
        <div className="pointer-events-none absolute inset-1 z-40 flex items-center justify-center rounded-lg border-2 border-dashed border-accent/60 bg-black/70 text-sm text-foreground">
          <Paperclip size={16} className="mr-2 text-accent" /> Drop to attach: images, PDFs, Word, Excel, code, anything
        </div>
      )}
      <div className="flex items-center gap-3">
        <Segmented
          label="Approval mode"
          size="sm"
          options={MODES.map((m) => ({ value: m.value, label: m.label }))}
          value={mode}
          onValueChange={onModeChange}
        />
        <span className={`truncate text-xs ${mode === "plan" ? "text-violet-300" : mode === "auto" ? "text-warning" : "text-muted"}`}>
          {modeHint}
        </span>
      </div>

      <div className="relative">
        {open && (
          <div
            role="listbox"
            className="absolute bottom-full left-0 z-30 mb-2 max-h-64 w-full max-w-lg overflow-y-auto rounded-lg border border-border bg-elevated p-1 shadow-2xl"
          >
            <div className="flex items-center gap-1.5 px-2 pb-1 pt-0.5 text-[11px] uppercase tracking-wide text-muted">
              {popup?.kind === "file" ? <AtSign size={11} /> : <Slash size={11} />}
              {popup?.kind === "file" ? "Attach a file or folder" : "Commands"}
              <span className="ml-auto normal-case tracking-normal text-muted/60">↑↓ · Tab</span>
            </div>
            {items.map((item, i) => {
              const cmd = commandItems.find((c) => c.cmd === item);
              const isDir = item.endsWith("/");
              return (
                <button
                  key={item}
                  role="option"
                  aria-selected={i === highlight}
                  onMouseDown={(e) => {
                    e.preventDefault();
                    choose(item);
                  }}
                  onMouseEnter={() => setHighlight(i)}
                  className={`flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-sm ${
                    i === highlight ? "bg-surface text-foreground" : "text-muted"
                  }`}
                >
                  {popup?.kind === "file" ? (
                    isDir ? <Folder size={13} className="shrink-0 text-accent" /> : <FileText size={13} className="shrink-0" />
                  ) : null}
                  <span className="truncate font-mono text-xs">{item}</span>
                  {cmd && <span className="ml-auto truncate text-xs text-muted/70">{cmd.hint}</span>}
                </button>
              );
            })}
          </div>
        )}
        <textarea
          ref={textareaRef}
          value={text}
          onChange={(e) => {
            setText(e.target.value);
            refreshPopup(e.target.value, e.target.selectionStart ?? e.target.value.length);
          }}
          onKeyDown={handleKeyDown}
          onPaste={handlePaste}
          onBlur={() => setTimeout(() => setPopup(null), 120)}
          placeholder={
            busy
              ? "Nova is working…"
              : mode === "plan"
                ? "Describe the task; Nova will come back with a plan…"
                : "Ask Nova to do something… (@ to attach a file, / for commands)"
          }
          className="tuff-input min-h-[40px] max-h-[192px] resize-none pr-20"
          rows={1}
          disabled={busy}
        />
        <div className="absolute right-2 top-2 flex items-center gap-1">
          {busy ? (
            <button
              onClick={onStop}
              className="tuff-btn-danger p-1.5 h-8 w-8"
              title="Stop generation"
            >
              <Square size={14} />
            </button>
          ) : (
            <button
              onClick={handleSubmit}
              disabled={uploading || (!(text ?? "").trim() && !attachments.some((a) => a.path))}
              className="tuff-btn-primary p-1.5 h-8 w-8"
              title="Send"
            >
              <Send size={14} />
            </button>
          )}
        </div>
      </div>

      {attachments.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {attachments.map((att, i) => (
            <div
              key={i}
              title={att.error || att.path || "Uploading…"}
              className={`flex items-center gap-1.5 rounded-md border bg-surface px-2 py-1 text-xs ${
                att.error ? "border-danger/60 text-danger" : "border-border"
              }`}
            >
              {att.preview ? (
                <img src={att.preview} alt="" className="h-8 w-8 rounded object-cover" />
              ) : (
                <FileText size={12} className="text-accent" />
              )}
              <span className="font-mono truncate max-w-[200px]">{att.name}</span>
              {!att.path && !att.error && <span className="text-muted">uploading…</span>}
              {att.error && <span className="truncate max-w-[180px]">{att.error}</span>}
              <button
                onClick={() => removeAttachment(i)}
                className="text-muted hover:text-danger transition-colors"
              >
                <X size={12} />
              </button>
            </div>
          ))}
        </div>
      )}

      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowDropZone(true)}
            className="tuff-btn-ghost p-1.5"
            title="Attach file"
          >
            <Paperclip size={16} />
          </button>
          <span className="text-xs text-muted font-mono">{model}</span>
        </div>
        <div className="text-xs text-muted/60">Shift+Tab switches mode</div>
      </div>

      {showDropZone && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4">
          <div className="w-full max-w-md tuff-card shadow-xl p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold">Attach files</h3>
              <button
                onClick={() => setShowDropZone(false)}
                className="tuff-btn-ghost p-1"
              >
                <X size={16} />
              </button>
            </div>
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                handleFileSelect(e.dataTransfer.files);
              }}
              className="border-2 border-dashed border-border rounded-lg p-8 text-center hover:border-accent/50 transition-colors"
            >
              <Code size={32} className="mx-auto text-muted mb-2" />
              <p className="text-sm text-muted">Drop any files here: images, PDFs, Word, Excel, code</p>
              <p className="text-xs text-muted/60 mt-1">or click to browse · you can also paste screenshots into the box</p>
              <input
                ref={fileInputRef}
                type="file"
                multiple
                onChange={(e) => handleFileSelect(e.target.files)}
                className="hidden"
              />
              <button
                onClick={() => fileInputRef.current?.click()}
                className="mt-3 tuff-btn-primary"
              >
                Browse files
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
