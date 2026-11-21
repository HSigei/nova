export const THEME = {
  surface: "#0B0E13",
  panel: "#10151D",
  elevated: "#151B25",
  border: "#252D39",
  muted: "#8995A5",
  accent: "#20D9F2",
  violet: "#9575FF",
  ok: "#36C98F",
  warn: "#E9B65A",
  danger: "#F07178",
};

export type Role = "user" | "assistant" | "tool" | "system";

export interface ToolCall {
  id: string;
  name: string;
  args: string;
  status: "running" | "ok" | "error";
  result?: string;
  duration?: number;
}

export interface Message {
  id: string;
  role: Role;
  text: string;
  toolCalls?: ToolCall[];
  streaming?: boolean;
  ts: number;
}

export interface PendingApproval {
  id: string;
  tool: string;
  summary: string;
  timeout: number;
}

export interface Session {
  id: string;
  title: string;
  createdAt: number;
  lastMessageAt: number;
  messages: Message[];
  /** Archived chats sit in their own group at the bottom of the list. */
  archived?: boolean;
}

export type ToastType = "error" | "success" | "info" | "warning";

export interface Toast {
  id: string;
  type: ToastType;
  message: string;
  duration?: number;
}

export type InspectorTab = "activity" | "files" | "terminal" | "artifacts" | "usage" | "tools" | "memory" | "globe";

export interface MemoryItem {
  id: number;
  kind: string;
  text: string;
  source: string;
  pinned: boolean;
  created: number;
  updated: number;
}

export interface TurnUsage {
  ts: number;
  tokens: number;
  seconds: number;
  provider: string;
}

export interface InspectorState {
  activeTab: InspectorTab;
  isOpen: boolean;
}

export interface SidebarState {
  isCollapsed: boolean;
}

export type AgentMode = "ask" | "smart" | "auto" | "plan";

export interface AskRequest {
  id: string;
  question: string;
  options: string[];
}

export interface SubAgentInfo {
  id: string;
  name: string;
  task: string;
  status: "running" | "done" | "failed" | "cancelled";
  progress: number;
  action?: string;
  elapsedMs: number;
  result?: string;
  role?: string;
  roleLabel?: string;
  provider?: string;
  model?: string;
  tier?: string;
}

export interface ServerCheckpoint {
  index: number;
  label: string;
  time: number;
  files: string[];
}

export interface HelloData {
  agent_name: string;
  model: string;
  mode?: AgentMode;
  workspace?: string;
  tools: {
    folders: string[];
    names: string[];
    /** Tools switched off in the Tools tab: built-in names, "server/tool" for MCP tools. */
    disabled?: string[];
    mcp?: {
      id: string;
      name: string;
      transport: "stdio" | "http";
      status: string;
      error?: string | null;
      tools: string[];
    }[];
  };
  awareness: Record<string, unknown>;
  settings: Record<string, unknown>;
  live?: { available: boolean; auto: boolean; barge_in: boolean };
  online: boolean;
  online_available: boolean;
  brain_ok: boolean;
}

export interface ToolStartData {
  turn: number;
  tool: string;
  args: string;
}

export interface ToolResultData {
  turn: number;
  id: string;
  ok: boolean;
  text: string;
}

export interface ConfirmRequestData {
  id: string;
  tool: string;
  summary: string;
  timeout: number;
}

export interface DoneData {
  cancelled: boolean;
  stats: {
    tokens?: number;
    total_s?: number;
    provider?: string;
    input_tokens?: number;
    output_tokens?: number;
    total_tokens?: number;
    context_usage?: number;
  } | null;
}