"""Turns that survive a model outage.

When every model stops answering in the middle of a job, the turn waits with backoff (cloud.outage_wait
seconds in total). If the models are still down after that, the work done so far (the tool calls and their
results) is saved to disk, and the next "continue" picks up from that point instead of starting again.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

# how long to wait between tries when no model answers (seconds); the last value repeats
OUTAGE_BACKOFF = (10, 20, 40, 60, 90, 120)
DEFAULT_OUTAGE_WAIT = 600          # give up and pause after this many seconds of waiting in one step
KEEP_HOURS = 48                    # a paused job older than this is dropped

_RESUME = re.compile(
    r"^\s*(please\s+)?(continue|resume|carry\s+on|go\s+on|keep\s+going|pick\s+(it\s+)?up|try\s+again|retry|"
    r"finish(\s+it|\s+the\s+job)?|go\s+ahead)\b", re.I)


def is_resume_request(text: str | None) -> bool:
    t = (text or "").strip()
    return bool(t) and len(t) <= 80 and bool(_RESUME.match(t))


def backoff(attempt: int) -> int:
    return OUTAGE_BACKOFF[min(attempt, len(OUTAGE_BACKOFF) - 1)]


class PausedTurns:
    """One paused job at a time, kept in data/paused_turn.json so it survives a restart."""

    def __init__(self, path: Path):
        self.path = Path(path)

    def save(self, task: str, tail: list[dict], steps: int, role: str, reason: str) -> None:
        tail = _whole_steps(tail)
        if not tail:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {"task": task, "tail": tail, "steps": steps, "role": role, "reason": reason, "time": time.time()}
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)

    def peek(self) -> dict | None:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if time.time() - float(data.get("time", 0)) > KEEP_HOURS * 3600 or not data.get("tail"):
            self.clear()
            return None
        return data

    def take(self) -> dict | None:
        data = self.peek()
        self.clear()
        return data

    def clear(self) -> None:
        try:
            self.path.unlink()
        except OSError:
            pass


def _whole_steps(tail: list[dict]) -> list[dict]:
    """Drop a trailing assistant message whose tool calls have no results, so the saved history is valid."""
    tail = [m for m in tail if isinstance(m, dict) and m.get("role") in ("assistant", "tool", "user")]
    while tail:
        last = tail[-1]
        if last.get("role") == "assistant" and last.get("tool_calls"):
            tail.pop()
            continue
        break
    # every tool result must follow the assistant message that asked for it
    ids: set[str] = set()
    clean: list[dict] = []
    for m in tail:
        if m.get("role") == "assistant":
            ids = {str(c.get("id")) for c in (m.get("tool_calls") or [])}
        elif m.get("role") == "tool" and str(m.get("tool_call_id")) not in ids:
            continue
        clean.append(m)
    return clean


def resume_note(paused: dict) -> str:
    return ("[System: The models stopped answering in the middle of this job, so it was paused. The messages above "
            f"are the work already done (step {paused.get('steps', '?')}). The original task was:\n"
            f"{paused.get('task', '')}\n"
            "Carry on from where it stopped. Do not redo steps that already succeeded; check the current state of "
            "files first if you're unsure, then finish and verify the job.]")
