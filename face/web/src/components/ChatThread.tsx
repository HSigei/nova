import { memo, useRef, useLayoutEffect, useMemo, useState, useCallback } from "react";
import { Bot, User, Copy, RotateCcw, ThumbsUp, ThumbsDown, Loader2, ChevronDown } from "lucide-react";
import type { Message } from "../theme";
import { ToolCallBlock } from "./ToolCallBlock";
import { MarkdownRenderer } from "./MarkdownRenderer";
import { MessageActions } from "./MessageActions";
import { EmptyState } from "./EmptyState";
import { PromptSuggestions } from "./PromptSuggestions";
import { formatRelativeTime } from "../lib/format";

interface Props {
  messages: Message[];
  busy: boolean;
  state: string;
  onSendPrompt: (prompt: string) => void;
  onCopyMessage: (text: string) => void;
  onRegenerate: (messageId: string) => void;
  onFeedback: (messageId: string, positive: boolean, reason?: string) => void;
}

export function ChatThread({
  messages,
  busy,
  state,
  onSendPrompt,
  onCopyMessage,
  onRegenerate,
  onFeedback,
}: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const [showJumpToBottom, setShowJumpToBottom] = useState(false);
  // a ref, not state: it changes on every scroll event and must not re-render the thread
  const stickToBottom = useRef(true);

  // Safety: ensure messages is always a valid array of objects
  const safeMessages = useMemo(
    () => (Array.isArray(messages) ? messages.filter((m) => m && typeof m === "object") : []),
    [messages],
  );

  const scrollToBottom = useCallback((smooth = false) => {
    // scroll only the thread: scrollIntoView also scrolls every ancestor, overflow-hidden ones
    // included, and a long message shoved the whole window up leaving a black gap
    const container = containerRef.current;
    if (container) {
      container.scrollTo({ top: container.scrollHeight, behavior: smooth ? "smooth" : "auto" });
    }
  }, []);

  const handleScroll = useCallback(() => {
    const container = containerRef.current;
    if (!container) return;
    const { scrollTop, scrollHeight, clientHeight } = container;
    const atBottom = scrollHeight - scrollTop - clientHeight < 150;
    stickToBottom.current = atBottom;
    setShowJumpToBottom(!atBottom && busy);
  }, [busy]);

  // Follow the stream while the user is at the bottom. Jump instantly, before paint: a smooth
  // scroll restarted on every streamed chunk made the thread jitter up and down.
  useLayoutEffect(() => {
    if (stickToBottom.current) scrollToBottom();
  }, [safeMessages, busy, scrollToBottom]);

  // stable handlers so memoized rows don't re-render when the parent passes fresh closures
  const handlers = useRef({ onCopyMessage, onRegenerate, onFeedback });
  handlers.current = { onCopyMessage, onRegenerate, onFeedback };
  const copy = useCallback((text: string) => handlers.current.onCopyMessage(text), []);
  const regenerate = useCallback((id: string) => handlers.current.onRegenerate(id), []);
  const feedback = useCallback(
    (id: string, positive: boolean, reason?: string) => handlers.current.onFeedback(id, positive, reason),
    [],
  );

  const handleJumpToBottom = () => {
    stickToBottom.current = true;
    scrollToBottom(true);
    setShowJumpToBottom(false);
  };

  const isEmpty = safeMessages.length === 0;

  if (isEmpty) {
    return (
      <div className="flex-1 min-h-0 overflow-y-auto" ref={containerRef}>
        <EmptyState onSendPrompt={onSendPrompt} />
        <div ref={endRef} />
      </div>
    );
  }

  return (
    <div className="flex-1 min-h-0 overflow-y-auto relative" ref={containerRef} onScroll={handleScroll}>
      <div className="p-4 space-y-4">
        {safeMessages.map((msg, idx) => (
          <MessageRow
            key={msg.id}
            msg={msg}
            isLast={idx === safeMessages.length - 1}
            onCopy={copy}
            onRegenerate={regenerate}
            onFeedback={feedback}
          />
        ))}

        {busy && state !== "idle" && (
          <div className="flex items-center justify-center gap-2 py-4">
            <Loader2 size={16} className="text-accent animate-spin" />
            <span className="text-sm text-muted">{state}…</span>
          </div>
        )}

        <div ref={endRef} />
      </div>

      {showJumpToBottom && (
        <button
          onClick={handleJumpToBottom}
          className="absolute bottom-4 left-1/2 -translate-x-1/2 tuff-btn-primary shadow-lg animate-slide-up"
        >
          <ChevronDown size={16} />
          <span className="hidden sm:inline">Jump to latest</span>
        </button>
      )}
    </div>
  );
}

interface MessageRowProps {
  msg: Message;
  isLast: boolean;
  onCopy: (text: string) => void;
  onRegenerate: (messageId: string) => void;
  onFeedback: (messageId: string, positive: boolean, reason?: string) => void;
}

// memo: while a reply streams only the last row changes; re-rendering (and re-parsing the
// markdown of) every earlier message on each chunk was a main cause of the flicker
const MessageRow = memo(function MessageRow({ msg, isLast, onCopy, onRegenerate, onFeedback }: MessageRowProps) {
  const safeMsg = msg && typeof msg === "object" ? msg : { id: "", role: "", text: "", toolCalls: [], streaming: false };
  const isUser = safeMsg.role === "user";
  const isAssistant = safeMsg.role === "assistant";
  const isSystem = safeMsg.role === "system";
  const isTool = safeMsg.role === "tool";
  const isStreaming = safeMsg.streaming && isLast;

  if (isSystem) {
    return (
      <div className="flex justify-center">
        <span className="text-xs text-muted/60 px-3 py-1 rounded-full bg-white/5">
          {safeMsg.text ?? ""}
        </span>
      </div>
    );
  }

  if (isTool) {
    return null;
  }

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%]">
          <div className="text-xs text-muted/60 mb-1 text-right">You</div>
          <div className="rounded-lg bg-elevated px-4 py-3 text-right">
            <p className="text-sm whitespace-pre-wrap">{safeMsg.text ?? ""}</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="group relative">
      <div className="flex gap-3">
        <div className="flex-shrink-0 w-8 h-8 rounded-full bg-accent/10 flex items-center justify-center">
          <Bot size={16} className="text-accent" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="relative">
            <MarkdownRenderer>{safeMsg.text ?? ""}</MarkdownRenderer>
            {isStreaming && (
              <span className="inline-block w-1 h-4 bg-accent animate-pulse ml-0.5 align-bottom" />
            )}
          </div>

          {safeMsg.toolCalls && safeMsg.toolCalls.length > 0 && (
            <div className="mt-2 space-y-1">
              {safeMsg.toolCalls.map((tc) => (
                <ToolCallBlock key={tc.id} call={tc} />
              ))}
            </div>
          )}

          <MessageActions
            messageId={safeMsg.id ?? ""}
            text={safeMsg.text ?? ""}
            onCopy={() => onCopy(safeMsg.text ?? "")}
            onRegenerate={() => onRegenerate(safeMsg.id ?? "")}
            onFeedback={onFeedback}
          />
        </div>
      </div>
    </div>
  );
});
