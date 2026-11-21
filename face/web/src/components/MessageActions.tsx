import { useState, useRef, useEffect } from "react";
import { Copy, RotateCcw, ThumbsUp, ThumbsDown, X, Check, AlertTriangle, MessageSquare, Loader2 } from "lucide-react";

interface Props {
  messageId: string;
  text: string;
  onCopy: () => void;
  onRegenerate: () => void;
  onFeedback: (messageId: string, positive: boolean, reason?: string) => void;
}

const FEEDBACK_REASONS = [
  { id: "incorrect", label: "Incorrect", icon: X },
  { id: "verbose", label: "Too verbose", icon: MessageSquare },
  { id: "wrong_tool", label: "Wrong tool", icon: AlertTriangle },
  { id: "refused", label: "Refused", icon: Loader2 },
];

export function MessageActions({ messageId, text, onCopy, onRegenerate, onFeedback }: Props) {
  const [showActions, setShowActions] = useState(false);
  const [showFeedback, setShowFeedback] = useState(false);
  const [feedbackType, setFeedbackType] = useState<"positive" | "negative" | null>(null);
  const popoverRef = useRef<HTMLDivElement>(null);
  const actionsRef = useRef<HTMLDivElement>(null);

  // Safety: ensure messageId and text are always strings
  const safeMessageId = messageId ?? "";
  const safeText = text ?? "";

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (popoverRef.current && !popoverRef.current.contains(e.target as Node)) {
        setShowFeedback(false);
        setFeedbackType(null);
      }
      if (actionsRef.current && !actionsRef.current.contains(e.target as Node)) {
        setShowActions(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleFeedback = (positive: boolean, reason?: string) => {
    onFeedback?.(safeMessageId, positive, reason);
    setShowFeedback(false);
    setFeedbackType(null);
    setShowActions(false);
  };

  return (
    <>
      <div
        ref={actionsRef}
        className={`absolute right-2 top-2 flex items-center gap-1 opacity-0 transition-opacity duration-150 group-hover:opacity-100 ${showActions ? "opacity-100" : ""}`}
      >
        <button
          onClick={() => {
            onCopy?.();
            setShowActions(false);
          }}
          className="tuff-btn-ghost p-1.5 h-8 w-8"
          title="Copy"
        >
          <Copy size={14} />
        </button>
        <button
          onClick={() => {
            onRegenerate?.();
            setShowActions(false);
          }}
          className="tuff-btn-ghost p-1.5 h-8 w-8"
          title="Regenerate"
        >
          <RotateCcw size={14} />
        </button>
        <div className="relative">
          <button
            onClick={() => handleFeedback(true)}
            className="tuff-btn-ghost p-1.5 h-8 w-8"
            title="Good response"
          >
            <ThumbsUp size={14} className="text-ok" />
          </button>
          <button
            onClick={() => {
              // the reason menu only renders for "negative"; this used to leave the type unset, so it never opened
              setFeedbackType("negative");
              setShowFeedback(true);
            }}
            className="tuff-btn-ghost p-1.5 h-8 w-8"
            title="Bad response"
          >
            <ThumbsDown size={14} className="text-danger" />
          </button>
        </div>
      </div>

      {showFeedback && feedbackType === "negative" && actionsRef.current && (
        <div
          ref={popoverRef}
          className="fixed z-50 tuff-card shadow-xl py-1 min-w-[180px]"
          style={{
            left: actionsRef.current.getBoundingClientRect().left,
            // open below the buttons, flipping up only when there's no room (it used to sit 200px above, often off-screen)
            top:
              actionsRef.current.getBoundingClientRect().bottom + 190 < window.innerHeight
                ? actionsRef.current.getBoundingClientRect().bottom + 4
                : actionsRef.current.getBoundingClientRect().top - 184,
          }}
        >
          {FEEDBACK_REASONS.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => handleFeedback(false, id)}
              className="w-full flex items-center gap-2 px-3 py-2 text-sm text-foreground hover:bg-white/5"
            >
              <Icon size={14} className="text-muted" />
              {label}
            </button>
          ))}
        </div>
      )}

    </>
  );
}