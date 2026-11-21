import { useEffect, useRef, useState, useCallback, Component, ErrorInfo, ReactNode } from "react";
import { pushGlobeView, globePower } from "@/components/ui/globe-view";
import { NovaWS } from "./ws";

class ErrorBoundary extends Component<{ children: ReactNode }, { error: Error | null }> {
  state: { error: Error | null } = { error: null };
  static getDerivedStateFromError(error: Error) { return { error }; }
  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("NOVA CRASH:", error, info.componentStack);
  }
  render() {
    if (this.state.error) {
      return (
        <div className="p-6 text-red-400 font-mono text-xs bg-background min-h-screen">
          <div className="mb-3 text-base font-bold">Nova UI crashed</div>
          <pre className="whitespace-pre-wrap rounded bg-surface p-4 overflow-auto">
            {(this.state.error as Error).stack || String(this.state.error)}
          </pre>
          <button
            onClick={() => { this.setState({ error: null }); location.reload(); }}
            className="mt-4 rounded bg-foreground px-4 py-2 text-sm font-medium text-background"
          >
            Reload
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
import { Header } from "./components/Header";
import { ChatThread } from "./components/ChatThread";
import { AgentStatus } from "./components/AgentStatus";
import { ApprovalDialog } from "./components/ApprovalDialog";
import { Composer } from "./components/Composer";
import { Sidebar } from "./components/Sidebar";
import { Inspector } from "./components/Inspector";
import { ToastContainer } from "./components/Toast";
import { AskUserCard, PlanBar } from "./components/AgentPrompts";
import { SettingsPanel, DEFAULT_DISPLAY } from "./components/SettingsPanel";
import type { RouteInfo } from "./components/Inspector";
import type { LessonItem, ModelStatsData, SkillsData } from "./components/SettingsPanel";
import type { Settings, ProviderKeys, ProviderInfo, KeyLogItem, DoctorCheck, DisplayPrefs, SettingsSection } from "./components/SettingsPanel";
import { VoiceSession } from "@/components/ui/voice-session";
import { useLiveVoice } from "./lib/live-voice";
import type { Message, ToolCall, PendingApproval, HelloData, Session, Toast, InspectorTab, MemoryItem, TurnUsage, AgentMode, AskRequest, SubAgentInfo } from "./theme";
import {
  loadSessions,
  saveSessions,
  loadActiveSessionId,
  saveActiveSessionId,
  createSession,
  addMessageToSession,
  updateMessageInSession,
  updateToolCallInSession,
  deleteSession,
  renameSession,
  getActiveSession,
} from "./lib/sessions";
import { formatRelativeTime } from "./lib/format";
import { isDemo, demoHello, demoSession, demoMemories, demoUsage, demoApproval, demoAsk, demoSubAgents, demoSettings, demoKeys, demoKeylog, demoDoctor } from "./lib/demo";

function generateId(): string {
  return Math.random().toString(36).slice(2) + Date.now().toString(36);
}

/** A chat's messages in the shape the brain's load_history expects. */
function historyOf(messages: Message[]): { role: string; text: string }[] {
  return (messages ?? [])
    .filter((m) => (m?.role === "user" || m?.role === "assistant") && (m.text ?? "").trim())
    .map((m) => ({ role: m.role, text: m.text }));
}

function generateMessageId(): string {
  return "msg_" + generateId();
}

function generateToolCallId(): string {
  return "tc_" + generateId();
}

function generateToastId(): string {
  return "toast_" + generateId();
}

export default function App() {
  try {
    return <AppInner />;
  } catch (err) {
    return (
      <div className="p-6 text-red-400 font-mono text-xs bg-background min-h-screen">
        <div className="mb-3 text-base font-bold">App render crashed</div>
        <pre className="whitespace-pre-wrap rounded bg-surface p-4 overflow-auto">
          {String(err)}
        </pre>
      </div>
    );
  }
}

const VOICE_HINTS: Record<string, string> = {
  Aoede: "breezy", Puck: "upbeat", Charon: "informative", Kore: "firm",
  Fenrir: "excitable", Leda: "youthful", Orus: "firm, low", Zephyr: "bright",
};

function loadJSON<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? { ...fallback, ...JSON.parse(raw) } : fallback;
  } catch {
    return fallback;
  }
}

function loadList(key: string): string[] {
  try {
    const v = JSON.parse(localStorage.getItem(key) || "[]");
    return Array.isArray(v) ? v.filter((x) => typeof x === "string") : [];
  } catch {
    return [];
  }
}

function saveRaw(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* storage unavailable */
  }
}

function AppInner() {
  const wsRef = useRef<NovaWS | null>(null);
  const uploadsRef = useRef(new Map<string, (r: { path?: string; error?: string }) => void>());

  /** Dropped/pasted files go to the brain as base64; it saves them in workspace/attachments. */
  const handleUpload = useCallback(
    (file: File) =>
      new Promise<{ path?: string; error?: string }>((resolve) => {
        if (!wsRef.current) return resolve({ error: "Nova's brain isn't connected." });
        if (file.size > 12_000_000) return resolve({ error: "Files over 12 MB can't be attached." });
        const reader = new FileReader();
        reader.onerror = () => resolve({ error: "Couldn't read the file." });
        reader.onload = () => {
          const id = Math.random().toString(36).slice(2);
          uploadsRef.current.set(id, resolve);
          setTimeout(() => {
            if (uploadsRef.current.delete(id)) resolve({ error: "Upload timed out." });
          }, 30_000);
          wsRef.current?.upload(id, file.name || "pasted.png", String(reader.result).split(",", 2)[1] || "");
        };
        reader.readAsDataURL(file);
      }),
    [],
  );
  const [hello, setHello] = useState<HelloData | null>(null);
  const [state, setState] = useState("idle");
  const [active, setActive] = useState(false);
  const [pendingApproval, setPendingApproval] = useState<PendingApproval | null>(null);
  const [sessions, setSessions] = useState<Session[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [inspectorOpen, setInspectorOpen] = useState(true);
  const [inspectorTab, setInspectorTab] = useState<InspectorTab>("activity");
  const [toasts, setToasts] = useState<Toast[]>([]);
  const [tokenCount, setTokenCount] = useState(0);
  const [memories, setMemories] = useState<MemoryItem[]>([]);
  const [usage, setUsage] = useState<TurnUsage[]>([]);
  const activeSessionIdRef = useRef<string | null>(null);
  activeSessionIdRef.current = activeSessionId;
  const [codeMode, setCodeMode] = useState<{ on: boolean; tools?: number } | null>(null);
  const sessionsRef = useRef<Session[]>(sessions);
  sessionsRef.current = sessions;
  const sessionStartRef = useRef(Date.now());
  const turnRef = useRef(0);
  const [turnStartedAt, setTurnStartedAt] = useState(Date.now());
  // How the last turn really ended (from the brain's done/error events), so the activity card
  // never has to guess from individual tool errors the agent may have recovered from.
  const [turnOutcome, setTurnOutcome] = useState<"done" | "failed" | "cancelled" | null>(null);
  const [turnEndedAt, setTurnEndedAt] = useState<number | null>(null);
  const activeRef = useRef(false);
  const currentAssistantMsgIdRef = useRef<string | null>(null);
  const [mode, setMode] = useState<AgentMode>("smart");
  const [ask, setAsk] = useState<AskRequest | null>(null);
  const [planReady, setPlanReady] = useState(false);
  const [subAgents, setSubAgents] = useState<SubAgentInfo[]>([]);
  const [fileItems, setFileItems] = useState<string[]>([]);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [settingsSection, setSettingsSection] = useState<SettingsSection>("voice");
  const [settings, setSettings] = useState<Settings>({});
  const [keys, setKeys] = useState<ProviderKeys[]>([]);
  const [keyNotice, setKeyNotice] = useState<{ text: string; error: boolean } | null>(null);
  const [catalog, setCatalog] = useState<ProviderInfo[]>([]);
  const [route, setRoute] = useState<RouteInfo | null>(null);
  const [modelStats, setModelStats] = useState<ModelStatsData | null>(null);
  const [skills, setSkills] = useState<SkillsData | null>(null);
  const [lessons, setLessons] = useState<LessonItem[]>([]);
  const [keylog, setKeylog] = useState<KeyLogItem[]>([]);
  const [doctor, setDoctor] = useState<DoctorCheck[] | null>(null);
  const [display, setDisplay] = useState<DisplayPrefs>(() => loadJSON("nova.display", DEFAULT_DISPLAY));
  const [recentFolders, setRecentFolders] = useState<string[]>(() => loadList("nova.recentFolders"));
  const displayRef = useRef(display);
  displayRef.current = display;

  const send = useCallback((msg: Record<string, unknown>) => wsRef.current?.send(msg), []);
  useEffect(() => {
    window.__novaSend = send;
  }, [send]);
  const live = useLiveVoice(send);
  const liveRef = useRef(live);
  liveRef.current = live;

  useEffect(() => {
    saveRaw("nova.display", display);
    // scale text through the root font size: CSS zoom on <html> makes Qt's WebEngine lay the app out
    // at a fraction of the window height, leaving a dead black band below it
    const root = document.documentElement.style as CSSStyleDeclaration & { zoom: string };
    root.zoom = "";
    root.fontSize = `${16 * Number(display.size || 1)}px`;
  }, [display]);

  const addToast = useCallback((type: Toast["type"], message: string, duration?: number) => {
    if (type !== "error" && !displayRef.current.popups) return;
    const id = generateToastId();
    setToasts((prev) => [...prev, { id, type, message, duration }]);
  }, []);

  // Persist chats whenever they change: to localStorage (fast cache) and to the brain's chat store
  // (MariaDB / data/chats.db), which survives the window, the browser profile and reinstalls.
  // Before this, new messages were only written when a chat was created/renamed/deleted, so replies were lost.
  const syncedRef = useRef<Map<string, string>>(new Map());
  const chatsLoadedRef = useRef(false);
  useEffect(() => {
    const t = setTimeout(() => {
      const stable = sessions.map((s) => ({ ...s, messages: s.messages.map((m) => (m.streaming ? { ...m, streaming: false } : m)) }));
      saveSessions(stable);
      if (!chatsLoadedRef.current || !wsRef.current) return; // don't push until the stored list has been merged in
      const seen = syncedRef.current;
      const changed = stable.filter((s) => {
        const sig = `${s.title}|${s.lastMessageAt}|${s.archived ? 1 : 0}|${s.messages.length}|${s.messages[s.messages.length - 1]?.text?.length ?? 0}`;
        if (seen.get(s.id) === sig || s.messages.length === 0) return false;
        seen.set(s.id, sig);
        return true;
      });
      const ids = new Set(stable.map((s) => s.id));
      const removed = [...seen.keys()].filter((id) => !ids.has(id));
      removed.forEach((id) => seen.delete(id));
      for (let i = 0; i < changed.length; i += 20) wsRef.current.send({ type: "chats_save", items: changed.slice(i, i + 20) });
      if (removed.length) wsRef.current.send({ type: "chats_delete", ids: removed });
    }, 1000);
    return () => clearTimeout(t);
  }, [sessions]);

  const dismissToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  useEffect(() => {
    if (isDemo()) {
      setHello(demoHello);
      setSessions([demoSession]);
      setActiveSessionId(demoSession.id);
      setMemories(demoMemories);
      setUsage(demoUsage);
      const which = new URLSearchParams(window.location.search).get("demo");
      const idle = which === "plan" || which === "idle";
      setState(idle ? "idle" : "running_command");
      setActive(!idle);
      setTurnStartedAt(Date.now() - 4 * 60_000);
      setSubAgents(demoSubAgents);
      if (which === "approval") setPendingApproval(demoApproval);
      if (which === "ask") setAsk(demoAsk);
      if (which === "plan") {
        setMode("plan");
        setPlanReady(true);
      }
      if (which === "settings") {
        setState("idle");
        setActive(false);
        setSettings(demoSettings);
        setKeys(demoKeys);
        setKeylog(demoKeylog);
        setDoctor(demoDoctor);
        setRecentFolders(["C:\\Users\\Harry\\projects\\shop", "D:\\cli", "C:\\Users\\Harry\\Downloads\\nova2"]);
        setSettingsSection((new URLSearchParams(window.location.search).get("section") as SettingsSection) || "voice");
        setSettingsOpen(true);
      }
      return;
    }

    const savedSessions = loadSessions();
    const savedActiveId = loadActiveSessionId();
    setSessions(savedSessions);
    setActiveSessionId(savedActiveId);

    // Get token from URL
    const urlParams = new URLSearchParams(window.location.search);
    const token = urlParams.get("token") || "";

    // Streamed tokens arrive dozens per second; re-rendering the whole app for each one made the UI
    // flicker. Buffer them and apply them to the chat in one update every ~50 ms instead.
    let pendingText = "";
    let flushTimer: ReturnType<typeof setTimeout> | null = null;
    const flushTokens = () => {
      if (flushTimer) clearTimeout(flushTimer);
      flushTimer = null;
      const text = pendingText;
      pendingText = "";
      if (!text) return;
      setSessions((prev) => {
        const activeSession = getActiveSession(prev, activeSessionIdRef.current);
        if (!activeSession) return prev;
        const lastMsg = activeSession.messages[activeSession.messages.length - 1];
        if (lastMsg && lastMsg.role === "assistant") {
          return updateMessageInSession(prev, activeSessionIdRef.current!, lastMsg.id, {
            text: lastMsg.text + text,
            streaming: true,
          });
        }
        const newMsg: Message = {
          id: generateMessageId(),
          role: "assistant",
          text,
          streaming: true,
          ts: Date.now(),
        };
        currentAssistantMsgIdRef.current = newMsg.id;
        return addMessageToSession(prev, activeSessionIdRef.current!, newMsg);
      });
      setTokenCount((prev) => prev + Math.ceil(text.length / 4));
    };

    const ws = new NovaWS(token, {
      onHello: (data: HelloData) => {
        setHello(data);
        if (typeof (data as { code_mode?: boolean }).code_mode === "boolean")
          setCodeMode({ on: !!(data as { code_mode?: boolean }).code_mode });
        if (data.mode) setMode(data.mode);
        if (data.settings) setSettings(data.settings as Settings);
        ws.send({ type: "chats_list" });
        ws.send({ type: "key_status" });
        if (savedSessions.length === 0) {
          const newSession = createSession();
          setSessions([newSession]);
          setActiveSessionId(newSession.id);
          saveSessions([newSession]);
          saveActiveSessionId(newSession.id);
        } else {
          // a (re)connected brain starts with an empty conversation: give it the open chat's history
          const open = getActiveSession(loadSessions(), loadActiveSessionId());
          if (open?.messages.length) ws.send({ type: "load_history", messages: historyOf(open.messages) });
        }
      },
      onToken: (_turn: number, text: string) => {
        pendingText += text;
        if (!flushTimer) flushTimer = setTimeout(flushTokens, 50);
      },
      onState: (newState: string) => {
        setState(newState);
        const busy = newState !== "idle";
        if (busy && !activeRef.current) {
          setTurnOutcome(null);
          setTurnEndedAt(null);
        }
        activeRef.current = busy;
        setActive(busy);
      },
      onTranscript: (text: string) => {
        // System transcript messages
      },
      onToolStart: (call: ToolCall) => {
        flushTokens();
        setSessions((prev) => {
          const activeSession = getActiveSession(prev, activeSessionIdRef.current);
          if (!activeSession) return prev;
          const lastMsg = activeSession.messages[activeSession.messages.length - 1];
          if (lastMsg && lastMsg.role === "assistant") {
            // Append to existing assistant message
            currentAssistantMsgIdRef.current = lastMsg.id;
            return updateMessageInSession(prev, activeSessionIdRef.current!, lastMsg.id, {
              toolCalls: [...(lastMsg.toolCalls || []), call],
            });
          }
          // No assistant message exists yet - create one with the tool call
          const newMsg: Message = {
            id: generateMessageId(),
            role: "assistant",
            text: "",
            toolCalls: [call],
            streaming: false,
            ts: Date.now(),
          };
          currentAssistantMsgIdRef.current = newMsg.id;
          return addMessageToSession(prev, activeSessionIdRef.current!, newMsg);
        });
      },
      onToolResult: (id: string, ok: boolean, text: string, durationMs?: number) => {
        flushTokens();
        setSessions((prev) => {
          const activeSession = getActiveSession(prev, activeSessionIdRef.current);
          if (!activeSession) return prev;
          const result = { status: ok ? "ok" as const : "error" as const, result: text, duration: durationMs };
          // Prefer the exact call this result belongs to; otherwise the oldest call still running.
          // (Previously every running call got this one result, so parallel calls showed wrong output.)
          let target: { msgId: string; callId: string } | null = null;
          for (const m of activeSession.messages) {
            const c = m.role === "assistant" ? m.toolCalls?.find((tc) => tc.id === id && tc.status === "running") : undefined;
            if (c) { target = { msgId: m.id, callId: c.id }; break; }
          }
          if (!target) {
            for (const m of activeSession.messages) {
              const c = m.role === "assistant" ? m.toolCalls?.find((tc) => tc.status === "running") : undefined;
              if (c) { target = { msgId: m.id, callId: c.id }; break; }
            }
          }
          if (target) {
            return updateToolCallInSession(prev, activeSessionIdRef.current!, target.msgId, target.callId, result);
          }
          // A result with no call to attach to (its start was never announced): drop it rather
          // than inventing a nameless "tool" row; the reply text carries the outcome anyway.
          return prev;
        });
      },
      onConfirmRequest: (req: PendingApproval) => {
        setPendingApproval(req);
      },
      onNotice: (text: string) => {
        setSessions((prev) => {
          const activeSession = getActiveSession(prev, activeSessionIdRef.current);
          if (!activeSession) return prev;
          const sysMsg: Message = {
            id: generateMessageId(),
            role: "system",
            text,
            ts: Date.now(),
          };
          return addMessageToSession(prev, activeSessionIdRef.current!, sysMsg);
        });
      },
      onError: (message: string) => {
        if (activeRef.current) setTurnOutcome("failed");
        addToast("error", message);
      },
      onMemoryList: (items, note) => {
        setMemories(items);
        if (note) addToast("info", note);
      },
      onDone: (cancelled, stats) => {
        flushTokens();
        setTurnOutcome((prev) => (cancelled ? "cancelled" : prev === "failed" ? "failed" : "done"));
        setTurnEndedAt(Date.now());
        activeRef.current = false;
        if (stats?.tokens) {
          const turnUsage: TurnUsage = {
            ts: Date.now(),
            tokens: stats.tokens,
            seconds: stats.total_s ?? 0,
            provider: stats.provider ?? "local",
          };
          setUsage((prev) => [...prev, turnUsage]);
        }
        if (!cancelled && stats?.provider && displayRef.current.showProvider) {
          const note: Message = { id: generateMessageId(), role: "system", text: `answered by ${stats.provider}`, ts: Date.now() };
          setSessions((prev) => addMessageToSession(prev, activeSessionIdRef.current!, note));
        }
        setSessions((prev) => {
          return prev.map(session => {
            const updatedMessages = session.messages.map(m =>
              m.role === "assistant" && m.streaming
                ? { ...m, streaming: false }
                : m
            );
            return { ...session, messages: updatedMessages };
          });
        });
        setActive(false);
        setState("idle");
        turnRef.current = 0;
        currentAssistantMsgIdRef.current = null;
        if (!cancelled) {
          addToast("info", "Task completed");
        }
      },
      onDisconnect: () => {
        flushTokens();
        if (activeRef.current) {
          setTurnOutcome("failed");
          setTurnEndedAt(Date.now());
        }
        activeRef.current = false;
        setActive(false);
        setState("idle");
        setAsk(null);
      },
      onMode: (m) => setMode(m),
      onAsk: (req) => setAsk(req),
      onAskDone: (id) => setAsk((cur) => (cur?.id === id ? null : cur)),
      onPlan: () => setPlanReady(true),
      onAgent: (agent) =>
        setSubAgents((prev) => {
          const i = prev.findIndex((a) => a.id === agent.id);
          if (i < 0) return [...prev, agent].slice(-12);
          const next = [...prev];
          next[i] = { ...next[i], ...agent };
          return next;
        }),
      onAttached: (paths) =>
        addToast("info", `Attached ${paths.length} file${paths.length === 1 ? "" : "s"}: ${paths.map((x) => x.split(/[\\/]/).pop()).join(", ")}`),
      onFileList: (_q, items) => setFileItems(items),
      onWorkspace: (path) => {
        setHello((h) => (h ? { ...h, workspace: path, tools: { ...h.tools, folders: [path, ...(h.tools?.folders ?? []).filter((f) => f !== path)] } } : h));
        setRecentFolders((prev) => {
          const next = [path, ...prev.filter((f) => f !== path)].slice(0, 8);
          saveRaw("nova.recentFolders", next);
          return next;
        });
        addToast("info", `Project folder: ${path}`);
      },
      onOther: (msg: any) => {
        if (liveRef.current.handle(msg)) return;
        switch (msg?.type) {
          case "settings_state": {
            const { type: _t, ...rest } = msg;
            setSettings(rest);
            break;
          }
          case "settings_notice":
            if (msg.text) addToast(msg.error ? "error" : "info", msg.text);
            if (msg.state) setSettings(msg.state);
            break;
          case "key_status":
            setKeys(msg.providers || []);
            if (Array.isArray(msg.catalog)) setCatalog(msg.catalog);
            if (msg.notice) setKeyNotice({ text: msg.notice, error: !!msg.error });
            break;
          case "keylog":
            setKeylog(msg.items || []);
            break;
          case "doctor":
            setDoctor(msg.checks || []);
            break;
          case "picked_folder":
            if (msg.path) ws.send({ type: "set_workspace", path: msg.path });
            break;
          case "chats": {
            // merge the stored history with what this window has; the newer copy of each chat wins
            const stored: Session[] = (msg.items ?? []).map((s: Session) => ({ ...s, messages: s.messages ?? [] }));
            setSessions((prev) => {
              const byId = new Map<string, Session>();
              for (const s of stored) byId.set(s.id, s);
              for (const s of prev) {
                const other = byId.get(s.id);
                if (!other || s.lastMessageAt > other.lastMessageAt || s.messages.length > other.messages.length) byId.set(s.id, s);
              }
              const merged = [...byId.values()].sort((a, b) => b.lastMessageAt - a.lastMessageAt);
              // remember what the store already has, so only real changes are sent back
              for (const s of stored) {
                const m = byId.get(s.id)!;
                if (m === s) syncedRef.current.set(s.id, `${s.title}|${s.lastMessageAt}|${s.archived ? 1 : 0}|${s.messages.length}|${s.messages[s.messages.length - 1]?.text?.length ?? 0}`);
              }
              return merged;
            });
            chatsLoadedRef.current = true;
            break;
          }
          case "code_mode":
            setCodeMode({ on: !!msg.on, tools: msg.tools });
            break;
          case "route":
            setRoute({ label: msg.label, role: msg.role, tier: msg.tier, provider: msg.provider ?? null,
                       model: msg.model ?? null, why: msg.why ?? "", dial: msg.dial, escalated: !!msg.escalated, step: msg.step ?? 0 });
            break;
          case "model_stats":
            setModelStats(msg as ModelStatsData);
            break;
          case "skills_busy":
            setSkills((s) => ({ items: s?.items ?? [], busy: true, note: msg.text }));
            break;
          case "lessons_list":
            setLessons(msg.items ?? []);
            break;
          case "skills_list":
            setSkills({ items: msg.items ?? [], note: msg.note || "", ok: msg.ok, op: msg.op, busy: false });
            break;
          case "gev_power":
            globePower(!!msg.on);
            break;
          case "gev_view":
            pushGlobeView(msg.view ?? {});
            setInspectorTab("globe");
            setInspectorOpen(true);
            break;
          case "mcp_status":
            // an MCP server finished connecting (or failed, or was reconnected) after hello was sent
            setHello((h) => (h ? { ...h, tools: { ...h.tools, mcp: msg.mcp ?? [] } } : h));
            break;
          case "tools_disabled":
            setHello((h) => (h ? { ...h, tools: { ...h.tools, disabled: msg.disabled ?? [] } } : h));
            break;
          case "uploaded": {
            const done = uploadsRef.current.get(msg.id);
            uploadsRef.current.delete(msg.id);
            done?.(msg.error ? { error: msg.error } : { path: msg.path });
            break;
          }
        }
      },
    });

    wsRef.current = ws;
    ws.connect();

    return () => {
      if (flushTimer) clearTimeout(flushTimer);
      ws.close();
      wsRef.current = null;
    };
  }, [addToast]);

  const activeSession = getActiveSession(sessions, activeSessionId);
  const messages = activeSession?.messages || [];

  const handleSend = useCallback((text: string) => {
    if (!wsRef.current || active) return;
    turnRef.current += 1;
    const turn = turnRef.current;

    const userMsg: Message = {
      id: generateMessageId(),
      role: "user",
      text,
      ts: Date.now(),
    };

    const assistantMsg: Message = {
      id: generateMessageId(),
      role: "assistant",
      text: "",
      streaming: true,
      ts: Date.now(),
    };
    currentAssistantMsgIdRef.current = assistantMsg.id;

    let sessionId = activeSessionId;
    if (!sessionId || !sessionsRef.current.some((s) => s.id === sessionId)) {
      // e.g. the open chat was just deleted: start a new one instead of dropping the message
      const fresh = createSession();
      sessionId = fresh.id;
      setSessions((prev) => [fresh, ...prev]);
      setActiveSessionId(fresh.id);
      saveActiveSessionId(fresh.id);
    }
    const sid = sessionId;
    setSessions((prev) => {
      let next = addMessageToSession(prev, sid, userMsg);
      next = addMessageToSession(next, sid, assistantMsg);
      return next;
    });

    setTurnStartedAt(Date.now());
    setTurnOutcome(null);
    setTurnEndedAt(null);
    activeRef.current = true;
    setPlanReady(false);
    wsRef.current.chat(text);
  }, [active, activeSessionId]);

  const handleMemoryEdit = useCallback((id: number, text: string) => {
    wsRef.current?.memory("update", { id, text });
  }, []);

  const handleMemoryForget = useCallback((id: number) => {
    wsRef.current?.memory("delete", { id });
  }, []);

  const handleStop = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.stop();
      activeRef.current = false;
      setTurnOutcome("cancelled");
      setTurnEndedAt(Date.now());
      setActive(false);
      setState("idle");
      turnRef.current = 0;
      const stoppedId = currentAssistantMsgIdRef.current || "";
      currentAssistantMsgIdRef.current = null;
      setSessions((prev) =>
        updateMessageInSession(prev, activeSessionId!, stoppedId, {
          streaming: false,
        })
      );
    }
  }, [activeSessionId]);

  const handleConfirm = useCallback((allow: boolean, scope: "once" | "session" | "always" = "once") => {
    if (wsRef.current && pendingApproval) {
      wsRef.current.confirm(pendingApproval.id, allow, scope);
      setPendingApproval(null);
      if (allow && scope !== "once") addToast("info", `${pendingApproval.tool} allowed for this session`);
    }
  }, [pendingApproval, addToast]);

  const handleModeChange = useCallback((m: AgentMode) => {
    setMode(m);
    wsRef.current?.setMode(m);
  }, []);

  const handleAnswer = useCallback((answer: string) => {
    if (ask) wsRef.current?.answer(ask.id, answer);
    setAsk(null);
  }, [ask]);

  const handleApprovePlan = useCallback(() => {
    setPlanReady(false);
    handleModeChange("smart");
    handleSend("Approved. Carry out the plan you just presented, step by step, and check your work as you go.");
  }, [handleModeChange, handleSend]);

  const handleRestoreCheckpoint = useCallback((steps: number) => {
    if (steps <= 0) {
      addToast("info", "Nothing changed after that point");
      return;
    }
    handleSend(`/undo ${steps}`);
  }, [addToast, handleSend]);

  const handleNewSession = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.send({ type: "reset" });
    }
    const newSession = createSession();
    setSessions((prev) => [newSession, ...prev]);
    setActiveSessionId(newSession.id);
    saveSessions([newSession, ...sessions]);
    saveActiveSessionId(newSession.id);
    sessionStartRef.current = Date.now();
    setTokenCount(0);
  }, [sessions]);

  const handleSelectSession = useCallback((id: string) => {
    if (id === activeSessionId) return;
    if (active) handleStop();
    setActiveSessionId(id);
    saveActiveSessionId(id);
    sessionStartRef.current = Date.now();
    setTokenCount(0);
    // the brain keeps one conversation: swap in this chat's history so replies follow from it
    const chat = sessionsRef.current.find((s) => s.id === id);
    wsRef.current?.send({ type: "load_history", messages: historyOf(chat?.messages ?? []) });
  }, [active, activeSessionId, handleStop]);

  const handleArchiveSession = useCallback((id: string, archived: boolean) => {
    setSessions((prev) => {
      const next = prev.map((s) => (s.id === id ? { ...s, archived } : s));
      saveSessions(next);
      return next;
    });
  }, []);

  const handleRenameSession = useCallback((id: string, title: string) => {
    setSessions((prev) => {
      const next = renameSession(prev, id, title);
      saveSessions(next);
      return next;
    });
  }, []);

  const handleDeleteSession = useCallback((id: string) => {
    const next = deleteSession(sessionsRef.current, id);
    if (activeSessionId === id) {
      if (active) handleStop();
      // keep a chat open: the next one, or a fresh one when this was the last
      const fallback = next[0] ?? createSession();
      const list = next.length ? next : [fallback];
      setSessions(list);
      saveSessions(list);
      setActiveSessionId(fallback.id);
      saveActiveSessionId(fallback.id);
      wsRef.current?.send({ type: "load_history", messages: historyOf(fallback.messages) });
    } else {
      setSessions(next);
      saveSessions(next);
    }
  }, [active, activeSessionId, handleStop]);

  const handleCopyMessage = useCallback((text: string) => {
    navigator.clipboard.writeText(text);
    addToast("success", "Copied to clipboard");
  }, [addToast]);

  const handleRegenerate = useCallback((messageId: string) => {
    const session = activeSession;
    if (!session || active) return;
    const msgIdx = session.messages.findIndex((m) => m.id === messageId);
    let userIdx = msgIdx - 1;
    while (userIdx >= 0 && session.messages[userIdx].role !== "user") userIdx--;
    if (userIdx < 0) return;
    const userText = session.messages[userIdx].text;
    // drop the old question and answer (in the UI and in the brain's history), then ask again,
    // so the retry doesn't appear twice or see its own earlier answer
    const kept = session.messages.slice(0, userIdx);
    setSessions((prev) => {
      const next = prev.map((s) => (s.id === session.id ? { ...s, messages: kept } : s));
      saveSessions(next);
      return next;
    });
    wsRef.current?.send({ type: "load_history", messages: historyOf(kept) });
    handleSend(userText);
  }, [active, activeSession, handleSend]);

  const handleFeedback = useCallback((messageId: string, positive: boolean, reason?: string) => {
    const list = activeSession?.messages ?? [];
    const idx = list.findIndex((m) => m.id === messageId);
    const prompt = [...list.slice(0, Math.max(idx, 0))].reverse().find((m) => m.role === "user")?.text ?? "";
    // saved by the brain in data/feedback.jsonl
    wsRef.current?.send({ type: "feedback", positive, reason, prompt, reply: list[idx]?.text ?? "" });
    addToast(positive ? "success" : "info", positive ? "Thanks — noted." : "Thanks — noted what went wrong.");
  }, [activeSession, addToast]);

  const handleToggleTools = useCallback((keys: string[], enabled: boolean) => {
    if (!keys.length) return;
    // optimistic; the brain answers with the saved list (tools_disabled)
    setHello((h) => {
      if (!h) return h;
      const off = new Set(h.tools.disabled ?? []);
      for (const k of keys) {
        if (enabled) off.delete(k);
        else off.add(k);
      }
      return { ...h, tools: { ...h.tools, disabled: [...off] } };
    });
    wsRef.current?.send({ type: "tool_toggle", keys, enabled });
  }, []);

  const handleToggleSidebar = useCallback(() => {
    setSidebarCollapsed((prev) => !prev);
  }, []);

  const handleToggleInspector = useCallback(() => {
    setInspectorOpen((prev) => !prev);
  }, []);

  const handleNotify = useCallback((m: string) => addToast("info", m), [addToast]);

  const handleInspectorTabChange = useCallback((tab: InspectorTab) => {
    setInspectorTab(tab);
  }, []);

  const openSettings = useCallback((section?: SettingsSection) => {
    if (section) setSettingsSection(section);
    setSettingsOpen(true);
    wsRef.current?.send({ type: "key_status" });
    wsRef.current?.send({ type: "keylog" });
  }, []);

  const handleExportChat = useCallback(() => {
    if (!activeSession) return;
    const body = activeSession.messages
      .filter((m) => m.text.trim())
      .map((m) => `## ${m.role === "user" ? "You" : m.role === "assistant" ? hello?.agent_name || "Nova" : "Note"}\n\n${m.text}`)
      .join("\n\n");
    const blob = new Blob([`# ${activeSession.title}\n\n${body}\n`], { type: "text/markdown" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${activeSession.title.replace(/[^\w\- ]+/g, "").trim() || "chat"}.md`;
    a.click();
    URL.revokeObjectURL(a.href);
  }, [activeSession, hello]);

  const handleClearChats = useCallback(() => {
    wsRef.current?.send({ type: "reset" });
    const fresh = createSession();
    setSessions([fresh]);
    setActiveSessionId(fresh.id);
    saveSessions([fresh]);
    saveActiveSessionId(fresh.id);
    setTokenCount(0);
    addToast("info", "All chats deleted");
  }, [addToast]);

  const toggleLive = useCallback(() => {
    if (live.open) live.end();
    else void live.start();
  }, [live]);

  // the desktop shell's floating head reads the call state from here (polled by face/head.py)
  const faceRef = useRef({ live, toggleLive, handleSend, state });
  faceRef.current = { live, toggleLive, handleSend, state };
  useEffect(() => {
    const w = window as unknown as Record<string, unknown>;
    w.__novaFace = () => {
      const f = faceRef.current;
      return { open: f.live.open, activity: f.live.activity, level: f.live.open ? f.live.getLevel() : 0, busy: f.state !== "idle" };
    };
    w.__novaToggleLive = () => faceRef.current.toggleLive();
    w.__novaEndLive = () => faceRef.current.live.end();
    w.__novaLiveSay = (text: string) => faceRef.current.handleSend(text);
  }, []);

  const agentName = hello?.agent_name || "Nova";
  const workspace = hello?.workspace || hello?.tools?.folders?.[0] || "";

  return (
    <ErrorBoundary>
      <div className="h-full flex flex-col bg-background">
        <ToastContainer toasts={toasts} onDismiss={dismissToast} />

        <div className="flex-1 flex flex-row overflow-hidden">
          <Sidebar
            isCollapsed={sidebarCollapsed}
            onToggleCollapse={handleToggleSidebar}
            activeSessionId={activeSessionId}
            onSelectSession={handleSelectSession}
            onNewSession={handleNewSession}
            onRenameSession={handleRenameSession}
            onDeleteSession={handleDeleteSession}
            onArchiveSession={handleArchiveSession}
            sessions={sessions}
            workspacePath={workspace}
            model={hello?.model}
            onOpenSettings={() => openSettings()}
          />

          <div className="flex-1 flex flex-col min-w-0 min-h-0 overflow-hidden">
            <Header
              online={hello?.online ?? false}
              model={hello?.model || ""}
              title={activeSession?.title || "New chat"}
              onTitleChange={(title) => handleRenameSession(activeSessionId!, title)}
              onToggleInspector={handleToggleInspector}
              inspectorOpen={inspectorOpen}
              liveOn={live.open}
              liveAvailable={hello?.live?.available ?? false}
              onVoice={toggleLive}
              onOpenSettings={() => openSettings()}
            />

            <ChatThread
              messages={messages}
              busy={active}
              state={state}
              onSendPrompt={handleSend}
              onCopyMessage={handleCopyMessage}
              onRegenerate={handleRegenerate}
              onFeedback={handleFeedback}
            />

            <AgentStatus
              state={state}
              active={active}
              onStop={handleStop}
              online={hello?.online ?? false}
              model={hello?.model || ""}
              tokenCount={tokenCount}
              codeMode={codeMode}
            />

            {ask && <AskUserCard req={ask} onAnswer={handleAnswer} />}
            {planReady && !active && !ask && (
              <PlanBar
                onApprove={handleApprovePlan}
                onRevise={() => setPlanReady(false)}
                onDismiss={() => setPlanReady(false)}
              />
            )}

            <Composer
              busy={active}
              model={hello?.model || ""}
              mode={mode}
              onModeChange={handleModeChange}
              onSend={(text) =>
                // /clear wipes the brain's memory of this chat; open a fresh chat so the screen matches
                text.trim().toLowerCase() === "/clear" ? handleNewSession() : handleSend(text)
              }
              onStop={handleStop}
              onQueryFiles={(q) => wsRef.current?.files(q)}
              fileItems={fileItems}
              onUpload={handleUpload}
            />
          </div>

          <Inspector
            isOpen={inspectorOpen}
            activeTab={inspectorTab}
            onTabChange={handleInspectorTabChange}
            messages={messages}
            state={state}
            active={active}
            hello={hello}
            sessionStart={sessionStartRef.current}
            turnStartedAt={turnStartedAt}
            turnEndedAt={turnEndedAt}
            turnOutcome={turnOutcome}
            memories={memories}
            usage={usage}
            onMemoryEdit={handleMemoryEdit}
            onMemoryForget={handleMemoryForget}
            onStop={handleStop}
            onNotify={handleNotify}
            subAgents={subAgents}
            route={route}
            onRestoreCheckpoint={handleRestoreCheckpoint}
            onToggleTools={handleToggleTools}
            onReconnectServer={(id) => wsRef.current?.send({ type: "mcp_reconnect", server: id })}
            onAsk={handleSend}
          />
        </div>

        {pendingApproval && (
          <ApprovalDialog req={pendingApproval} agentName={hello?.agent_name} onRespond={handleConfirm} />
        )}

        {live.open && (
          <div className="fixed bottom-24 right-6 z-40 w-[min(420px,calc(100vw-32px))] shadow-2xl">
            <VoiceSession
              activity={live.activity}
              getLevel={live.getLevel}
              turns={live.turns}
              agentName={agentName}
              title={`Talking to ${agentName}`}
              subtitle={live.note ?? undefined}
              startedAt={live.startedAt ?? undefined}
              muted={live.muted}
              onMutedChange={live.setMuted}
              held={live.held}
              onHeldChange={live.setHeld}
              voices={((settings["live.voices"] as string[]) ?? Object.keys(VOICE_HINTS)).map((v) => ({ value: v, label: v, description: VOICE_HINTS[v] }))}
              voice={(settings["live.voice"] as string) ?? "Aoede"}
              onVoiceChange={(v) => send({ type: "setting", key: "live.voice", value: v })}
              onEnd={live.end}
            />
          </div>
        )}

        <SettingsPanel
          open={settingsOpen}
          onClose={() => setSettingsOpen(false)}
          section={settingsSection}
          onSection={(sec) => {
            setSettingsSection(sec);
            if (sec === "keys") send({ type: "keylog" });
          }}
          agentName={agentName}
          settings={settings}
          keys={keys}
          catalog={catalog}
          modelStats={modelStats}
          skills={skills}
          lessons={lessons}
          keyNotice={keyNotice}
          keylog={keylog}
          doctor={doctor}
          workspace={workspace}
          recentFolders={recentFolders}
          mode={mode}
          liveAvailable={hello?.live?.available ?? false}
          liveOn={live.open}
          display={display}
          onDisplay={setDisplay}
          send={send}
          onCommand={(text) => {
            setSettingsOpen(false);
            handleSend(text);
          }}
          onModeChange={handleModeChange}
          onToggleLive={() => {
            setSettingsOpen(false);
            toggleLive();
          }}
          onNewChat={() => {
            setSettingsOpen(false);
            handleNewSession();
          }}
          onExportChat={handleExportChat}
          onDeleteChat={() => activeSessionId && handleDeleteSession(activeSessionId)}
          onClearChats={handleClearChats}
          onStop={handleStop}
        />
      </div>
    </ErrorBoundary>
  );
}