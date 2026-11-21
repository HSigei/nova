import { useEffect, useRef, useState } from "react";
import { ExternalLink, RotateCw } from "lucide-react";

/** Where God's Eye View runs (its own Vite server). */
export const GEV_URL = "http://localhost:4173";

type View = Record<string, unknown>;
declare global {
  interface Window {
    __gevView?: View;
    __novaSend?: (msg: Record<string, unknown>) => void;
  }
}

/** The brain says it turned God's Eye View on or off. */
export function globePower(on: boolean) {
  window.dispatchEvent(new CustomEvent("nova-gev-power", { detail: on }));
}

/** Nova calls this when the brain sends {type: "gev_view"}; the Globe tab applies it. */
export function pushGlobeView(view: View) {
  window.__gevView = view;
  window.dispatchEvent(new CustomEvent("nova-gev-view", { detail: view }));
}

/** God's Eye View in embed mode; Nova steers it with postMessage views. */
export function GlobeView({ active = true }: { active?: boolean }) {
  const frame = useRef<HTMLIFrameElement>(null);
  const ready = useRef(false);
  const [status, setStatus] = useState<"loading" | "ready" | "down" | "off">("loading");
  const [reloadKey, setReloadKey] = useState(0);
  const [note, setNote] = useState("");

  const post = (view: View) => {
    const win = frame.current?.contentWindow;
    if (!win || !ready.current) return;
    win.postMessage({ type: "gev:view", id: String(Date.now()), view }, GEV_URL);
  };

  useEffect(() => {
    window.__novaSend?.({ type: "globe_tab", open: active });
    return () => window.__novaSend?.({ type: "globe_tab", open: false });
  }, [active]);

  useEffect(() => {
    const onPower = (e: Event) => {
      if ((e as CustomEvent).detail) setReloadKey((k) => k + 1);
      else {
        ready.current = false;
        setStatus("off");
      }
    };
    window.addEventListener("nova-gev-power", onPower);
    return () => window.removeEventListener("nova-gev-power", onPower);
  }, []);

  useEffect(() => {
    ready.current = false;
    setStatus("loading");
    const onMsg = (e: MessageEvent) => {
      if (e.origin !== GEV_URL || e.source !== frame.current?.contentWindow) return;
      const d = e.data || {};
      if (d.type === "gev:ready") {
        ready.current = true;
        setStatus("ready");
        if (window.__gevView) post(window.__gevView);
      } else if (d.type === "gev:view-applied") {
        setNote(d.ok ? "" : "Some of that view could not be shown.");
      }
    };
    const onView = (e: Event) => post((e as CustomEvent).detail);
    window.addEventListener("message", onMsg);
    window.addEventListener("nova-gev-view", onView);
    // the app never says ready if it is not running or refuses to be framed
    const t = window.setTimeout(() => {
      if (!ready.current) setStatus("down");
    }, 120000);
    return () => {
      window.removeEventListener("message", onMsg);
      window.removeEventListener("nova-gev-view", onView);
      window.clearTimeout(t);
    };
  }, [reloadKey]);

  return (
    <div className="flex h-full min-h-[420px] flex-col gap-2">
      <div className="flex items-center gap-2 text-xs text-muted-foreground">
        <span className={status === "ready" ? "text-emerald-400" : status === "down" ? "text-amber-400" : ""}>
          {status === "ready" ? "God's Eye View" : status === "down" ? "Globe not responding" : status === "off" ? "Globe is off" : "Starting globe…"}
        </span>
        <span className="truncate">{note || "Ask Nova: \"show flights over Nairobi in thermal\""}</span>
        <div className="ml-auto flex gap-1">
          <button
            className="rounded p-1 hover:bg-white/10"
            title="Reload globe"
            onClick={() => setReloadKey((k) => k + 1)}
          >
            <RotateCw className="h-3.5 w-3.5" />
          </button>
          <a className="rounded p-1 hover:bg-white/10" title="Open full app" href={GEV_URL} target="_blank" rel="noreferrer">
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>
      </div>
      {(status === "down" || status === "off") && (
        <div className="rounded-md border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
          {status === "off"
            ? "Nova turned God's Eye View off because it wasn't being used. "
            : "God's Eye View didn't answer; see logs/gods-eye-view.log. "}
          <button
            className="underline"
            onClick={() => {
              window.__novaSend?.({ type: "globe_tab", open: true });
              setReloadKey((k) => k + 1);
            }}
          >
            Turn it on
          </button>
        </div>
      )}
      <iframe
        key={reloadKey}
        hidden={status === "off"}
        ref={frame}
        title="God's Eye View"
        src={`${GEV_URL}/?embed=1`}
        className="w-full flex-1 rounded-lg border border-white/10 bg-black"
        allow="fullscreen; geolocation; autoplay"
      />
    </div>
  );
}
