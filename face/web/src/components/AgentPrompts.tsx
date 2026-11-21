import { useEffect, useRef, useState } from "react";
import { MessageCircleQuestion, ListChecks, Play, PencilLine, X } from "lucide-react";
import type { AskRequest } from "../theme";

/** Nova's ask_user question: pick an option or type an answer. */
export function AskUserCard({ req, onAnswer }: { req: AskRequest; onAnswer: (answer: string) => void }) {
  const [custom, setCustom] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!req.options.length) inputRef.current?.focus();
  }, [req.id, req.options.length]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (document.activeElement === inputRef.current) return;
      const n = Number(e.key);
      if (n >= 1 && n <= req.options.length) onAnswer(req.options[n - 1]);
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [req, onAnswer]);

  return (
    <div className="mx-3 mb-2 rounded-lg border border-accent/40 bg-elevated p-3 shadow-lg animate-in fade-in slide-in-from-bottom-2">
      <div className="mb-2 flex items-start gap-2">
        <MessageCircleQuestion size={16} className="mt-0.5 shrink-0 text-accent" />
        <p className="text-sm font-medium text-foreground">{req.question}</p>
      </div>
      {req.options.length > 0 && (
        <div className="mb-2 flex flex-col gap-1.5">
          {req.options.map((opt, i) => (
            <button
              key={opt}
              onClick={() => onAnswer(opt)}
              className="group flex items-center gap-2 rounded-md border border-border bg-surface px-3 py-2 text-left text-sm text-foreground transition-colors hover:border-accent/60"
            >
              <kbd className="flex h-5 w-5 shrink-0 items-center justify-center rounded border border-border text-[11px] text-muted group-hover:text-accent">
                {i + 1}
              </kbd>
              {opt}
            </button>
          ))}
        </div>
      )}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (custom.trim()) onAnswer(custom.trim());
        }}
        className="flex gap-2"
      >
        <input
          ref={inputRef}
          value={custom}
          onChange={(e) => setCustom(e.target.value)}
          placeholder={req.options.length ? "Or type your own answer…" : "Type your answer…"}
          className="tuff-input h-8 flex-1 text-sm"
        />
        <button type="submit" disabled={!custom.trim()} className="tuff-btn-primary h-8 px-3 text-xs">
          Answer
        </button>
      </form>
    </div>
  );
}

/** Shown after Nova presents a plan in plan mode. */
export function PlanBar({
  onApprove,
  onRevise,
  onDismiss,
}: {
  onApprove: () => void;
  onRevise: () => void;
  onDismiss: () => void;
}) {
  return (
    <div className="mx-3 mb-2 flex flex-wrap items-center gap-2 rounded-lg border border-violet-400/40 bg-elevated px-3 py-2 shadow-lg">
      <ListChecks size={16} className="shrink-0 text-violet-300" />
      <span className="mr-auto text-sm text-foreground">The plan is ready. Run it?</span>
      <button onClick={onRevise} className="tuff-btn-ghost flex h-8 items-center gap-1.5 px-3 text-xs">
        <PencilLine size={13} /> Keep planning
      </button>
      <button onClick={onApprove} className="tuff-btn-primary flex h-8 items-center gap-1.5 px-3 text-xs">
        <Play size={13} /> Approve &amp; run
      </button>
      <button onClick={onDismiss} className="tuff-btn-ghost p-1" title="Dismiss">
        <X size={14} />
      </button>
    </div>
  );
}
