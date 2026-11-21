import { useEffect, useState } from "react";
import { X, CheckCircle, AlertCircle, Info } from "lucide-react";
import type { Toast } from "../theme";

interface Props {
  toasts: Toast[];
  onDismiss: (id: string) => void;
}

const ICONS = {
  error: AlertCircle,
  success: CheckCircle,
  info: Info,
  warning: AlertCircle,
};

const COLORS = {
  error: "text-danger border-danger/30",
  success: "text-ok border-ok/30",
  info: "text-accent border-accent/30",
  warning: "text-warn border-warn/30",
};

export function ToastContainer({ toasts, onDismiss }: Props) {
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted) return null;

  return (
    <div className="fixed top-4 right-4 z-50 flex flex-col gap-2 pointer-events-none max-w-sm">
      {toasts.slice(0, 3).map((toast) => (
        <ToastItem key={toast.id} toast={toast} onDismiss={onDismiss} />
      ))}
    </div>
  );
}

function ToastItem({ toast, onDismiss }: { toast: Toast; onDismiss: (id: string) => void }) {
  const [visible, setVisible] = useState(true);
  const Icon = ICONS[toast.type];

  useEffect(() => {
    const duration = toast.duration ?? 4000;
    const timer = setTimeout(() => {
      setVisible(false);
      setTimeout(() => onDismiss(toast.id), 200);
    }, duration);
    return () => clearTimeout(timer);
  }, [toast, onDismiss]);

  if (!visible) return null;

  return (
    <div
      className={`pointer-events-auto tuff-card border-l-4 ${COLORS[toast.type]} shadow-xl animate-slide-in p-3 flex items-start gap-3 min-w-0`}
      role="alert"
    >
      <Icon size={18} className="shrink-0 mt-0.5" />
      <div className="flex-1 min-w-0">
        <p className="text-sm text-foreground">{toast.message}</p>
      </div>
      <button
        onClick={() => {
          setVisible(false);
          setTimeout(() => onDismiss(toast.id), 200);
        }}
        className="shrink-0 text-muted hover:text-foreground transition-colors p-0.5"
      >
        <X size={14} />
      </button>
    </div>
  );
}