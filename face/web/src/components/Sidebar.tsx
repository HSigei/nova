import { useState, useRef, useEffect, useMemo, useCallback } from "react";
import {
  Plus,
  Search,
  MessageSquare,
  Clock,
  Calendar,
  ChevronRight,
  MoreVertical,
  Settings,
  FolderKanban,
  ChevronLeft,
  X,
  Trash2,
  Edit2,
  Copy,
  Archive,
  ExternalLink,
  Bot,
} from "lucide-react";
import type { Session } from "../theme";
import { formatRelativeTime } from "../lib/format";

interface Props {
  isCollapsed: boolean;
  onToggleCollapse: () => void;
  activeSessionId: string | null;
  onSelectSession: (id: string) => void;
  onNewSession: () => void;
  onRenameSession: (id: string, title: string) => void;
  onDeleteSession: (id: string) => void;
  onArchiveSession?: (id: string, archived: boolean) => void;
  sessions: Session[];
  workspacePath?: string;
  model?: string;
  onOpenSettings?: () => void;
}

const SUGGESTIONS = [
  "Run the command Get-ChildItem",
  "What's in my workspace?",
  "Create a python script that prints hello world",
  "Find all python files in my projects",
];

function SessionItem({
  session,
  isActive,
  onSelect,
  onRename,
  onDelete,
  onContextMenu,
  renameRequested,
  onRenameStarted,
}: {
  session: Session;
  isActive: boolean;
  onSelect: () => void;
  onRename: (title: string) => void;
  onDelete: () => void;
  onContextMenu: (e: React.MouseEvent) => void;
  /** Set by the right-click menu's Rename: opens this row's rename box. */
  renameRequested?: boolean;
  onRenameStarted?: () => void;
}) {
  const [isRenaming, setIsRenaming] = useState(false);
  const [renameValue, setRenameValue] = useState(session.title ?? "Untitled");
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!renameRequested) return;
    setRenameValue(session.title ?? "Untitled");
    setIsRenaming(true);
    onRenameStarted?.();
  }, [renameRequested, session.title, onRenameStarted]);

  useEffect(() => {
    if (isRenaming) {
      inputRef.current?.focus();
      inputRef.current?.select();
    }
  }, [isRenaming]);

  const handleBlur = () => {
    const trimmed = (renameValue ?? "").trim();
    if (isRenaming && trimmed && trimmed !== (session.title ?? "Untitled")) {
      onRename(trimmed);
    }
    setIsRenaming(false);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter") {
      handleBlur();
    } else if (e.key === "Escape") {
      setRenameValue(session.title ?? "Untitled");
      setIsRenaming(false);
    }
  };

  const displayTitle = session.title ?? "Untitled";
  const lastMessageText = [...session.messages].reverse().find((m) => m.text?.trim())?.text ?? "";
  const previewText = lastMessageText.slice(0, 60) || "No messages";

  return (
    <div
      className={`group relative w-full transition-colors duration-150 ${isActive ? "bg-white/5" : ""}`}
      onClick={onSelect}
      onContextMenu={onContextMenu}
    >
      {!isRenaming ? (
        <div className="flex items-center gap-2 px-2.5 py-2 rounded-md hover:bg-white/5">
          <MessageSquare size={14} className="text-muted shrink-0" />
          <div className="flex-1 min-w-0 text-left">
            <p className="text-sm font-medium truncate text-foreground">{displayTitle}</p>
            <p className="text-xs text-muted truncate">{previewText}</p>
          </div>
          <span className="text-xs text-muted/60 shrink-0">
            {formatRelativeTime(session.lastMessageAt ?? Date.now())}
          </span>
        </div>
      ) : (
        <input
          ref={inputRef}
          type="text"
          value={renameValue}
          onChange={(e) => setRenameValue(e.target.value)}
          onBlur={handleBlur}
          onKeyDown={handleKeyDown}
          className="w-full px-2.5 py-1.5 text-sm bg-white/5 border border-border rounded-md focus:border-accent focus:outline-none focus:ring-1 focus:ring-accent"
          autoFocus
        />
      )}
    </div>
  );
}

function SectionHeader({ title, count }: { title: string; count: number }) {
  return (
    <div className="px-2.5 py-1.5 text-xs font-semibold text-muted/70 uppercase tracking-wider">
      {title} <span className="font-normal text-muted/50">({count})</span>
    </div>
  );
}

export function Sidebar({
  isCollapsed,
  onToggleCollapse,
  activeSessionId,
  onSelectSession,
  onNewSession,
  onRenameSession,
  onDeleteSession,
  onArchiveSession,
  sessions,
  workspacePath,
  model,
  onOpenSettings,
}: Props) {
  const [contextMenu, setContextMenu] = useState<{ x: number; y: number; sessionId: string } | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  // the right-click menu's Rename used to set state nothing read; now it opens that row's rename box
  const [renameId, setRenameId] = useState<string | null>(null);
  const clearRename = useCallback(() => setRenameId(null), []);

  const groupedSessions = useMemo(() => {
    return sessions.reduce(
      (acc: Record<string, Session[]>, session: Session) => {
        const now = new Date();
        const sessionDate = new Date(session.lastMessageAt ?? Date.now());
        const diffDays = Math.floor((now.getTime() - sessionDate.getTime()) / (1000 * 60 * 60 * 24));

        let key = "Older";
        if (session.archived) key = "Archived";
        else if (diffDays === 0) key = "Today";
        else if (diffDays === 1) key = "Yesterday";
        else if (diffDays <= 7) key = "This week";

        if (!acc[key]) acc[key] = [];
        acc[key].push(session);
        return acc;
      },
      {} as Record<string, Session[]>
    );
  }, [sessions]);

  const filteredGroups = useMemo((): [string, Session[]][] => {
    const query = (searchQuery ?? "").toLowerCase();
    const order = ["Today", "Yesterday", "This week", "Older", "Archived"];
    return (Object.entries(groupedSessions) as [string, Session[]][])
      .sort(([a], [b]) => order.indexOf(a) - order.indexOf(b))
      .map(([key, items]) => [
      key,
      items.filter(
        (s: Session) =>
          (s.title ?? "").toLowerCase().includes(query) ||
          (s.messages ?? []).some((m) => m && (m.text ?? "").toLowerCase().includes(query))
      ),
    ]).filter(([, items]) => items.length > 0) as [string, Session[]][];
  }, [groupedSessions, searchQuery]);

  const handleContextMenu = (e: React.MouseEvent, sessionId: string) => {
    e.preventDefault();
    setContextMenu({ x: e.clientX, y: e.clientY, sessionId });
  };

  useEffect(() => {
    const handleClick = () => setContextMenu(null);
    document.addEventListener("click", handleClick);
    return () => document.removeEventListener("click", handleClick);
  }, []);

  if (isCollapsed) {
    return (
      <aside className="w-14 h-full border-r border-border bg-panel flex flex-col transition-all duration-200">
        <div className="flex h-14 items-center justify-center border-b border-border">
          <Bot size={20} className="text-accent" />
        </div>
        <button
          onClick={onNewSession}
          className="mx-2 mt-2 flex h-9 items-center justify-center gap-2 rounded-md bg-accent text-surface text-sm font-medium hover:bg-accent/90 transition-colors"
          title="New chat"
        >
          <Plus size={16} />
        </button>
        <div className="mx-2 mt-2 rounded-md border border-border bg-surface">
          <Search size={14} className="mx-2 text-muted" />
          <input
            type="text"
            placeholder="Search…"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full h-9 px-2 text-xs bg-transparent focus:outline-none"
          />
        </div>
        <div className="flex-1 overflow-y-auto px-1 py-2 space-y-1">
          {filteredGroups.map((group: [string, Session[]]) => {
            const [groupTitle, items] = group;
            return (
              <div key={groupTitle} className="space-y-0.5">
                <div className="px-2 py-1 text-xs font-semibold text-muted/70 uppercase tracking-wider text-center">
                  {groupTitle}
                </div>
                {items.map((session: Session) => (
                <button
                  key={session.id}
                  onClick={() => onSelectSession(session.id)}
                  className={`w-full flex items-center justify-center gap-2 px-2 py-2 rounded-md transition-colors ${
                    activeSessionId === session.id
                      ? "bg-white/10 text-foreground"
                      : "text-muted hover:bg-white/5 hover:text-foreground"
                  }`}
                  title={session.title}
                >
                  <MessageSquare size={16} />
                </button>
              ))}
            </div>
          );
        })}
        </div>
        <div className="border-t border-border p-2">
          <button
            onClick={onToggleCollapse}
            className="mx-auto flex h-9 w-9 items-center justify-center rounded-md text-muted hover:bg-white/5 hover:text-foreground transition-colors"
            title="Expand sidebar"
          >
            <ChevronRight size={18} />
          </button>
        </div>
      </aside>
    );
  }

  return (
    <aside className="w-[260px] h-full border-r border-border bg-panel flex flex-col transition-all duration-200">
      <div className="flex h-14 items-center justify-between px-3 border-b border-border">
        <div className="flex items-center gap-2">
          <Bot size={20} className="text-accent" />
          <span className="font-mono font-semibold text-sm tracking-tight">NOVA</span>
        </div>
        <button
          onClick={onToggleCollapse}
          className="flex h-8 w-8 items-center justify-center rounded-md text-muted hover:bg-white/5 hover:text-foreground transition-colors"
          title="Collapse sidebar"
        >
          <ChevronLeft size={18} />
        </button>
      </div>

      <div className="p-2 space-y-2 border-b border-border">
        <button
          onClick={onNewSession}
          className="w-full tuff-btn-primary justify-start"
        >
          <Plus size={16} />
          <span>New chat</span>
        </button>
        <div className="relative">
          <Search size={14} className="absolute left-2 top-1/2 -translate-y-1/2 text-muted" />
          <input
            type="text"
            placeholder="Search conversations…"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="tuff-input pl-8"
          />
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-2 space-y-3">
        {filteredGroups.length === 0 ? (
          <div className="px-2 py-8 text-center text-muted/60 text-xs">
            No conversations yet
          </div>
        ) : (
          filteredGroups.map(([groupTitle, items]) => (
            <div key={groupTitle} className="space-y-1">
              <SectionHeader title={groupTitle} count={items.length} />
              {items.map((session: Session) => (
                <SessionItem
                  key={session.id}
                  session={session}
                  isActive={activeSessionId === session.id}
                  onSelect={() => onSelectSession(session.id)}
                  onRename={(title) => onRenameSession(session.id, title)}
                  onDelete={() => onDeleteSession(session.id)}
                  onContextMenu={(e) => handleContextMenu(e, session.id)}
                  renameRequested={renameId === session.id}
                  onRenameStarted={clearRename}
                />
              ))}
            </div>
          ))
        )}
      </div>

      <div className="border-t border-border p-2 space-y-2">
        {workspacePath && (
          <div className="px-2 py-1.5 rounded-md bg-surface border border-border">
            <div className="flex items-center gap-1.5 text-xs">
              <FolderKanban size={14} className="text-muted" />
              <span className="truncate font-mono text-muted">{workspacePath}</span>
            </div>
          </div>
        )}
        <div className="flex items-center justify-between px-2 py-1.5">
          {model && (
            <span className="tuff-pill-muted font-mono text-xs">{model}</span>
          )}
          <button className="tuff-btn-ghost p-1.5" title="Settings" onClick={onOpenSettings}>
            <Settings size={16} />
          </button>
        </div>
      </div>

      {contextMenu && (
        <div
          className="fixed z-50 tuff-card shadow-xl py-1"
          style={{ left: contextMenu.x, top: contextMenu.y }}
        >
          <button
            onClick={() => {
              setRenameId(contextMenu.sessionId);
              setContextMenu(null);
            }}
            className="w-full flex items-center gap-2 px-3 py-1.5 text-sm text-foreground hover:bg-white/5"
          >
            <Edit2 size={14} />
            Rename
          </button>
          <button
            onClick={() => {
              navigator.clipboard.writeText(
                sessions.find((s) => s.id === contextMenu?.sessionId)?.title ?? ""
              );
              setContextMenu(null);
            }}
            className="w-full flex items-center gap-2 px-3 py-1.5 text-sm text-foreground hover:bg-white/5"
          >
            <Copy size={14} />
            Copy title
          </button>
          <button
            onClick={() => {
              onDeleteSession(contextMenu.sessionId);
              setContextMenu(null);
            }}
            className="w-full flex items-center gap-2 px-3 py-1.5 text-sm text-danger hover:bg-white/5"
          >
            <Trash2 size={14} />
            Delete
          </button>
          <button
            onClick={() => {
              const session = sessions.find((s) => s.id === contextMenu?.sessionId);
              onArchiveSession?.(contextMenu.sessionId, !session?.archived);
              setContextMenu(null);
            }}
            className="w-full flex items-center gap-2 px-3 py-1.5 text-sm text-foreground hover:bg-white/5"
          >
            <Archive size={14} />
            {sessions.find((s) => s.id === contextMenu.sessionId)?.archived ? "Unarchive" : "Archive"}
          </button>
        </div>
      )}
    </aside>
  );
}