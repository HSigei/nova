import { useState, useRef, useEffect } from "react";
import { Wifi, WifiOff, PanelRight, Check, X, Mic, Settings } from "lucide-react";

interface Props {
  online: boolean;
  model: string;
  title: string;
  onTitleChange: (title: string) => void;
  onToggleInspector: () => void;
  inspectorOpen: boolean;
  liveOn?: boolean;
  liveAvailable?: boolean;
  onVoice?: () => void;
  onOpenSettings?: () => void;
}

export function Header({ online, model, title, onTitleChange, onToggleInspector, inspectorOpen, liveOn, liveAvailable, onVoice, onOpenSettings }: Props) {
  const [isEditing, setIsEditing] = useState(false);
  const [editValue, setEditValue] = useState(title);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (isEditing) {
      inputRef.current?.focus();
      inputRef.current?.select();
    }
  }, [isEditing]);

  const handleBlur = () => {
    const trimmed = (editValue ?? "").trim();
    if (trimmed && trimmed !== title) {
      onTitleChange(trimmed);
    }
    setIsEditing(false);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter") {
      handleBlur();
    } else if (e.key === "Escape") {
      setEditValue(title);
      setIsEditing(false);
    }
  };

  return (
    <header className="flex h-14 items-center justify-between border-b border-border bg-panel px-4 shrink-0">
      <div className="flex items-center gap-3 min-w-0">
        {isEditing ? (
          <input
            ref={inputRef}
            type="text"
            value={editValue}
            onChange={(e) => setEditValue(e.target.value)}
            onBlur={handleBlur}
            onKeyDown={handleKeyDown}
            className="tuff-input text-sm font-medium"
            autoFocus
          />
        ) : (
          <h1
            className="text-sm font-semibold truncate cursor-text hover:text-accent transition-colors"
            onDoubleClick={() => {
              setEditValue(title);
              setIsEditing(true);
            }}
            title="Double-click to edit"
          >
            {title}
          </h1>
        )}
      </div>

      <div className="flex items-center gap-2">
        <div
          className={`tuff-pill ${online ? "bg-ok/10 text-ok" : "bg-danger/10 text-danger"}`}
        >
          {online ? <Wifi size={12} /> : <WifiOff size={12} />}
          <span>{online ? "Connected" : "Disconnected"}</span>
        </div>

        {model && (
          <div className="tuff-pill bg-white/5 text-muted font-mono">
            {model}
          </div>
        )}

        {onVoice && (
          <button
            onClick={onVoice}
            disabled={!liveAvailable && !liveOn}
            className={`tuff-btn-ghost p-2 disabled:opacity-40 ${liveOn ? "text-danger bg-danger/10" : ""}`}
            title={liveOn ? "End the voice call" : liveAvailable ? "Talk by voice" : "Add a Gemini key in Settings → API keys to talk by voice"}
          >
            <Mic size={16} />
          </button>
        )}

        {onOpenSettings && (
          <button onClick={onOpenSettings} className="tuff-btn-ghost p-2" title="Settings">
            <Settings size={16} />
          </button>
        )}

        <button
          onClick={onToggleInspector}
          className={`tuff-btn-ghost p-2 ${inspectorOpen ? "text-accent bg-accent/10" : ""}`}
          title={inspectorOpen ? "Hide inspector" : "Show inspector"}
        >
          <PanelRight size={16} />
        </button>
      </div>
    </header>
  );
}