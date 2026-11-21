// Crash reporter: catches errors BEFORE React mounts
window.addEventListener("error", (e) => {
  const el = document.getElementById("root");
  if (el && !el.hasChildNodes()) {
    el.innerHTML = `
      <div style="padding:24px;color:#F07178;font-family:monospace;font-size:12px;background:#0B0E13;min-height:100vh">
        <div style="font-size:16px;font-weight:bold;margin-bottom:12px">Nova crashed during startup</div>
        <pre style="white-space:pre-wrap;background:#151B25;padding:16px;border-radius:4px">${(e.error?.stack || e.message || "unknown error").replace(/</g, "<")}</pre>
      </div>`;
  }
});
window.addEventListener("unhandledrejection", (e) => {
  const el = document.getElementById("root");
  if (el && !el.hasChildNodes()) {
    el.innerHTML = `
      <div style="padding:24px;color:#F07178;font-family:monospace;font-size:12px;background:#0B0E13;min-height:100vh">
        <div style="font-size:16px;font-weight:bold;margin-bottom:12px">Nova crashed: async error</div>
        <pre style="white-space:pre-wrap;background:#151B25;padding:16px;border-radius:4px">${(e.reason?.stack || String(e.reason) || "unknown").replace(/</g, "<")}</pre>
      </div>`;
  }
});

import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./index.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);