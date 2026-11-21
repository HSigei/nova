import type { ToolCall, PendingApproval, DoneData, MemoryItem, AgentMode, AskRequest, SubAgentInfo, ServerCheckpoint } from "./theme";

export interface WSEvents {
  onHello: (hello: any) => void;
  onToken: (turn: number, text: string) => void;
  onState: (state: string) => void;
  onTranscript: (text: string) => void;
  onToolStart: (call: ToolCall) => void;
  onToolResult: (id: string, ok: boolean, text: string, durationMs?: number) => void;
  onConfirmRequest: (req: PendingApproval) => void;
  onDone: (cancelled: boolean, stats: DoneData["stats"]) => void;
  onMemoryList?: (items: MemoryItem[], note: string | null) => void;
  onError: (message: string) => void;
  onNotice: (text: string) => void;
  onDisconnect: () => void;
  onMode?: (mode: AgentMode) => void;
  onAsk?: (req: AskRequest) => void;
  onAskDone?: (id: string) => void;
  onPlan?: (plan: string) => void;
  onAgent?: (agent: SubAgentInfo) => void;
  onAttached?: (paths: string[]) => void;
  onFileList?: (q: string, items: string[]) => void;
  onCheckpoints?: (items: ServerCheckpoint[]) => void;
  onWorkspace?: (path: string) => void;
  /** Everything else (settings_state, key_status, keylog, doctor, live_*, ...) */
  onOther?: (msg: any) => void;
}

export class NovaWS {
  private ws: WebSocket | null = null;
  private token: string;
  private url: string;
  private events: WSEvents;
  private reconnectTimer: number | null = null;
  private toolStarts = new Map<string, { id: string; t: number }[]>();

  constructor(token: string, events: WSEvents) {
    this.token = token;
    this.events = events;
    const proto = location.protocol === "https:" ? "wss" : "ws";
    this.url = `${proto}://${location.host}/ws?token=${encodeURIComponent(token)}`;
  }

  connect() {
    this.ws = new WebSocket(this.url);
    this.ws.onopen = () => {
      this.ws?.send(JSON.stringify({ type: "set", speak: false, actions: true }));
      this.ws?.send(JSON.stringify({ type: "memory", op: "list" }));
    };
    this.ws.onmessage = (e) => this.handle(JSON.parse(e.data));
    this.ws.onclose = () => {
      this.events.onDisconnect();
      this.reconnectTimer = window.setTimeout(() => this.connect(), 1500);
    };
    this.ws.onerror = () => {};
  }

  close() {
    if (this.reconnectTimer) window.clearTimeout(this.reconnectTimer);
    if (this.ws) {
      this.ws.onclose = null;
      this.ws.close();
    }
    this.ws = null;
  }

  send(obj: any) {
    if (this.ws?.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify(obj));
  }

  chat(text: string) {
    this.send({ type: "chat", text });
  }

  confirm(id: string, allow: boolean, scope: "once" | "session" | "always" = "once") {
    this.send({ type: "confirm_response", id, allow, scope });
  }

  setMode(mode: AgentMode) {
    this.send({ type: "set", mode });
  }

  answer(id: string, answer: string) {
    this.send({ type: "ask_response", id, answer });
  }

  files(q: string) {
    this.send({ type: "files", q });
  }

  /** Send a dropped/pasted file to the brain, which saves it under workspace/attachments. */
  upload(id: string, name: string, data: string) {
    this.send({ type: "upload", id, name, data });
  }

  checkpoints() {
    this.send({ type: "checkpoints" });
  }

  memory(op: "list" | "add" | "update" | "delete" | "clear", payload: Record<string, unknown> = {}) {
    this.send({ type: "memory", op, ...payload });
  }

  stop() {
    this.send({ type: "stop" });
  }

  private handle(msg: any) {
    switch (msg.type) {
      case "hello": this.events.onHello(msg); break;
      case "token": this.events.onToken(msg.turn, msg.text || ""); break;
      case "state": this.events.onState(msg.state || ""); break;
      case "transcript": this.events.onTranscript(msg.text || ""); break;
      case "tool_start":
        {
          const name = msg.name || msg.tool || "tool";
          const id = `${name}-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
          const queue = this.toolStarts.get(name) ?? [];
          queue.push({ id, t: Date.now() });
          this.toolStarts.set(name, queue);
          this.events.onToolStart({ id, name, status: "running",
            args: typeof msg.args === "string" ? msg.args : msg.args ? JSON.stringify(msg.args) : "" });
        }
        break;
      case "tool_result":
        {
          // pair the result with the oldest open call of the same tool, so parallel calls each get their own result
          const key = msg.name || Array.from(this.toolStarts.keys()).pop() || "";
          const queue = this.toolStarts.get(key) ?? [];
          const started = queue.shift();
          if (!queue.length) this.toolStarts.delete(key);
          this.events.onToolResult(started?.id || msg.id || "", msg.ok !== false, msg.text || "",
            started ? Date.now() - started.t : undefined);
        }
        break;
      case "confirm_request":
        this.events.onConfirmRequest({
          id: msg.id,
          tool: msg.tool || "",
          summary: msg.summary || "",
          timeout: msg.timeout || 90,
        });
        break;
      case "notice": this.events.onNotice(msg.text || ""); break;
      case "error": this.events.onError(msg.message || "Something went wrong"); break;
      case "done": this.toolStarts.clear(); this.events.onDone(!!msg.cancelled, msg.stats ?? null); break;
      case "mode": this.events.onMode?.(msg.mode); break;
      case "ask_user":
        this.events.onAsk?.({ id: msg.id, question: msg.question || "", options: msg.options || [] });
        break;
      case "ask_done": this.events.onAskDone?.(msg.id); break;
      case "plan": this.events.onPlan?.(msg.plan || ""); break;
      case "agent": this.events.onAgent?.(msg as SubAgentInfo); break;
      case "attached": this.events.onAttached?.(msg.paths || []); break;
      case "file_list": this.events.onFileList?.(msg.q || "", msg.items || []); break;
      case "checkpoints": this.events.onCheckpoints?.(msg.items || []); break;
      case "workspace": this.events.onWorkspace?.(msg.path || ""); break;
      case "memory_list": this.events.onMemoryList?.(msg.items || [], msg.note ?? null); break;
      default: this.events.onOther?.(msg);
    }
  }
}