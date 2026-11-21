import { useState, useRef, useEffect } from "react";
import { Send, Square, Paperclip, X, FileText, Code } from "lucide-react";

interface Props {
  busy: boolean;
  model: string;
  onSend: (text: string) => void;
  onStop: () => void;
}

type Mode = "ask" | "act" | "plan";

const MODE_PREFIX: Record<Mode, string> = {
  ask: "",
  act: "[mode: act] ",
  plan: "[mode: plan] ",
};

export function Composer({ busy, model, onSend, onStop }: Props) {
  const [text, setText] = useState("");
  const [mode, setMode] = useState<Mode>("ask");
  const [attachments, setAttachments] = useState<{ name: string; content: string }[]>([]);
  const [showDropZone, setShowDropZone] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const adjustHeight = () => {
    const textarea = textareaRef.current;
    if (!textarea) return;
    textarea.style.height = "auto";
    const newHeight = Math.min(textarea.scrollHeight, 5 * 24);
    textarea.style.height = `${newHeight}px`;
  };

  useEffect(() => {
    adjustHeight();
  }, [text]);

  const handleSubmit = () => {
    const trimmed = (text ?? "").trim();
    if (!trimmed && attachments.length === 0) return;

    let finalText = trimmed;
    if (MODE_PREFIX[mode]) {
      finalText = MODE_PREFIX[mode] + finalText;
    }

    if (attachments.length > 0) {
      const attachmentBlocks = attachments
        .map((a) => "```" + a.name + "\n" + a.content + "\n```")
        .join("\n\n");
      finalText = finalText ? `${finalText}\n\n${attachmentBlocks}` : attachmentBlocks;
    }

    onSend(finalText);
    setText("");
    setAttachments([]);
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    } else if (e.key === "Escape" && busy) {
      onStop();
    }
  };

  const handleFileSelect = async (files: FileList | null) => {
    if (!files) return;
    const newAttachments: { name: string; content: string }[] = [];
    for (const file of Array.from(files)) {
      if (file.size > 1024 * 1024) continue;
      const content = await file.text();
      newAttachments.push({ name: file.name, content });
    }
    setAttachments((prev) => [...prev, ...newAttachments]);
    setShowDropZone(false);
  };

  const removeAttachment = (index: number) => {
    setAttachments((prev) => prev.filter((_, i) => i !== index));
  };

  return (
    <div className="border-t border-border bg-panel p-3 space-y-2">
      <div className="flex items-center gap-2">
        <div className="flex rounded-md border border-border bg-surface p-0.5">
          {(["ask", "act", "plan"] as Mode[]).map((m) => (
            <button
              key={m}
              onClick={() => setMode(m)}
              className={`px-3 py-1 text-xs font-medium rounded transition-colors ${
                mode === m
                  ? "bg-accent text-surface"
                  : "text-muted hover:text-foreground"
              }`}
            >
              {(m ?? "").charAt(0).toUpperCase() + (m ?? "").slice(1)}
            </button>
          ))}
        </div>
      </div>

      <div className="relative">
        <textarea
          ref={textareaRef}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={busy ? "Nova is working…" : "Ask Nova to do something…"}
          className="tuff-input min-h-[40px] max-h-[120px] resize-none pr-20"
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
              disabled={!(text ?? "").trim() && attachments.length === 0}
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
              className="flex items-center gap-1.5 rounded-md border border-border bg-surface px-2 py-1 text-xs"
            >
              <FileText size={12} className="text-accent" />
              <span className="font-mono truncate max-w-[200px]">{att.name}</span>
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
        <div className="text-xs text-muted/60">
          {mode !== "ask" && `Mode: ${mode}`}
        </div>
      </div>

      {showDropZone && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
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
              <p className="text-sm text-muted">Drop text/code files here</p>
              <p className="text-xs text-muted/60 mt-1">or click to browse</p>
              <input
                ref={fileInputRef}
                type="file"
                multiple
                accept=".txt,.md,.js,.ts,.tsx,.jsx,.py,.json,.css,.html,.svg"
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