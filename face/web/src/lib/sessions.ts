import type { Message, ToolCall } from "../theme";

export interface Session {
  id: string;
  title: string;
  createdAt: number;
  lastMessageAt: number;
  messages: Message[];
  /** Archived chats sit in their own group at the bottom of the list. */
  archived?: boolean;
}

const SESSIONS_KEY = "nova.sessions";
const ACTIVE_SESSION_KEY = "nova.activeSession";
const MAX_MESSAGES_PER_SESSION = 1000;

function generateId(): string {
  return Math.random().toString(36).slice(2) + Date.now().toString(36);
}

function getDefaultTitle(messages: Message[]): string {
  const firstUserMsg = messages.find((m) => m.role === "user");
  if (firstUserMsg) {
    const text = firstUserMsg.text.trim();
    return text.length > 50 ? text.slice(0, 50) + "…" : text;
  }
  return "New chat";
}

function normalizeSession(s: any): Session {
  return {
    id: s?.id ?? generateId(),
    title: typeof s?.title === "string" && s.title.trim() ? s.title : "Untitled",
    createdAt: typeof s?.createdAt === "number" ? s.createdAt : Date.now(),
    lastMessageAt: typeof s?.lastMessageAt === "number" ? s.lastMessageAt : Date.now(),
    messages: Array.isArray(s?.messages) ? s.messages : [],
    archived: s?.archived === true,
  };
}

export function loadSessions(): Session[] {
  try {
    const raw = localStorage.getItem(SESSIONS_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    const sessions = Array.isArray(parsed) ? parsed.map(normalizeSession) : [];
    return sessions
      // chats are kept until deleted (they used to vanish after 30 days)
      .map((s) => ({
        ...s,
        messages: s.messages.slice(-MAX_MESSAGES_PER_SESSION),
      }))
      .sort((a, b) => b.lastMessageAt - a.lastMessageAt);
  } catch {
    return [];
  }
}

export function saveSessions(sessions: Session[]): void {
  try {
    localStorage.setItem(SESSIONS_KEY, JSON.stringify(sessions));
  } catch {
    // Ignore quota exceeded
  }
}

export function loadActiveSessionId(): string | null {
  try {
    return localStorage.getItem(ACTIVE_SESSION_KEY);
  } catch {
    return null;
  }
}

export function saveActiveSessionId(id: string): void {
  try {
    localStorage.setItem(ACTIVE_SESSION_KEY, id);
  } catch {
    // Ignore
  }
}

export function createSession(initialMessages: Message[] = []): Session {
  const now = Date.now();
  return {
    id: generateId(),
    title: getDefaultTitle(initialMessages),
    createdAt: now,
    lastMessageAt: now,
    messages: initialMessages,
  };
}

export function addMessageToSession(
  sessions: Session[],
  sessionId: string,
  message: Message
): Session[] {
  return sessions.map((s) => {
    if (s.id !== sessionId) return s;
    const messages = [...s.messages, message].slice(-MAX_MESSAGES_PER_SESSION);
    return {
      ...s,
      messages,
      lastMessageAt: message.ts,
      title: s.messages.length === 0 ? getDefaultTitle(messages) : s.title,
    };
  });
}

export function updateMessageInSession(
  sessions: Session[],
  sessionId: string,
  messageId: string,
  updates: Partial<Message>
): Session[] {
  return sessions.map((s) => {
    if (s.id !== sessionId) return s;
    return {
      ...s,
      messages: s.messages.map((m) =>
        m.id === messageId ? { ...m, ...updates } : m
      ),
      lastMessageAt: Math.max(s.lastMessageAt, updates.ts ?? s.lastMessageAt),
    };
  });
}

export function updateToolCallInSession(
  sessions: Session[],
  sessionId: string,
  messageId: string,
  toolCallId: string,
  updates: Partial<ToolCall>
): Session[] {
  return sessions.map((s) => {
    if (s.id !== sessionId) return s;
    return {
      ...s,
      messages: s.messages.map((m) => {
        if (m.id !== messageId || !m.toolCalls) return m;
        return {
          ...m,
          toolCalls: m.toolCalls.map((tc) =>
            tc.id === toolCallId ? { ...tc, ...updates } : tc
          ),
        };
      }),
    };
  });
}

export function deleteSession(sessions: Session[], sessionId: string): Session[] {
  return sessions.filter((s) => s.id !== sessionId);
}

export function renameSession(sessions: Session[], sessionId: string, title: string): Session[] {
  return sessions.map((s) => (s.id === sessionId ? { ...s, title } : s));
}

export function getActiveSession(sessions: Session[], activeId: string | null): Session | undefined {
  if (!activeId) return sessions[0];
  return sessions.find((s) => s.id === activeId);
}