"""Engineering skills that load by themselves on every coding job.

The model used to be *offered* skills and could skip them (small models usually did). For coding work that is
not optional any more: the right playbook from the agent-skills pack (addyosmani/agent-skills, MIT, installed
in skills/installed/agent-skills) is put straight into the prompt, plus the pack's core operating behaviours
and its Definition of Done. The critic is held to the same bar.
"""
from __future__ import annotations

import re

PACK = "agent-skills"

# what the job is -> which playbooks it needs (first match wins its slot; at most MAX_SKILLS are loaded)
ROUTES: list[tuple[re.Pattern, list[str]]] = [
    (re.compile(r"\b(bug|broken|error|crash|fails?|failing|traceback|exception|doesn'?t work|not working|fix)\b", re.I),
     ["debugging-and-error-recovery"]),
    (re.compile(r"\b(landing ?page|website|web ?site|web ?page|page|ui|ux|frontend|front-end|css|html|style|styled|"
                r"layout|design|component|react|tailwind|responsive|dashboard|screen)\b", re.I),
     ["frontend-ui-engineering"]),
    (re.compile(r"\b(app|application|saas|platform|system|backend|full.?stack|django|flask|fastapi|feature|mvp|"
                r"product|portal|crud)\b", re.I),
     ["planning-and-task-breakdown", "incremental-implementation"]),
    (re.compile(r"\b(api|endpoint|rest|graphql|interface|schema|sdk)\b", re.I), ["api-and-interface-design"]),
    (re.compile(r"\b(tests?|tdd|pytest|unit test|coverage)\b", re.I), ["test-driven-development"]),
    (re.compile(r"\b(review|audit|code quality|clean ?up)\b", re.I), ["code-review-and-quality"]),
    (re.compile(r"\b(refactor|simplif\w*|restructure)\b", re.I), ["code-simplification"]),
    (re.compile(r"\b(secur\w*|auth\w*|login|password|xss|csrf|injection|secrets?)\b", re.I), ["security-and-hardening"]),
    (re.compile(r"\b(slow|performance|speed|optimi[sz]e|latency|memory leak)\b", re.I), ["performance-optimization"]),
    (re.compile(r"\b(deploy|ship|launch|release|production)\b", re.I), ["shipping-and-launch"]),
]

CODING = re.compile(
    r"\b(build|code|coding|program|script|implement|develop|create|make|write|fix|debug|refactor|improve|better|"
    r"redesign|restyle|add|update|change|website|web ?site|landing|page|app|application|api|function|class|bug|"
    r"repo|project|feature|test|deploy|django|react|python|javascript|typescript|html|css)\b", re.I)
NOT_CODING = re.compile(r"^\s*(what|who|when|why|how much|tell me about|explain|summari[sz]e|translate)\b", re.I)

MAX_SKILLS = 2
BODY_CHARS = 14000          # one playbook in full (the larger ones are trimmed at a heading)


def is_coding(request: str, history: str = "") -> bool:
    text = (request or "").strip()
    if not text:
        return False
    if NOT_CODING.search(text) and not re.search(r"\b(build|fix|make|write|create|code)\b", text, re.I):
        return False
    # a short follow-up ("make it better") is coding when the conversation was
    return bool(CODING.search(text)) or (len(text) < 120 and bool(CODING.search(history or "")))


def pick(request: str, history: str = "") -> list[str]:
    text = f"{request}\n{history[-1500:] if len(request or '') < 120 else ''}"
    chosen: list[str] = []
    for rx, names in ROUTES:
        if rx.search(text):
            for n in names:
                if n not in chosen:
                    chosen.append(n)
        if len(chosen) >= MAX_SKILLS:
            break
    return chosen[:MAX_SKILLS] or ["incremental-implementation"]


def _section(text: str, heading: str) -> str:
    m = re.search(rf"^##\s+{re.escape(heading)}.*?(?=^##\s|\Z)", text, re.M | re.S)
    return m.group(0).strip() if m else ""


def _trim(body: str, limit: int) -> str:
    if len(body) <= limit:
        return body
    cut = body.rfind("\n## ", 0, limit)
    return body[: cut if cut > limit // 2 else limit].rstrip() + "\n\n(…rest of this playbook: use_skill(name=...) loads it in full)"


def prompt_block(store, request: str, history: str = "") -> tuple[str, list[str]]:
    """The text to add to the system prompt for a coding turn, and the skills it loaded (for the critic)."""
    if store is None or not is_coding(request, history):
        return "", []
    skills = store.enabled() if hasattr(store, "enabled") else store.list()
    parts: list[str] = []
    meta = skills.get("using-agent-skills")
    if meta:
        core = _section(meta["body"], "Core Operating Behaviors")
        fails = _section(meta["body"], "Failure Modes to Avoid")
        if core:
            parts.append(core + ("\n\n" + fails if fails else ""))
    loaded: list[str] = []
    for name in pick(request, history):
        s = skills.get(name)
        if not s:
            continue
        loaded.append(name)
        parts.append(f"## Playbook: {name}\n\n" + _trim(s["body"].strip(), BODY_CHARS))
    dod = None
    for s in skills.values():
        if s.get("dir") is not None and (s["dir"] / "references" / "definition-of-done.md").is_file():
            dod = (s["dir"] / "references" / "definition-of-done.md").read_text(encoding="utf-8", errors="replace")
            break
    if dod:
        parts.append(_section(dod, "The Standing Checklist") or dod[:3500])
    if not parts:
        return "", []
    head = ("# Engineering Playbooks (loaded automatically: this is a coding job)\n"
            "Follow these. They are how professional engineers do this kind of work, and the independent critic "
            "will hold your result to them. Bundled files a playbook mentions (references/...) open with "
            "use_skill(name=..., file='references/...'). Before you say done: every item of the Definition of Done "
            "that applies is met, and you checked it (ran it, tested it, check_page for web pages). Never call "
            "something finished that a check says is broken.")
    return head + "\n\n" + "\n\n".join(parts), loaded


def critic_checks(loaded: list[str]) -> list[str]:
    checks = ["It does what the user actually asked for (the right product, the right content), not a lookalike",
              "Verified at runtime: run it / open it, not just written"]
    if "frontend-ui-engineering" in loaded:
        checks += ["check_page reports no problems at desktop and phone size (no dead links, contrast >= 4.5:1 for "
                   "text, tap targets >= 24px, no overflow)",
                   "Looks production-quality and deliberate, not AI-generic: clear hierarchy, consistent spacing, "
                   "alignment and component styles"]
    if "debugging-and-error-recovery" in loaded:
        checks.append("The root cause is fixed and a test or reproduction proves it")
    if "incremental-implementation" in loaded or "planning-and-task-breakdown" in loaded:
        checks.append("Every planned part exists and works end to end; tests pass")
    return checks
