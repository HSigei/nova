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
}

export type ToastType = "error" | "success" | "info" | "warning";

export interface Toast {
  id: string;
  type: ToastType;
  message: string;
  duration?: number;
}

export type InspectorTab = "activity" | "files" | "terminal" | "usage";

export interface InspectorState {
  activeTab: InspectorTab;
  isOpen: boolean;
}

export interface SidebarState {
  isCollapsed: boolean;
}

export interface ComposerMode {
  mode: "ask" | "act" | "plan";
}

export interface HelloData {
  agent_name: string;
  model: string;
  tools: {
    folders: string[];
    names: string[];
  };
  awareness: Record<string, unknown>;
  settings: Record<string, unknown>;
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
    input_tokens?: number;
    output_tokens?: number;
    total_tokens?: number;
    context_usage?: number;
  } | null;
}