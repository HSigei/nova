// Sample data for /ui/?demo=1 — lets the face render every panel without a brain.
import type { HelloData, Message, MemoryItem, Session, TurnUsage, PendingApproval, AskRequest, SubAgentInfo } from "../theme";

const now = Date.now();
const min = 60_000;

export const demoHello: HelloData = {
  agent_name: "Nova",
  model: "cloud",
  mode: "smart",
  workspace: "C:\Users\Harry\projects\shop",
  tools: {
    folders: ["C:\\Users\\Harry\\projects\\shop"],
    names: [
      "read_file", "write_file", "edit_file", "delete_file", "glob", "grep",
      "run_shell", "web_search", "fetch_url", "open_app", "screenshot", "remember",
    ],
  },
  awareness: {},
  settings: { context_window: 64000 },
  online: true,
  online_available: true,
  brain_ok: true,
};

const j = (o: unknown) => JSON.stringify(o);

export const demoMessages: Message[] = [
  { id: "u1", role: "user", text: "Add a /health endpoint to the shop API and run the tests", ts: now - 22 * min },
  {
    id: "a1", role: "assistant", ts: now - 21 * min,
    text: "I added the endpoint and a test. Here's the route:\n\n```python\n@app.get(\"/health\")\nasync def health():\n    db_ok = await db.ping()\n    return {\"status\": \"ok\" if db_ok else \"degraded\", \"db\": db_ok}\n```\n\nAll 14 tests pass.",
    toolCalls: [
      { id: "t1", name: "read_file", args: j({ path: "api/main.py" }), status: "ok", result: "1  from fastapi import FastAPI\n2  app = FastAPI()", duration: 120 },
      { id: "t2", name: "edit_file", args: j({ path: "api/main.py", old_string: "app = FastAPI()", new_string: "app = FastAPI()\n\n@app.get(\"/health\")\nasync def health():\n    db_ok = await db.ping()\n    return {\"status\": \"ok\" if db_ok else \"degraded\", \"db\": db_ok}" }), status: "ok", result: "Edited api/main.py", duration: 340 },
      { id: "t3", name: "write_file", args: j({ path: "tests/test_health.py", content: "from fastapi.testclient import TestClient\nfrom api.main import app\n\n\ndef test_health():\n    r = TestClient(app).get(\"/health\")\n    assert r.status_code == 200\n    assert r.json()[\"status\"] in {\"ok\", \"degraded\"}" }), status: "ok", result: "Wrote 8 lines", duration: 210 },
      { id: "t4", name: "run_shell", args: j({ command: "python -m pytest -q", cwd: "C:\\Users\\Harry\\projects\\shop" }), status: "ok", result: "..............                                                [100%]\n14 passed in 2.31s\nexit code: 0", duration: 3120 },
    ],
  },
  { id: "u2", role: "user", text: "Now clean up the old build folder and lint everything", ts: now - 4 * min },
  {
    id: "a2", role: "assistant", ts: now - 3 * min, text: "", streaming: true,
    toolCalls: [
      { id: "t4b", name: "todo", args: j({ items: [{ text: "Delete old build output", status: "done" }, { text: "Fix lint errors", status: "in_progress" }, { text: "Run the full test suite", status: "pending" }] }), status: "ok", result: "Task list (1/3 done)", duration: 5 },
      { id: "t4c", name: "apply_patch", args: j({ patch: "--- a/api/orders.py\n+++ b/api/orders.py\n@@ -39,4 +39,3 @@\n def order_total(items):\n-    total = 0\n     return sum(i.price * i.qty for i in items)\n" }), status: "ok", result: "Patch applied: edit api/orders.py", duration: 40 },
      { id: "t5", name: "delete_file", args: j({ path: "build/old_bundle.js" }), status: "ok", result: "Deleted", duration: 80 },
      { id: "t6", name: "run_shell", args: j({ command: "ruff check . --fix" }), status: "error", result: "api/orders.py:41:5: F841 Local variable `total` is assigned to but never used\nFound 1 error.\nexit code: 1", duration: 900 },
      { id: "t7", name: "run_shell", args: j({ command: "npm run lint" }), status: "running", result: "> shop-web@1.0.0 lint\n> eslint src --max-warnings 0\n", duration: undefined },
    ],
  },
];

export const demoSession: Session = {
  id: "demo",
  title: "Shop API health check",
  createdAt: now - 25 * min,
  lastMessageAt: now - 3 * min,
  messages: demoMessages,
};

const sec = (ms: number) => (now - ms) / 1000;

export const demoMemories: MemoryItem[] = [
  { id: 1, kind: "preference", text: "Prefers Python/Django over Next.js for web apps", source: "you", pinned: true, created: sec(9e8), updated: sec(9e8) },
  { id: 2, kind: "project", text: "Shop API lives in C:\\Users\\Harry\\projects\\shop and uses FastAPI + pytest", source: "conversation", pinned: false, created: sec(2 * min), updated: sec(2 * min) },
  { id: 3, kind: "fact", text: "Uses DeepSeek as the main cloud model", source: "you", pinned: false, created: sec(3e8), updated: sec(3e8) },
  { id: 4, kind: "note", text: "Run `ruff check` before committing Python changes", source: "conversation", pinned: false, created: sec(5e7), updated: sec(5e7) },
];

const day = 864e5;
export const demoUsage: TurnUsage[] = [6, 5, 5, 4, 3, 2, 1, 1, 0, 0].flatMap((d, i) => [
  { ts: now - d * day, tokens: 40_000 + ((i * 7919) % 90_000), seconds: 12, provider: "deepseek" },
  ...(i % 3 === 0 ? [{ ts: now - d * day, tokens: 18_000 + ((i * 3571) % 30_000), seconds: 8, provider: "openai" }] : []),
]);

export const demoApproval: PendingApproval = {
  id: "demo-approval",
  tool: "run_shell",
  summary: "Run this command:\nnpm run lint -- --fix",
  timeout: 90,
};

export const demoAsk: AskRequest = {
  id: "q1",
  question: "Should /health also check the payment provider, or only the database?",
  options: ["Database only", "Database and payment provider", "Make it configurable"],
};

export const demoSubAgents: SubAgentInfo[] = [
  { id: "agent_a1", name: "Find API routes", task: "List every FastAPI route in the shop API", status: "done",
    progress: 1, action: "Finished in 6 steps", elapsedMs: 41_000 },
  { id: "agent_b2", name: "Audit test coverage", task: "Find modules without tests", status: "running",
    progress: 0.45, action: "grep def test_", elapsedMs: 23_000 },
];

export const isDemo = () => new URLSearchParams(window.location.search).has("demo");

const ORDER = ["deepseek", "openrouter", "groq", "cerebras", "gemini", "pollinations"];

export const demoSettings: Record<string, any> = {
  camera: "deny", screen: "confirm", delete_file: "confirm", move_file: "allow", powershell: "confirm",
  "cloud.share_private_content": false, "cloud.share_memories": true,
  "memory.auto_extract": true, "memory.remember_conversation": true,
  "live.enabled": true, "live.start_on_launch": false, "live.barge_in": false,
  "live.voice": "Aoede", "live.voices": ["Aoede", "Puck", "Charon", "Kore", "Fenrir", "Leda", "Orus", "Zephyr"],
  "voice.speak": true, "cloud.enabled": true, "cloud.order": ORDER, "cloud.only": "",
  "cloud.models": {
    deepseek: ["deepseek-chat", "deepseek-reasoner"], openrouter: ["deepseek/deepseek-chat-v3.1:free"],
    groq: ["llama-3.3-70b-versatile"], cerebras: [], gemini: ["gemini-2.5-flash"], pollinations: ["openai"],
  },
};

export const demoKeys = [
  { provider: "deepseek", active: true, model: "deepseek-chat", keys: [
    { id: "DEEPSEEK_API_KEY", masked: "sk-…9f2a", status: "ready", preferred: true, last_used: true },
    { id: "DEEPSEEK_API_KEYS#2", masked: "sk-…11c0", status: "resting", cooldown_seconds: 42 },
  ] },
  { provider: "openrouter", model: "deepseek/deepseek-chat-v3.1:free", keys: [
    { id: "OPENROUTER_API_KEY", masked: "sk-or-…a7d1", status: "ready" },
  ] },
  { provider: "groq", model: "llama-3.3-70b-versatile", keys: [
    { id: "GROQ_API_KEY", masked: "gsk_…03be", status: "dead" },
  ] },
  { provider: "cerebras", keys: [] },
  { provider: "gemini", model: "gemini-2.5-flash", keys: [
    { id: "GEMINI_API_KEY", masked: "AIza…Xq4", status: "ready" },
  ] },
];

const nowS = Date.now() / 1000;
export const demoKeylog = [
  { t: nowS - 900, level: "warning", text: "groq key GROQ_API_KEY rejected (401) — marked dead" },
  { t: nowS - 420, level: "warning", text: "deepseek DEEPSEEK_API_KEYS#2 rate-limited (429) — resting 60s" },
  { t: nowS - 410, level: "info", text: "failover: deepseek → openrouter for 1 request" },
  { t: nowS - 120, level: "info", text: "deepseek back to ready" },
];

export const demoDoctor = [
  { name: "Python", ok: true, detail: "3.12.6" },
  { name: "Config", ok: true, detail: "config.json loaded" },
  { name: "Online brain", ok: true, detail: "deepseek answering (4 providers with keys)" },
  { name: "Live voice", ok: true, detail: "Gemini key present" },
  { name: "Microphone", ok: false, detail: "sounddevice not installed (pip install -r requirements-voice.txt)" },
  { name: "MCP servers", ok: true, detail: "1 connected, 16 tools" },
];
