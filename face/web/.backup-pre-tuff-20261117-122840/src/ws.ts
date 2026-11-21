import type { Message, ToolCall, PendingApproval } from "./theme";

export interface WSEvents {
  onHello: (hello: any) => void;
  onToken: (turn: number, text: string) => void;
  onState: (state: string) => void;
  onTranscript: (text: string) => void;
  onToolStart: (call: ToolCall) => void;
  onToolResult: (id: string, ok: boolean, text: string) => void;
  onConfirmRequest: (req: PendingApproval) => void;
  onDone: (cancelled: boolean) => void;
  onError: (message: string) => void;
  onNotice: (text: string) => void;
  onDisconnect: () => void;
}

export class NovaWS {
  private ws: WebSocket | null = null;
  private token: string;
  private url: string;
  private events: WSEvents;
  private reconnectTimer: number | null = null;
  private toolStarts = new Map<string, number>();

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
    };
    this.ws.onmessage = (e) => this.handle(JSON.parse(e.data));
    this.ws.onclose = () => {
      this.events.onDisconnect();
      this.reconnectTimer = window.setTimeout(() => this.connect(), 1500);
    };
    this.ws.onerror = () => {};
  }

  send(obj: any) {
    if (this.ws?.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify(obj));
  }

  chat(text: string) {
    this.send({ type: "chat", text });
  }

  confirm(id: string, allow: boolean) {
    this.send({ type: "confirm_response", id, allow });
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
        this.toolStarts.set(String(msg.turn) + msg.tool, Date.now());
        this.events.onToolStart({
          id: String(msg.turn) + "-" + msg.tool + "-" + Date.now(),
          name: msg.tool,
          args: msg.args || "",
          status: "running",
        });
        break;
      case "tool_result":
        this.events.onToolResult(msg.id || "", msg.ok !== false, msg.text || "");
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
      case "done": this.events.onDone(!!msg.cancelled); break;
    }
  }
}