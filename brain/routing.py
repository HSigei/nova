"""Which kind of model does which job: the model dial, roles, escalation and performance stats.

The dial (cloud.dial):
  max       frontier models for every role
  balanced  frontier models plan and judge; free models research, build, operate and chat
  free      free models only (frontier models are never used, even as a fallback)

A step that keeps failing its checks moves up to a frontier model for the rest of the turn (unless the dial is
"free"). Every step is recorded per model and role in data/model_stats.json, and in "balanced" Nova starts a role
on a frontier model when the free models have needed rescuing too often for that role recently.

Tiers: each provider/model is "frontier" or "free". cloud.tiers can set either per model ("openrouter/x/y") or per
provider ("gemini"); otherwise free tiers are guessed (":free" models, providers with free plans).
"""
from __future__ import annotations

import json
import logging
import re
import threading
import time
from pathlib import Path

log = logging.getLogger("nova.routing")

DIALS = ("max", "balanced", "free")
ROLES = ("plan", "research", "build", "operate", "judge", "chat")
ROLE_LABELS = {"plan": "Planner", "research": "Researcher", "build": "Builder", "operate": "Operator",
               "judge": "Critic", "chat": "Chat"}
FRONTIER, FREE = "frontier", "free"

# providers whose usual plan costs nothing (a model listed in cloud.tiers overrides this)
FREE_PROVIDERS = {"pollinations", "abliteration", "gemini", "groq", "cerebras", "nvidia", "github", "mistral",
                  "sambanova", "ovh", "kilo", "llm7", "modelscope", "requesty", "huggingface", "siliconflow", "aion",
                  "vercel", "cohere", "ollama"}

ESCALATE_AFTER = 2          # failed checks in a row before moving up a tier
LEARN_WINDOW = 10           # recent turns per role considered by "balanced"
LEARN_RESCUE_RATE = 0.5     # rescued this often -> start that role on a frontier model


def tier_of(provider: str, model: str | None, cloud_cfg: dict) -> str:
    tiers = cloud_cfg.get("tiers") or {}
    if model and f"{provider}/{model}" in tiers:
        return tiers[f"{provider}/{model}"]
    if provider in tiers:
        return tiers[provider]
    if model and (model.endswith((":free", "/free", "-free"))):
        return FREE
    return FREE if provider in FREE_PROVIDERS else FRONTIER


def wanted_tier(dial: str, role: str) -> str:
    if dial == "max":
        return FRONTIER
    if dial == "free":
        return FREE
    return FRONTIER if role in ("plan", "judge") else FREE


class Route:
    """The tier one model call asks for. strict = never use the other tier (the "free" dial)."""

    def __init__(self, role: str, tier: str, strict: bool, why: str = ""):
        self.role, self.tier, self.strict, self.why = role, tier, strict, why

    def as_dict(self) -> dict:
        return {"role": self.role, "label": ROLE_LABELS.get(self.role, self.role), "tier": self.tier,
                "strict": self.strict, "why": self.why}


class TurnRouter:
    """One turn's routing: picks the tier for each step and escalates after repeated failed checks."""

    def __init__(self, dial: str, stats: "ModelStats | None" = None):
        self.dial = dial if dial in DIALS else "balanced"
        self.stats = stats
        self.fails_in_row = 0
        self.escalated = False
        self.escalated_at_step: int | None = None
        self.roles_used: set[str] = set()
        self.big_build = False      # a large build (whole site/app): free models do it badly, so start higher

    def route(self, role: str, step: int = 0) -> Route:
        self.roles_used.add(role)
        if self.dial == "free":
            return Route(role, FREE, True, "dial: free")
        tier = wanted_tier(self.dial, role)
        why = f"dial: {self.dial}"
        if tier == FREE and self.big_build and role in ("build", "plan", "judge"):
            tier, why = FRONTIER, "big build, so the stronger model does it"
        elif tier == FREE and self.escalated:
            tier, why = FRONTIER, f"moved up after {ESCALATE_AFTER} failed checks"
        elif tier == FREE and self.stats is not None and self.stats.needs_rescue(role):
            tier, why = FRONTIER, "free models often needed help with this recently"
        return Route(role, tier, False, why)

    def note_check(self, ok: bool, step: int) -> bool:
        """Record a tool/check outcome. Returns True exactly when this failure triggers an escalation."""
        if ok:
            self.fails_in_row = 0
            return False
        self.fails_in_row += 1
        if (self.fails_in_row >= ESCALATE_AFTER and not self.escalated and self.dial != "free"
                and self.dial != "max"):
            self.escalated = True
            self.escalated_at_step = step
            return True
        return False


class ModelStats:
    """Per model and role: steps, checks passed/failed, turns, rescues. Stored in data/model_stats.json."""

    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.Lock()
        try:
            self.data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.data = {}
        self.data.setdefault("models", {})
        self.data.setdefault("turns", [])

    def _row(self, provider: str, model: str, role: str, tier: str) -> dict:
        key = f"{provider}/{model}|{role}"
        row = self.data["models"].setdefault(key, {"provider": provider, "model": model, "role": role,
                                                    "tier": tier, "steps": 0, "checks_ok": 0, "checks_failed": 0})
        row["tier"] = tier
        return row

    def step(self, provider: str | None, model: str | None, role: str, tier: str) -> None:
        if not provider:
            return
        with self.lock:
            self._row(provider, model or "?", role, tier)["steps"] += 1

    def check(self, provider: str | None, model: str | None, role: str, tier: str, ok: bool) -> None:
        if not provider:
            return
        with self.lock:
            self._row(provider, model or "?", role, tier)["checks_ok" if ok else "checks_failed"] += 1

    def turn(self, dial: str, roles: set[str], escalated: bool, ok: bool) -> None:
        with self.lock:
            self.data["turns"].append({"t": int(time.time()), "dial": dial, "roles": sorted(roles),
                                       "escalated": escalated, "ok": ok})
            self.data["turns"] = self.data["turns"][-500:]
        self.save()

    def needs_rescue(self, role: str) -> bool:
        """balanced: did free models need rescuing for this role in at least half of its recent turns?"""
        recent = [t for t in self.data["turns"] if t.get("dial") == "balanced" and role in t.get("roles", [])]
        recent = recent[-LEARN_WINDOW:]
        if len(recent) < 4:
            return False
        return sum(1 for t in recent if t.get("escalated")) / len(recent) >= LEARN_RESCUE_RATE

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            with self.lock:
                tmp.write_text(json.dumps(self.data, indent=1), encoding="utf-8")
            tmp.replace(self.path)
        except OSError as exc:
            log.warning("couldn't save model stats: %s", exc)

    def summary(self) -> dict:
        with self.lock:
            rows = []
            for r in self.data["models"].values():
                checks = r["checks_ok"] + r["checks_failed"]
                rows.append({**r, "pass_rate": round(r["checks_ok"] / checks, 3) if checks else None})
            rows.sort(key=lambda r: (-r["steps"], r["provider"], r["model"]))
            learned = {role: self.needs_rescue(role) for role in ROLES}
            turns = self.data["turns"]
            return {"rows": rows[:200], "turns": len(turns),
                    "rescued": sum(1 for t in turns if t.get("escalated")),
                    "learned_frontier_roles": [r for r, v in learned.items() if v]}


_RESEARCH = {"web_search", "web_fetch", "youtube_transcript", "recall", "find", "read_file", "glob", "grep", "view",
             "find_skill", "use_skill"}
_OPERATE_GROUPS = {"apps", "screen", "computer", "time"}


_BIG_BUILD = re.compile(r"\b(website|web ?site|web app|landing page|dashboard|full[- ]stack|whole (site|app)|"
                        r"next\.?js|react|django|tailwind|multi[- ]page|pages?:)\b", re.I)


def is_big_build(request: str) -> bool:
    """A request to build a whole site or app (long spec, or site/app words with a build verb)."""
    text = request or ""
    if len(text) >= 1500:
        return True
    return bool(_BIG_BUILD.search(text)) and any(w in text.lower() for w in ("build", "create", "make", "design"))


def role_for_tools(names: list[str], groups: dict[str, str], mode: str = "") -> str:
    """The role the NEXT step plays, judged from the tools this step used."""
    if mode == "plan":
        return "plan"
    if not names:
        return "build"
    if all(n in _RESEARCH for n in names):
        return "research"
    if any(groups.get(n) in _OPERATE_GROUPS for n in names) and not any(
            n in ("write_file", "edit_file", "str_replace", "run_shell", "run_code") for n in names):
        return "operate"
    return "build"


_BUILD_WORDS = ("create", "build", "make", "write", "fix", "edit", "change", "add", "implement", "refactor", "install",
                "run", "delete", "rename", "move", "update", "generate", "set up", "setup", "deploy", "test")
_OPERATE_WORDS = ("open", "close", "launch", "play", "pause", "click", "type", "screenshot", "remind", "volume")
_ASK_WORDS = ("what", "who", "when", "where", "why", "how", "which", "is", "are", "does", "do", "can", "search",
              "find", "look up", "lookup", "research", "compare", "tell me", "explain", "summarize", "summarise")


def first_role(text: str, has_tools: bool, mode: str = "") -> str:
    """The role of a turn's first step, judged from the request (later steps follow the tools used)."""
    if mode == "plan":
        return "plan"
    if not has_tools:
        return "chat"
    t = " " + " ".join(str(text or "").lower().split())[:400] + " "
    first = t.split()[0] if t.split() else ""
    if any(f" {w} " in t for w in _BUILD_WORDS):
        return "build"
    if first in _OPERATE_WORDS:
        return "operate"
    if any(t.startswith(f" {w} ") for w in _ASK_WORDS):
        return "research"
    return "build"
