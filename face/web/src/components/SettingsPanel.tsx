import { useEffect, useMemo, useState } from "react";
import {
  ArrowDown,
  ArrowSquareOut,
  ArrowUp,
  ChatsCircle,
  CheckCircle,
  Cpu,
  FolderOpen,
  HandPalm,
  Key,
  Monitor,
  BookOpenText,
  ShieldCheck,
  Star,
  Stethoscope,
  Trash,
  Waveform,
  WarningCircle,
  X,
} from "@phosphor-icons/react";
import { Button } from "@/components/ui/action-button";
import { Checkbox, Radio, RadioGroup, Switch } from "@/components/ui/choice-controls";
import { Segmented } from "@/components/ui/segmented-control";
import { StatusPill } from "@/components/ui/status-pill";
import { Inset, Panel, Shell, ShellHeader } from "@/components/ui/surface";
import { TextField } from "@/components/ui/text-field";
import { cn } from "@/lib/utils";
import type { AgentMode } from "../theme";

/* ───────────────────────── types shared with App ───────────────────────── */

export type Settings = Record<string, any>;

export interface KeyEntry {
  id: string;
  masked: string;
  status: string;
  preferred?: boolean;
  last_used?: boolean;
  cooldown_seconds?: number;
}

export interface ProviderKeys {
  provider: string;
  active?: boolean;
  model?: string | null;
  health?: Record<string, unknown>;
  keys: KeyEntry[];
}

export interface ProviderInfo {
  name: string;
  label: string;
  key_url: string;
  base_url: string;
  models: string[];
  enabled: boolean;
  builtin: boolean;
  preset: boolean;
  custom: boolean;
  keyless: boolean;
}

export interface KeyLogItem { t: number; level: string; text: string }
export interface DoctorCheck { name: string; ok: boolean; detail: string }

export interface DisplayPrefs {
  showProvider: boolean;
  popups: boolean;
  size: "0.85" | "1" | "1.15" | "1.3";
}

export const DEFAULT_DISPLAY: DisplayPrefs = { showProvider: true, popups: true, size: "1" };

export type SettingsSection =
  | "voice" | "display" | "workspace" | "chats" | "asking" | "engine" | "skills" | "keys" | "permissions" | "status";

const SECTIONS: { id: SettingsSection; label: string; icon: typeof Waveform }[] = [
  { id: "voice", label: "Voice", icon: Waveform },
  { id: "display", label: "Display", icon: Monitor },
  { id: "workspace", label: "Workspace", icon: FolderOpen },
  { id: "chats", label: "Chats", icon: ChatsCircle },
  { id: "asking", label: "Asking before acting", icon: HandPalm },
  { id: "engine", label: "AI engine", icon: Cpu },
  { id: "skills", label: "Skills", icon: BookOpenText },
  { id: "keys", label: "API keys", icon: Key },
  { id: "permissions", label: "Permissions & privacy", icon: ShieldCheck },
  { id: "status", label: "Status & setup", icon: Stethoscope },
];

const VOICE_HINTS: Record<string, string> = {
  Aoede: "breezy", Puck: "upbeat", Charon: "informative", Kore: "firm",
  Fenrir: "excitable", Leda: "youthful", Orus: "firm, low", Zephyr: "bright",
};

const MODES: { value: AgentMode; label: string; help: string }[] = [
  { value: "ask", label: "Ask", help: "Checks with you before every change or command." },
  { value: "smart", label: "Smart", help: "Reads and safe commands run freely; risky ones ask first." },
  { value: "auto", label: "Auto", help: "Acts without asking (dangerous commands still ask)." },
  { value: "plan", label: "Plan", help: "Investigates and proposes a plan; nothing changes until you approve." },
];

const PERMISSIONS: { target: string; label: string }[] = [
  { target: "powershell", label: "Run commands (PowerShell / shell)" },
  { target: "delete_file", label: "Delete files" },
  { target: "move_file", label: "Move / rename files" },
  { target: "screen", label: "Look at my screen" },
  { target: "camera", label: "Use the camera" },
];

const PRIVACY: { key: string; label: string; description: string }[] = [
  { key: "cloud.share_private_content", label: "Share private content with the online brain", description: "Files, screen text and clipboard can be sent to the AI engine." },
  { key: "cloud.share_memories", label: "Share memories with the online brain", description: "What Nova remembers about you is included in requests." },
  { key: "memory.auto_extract", label: "Learn from conversations", description: "Save useful facts about you automatically." },
  { key: "memory.remember_conversation", label: "Remember the conversation between restarts", description: "" },
];

const PROVIDER_LABEL: Record<string, string> = {
  deepseek: "DeepSeek", openrouter: "OpenRouter", abliteration: "Abliteration", pollinations: "Pollinations",
  groq: "Groq", cerebras: "Cerebras", nvidia: "NVIDIA", mistral: "Mistral", github: "GitHub Models",
  gemini: "Gemini", openai: "OpenAI", "gemini-voice": "Gemini (voice)",
};
const pname = (p: string) => PROVIDER_LABEL[p] ?? p;

/* ───────────────────────── component ───────────────────────── */

interface Props {
  open: boolean;
  onClose: () => void;
  section: SettingsSection;
  onSection: (s: SettingsSection) => void;
  agentName: string;
  settings: Settings;
  keys: ProviderKeys[];
  catalog: ProviderInfo[];
  modelStats?: ModelStatsData | null;
  skills?: SkillsData | null;
  lessons?: LessonItem[];
  keyNotice: { text: string; error: boolean } | null;
  keylog: KeyLogItem[];
  doctor: DoctorCheck[] | null;
  workspace: string;
  recentFolders: string[];
  mode: AgentMode;
  liveAvailable: boolean;
  liveOn: boolean;
  display: DisplayPrefs;
  onDisplay: (d: DisplayPrefs) => void;
  send: (msg: Record<string, unknown>) => void;
  onCommand: (text: string) => void;
  onModeChange: (m: AgentMode) => void;
  onToggleLive: () => void;
  onNewChat: () => void;
  onExportChat: () => void;
  onDeleteChat: () => void;
  onClearChats: () => void;
  onStop: () => void;
}

export function SettingsPanel(props: Props) {
  const { open, onClose, section, onSection } = props;

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;
  const current = SECTIONS.find((s) => s.id === section) ?? SECTIONS[0];

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4"
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <Shell className="flex h-[min(720px,92vh)] w-full max-w-4xl flex-col overflow-hidden">
        <ShellHeader
          title="Settings"
          subtitle={`${props.agentName} · everything from the right-click menu`}
          aside={
            <button className="tuff-btn-ghost rounded-md p-1.5" onClick={onClose} aria-label="Close settings">
              <X size={16} weight="bold" />
            </button>
          }
        />
        <div className="flex min-h-0 flex-1 gap-2 p-2 pt-0 max-sm:flex-col">
          <nav className="flex shrink-0 flex-col gap-0.5 overflow-y-auto sm:w-52 max-sm:flex-row max-sm:overflow-x-auto">
            {SECTIONS.map((s) => (
              <button
                key={s.id}
                onClick={() => onSection(s.id)}
                className={cn(
                  "flex items-center gap-2.5 whitespace-nowrap rounded-lg px-3 py-2 text-left text-sm transition-colors",
                  s.id === current.id
                    ? "bg-surface-raised text-foreground"
                    : "text-muted-foreground hover:bg-surface-raised/60 hover:text-foreground",
                )}
              >
                <s.icon size={16} weight={s.id === current.id ? "fill" : "regular"} />
                {s.label}
              </button>
            ))}
          </nav>
          <Panel className="min-h-0 flex-1 overflow-y-auto p-5">
            <h2 className="mb-4 text-base font-medium">{current.label}</h2>
            {current.id === "voice" && <VoiceSection {...props} />}
            {current.id === "display" && <DisplaySection {...props} />}
            {current.id === "workspace" && <WorkspaceSection {...props} />}
            {current.id === "chats" && <ChatsSection {...props} />}
            {current.id === "asking" && <AskingSection {...props} />}
            {current.id === "engine" && <EngineSection {...props} />}
            {current.id === "skills" && <SkillsSection {...props} />}
            {current.id === "keys" && <KeysSection {...props} />}
            {current.id === "permissions" && <PermissionsSection {...props} />}
            {current.id === "status" && <StatusSection {...props} />}
          </Panel>
        </div>
      </Shell>
    </div>
  );
}

/* ───────────────────────── helpers ───────────────────────── */

function Group({ title, children, className }: { title?: string; children: React.ReactNode; className?: string }) {
  return (
    <section className={cn("mb-6 last:mb-0", className)}>
      {title && <h3 className="mb-2 text-xs font-medium uppercase tracking-wide text-muted-foreground">{title}</h3>}
      <Inset className="flex flex-col gap-4 p-4">{children}</Inset>
    </section>
  );
}

function setting(send: Props["send"], key: string, value: unknown) {
  send({ type: "setting", key, value });
}

function Toggle({ k, label, description, ...p }: Props & { k: string; label: string; description?: string }) {
  return (
    <Switch
      label={label}
      description={description}
      checked={!!p.settings[k]}
      onCheckedChange={(v) => setting(p.send, k, v)}
    />
  );
}

/* ───────────────────────── sections ───────────────────────── */

function VoiceSection(p: Props) {
  const voices: string[] = p.settings["live.voices"] ?? Object.keys(VOICE_HINTS);
  const voice: string = p.settings["live.voice"] ?? "Aoede";
  return (
    <>
      <Group>
        <div className="flex items-center justify-between gap-4">
          <div>
            <div className="text-sm">Talk to {p.agentName}</div>
            <div className="text-[0.8125rem] text-muted-foreground">
              {p.liveAvailable ? "Live, back-and-forth voice through Gemini Live." : "Add a Gemini key under API keys to talk by voice."}
            </div>
          </div>
          <Button
            variant={p.liveOn ? "danger" : "primary"}
            icon={Waveform}
            disabled={!p.liveAvailable && !p.liveOn}
            onClick={p.onToggleLive}
          >
            {p.liveOn ? "End call" : "Start talking"}
          </Button>
        </div>
      </Group>
      <Group title="Behaviour">
        <Toggle {...p} k="live.enabled" label="Live voice replies" description="Talk back-and-forth instead of reading a summary." />
        <Toggle {...p} k="live.start_on_launch" label="Connect live voice on start-up" />
        <Toggle {...p} k="voice.speak" label="Read its steps aloud as it works" description="Spoken updates from the desktop face." />
        <Toggle {...p} k="live.barge_in" label={`Let me talk over ${p.agentName}`} description="Headphones only, or it hears itself." />
      </Group>
      <Group title="Voice">
        <RadioGroup label="Voice" value={voice} onValueChange={(v) => setting(p.send, "live.voice", v)} className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {voices.map((v) => (
            <Radio key={v} value={v} label={v} description={VOICE_HINTS[v]} />
          ))}
        </RadioGroup>
      </Group>
    </>
  );
}

function DisplaySection(p: Props) {
  const d = p.display;
  return (
    <>
      <Group>
        <Switch label="Show which AI replied" description="A note after each answer naming the engine that wrote it." checked={d.showProvider} onCheckedChange={(v) => p.onDisplay({ ...d, showProvider: v })} />
        <Switch label="Show popup bubbles" description="Toasts for finished tasks and notices (errors always show)." checked={d.popups} onCheckedChange={(v) => p.onDisplay({ ...d, popups: v })} />
      </Group>
      <Group title="Size">
        <Segmented
          label="Size"
          value={d.size}
          onValueChange={(v) => p.onDisplay({ ...d, size: v })}
          options={[
            { value: "0.85", label: "Small" },
            { value: "1", label: "Normal" },
            { value: "1.15", label: "Large" },
            { value: "1.3", label: "Huge" },
          ]}
        />
      </Group>
    </>
  );
}

function WorkspaceSection(p: Props) {
  const [path, setPath] = useState(p.workspace);
  useEffect(() => setPath(p.workspace), [p.workspace]);
  return (
    <>
      <Group>
        <div className="font-mono text-[0.8125rem] break-all">{p.workspace || "—"}</div>
        <div className="flex flex-wrap gap-2">
          <Button variant="primary" icon={FolderOpen} onClick={() => p.send({ type: "pick_folder" })}>Choose a folder…</Button>
          <Button onClick={() => p.send({ type: "open_folder" })}>Open the workspace folder</Button>
          <Button variant="quiet" onClick={() => p.onCommand("/init")}>Write NOVA.md for this project</Button>
        </div>
        <form
          className="flex items-end gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (path.trim()) p.send({ type: "set_workspace", path: path.trim() });
          }}
        >
          <TextField label="Or type a path" value={path} onChange={(e) => setPath(e.target.value)} className="flex-1" spellCheck={false} />
          <Button type="submit">Use it</Button>
        </form>
      </Group>
      {p.recentFolders.length > 0 && (
        <Group title="Recent">
          <div className="-my-1 flex flex-col">
            {p.recentFolders.map((f) => (
              <button
                key={f}
                onClick={() => p.send({ type: "set_workspace", path: f })}
                className="flex items-center gap-2 rounded-md px-2 py-1.5 text-left font-mono text-[0.8125rem] hover:bg-surface-raised"
              >
                {f === p.workspace ? <CheckCircle size={14} weight="fill" className="text-positive" /> : <span className="w-3.5" />}
                <span className="truncate">{f}</span>
              </button>
            ))}
          </div>
        </Group>
      )}
    </>
  );
}

function ChatsSection(p: Props) {
  const [confirm, setConfirm] = useState(false);
  return (
    <>
      <Group>
        <div className="flex flex-wrap gap-2">
          <Button variant="primary" onClick={p.onNewChat}>New chat</Button>
          <Button onClick={p.onExportChat}>Save this chat as Markdown</Button>
          <Button onClick={() => p.onCommand("/compact")}>Shrink the conversation (compact)</Button>
        </div>
      </Group>
      <Group title="Clean up">
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" onClick={() => p.send({ type: "reset" })}>Reset {p.agentName}'s memory of this chat</Button>
          <Button variant="danger" icon={Trash} onClick={p.onDeleteChat}>Delete this chat</Button>
          {confirm ? (
            <Button variant="danger" onClick={() => { p.onClearChats(); setConfirm(false); }}>Really delete every chat</Button>
          ) : (
            <Button variant="quiet" onClick={() => setConfirm(true)}>Delete all chats…</Button>
          )}
        </div>
      </Group>
    </>
  );
}

function AskingSection(p: Props) {
  return (
    <Group>
      <RadioGroup label="Asking before acting" value={p.mode} onValueChange={(v) => p.onModeChange(v as AgentMode)} className="flex flex-col gap-4">
        {MODES.map((m) => (
          <Radio key={m.value} value={m.value} label={m.label} description={m.help} />
        ))}
      </RadioGroup>
      <p className="text-[0.8125rem] text-muted-foreground">Shift+Tab in the message box cycles these too.</p>
    </Group>
  );
}

export type ModelStatsRow = {
  provider: string; model: string; role: string; tier: string; steps: number;
  checks_ok: number; checks_failed: number; pass_rate: number | null;
};
export type ModelStatsData = {
  rows: ModelStatsRow[]; turns: number; rescued: number; learned_frontier_roles: string[];
  frontier_ready: boolean; free_ready: boolean;
};

const DIAL_HINT: Record<string, string> = {
  max: "Frontier models do every job. Best quality, uses paid credit.",
  balanced: "Frontier models plan and judge; free models research and build. A step that fails its checks twice moves up.",
  free: "Only free models, never paid ones. Nothing moves up.",
};
const ROLE_NAME: Record<string, string> = { plan: "Planner", research: "Researcher", build: "Builder", operate: "Operator", judge: "Critic", chat: "Chat" };

function DialGroup(p: Props) {
  const dial: string = p.settings["cloud.dial"] ?? "balanced";
  const tierOf: Record<string, string> = p.settings["cloud.tier_of"] ?? {};
  const overrides: Record<string, string> = p.settings["cloud.tiers"] ?? {};
  const st = p.modelStats;
  const send = p.send;
  useEffect(() => { send({ type: "model_stats" }); }, [send, dial]);
  return (
    <>
      <Group title="Model dial">
        <Segmented
          label="Model dial"
          value={dial}
          onValueChange={(v) => setting(p.send, "cloud.dial", v)}
          options={[
            { value: "max", label: "Max" },
            { value: "balanced", label: "Balanced" },
            { value: "free", label: "Free" },
          ]}
        />
        <p className="text-xs text-muted-foreground">{DIAL_HINT[dial]}</p>
        {st && !st.frontier_ready && dial !== "free" && (
          <p className="text-xs text-amber-300">No frontier model is ready, so free models do every job. Add a key for a frontier provider, or mark a model as frontier below.</p>
        )}
        {st && !st.free_ready && dial === "free" && (
          <p className="text-xs text-amber-300">No free model is ready. Add a free provider (Gemini, Groq, OpenRouter ":free" models) or turn the dial up.</p>
        )}
      </Group>
      <Group title="Model tiers">
        <p className="text-xs text-muted-foreground">Nova guesses which models are free. Correct it here if a guess is wrong.</p>
        <div className="-my-1 flex flex-col">
          {Object.entries(tierOf).map(([name, tier]) => (
            <div key={name} className="flex items-center gap-2 py-1 text-sm">
              <span className="min-w-0 flex-1 truncate font-mono text-[0.8125rem]" title={name}>{name}</span>
              <select
                className="h-7 rounded-md border border-border bg-surface px-1.5 text-xs outline-none focus:ring-2 focus:ring-ring"
                value={overrides[name] ?? "auto"}
                onChange={(e) => setting(p.send, `cloud.tiers.${name}`, e.target.value)}
                aria-label={`Tier for ${name}`}
              >
                <option value="auto">auto ({tier})</option>
                <option value="frontier">frontier</option>
                <option value="free">free</option>
              </select>
            </div>
          ))}
        </div>
      </Group>
      <Group title="What Nova has learned">
        {!st || st.rows.length === 0 ? (
          <p className="text-xs text-muted-foreground">No data yet. After a few tasks this shows how often each model passes its checks in each role.</p>
        ) : (
          <>
            <p className="text-xs text-muted-foreground">
              {st.turns} turns recorded; {st.rescued} needed a stronger model.
              {st.learned_frontier_roles.length > 0 && ` Balanced now starts ${st.learned_frontier_roles.map((r) => ROLE_NAME[r] ?? r).join(", ")} on a frontier model, because free models often needed help there.`}
            </p>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead className="text-muted-foreground">
                  <tr><th className="py-1 text-left font-normal">Model</th><th className="text-left font-normal">Role</th><th className="text-right font-normal">Steps</th><th className="text-right font-normal">Checks passed</th></tr>
                </thead>
                <tbody>
                  {st.rows.slice(0, 30).map((r) => (
                    <tr key={`${r.provider}/${r.model}|${r.role}`} className="border-t border-border">
                      <td className="max-w-[14rem] truncate py-1 font-mono" title={`${r.provider}/${r.model}`}>{r.provider}/{r.model}</td>
                      <td>{ROLE_NAME[r.role] ?? r.role}</td>
                      <td className="text-right tabular-nums">{r.steps}</td>
                      <td className="text-right tabular-nums">{r.pass_rate == null ? "—" : `${Math.round(r.pass_rate * 100)}% of ${r.checks_ok + r.checks_failed}`}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </Group>
    </>
  );
}

function EngineSection(p: Props) {
  const order: string[] = p.settings["cloud.order"] ?? [];
  const only: string = p.settings["cloud.only"] ?? "";
  const models: Record<string, string[]> = p.settings["cloud.models"] ?? {};
  const status = useMemo(() => Object.fromEntries(p.keys.map((k) => [k.provider, k])), [p.keys]);
  const move = (i: number, d: number) => {
    const next = [...order];
    const [x] = next.splice(i, 1);
    next.splice(i + d, 0, x);
    setting(p.send, "cloud.order", next);
  };
  return (
    <>
      <Group>
        <Toggle {...p} k="cloud.enabled" label="Online brain" description="Off = no AI engine at all (restart to apply)." />
      </Group>
      <DialGroup {...p} />
      <Group title="Which engine answers">
        <RadioGroup label="Engine" value={only || "auto"} onValueChange={(v) => setting(p.send, "cloud.only", v === "auto" ? "" : v)} className="flex flex-col gap-3">
          <Radio value="auto" label="Automatic failover" description="Try them in order; if one fails, is slow or out of credit, the next takes over." />
          {order.map((name) => {
            const s = status[name];
            const why = !s?.keys?.length && name !== "pollinations" ? "no key" : "";
            return <Radio key={name} value={name} label={`Use only ${pname(name)}`} description={why ? `Unused: ${why}` : "Falls back to the others only if it is down."} />;
          })}
        </RadioGroup>
      </Group>
      <Group title="Failover order">
        <div className="-my-1 flex flex-col">
          {order.map((name, i) => {
            const s = status[name];
            return (
              <div key={name} className="flex items-center gap-3 py-1.5">
                <span className="w-5 text-right text-xs tabular-nums text-muted-foreground">{i + 1}</span>
                <span className="flex-1 text-sm">{pname(name)}</span>
                {s?.active && <StatusPill tone="brand" size="sm">answering</StatusPill>}
                <StatusPill tone={s?.keys?.length || name === "pollinations" ? "positive" : "warning"} size="sm">
                  {name === "pollinations" ? "keyless" : `${s?.keys?.length ?? 0} key${s?.keys?.length === 1 ? "" : "s"}`}
                </StatusPill>
                <button className="tuff-btn-ghost rounded p-1 disabled:opacity-30" disabled={i === 0} onClick={() => move(i, -1)} aria-label={`Move ${name} up`}><ArrowUp size={14} /></button>
                <button className="tuff-btn-ghost rounded p-1 disabled:opacity-30" disabled={i === order.length - 1} onClick={() => move(i, 1)} aria-label={`Move ${name} down`}><ArrowDown size={14} /></button>
              </div>
            );
          })}
        </div>
      </Group>
      <Group title="Model">
        {order.map((name) => <ModelRow key={name} name={name} models={models[name] ?? []} send={p.send} />)}
      </Group>
    </>
  );
}

function ModelRow({ name, models, send }: { name: string; models: string[]; send: Props["send"] }) {
  const [custom, setCustom] = useState("");
  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-center gap-2 text-sm">
        <span className="w-28 shrink-0">{pname(name)}</span>
        <select
          className="h-8 min-w-0 flex-1 rounded-md border border-border bg-surface px-2 font-mono text-[0.8125rem] outline-none focus:ring-2 focus:ring-ring"
          value={models[0] ?? "auto"}
          onChange={(e) => setting(send, `cloud.models.${name}`, e.target.value)}
        >
          {models.length === 0 && <option value="auto">automatic</option>}
          {models.map((m) => <option key={m} value={m}>{m}</option>)}
          {models.length > 0 && <option value="auto">reset to default</option>}
        </select>
        <form
          className="flex gap-1"
          onSubmit={(e) => {
            e.preventDefault();
            if (custom.trim()) { setting(send, `cloud.models.${name}`, custom.trim()); setCustom(""); }
          }}
        >
          <input
            value={custom}
            onChange={(e) => setCustom(e.target.value)}
            placeholder="other model id"
            spellCheck={false}
            className="h-8 w-40 rounded-md border border-border bg-surface px-2 font-mono text-[0.8125rem] outline-none focus:ring-2 focus:ring-ring max-sm:w-28"
          />
        </form>
      </div>
    </div>
  );
}

function KeyLink({ url, send, children }: { url: string; send: (m: Record<string, unknown>) => void; children: React.ReactNode }) {
  return (
    <a
      href={url}
      target="_blank"
      rel="noreferrer noopener"
      className="inline-flex items-center gap-1 text-xs text-brand underline-offset-2 hover:underline"
      onClick={(e) => { e.preventDefault(); send({ type: "open_link", url }); }}
    >
      {children}
      <ArrowSquareOut size={12} />
    </a>
  );
}

function AddProviderForm({ send }: { send: (m: Record<string, unknown>) => void }) {
  const [open, setOpen] = useState(false);
  const [f, setF] = useState({ provider: "", label: "", base_url: "", model: "", key: "", key_url: "" });
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value });
  const name = f.provider.trim().toLowerCase().replace(/[^a-z0-9_]+/g, "_").replace(/^_+|_+$/g, "");
  const ready = /^[a-z][a-z0-9_]{1,30}$/.test(name) && /^https?:\/\/\S+$/.test(f.base_url.trim()) && f.model.trim().length > 0;
  return (
    <Group title="Add a custom provider">
      {!open ? (
        <div className="flex flex-wrap items-center gap-2">
          <p className="flex-1 text-[0.8125rem] text-muted-foreground">Any OpenAI-compatible API works (Together, Fireworks, Cerebras, a local LM Studio or Ollama server, your own gateway...).</p>
          <Button size="sm" onClick={() => setOpen(true)}>Add provider</Button>
        </div>
      ) : (
        <form
          className="grid grid-cols-2 gap-2 max-sm:grid-cols-1"
          onSubmit={(e) => {
            e.preventDefault();
            if (!ready) return;
            send({ type: "key_manage", op: "add_provider", provider: name, label: f.label.trim() || f.provider.trim(),
                   base_url: f.base_url.trim(), model: f.model.trim(), key: f.key.trim(), key_url: f.key_url.trim(),
                   keyless: !f.key.trim() && /^http:\/\/(localhost|127\.0\.0\.1)/.test(f.base_url.trim()) });
            setF({ provider: "", label: "", base_url: "", model: "", key: "", key_url: "" });
            setOpen(false);
          }}
        >
          <TextField label="Name" value={f.provider} onChange={set("provider")} placeholder="together" spellCheck={false} />
          <TextField label="Display name (optional)" value={f.label} onChange={set("label")} placeholder="Together AI" />
          <TextField label="Base URL" value={f.base_url} onChange={set("base_url")} placeholder="https://api.together.xyz/v1" spellCheck={false} className="col-span-2 max-sm:col-span-1" />
          <TextField label="Model(s), comma separated" value={f.model} onChange={set("model")} placeholder="meta-llama/Llama-3.3-70B-Instruct-Turbo" spellCheck={false} className="col-span-2 max-sm:col-span-1" />
          <TextField label="API key (optional for local servers)" type="password" value={f.key} onChange={set("key")} autoComplete="off" spellCheck={false} />
          <TextField label="Key page link (optional)" value={f.key_url} onChange={set("key_url")} placeholder="https://.../keys" spellCheck={false} />
          <div className="col-span-2 flex gap-2 max-sm:col-span-1">
            <Button type="submit" variant="primary" disabled={!ready}>Save provider</Button>
            <Button type="button" onClick={() => setOpen(false)}>Cancel</Button>
          </div>
        </form>
      )}
    </Group>
  );
}

function KeysSection(p: Props) {
  const providers = useMemo(() => {
    const fromCatalog = p.catalog.filter((c) => !c.keyless).map((c) => c.name);
    const names = new Set<string>(fromCatalog.length ? fromCatalog : (p.settings["cloud.order"] ?? []));
    ["groq", "openrouter", "deepseek", "gemini"].forEach((n) => names.add(n));
    return [...names].filter((n) => n !== "pollinations");
  }, [p.catalog, p.settings]);
  const info = (name: string) => p.catalog.find((c) => c.name === (name === "gemini-voice" ? "gemini" : name));
  const label = (name: string) => info(name)?.label || pname(name);
  const [provider, setProvider] = useState(providers[0] ?? "deepseek");
  const [key, setKey] = useState("");
  const keyFor = (prov: string) => (prov === "gemini-voice" ? "gemini" : prov);
  const keyCount = (name: string) => p.keys.find((k) => k.provider === name)?.keys.length ?? 0;
  return (
    <>
      <Group title="Add an API key">
        <form
          className="flex flex-wrap items-end gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (!key.trim()) return;
            p.send({ type: "key_manage", op: "add", provider, key: key.trim() });
            setKey("");
          }}
        >
          <label className="flex flex-col gap-1.5 text-sm">
            Provider
            <select
              className="h-9 rounded-md border border-border bg-surface px-2 text-sm outline-none focus:ring-2 focus:ring-ring"
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
            >
              {providers.map((n) => <option key={n} value={n}>{n === "gemini" ? "Gemini (voice + chat)" : label(n)}</option>)}
            </select>
          </label>
          <TextField label="Key" type="password" value={key} onChange={(e) => setKey(e.target.value)} className="min-w-48 flex-1" autoComplete="off" spellCheck={false} />
          <Button type="submit" variant="primary" disabled={!key.trim()}>Add key</Button>
        </form>
        {info(provider)?.key_url && (
          <p className="text-[0.8125rem] text-muted-foreground">
            No key for {label(provider)} yet? <KeyLink url={info(provider)!.key_url} send={p.send}>Get one here</KeyLink>
          </p>
        )}
        {p.keyNotice?.text && (
          <p className={cn("text-[0.8125rem]", p.keyNotice.error ? "text-negative" : "text-positive")}>{p.keyNotice.text}</p>
        )}
        <p className="text-[0.8125rem] text-muted-foreground">Keys are saved to Nova's .env file on this PC and never shown in full again. Add as many keys per provider as you like; Nova rotates and fails over between them.</p>
      </Group>
      <Group title="Providers">
        <div className="-my-1 flex flex-col divide-y divide-border">
          {p.catalog.length === 0 && <span className="py-2 text-sm text-muted-foreground">Loading providers...</span>}
          {p.catalog.map((c) => (
            <div key={c.name} className="flex flex-wrap items-center gap-2 py-2 text-sm">
              <span className="font-medium">{c.label}</span>
              {c.custom && <StatusPill size="sm" tone="neutral">custom</StatusPill>}
              {c.enabled ? <StatusPill size="sm" tone="positive">on</StatusPill> : <StatusPill size="sm" tone="neutral">off</StatusPill>}
              <span className="text-xs text-muted-foreground">
                {c.keyless ? "no key needed" : `${keyCount(c.name)} key${keyCount(c.name) === 1 ? "" : "s"}`}
              </span>
              {c.models[0] && <span className="truncate font-mono text-xs text-muted-foreground max-sm:hidden">{c.models[0]}</span>}
              <span className="flex-1" />
              {c.key_url && <KeyLink url={c.key_url} send={p.send}>Get a key</KeyLink>}
              {!c.keyless && (
                <button
                  className="tuff-btn-ghost rounded px-2 py-1 text-xs"
                  onClick={() => { setProvider(c.name); window.scrollTo?.(0, 0); }}
                >
                  Add key
                </button>
              )}
              {c.enabled && c.name !== "gemini" && (
                <button
                  title="Stop using this provider (its keys stay in .env)"
                  className="tuff-btn-ghost rounded px-2 py-1 text-xs hover:text-negative"
                  onClick={() => window.confirm(`Switch off ${c.label}?`) && p.send({ type: "key_manage", op: "remove_provider", provider: c.name })}
                >
                  Switch off
                </button>
              )}
            </div>
          ))}
        </div>
      </Group>
      <AddProviderForm send={p.send} />
      <Group title="Your keys">
        <div className="-my-1 flex flex-col divide-y divide-border">
          {p.keys.length === 0 && <span className="py-2 text-sm text-muted-foreground">No keys yet.</span>}
          {p.keys.map((prov) => (
            <div key={prov.provider} className="py-2.5">
              <div className="mb-1.5 flex items-center gap-2 text-sm">
                <span className="font-medium">{label(prov.provider)}</span>
                {prov.active && <StatusPill tone="brand" size="sm">in use</StatusPill>}
                {prov.model && <span className="font-mono text-xs text-muted-foreground">{prov.model}</span>}
                {!prov.keys.length && <span className="text-xs text-muted-foreground">no key</span>}
              </div>
              {prov.keys.map((k) => (
                <div key={k.id} className="flex items-center gap-2 py-1 pl-2">
                  <span className="font-mono text-[0.8125rem]">{k.masked}</span>
                  <span className="truncate text-xs text-muted-foreground">{k.id}</span>
                  <span className="flex-1" />
                  <StatusPill size="sm" tone={k.status === "ready" ? "positive" : k.status === "resting" || k.status === "cooling" ? "warning" : k.status === "dead" || k.status === "rejected" ? "negative" : "neutral"}>
                    {k.status}{k.cooldown_seconds ? ` ${Math.ceil(k.cooldown_seconds)}s` : ""}
                  </StatusPill>
                  <button
                    title={k.preferred ? "Preferred key" : "Use this key first"}
                    className={cn("tuff-btn-ghost rounded p-1", k.preferred && "text-warning")}
                    onClick={() => p.send({ type: "key_manage", op: "prefer", provider: keyFor(prov.provider), key_id: k.id })}
                  >
                    <Star size={14} weight={k.preferred ? "fill" : "regular"} />
                  </button>
                  <button
                    title="Remove this key"
                    className="tuff-btn-ghost rounded p-1 hover:text-negative"
                    onClick={() => window.confirm(`Remove ${k.masked} from .env?`) && p.send({ type: "key_manage", op: "remove", provider: keyFor(prov.provider), key_id: k.id })}
                  >
                    <Trash size={14} />
                  </button>
                </div>
              ))}
            </div>
          ))}
        </div>
        <div className="flex gap-2">
          <Button size="sm" onClick={() => p.send({ type: "key_status" })}>Refresh status</Button>
        </div>
      </Group>
      <Group title={`API key log${p.keylog.length ? ` (${p.keylog.length})` : ""}`}>
        <div className="max-h-56 overflow-y-auto font-mono text-xs leading-relaxed">
          {p.keylog.length === 0 && <span className="text-muted-foreground">Nothing yet: rejected keys, credit and rate limits, and failovers show up here.</span>}
          {[...p.keylog].reverse().map((e, i) => (
            <div key={i} className="flex gap-2">
              <span className="shrink-0 text-muted-foreground">{new Date(e.t * 1000).toLocaleTimeString()}</span>
              <span className={e.level === "warning" || e.level === "error" ? "text-warning" : ""}>{e.text}</span>
            </div>
          ))}
        </div>
        <div className="flex gap-2">
          <Button size="sm" onClick={() => p.send({ type: "keylog" })}>Refresh</Button>
          <Button size="sm" variant="quiet" onClick={() => p.send({ type: "keylog", clear: true })}>Clear the key log</Button>
        </div>
      </Group>
    </>
  );
}


/* ───────────────────────── skills ───────────────────────── */

export interface SkillItem {
  name: string; title: string; description: string; source: string; enabled: boolean;
  format?: string; files: number; origin: string;
}
export interface SkillsData { items: SkillItem[]; note?: string; ok?: boolean; busy?: boolean; op?: string }

const SOURCE_LABEL: Record<string, string> = { installed: "Installed", learned: "Learned", "built-in": "Built in" };

function SkillsSection(p: Props) {
  const [source, setSource] = useState("");
  const [query, setQuery] = useState("");
  const data = p.skills;
  useEffect(() => { p.send({ type: "skills_list" }); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const items = (data?.items ?? []).filter((s) =>
    !query.trim() || (s.name + " " + s.description).toLowerCase().includes(query.trim().toLowerCase()));
  const install = () => {
    const src = source.trim();
    if (!src) return;
    p.send({ type: "skill_install", source: src });
  };
  return (
    <>
      <Group title="Install a skill">
        <p className="text-xs text-muted-foreground">
          Skills are playbooks in the Claude <span className="font-mono">SKILL.md</span> format: steps, scripts and checks Nova
          follows when a task fits. Paste a GitHub link, a folder path or a .zip. Nothing in a skill runs while it installs.
        </p>
        <div className="flex gap-2 max-sm:flex-col">
          <TextField
            label="GitHub link, folder or .zip"
            placeholder="https://github.com/owner/repo  or  C:\path\to\skill"
            value={source}
            onChange={(e) => setSource(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter") install(); }}
            className="flex-1"
          />
          <Button onClick={install} disabled={!source.trim() || !!data?.busy} className="self-end">
            {data?.busy ? "Installing…" : "Install"}
          </Button>
        </div>
        {data?.note && (
          <p className={cn("text-xs", data.ok === false ? "text-negative" : "text-positive")}>{data.note}</p>
        )}
      </Group>
      <Group title={`Your skills (${data?.items.length ?? 0})`}>
        <TextField label="Filter" placeholder="Filter skills" value={query} onChange={(e) => setQuery(e.target.value)} />
        {!data && <p className="text-xs text-muted-foreground">Loading…</p>}
        <div className="flex flex-col gap-2">
          {items.map((s) => (
            <Inset key={s.name} className="flex items-start justify-between gap-3 p-3">
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-sm">{s.name}</span>
                  <StatusPill tone={s.source === "installed" ? "brand" : s.source === "learned" ? "positive" : "neutral"}>
                    {SOURCE_LABEL[s.source] ?? s.source}
                  </StatusPill>
                  {s.files > 0 && <span className="text-[11px] text-muted-foreground">{s.files} files</span>}
                </div>
                <p className="mt-1 line-clamp-2 text-xs text-muted-foreground" title={s.description}>{s.description}</p>
                {s.origin && <p className="mt-1 truncate font-mono text-[11px] text-muted-foreground" title={s.origin}>{s.origin}</p>}
              </div>
              <div className="flex shrink-0 items-center gap-2">
                <Switch
                  label={`Use ${s.name}`}
                  checked={s.enabled}
                  onCheckedChange={(v) => p.send({ type: "skill_toggle", name: s.name, on: v })}
                />
                {s.source === "installed" && (
                  <Button variant="quiet" size="sm" aria-label={`Remove ${s.name}`}
                          onClick={() => p.send({ type: "skill_remove", name: s.name })}>
                    <Trash size={14} />
                  </Button>
                )}
              </div>
            </Inset>
          ))}
        </div>
      </Group>
      <LessonsGroup {...p} />
    </>
  );
}

export interface LessonItem { id: string; text: string; source: string; hits: number; used: number; updated: number }

function LessonsGroup(p: Props) {
  const [draft, setDraft] = useState("");
  useEffect(() => { p.send({ type: "lessons_list" }); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const items = p.lessons ?? [];
  const add = () => {
    if (!draft.trim()) return;
    p.send({ type: "lesson_add", text: draft.trim() });
    setDraft("");
  };
  return (
    <Group title={`Lessons learned (${items.length})`}>
      <p className="text-xs text-muted-foreground">
        When a job goes wrong (failed checks, the critic rejects it, or it needs a stronger model), Nova writes a short
        "When X, do Y" rule and follows it on similar jobs. You can add your own or delete ones that are wrong.
      </p>
      <div className="flex gap-2 max-sm:flex-col">
        <TextField label="Add a lesson" placeholder="When …, do …" value={draft}
                   onChange={(e) => setDraft(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") add(); }}
                   className="flex-1" />
        <Button onClick={add} disabled={draft.trim().length < 15} className="self-end">Add</Button>
      </div>
      {items.length === 0 && <p className="text-xs text-muted-foreground">No lessons yet.</p>}
      <div className="flex flex-col gap-2">
        {items.map((l) => (
          <Inset key={l.id} className="flex items-start justify-between gap-3 p-3">
            <div className="min-w-0 flex-1">
              <p className="text-sm">{l.text}</p>
              <p className="mt-1 text-[11px] text-muted-foreground">
                {l.source === "you" ? "Added by you" : "Learned"} · seen {l.hits}× · used {l.used}×
              </p>
            </div>
            <Button variant="quiet" size="sm" aria-label="Delete lesson"
                    onClick={() => p.send({ type: "lesson_delete", id: l.id })}>
              <Trash size={14} />
            </Button>
          </Inset>
        ))}
      </div>
    </Group>
  );
}

function PermissionsSection(p: Props) {
  return (
    <>
      <Group title="Tools">
        {PERMISSIONS.map(({ target, label }) => (
          <div key={target} className="flex items-center justify-between gap-4 max-sm:flex-col max-sm:items-start">
            <span className="text-sm">{label}</span>
            <Segmented
              label={label}
              size="sm"
              value={String(p.settings[target] ?? "confirm")}
              onValueChange={(level) => p.send({ type: "permission", target, level })}
              options={[
                { value: "deny", label: "Never" },
                { value: "confirm", label: "Ask me" },
                { value: "allow", label: "Allow" },
              ]}
            />
          </div>
        ))}
      </Group>
      <Group title="Privacy">
        {PRIVACY.map((x) => (
          <Checkbox
            key={x.key}
            label={x.label}
            description={x.description || undefined}
            checked={!!p.settings[x.key]}
            onCheckedChange={(v) => setting(p.send, x.key, v)}
          />
        ))}
      </Group>
    </>
  );
}

function StatusSection(p: Props) {
  useEffect(() => {
    if (!p.doctor) p.send({ type: "doctor" });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  const bad = p.doctor?.filter((c) => !c.ok).length ?? 0;
  return (
    <>
      <Group title="Check setup (doctor)">
        {!p.doctor && <span className="text-sm text-muted-foreground">Checking…</span>}
        {p.doctor && (
          <div className="-my-1 flex flex-col">
            {p.doctor.map((c) => (
              <div key={c.name} className="flex items-start gap-2.5 py-1.5 text-sm">
                {c.ok
                  ? <CheckCircle size={16} weight="fill" className="mt-0.5 shrink-0 text-positive" />
                  : <WarningCircle size={16} weight="fill" className="mt-0.5 shrink-0 text-warning" />}
                <span className="w-40 shrink-0">{c.name}</span>
                <span className="min-w-0 break-all text-[0.8125rem] text-muted-foreground">{c.detail}</span>
              </div>
            ))}
          </div>
        )}
        <div className="flex items-center gap-2">
          <Button size="sm" onClick={() => p.send({ type: "doctor" })}>Run again</Button>
          {p.doctor && <StatusPill tone={bad ? "warning" : "positive"} size="sm">{bad ? `${bad} to fix` : "all good"}</StatusPill>}
        </div>
      </Group>
      <Group title="Actions">
        <div className="flex flex-wrap gap-2">
          <Button onClick={p.onStop}>Stop what {p.agentName} is doing</Button>
          <Button onClick={() => p.onCommand("/undo")}>Undo the last task's file changes</Button>
          <Button onClick={() => p.onCommand("/checkpoints")}>Show checkpoints</Button>
          <Button onClick={() => p.onCommand("/tools")}>What can you use?</Button>
          <Button onClick={() => p.onCommand("/mcp")}>MCP servers</Button>
          <Button onClick={() => p.onCommand("Show my running jobs, reminders and timers.")}>Show running jobs & reminders</Button>
        </div>
      </Group>
    </>
  );
}
