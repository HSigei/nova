import { useEffect, useRef, useState, useCallback, Component, ErrorInfo, ReactNode } from "react";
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
        <div className="p-6 text-red-400 font-mono text-xs bg-[#0B0E13] min-h-screen">
          <div className="mb-3 text-base font-bold">Nova UI crashed</div>
          <pre className="whitespace-pre-wrap rounded bg-[#151B25] p-4 overflow-auto">
            {(this.state.error as Error).stack || String(this.state.error)}
          </pre>
          <button
            onClick={() => { this.setState({ error: null }); location.reload(); }}
            className="mt-4 rounded bg-[#20D9F2] px-4 py-2 text-sm font-bold text-black"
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
import type { Message, ToolCall, PendingApproval, HelloData, Session, Toast, InspectorTab } from "./theme";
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
import { formatRelativeTime } from "./lib/utils";

function generateId(): string {
  return Math.random().toString(36).slice(2) + Date.now().toString(36);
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
      <div className="p-6 text-red-400 font-mono text-xs bg-[#0B0E13] min-h-screen">
        <div className="mb-3 text-base font-bold">App render crashed</div>
        <pre className="whitespace-pre-wrap rounded bg-[#151B25] p-4 overflow-auto">
          {String(err)}
        </pre>
      </div>
    );
  }
}

function AppInner() {
  const wsRef = useRef<NovaWS | null>(null);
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
  const sessionStartRef = useRef(Date.now());
  const turnRef = useRef(0);
  const currentAssistantMsgIdRef = useRef<string | null>(null);

  const addToast = useCallback((type: Toast["type"], message: string, duration?: number) => {
    const id = generateToastId();
    setToasts((prev) => [...prev, { id, type, message, duration }]);
  }, []);

  const dismissToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  useEffect(() => {
    const savedSessions = loadSessions();
    const savedActiveId = loadActiveSessionId();
    setSessions(savedSessions);
    setActiveSessionId(savedActiveId);

    // Get token from URL
    const urlParams = new URLSearchParams(window.location.search);
    const token = urlParams.get("token") || "";

    const ws = new NovaWS(token, {
      onHello: (data: HelloData) => {
        setHello(data);
        if (savedSessions.length === 0) {
          const newSession = createSession();
          setSessions([newSession]);
          setActiveSessionId(newSession.id);
          saveSessions([newSession]);
          saveActiveSessionId(newSession.id);
        }
      },
      onToken: (turn: number, text: string) => {
        if (turn !== turnRef.current) return;
        setSessions((prev) => {
          const activeSession = getActiveSession(prev, activeSessionId);
          if (!activeSession) return prev;
          const lastMsg = activeSession.messages[activeSession.messages.length - 1];
          if (lastMsg && lastMsg.role === "assistant") {
            return updateMessageInSession(prev, activeSessionId!, lastMsg.id, {
              text: lastMsg.text + text,
              streaming: true,
            });
          }
          // No assistant message exists yet - create one
          const newMsg: Message = {
            id: generateMessageId(),
            role: "assistant",
            text,
            streaming: true,
            ts: Date.now(),
          };
          currentAssistantMsgIdRef.current = newMsg.id;
          return addMessageToSession(prev, activeSessionId!, newMsg);
        });
        setTokenCount((prev) => prev + Math.ceil(text.length / 4));
      },
      onState: (newState: string) => {
        setState(newState);
        setActive(newState !== "idle");
      },
      onTranscript: (text: string) => {
        // System transcript messages
      },
      onToolStart: (call: ToolCall) => {
        setSessions((prev) => {
          const activeSession = getActiveSession(prev, activeSessionId);
          if (!activeSession) return prev;
          const lastMsg = activeSession.messages[activeSession.messages.length - 1];
          if (lastMsg && lastMsg.role === "assistant") {
            // Append to existing assistant message
            currentAssistantMsgIdRef.current = lastMsg.id;
            return updateMessageInSession(prev, activeSessionId!, lastMsg.id, {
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
          return addMessageToSession(prev, activeSessionId!, newMsg);
        });
      },
      onToolResult: (_id: string, ok: boolean, text: string) => {
        setSessions((prev) => {
          const activeSession = getActiveSession(prev, activeSessionId);
          if (!activeSession) return prev;
          // Find the LAST assistant message that has a running tool call
          for (let i = activeSession.messages.length - 1; i >= 0; i--) {
            const m = activeSession.messages[i];
            if (m.role === "assistant" && m.toolCalls?.some(c => c.status === "running")) {
              const calls = m.toolCalls.map((c) =>
                c.status === "running"
                  ? { ...c, status: ok ? "ok" as const : "error" as const, result: text }
                  : c
              ) as ToolCall[];
              return updateMessageInSession(prev, activeSessionId!, m.id, { toolCalls: calls });
            }
          }
          // No running tool call found - create a new assistant message with the result
          const newMsg: Message = {
            id: generateMessageId(),
            role: "assistant",
            text: "",
            streaming: true,
            ts: Date.now(),
            toolCalls: [{
              id: generateMessageId(),
              name: "tool",
              args: "",
              status: ok ? "ok" as const : "error" as const,
              result: text
            }]
          };
          return addMessageToSession(prev, activeSessionId!, newMsg);
        });
      },
      onConfirmRequest: (req: PendingApproval) => {
        setPendingApproval(req);
      },
      onNotice: (text: string) => {
        setSessions((prev) => {
          const activeSession = getActiveSession(prev, activeSessionId);
          if (!activeSession) return prev;
          const sysMsg: Message = {
            id: generateMessageId(),
            role: "system",
            text,
            ts: Date.now(),
          };
          return addMessageToSession(prev, activeSessionId!, sysMsg);
        });
      },
      onError: (message: string) => {
        addToast("error", message);
      },
      onDone: (cancelled: boolean) => {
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
        setActive(false);
        setState("idle");
      },
    });

    wsRef.current = ws;
    ws.connect();

    return () => {
      ws.send({ type: "stop" });
      wsRef.current = null;
    };
  }, [activeSessionId, addToast]);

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

    setSessions((prev) => {
      let next = addMessageToSession(prev, activeSessionId!, userMsg);
      next = addMessageToSession(next, activeSessionId!, assistantMsg);
      return next;
    });

    wsRef.current.chat(text);
  }, [active, activeSessionId]);

  const handleStop = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.stop();
      setActive(false);
      setState("idle");
      turnRef.current = 0;
      currentAssistantMsgIdRef.current = null;
      setSessions((prev) =>
        updateMessageInSession(prev, activeSessionId!, currentAssistantMsgIdRef.current || "", {
          streaming: false,
        })
      );
    }
  }, [activeSessionId]);

  const handleConfirm = useCallback((allow: boolean) => {
    if (wsRef.current && pendingApproval) {
      wsRef.current.confirm(pendingApproval.id, allow);
      setPendingApproval(null);
    }
  }, [pendingApproval]);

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
    setActiveSessionId(id);
    saveActiveSessionId(id);
    sessionStartRef.current = Date.now();
    setTokenCount(0);
  }, []);

  const handleRenameSession = useCallback((id: string, title: string) => {
    setSessions((prev) => {
      const next = renameSession(prev, id, title);
      saveSessions(next);
      return next;
    });
  }, []);

  const handleDeleteSession = useCallback((id: string) => {
    setSessions((prev) => {
      const next = deleteSession(prev, id);
      saveSessions(next);
      if (activeSessionId === id) {
        const newActive = next[0]?.id || null;
        setActiveSessionId(newActive);
        saveActiveSessionId(newActive || "");
      }
      return next;
    });
  }, [activeSessionId]);

  const handleCopyMessage = useCallback((text: string) => {
    navigator.clipboard.writeText(text);
    addToast("success", "Copied to clipboard");
  }, [addToast]);

  const handleRegenerate = useCallback((messageId: string) => {
    const session = activeSession;
    if (!session) return;
    const msgIdx = session.messages.findIndex((m) => m.id === messageId);
    if (msgIdx > 0 && session.messages[msgIdx - 1].role === "user") {
      const userMsg = session.messages[msgIdx - 1];
      handleSend(userMsg.text);
    }
  }, [activeSession, handleSend]);

  const handleFeedback = useCallback((messageId: string, positive: boolean, reason?: string) => {
    addToast(positive ? "success" : "info", positive ? "Thanks for the feedback!" : `Feedback: ${reason}`);
  }, [addToast]);

  const handleToggleSidebar = useCallback(() => {
    setSidebarCollapsed((prev) => !prev);
  }, []);

  const handleToggleInspector = useCallback(() => {
    setInspectorOpen((prev) => !prev);
  }, []);

  const handleInspectorTabChange = useCallback((tab: InspectorTab) => {
    setInspectorTab(tab);
  }, []);

  return (
    <ErrorBoundary>
      <div className="h-full flex flex-col bg-surface">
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
            sessions={sessions}
            workspacePath={hello?.tools?.folders?.[0]}
            model={hello?.model}
          />

          <div className="flex-1 flex flex-col min-w-0">
            <Header
              online={hello?.online ?? false}
              model={hello?.model || ""}
              title={activeSession?.title || "New chat"}
              onTitleChange={(title) => handleRenameSession(activeSessionId!, title)}
              onToggleInspector={handleToggleInspector}
              inspectorOpen={inspectorOpen}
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
            />

            <Composer
              busy={active}
              model={hello?.model || ""}
              onSend={handleSend}
              onStop={handleStop}
            />
          </div>

          <Inspector
            isOpen={inspectorOpen}
            activeTab={inspectorTab}
            onTabChange={handleInspectorTabChange}
            messages={messages}
            state={state}
            hello={hello}
            sessionStart={sessionStartRef.current}
          />
        </div>

        {pendingApproval && (
          <ApprovalDialog req={pendingApproval} onRespond={handleConfirm} />
        )}
      </div>
    </ErrorBoundary>
  );
}