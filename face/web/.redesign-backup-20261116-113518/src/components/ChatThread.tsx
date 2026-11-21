import { useRef, useEffect, useState, useCallback } from "react";
import { Bot, User, Copy, RotateCcw, ThumbsUp, ThumbsDown, Loader2, ChevronDown } from "lucide-react";
import type { Message } from "../theme";
import { ToolCallBlock } from "./ToolCallBlock";
import { MarkdownRenderer } from "./MarkdownRenderer";
import { MessageActions } from "./MessageActions";
import { EmptyState } from "./EmptyState";
import { PromptSuggestions } from "./PromptSuggestions";
import { formatRelativeTime } from "../lib/utils";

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
  const [userScrolledUp, setUserScrolledUp] = useState(false);
  const lastMessageCount = useRef(messages.length);

  // Safety: ensure messages is always a valid array of objects
  const safeMessages = Array.isArray(messages) ? messages.filter((m) => m && typeof m === "object") : [];

  const scrollToBottom = useCallback((instant = false) => {
    if (endRef.current) {
      endRef.current.scrollIntoView({ behavior: instant ? "auto" : "smooth" });
    }
  }, []);

  const handleScroll = useCallback(() => {
    const container = containerRef.current;
    if (!container) return;
    const { scrollTop, scrollHeight, clientHeight } = container;
    const distanceFromBottom = scrollHeight - scrollTop - clientHeight;
    const wasAtBottom = distanceFromBottom < 150;
    setUserScrolledUp(!wasAtBottom);
    setShowJumpToBottom(!wasAtBottom && busy);
  }, [busy]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;
    container.addEventListener("scroll", handleScroll, { passive: true });
    return () => container.removeEventListener("scroll", handleScroll);
  }, [handleScroll]);

  useEffect(() => {
    if (safeMessages.length > lastMessageCount.current && !userScrolledUp) {
      scrollToBottom();
    }
    lastMessageCount.current = safeMessages.length;
  }, [safeMessages, userScrolledUp, scrollToBottom]);

  const handleJumpToBottom = () => {
    scrollToBottom();
    setUserScrolledUp(false);
    setShowJumpToBottom(false);
  };

  const isEmpty = safeMessages.length === 0;

  if (isEmpty) {
    return (
      <div className="flex-1 overflow-y-auto" ref={containerRef}>
        <EmptyState onSendPrompt={onSendPrompt} />
        <div ref={endRef} />
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto relative" ref={containerRef} onScroll={handleScroll}>
      <div className="p-4 space-y-4">
        {safeMessages.map((msg, idx) => (
          <MessageRow
            key={msg.id}
            msg={msg}
            idx={idx}
            messages={safeMessages}
            onCopy={onCopyMessage}
            onRegenerate={onRegenerate}
            onFeedback={onFeedback}
          />
        ))}

        {busy && state !== "idle" && (
          <div className="flex items-center justify-center gap-2 py-4">
            <Loader2 size={16} className="text-accent animate-spin" />
            <span className="text-sm text-muted">{state}{"." .repeat((Date.now() / 400) % 4)}</span>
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
  idx: number;
  messages: Message[];
  onCopy: (text: string) => void;
  onRegenerate: (messageId: string) => void;
  onFeedback: (messageId: string, positive: boolean, reason?: string) => void;
}

function MessageRow({ msg, idx, messages, onCopy, onRegenerate, onFeedback }: MessageRowProps) {
  const safeMsg = msg && typeof msg === "object" ? msg : { id: "", role: "", text: "", toolCalls: [], streaming: false };
  const isUser = safeMsg.role === "user";
  const isAssistant = safeMsg.role === "assistant";
  const isSystem = safeMsg.role === "system";
  const isTool = safeMsg.role === "tool";
  const isLast = idx === messages.length - 1;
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
}