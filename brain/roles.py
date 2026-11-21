"""Fixed sub-agent roles (Researcher, Builder, Operator, Critic) and the critic's finish gate.

The critic is independent on purpose: it gets the user's request, the finish line and where the result is,
never the builder's reasoning or chat, so it judges the work instead of agreeing with the story about it.
"""
from __future__ import annotations

import re

ROLES = {
    "researcher": {
        "label": "Researcher", "route": "research", "write": False,
        "prompt": ("Your role: RESEARCHER. Find facts, read code and documents, search the web. You change nothing. "
                   "Report what you found with exact sources (file paths with line numbers, URLs) and say plainly "
                   "what you could not confirm."),
    },
    "builder": {
        "label": "Builder", "route": "build", "write": True,
        "prompt": ("Your role: BUILDER. Make the change you were given: write and edit files, run commands and tests. "
                   "Run the checks you were given (tests, check_page, the program itself) and fix failures before "
                   "you report. Report exactly which files you changed and the check output that proves it works."),
    },
    "operator": {
        "label": "Operator", "route": "operate", "write": True,
        "prompt": ("Your role: OPERATOR. Do the job on this Windows PC: files, folders, apps, windows, settings. "
                   "Act carefully and verify each change took effect (list the folder, read the file back, check the "
                   "window). Report what you did and the evidence."),
    },
    "critic": {
        "label": "Critic", "route": "judge", "write": False,
        "prompt": ("Your role: CRITIC (independent QA). You did NOT build this and you can't see how it was built. "
                   "Judge only the result against the request and the finish line. Run the checks yourself: open "
                   "and read the files, run the tests or the program, use check_page on web pages. Don't trust any "
                   "claim; verify it. Don't fix anything yourself.\n"
                   "End your reply with exactly one line: `VERDICT: PASS` or `VERDICT: FAIL`. Above it, for a FAIL, "
                   "list every problem as `- <file or area>: <problem> -> <what would fix it>`, most serious first. "
                   "PASS only if a demanding user would sign off on it now."),
    },
}

# the critic may run things (tests, the app, page checks) but never edit files
CRITIC_DENY = {"write_file", "edit_file", "delete_file", "move_file", "copy_file", "make_folder", "apply_patch",
               "skill_update", "skill_save", "remember", "forget"}

VERDICT = re.compile(r"VERDICT:\s*\**\s*(PASS|FAIL)", re.I)
FILE_TOOLS = {"write_file": "path", "edit_file": "path", "apply_patch": "path", "make_folder": "path",
              "copy_file": "dest", "move_file": "dest"}


def role_of(name: str | None, write: bool) -> str:
    key = (name or "").strip().lower()
    if key in ROLES:
        return key
    return "builder" if write else "researcher"


def verdict(report: str) -> str | None:
    found = VERDICT.findall(report or "")
    return found[-1].upper() if found else None


def critic_prompt(request: str, changed: list[str], checks: list[str], workspace: str, claimed: str = "") -> str:
    parts = [f"The user asked for this (verbatim):\n\"\"\"\n{request.strip()[:6000]}\n\"\"\""]
    if changed:
        parts.append("Files that were created or changed (relative to the workspace " + workspace + "):\n"
                     + "\n".join(f"- {c}" for c in changed[:60]))
    if checks:
        parts.append("Finish line (every item must hold):\n" + "\n".join(f"- {c}" for c in checks[:30]))
    if claimed:
        # only the claim, never the reasoning: so the critic can test whether it's true
        parts.append("The builder claims (verify this, don't trust it):\n" + claimed.strip()[:1500])
    parts.append("Check the result now and give your verdict.")
    return "\n\n".join(parts)


_BUILD_ASK = re.compile(r"\b(build|make|create|write|fix|improve|better|redesign|restyle|style|change|update|"
                        r"add|implement|refactor|generate|design|rewrite|finish|complete)\b", re.I)


def needs_gate(request: str, changed: list[str], mutated: int) -> bool:
    """Run the critic on real build work: files changed, several changing steps, or the user asked for work
    (then 'done' with nothing changed must be checked too - that is how a false 'done' slips through)."""
    if changed or mutated >= 2:
        return True
    return bool(_BUILD_ASK.search(request or ""))
