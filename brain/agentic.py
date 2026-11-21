"""Coding-agent features layered on the chat loop: approval modes, plan mode, ask_user, subagents,
@file mentions and slash commands.

The server owns the conversation and the websocket; this module holds the pieces that don't need to live
inside run_generation so they can be read (and tested) on their own.
"""
from __future__ import annotations

import asyncio
import logging
import os
import re
import secrets
import time
from contextlib import aclosing
from pathlib import Path

from brain.repair import INVALID, coerce, parse_args
from brain.tools.base import Tool, ToolError

log = logging.getLogger("agentic")

MODES = ("ask", "smart", "auto", "plan")
MODE_TEXT = {
    "ask": "Ask: I check with you before anything that changes files or runs commands.",
    "smart": "Smart: safe reads run straight away; changes and commands follow your permission settings.",
    "auto": "Auto: I run everything your settings allow without asking. Risky commands still ask.",
    "plan": "Plan: I only look around and write a plan. Nothing gets changed until you approve it.",
}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", ".mypy_cache",
             ".pytest_cache", ".idea", ".vscode", "target", ".cache"}

PLAN_RULES = (
    "# Plan mode is ON\nThe user wants a plan before any change. Use only read-only tools (read, search, list) to "
    "understand the task. Do NOT edit files, write files, or run commands that change anything; those calls will be "
    "refused. When you understand enough, call present_plan once with a clear numbered plan: the files you will "
    "touch, what changes in each, how you will verify it, and any risks or open questions. Then stop.")

AGENT_RULES = (
    "# Working like a coding agent\n"
    "- If a request is ambiguous in a way that changes what you would build, call ask_user with 2-4 short options "
    "instead of guessing. Don't ask about things you can find out yourself with tools.\n"
    "- For broad searches or independent research (\"find every place that...\", \"look through these folders\"), "
    "call task to hand it to a sub-agent; several task calls in one step run at the same time. Give each a "
    "complete, self-contained instruction: it can't see this conversation.\n"
    "- Every file change in a request is checkpointed; the user can undo the whole request with /undo.")


# ─── tools the server runs itself (they need the conversation or the websocket) ──────────────
def _server_only(args, env):
    raise ToolError("This tool is handled by the agent loop.")


def agent_tools() -> list[Tool]:
    s = {"type": "string"}
    return [
        Tool("ask_user", "Ask the user a question and wait for the answer. Use when a choice is genuinely theirs to "
             "make. Offer 2-4 short options when you can; they can also type their own answer.",
             {"question": s, "options": {"type": "array", "items": s}}, ["question"], _server_only, "agent",
             readonly=True),
        Tool("task", "Hand a self-contained job to a sub-agent with its own context window and a fixed role. It "
             "reports back with a summary. Roles: researcher (finds facts, reads code/docs/web, changes nothing), "
             "builder (writes code and files, runs tests), operator (PC jobs: files, apps, windows), critic "
             "(independent QA: give it the request, the finish line and where the result is - never your reasoning; "
             "it ends with VERDICT: PASS or FAIL). Researcher and critic tasks in one step run in parallel; builders "
             "and operators run one at a time.",
             {"description": {"type": "string", "description": "3-5 word label shown to the user"},
              "prompt": {"type": "string", "description": "Complete instructions; it can't see this chat"},
              "role": {"type": "string", "enum": ["researcher", "builder", "operator", "critic"]},
              "write": {"type": "boolean", "description": "Deprecated: use role"}},
             ["description", "prompt"], _server_only, "agent", readonly=True),
        Tool("present_plan", "Plan mode only: show your finished plan to the user for approval, then stop.",
             {"plan": {"type": "string", "description": "Markdown, numbered steps"}}, ["plan"], _server_only,
             "agent", readonly=True),
    ]


# ─── @file mentions ──────────────────────────────────────────────────────────────────────────
MENTION = re.compile(r"(?<![\w/\\])@(\"[^\"]+\"|[^\s@,;()\[\]{}<>]+)")


def _resolve(raw: str, workspace: Path) -> Path | None:
    raw = raw.strip('"').rstrip(".:!?")
    p = Path(os.path.expandvars(raw)).expanduser()
    if not p.is_absolute():
        p = workspace / p
    try:
        p = p.resolve()
    except OSError:
        return None
    return p if p.exists() else None


def expand_mentions(text: str, workspace: Path, limit: int = 60_000) -> tuple[str, list[str]]:
    """Attach the contents of every @file (or a listing of every @folder) the user mentioned."""
    blocks, found, used = [], [], 0
    for m in MENTION.finditer(text):
        p = _resolve(m.group(1), workspace)
        if p is None or str(p) in found:
            continue
        found.append(str(p))
        if p.is_dir():
            names = []
            for i, child in enumerate(sorted(p.iterdir())):
                if i >= 200:
                    names.append("...")
                    break
                names.append(child.name + ("/" if child.is_dir() else ""))
            body = "\n".join(names)
            blocks.append(f'<folder path="{p}">\n{body}\n</folder>')
            continue
        try:
            data = p.read_bytes()
        except OSError as exc:
            blocks.append(f'<file path="{p}">(could not read: {exc})</file>')
            continue
        ext = p.suffix.lower()
        if ext in {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tif", ".tiff"}:
            blocks.append(f'<file path="{p}">(image, {len(data)} bytes: call view_image with this path to see it)</file>')
            continue
        if ext in {".pdf", ".docx", ".xlsx", ".xlsm", ".xls", ".pptx"}:
            try:
                from brain.tools.power import read_document
                body = read_document(p)
            except Exception as exc:
                body = f"(could not extract text: {exc}; try read_document)"
            room = max(2000, limit - used)
            if len(body) > room:
                body = body[:room] + "\n... (cut; use read_document for the rest)"
            used += len(body)
            blocks.append(f'<file path="{p}">\n{body}\n</file>')
            continue
        if b"\x00" in data[:4096]:
            blocks.append(f'<file path="{p}">(binary file, {len(data)} bytes)</file>')
            continue
        body = data.decode("utf-8", "replace")
        room = max(2000, limit - used)
        if len(body) > room:
            body = body[:room] + f"\n... (cut: the file has {len(body)} characters; use read_file for the rest)"
        used += len(body)
        blocks.append(f'<file path="{p}">\n{body}\n</file>')
    if not blocks:
        return text, []
    return text + "\n\n[Files the user attached with @]\n" + "\n\n".join(blocks), found


def list_files(workspace: Path, query: str = "", limit: int = 30, scan: int = 5000) -> list[str]:
    """Paths under the workspace for the @ autocomplete, best matches first."""
    q = query.lower().replace("\\", "/")
    hits: list[tuple[int, str]] = []
    seen = 0
    for dirpath, dirs, files in os.walk(workspace):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        rel_dir = Path(dirpath).relative_to(workspace).as_posix()
        for name in [*(d + "/" for d in dirs), *sorted(files)]:
            seen += 1
            rel = name if rel_dir == "." else f"{rel_dir}/{name}"
            low = rel.lower()
            if not q:
                score = rel.count("/")
            elif q in low.rsplit("/", 1)[-1]:
                score = 0 + rel.count("/")
            elif q in low:
                score = 10 + rel.count("/")
            else:
                continue
            hits.append((score, rel))
        if seen > scan:
            break
    hits.sort()
    return [h for _, h in hits[:limit]]


# ─── sub-agents ──────────────────────────────────────────────────────────────────────────────
SUB_PROMPT = (
    "You are a sub-agent working for Nova, an AI assistant on the user's Windows PC. You were given one job. Use "
    "your tools to do it thoroughly, then reply with a concise report: what you found or did, with exact file "
    "paths and line numbers where relevant. You can't talk to the user; nobody sees your text except Nova. "
    "Workspace: {workspace}. Today is {today}.")


async def run_subagent(state, model: str, description: str, prompt: str, *, write: bool, send, run_tool,
                       max_steps: int = 30, role: str | None = None) -> str:
    """A self-contained agent loop. run_tool(name, args, notify) executes a call through the normal approvals."""
    aid = "agent_" + secrets.token_hex(3)
    started = time.monotonic()
    from brain import roles as role_defs
    role = role_defs.role_of(role, write)
    rdef = role_defs.ROLES[role]
    critic = role == "critic"
    # the critic runs things (tests, the app, page checks) but never edits; others follow the write flag
    tools = [t for t in state.registry.tools.values()
             if t.group not in ("agent", "mcp") and not state.registry.is_disabled(t)
             and ((t.name not in role_defs.CRITIC_DENY) if critic else (t.readonly or write))]
    schemas = [t.schema() for t in tools]
    allowed = {t.name for t in tools}
    messages = [{"role": "system", "content": SUB_PROMPT.format(workspace=state.env.workspace,
                                                               today=time.strftime("%A %d %B %Y"))
                  + "\n\n" + rdef["prompt"]},
                {"role": "user", "content": prompt}]
    info = {"type": "agent", "id": aid, "name": description[:60], "task": prompt[:400], "status": "running",
            "progress": 0.02, "action": "Starting", "write": write, "role": role, "roleLabel": rdef["label"]}

    async def report(**changes):
        info.update(changes, elapsedMs=int((time.monotonic() - started) * 1000))
        await send(dict(info))

    async def notify(event: dict):
        if event.get("type") == "tool_start":
            await report(action=f"{event.get('name')} {str(event.get('args', ''))[:80]}")

    await report()
    steps, text = 0, ""
    try:
        while True:
            from brain.server import compact          # late import: server imports this module
            compact(messages, 120_000)
            calls, parts = [], []
            route = None
            if getattr(state.llm, "providers", None):
                from brain import routing
                dial = str(state.cfg["cloud"].get("dial") or "balanced") if getattr(state, "cfg", None) else "balanced"
                route = routing.TurnRouter(dial, getattr(state, "model_stats", None)).route(rdef["route"])
            async with aclosing(state.llm.stream_chat(model, messages, schemas, route=route)) as stream:
                async for ev in stream:
                    if ev.get("content"):
                        parts.append(ev["content"])
                    if ev.get("tool_calls"):
                        calls.extend(ev["tool_calls"])
            text = "".join(parts).strip()
            prov = getattr(state.llm, "last_provider", None)
            if prov:
                pobj = next((p for p in getattr(state.llm, "providers", []) if p.name == prov), None)
                await report(provider=prov, model=getattr(pobj, "last_model", None) or "",
                             tier=(route.tier if route else ""))
            if not calls:
                break
            steps += 1
            if steps > max_steps:
                text = (text + f"\n(Stopped after {max_steps} steps.)").strip()
                break
            calls = calls[:8]
            for i, c in enumerate(calls):
                c.setdefault("id", f"sub_{steps}_{i}")
                if not c["id"]:
                    c["id"] = f"sub_{steps}_{i}"
            messages.append({"role": "assistant", "content": text, "tool_calls": calls})
            await report(progress=min(0.95, 0.05 + steps / max_steps))

            async def one(call):
                fn = call.get("function") or {}
                name = str(fn.get("name", ""))
                args = fn.get("arguments") or {}
                if isinstance(args, str):
                    args, _ = parse_args(args)
                if not isinstance(args, dict) or INVALID in args:
                    return "Failed: arguments were not valid JSON."
                if name not in allowed:
                    return f"Failed: '{name}' isn't available to you." + (
                        "" if write else " You are read-only; report what should change instead.")
                tool = state.registry.get(name)
                outcome = await run_tool(name, coerce(args, {"properties": tool.properties}), notify)
                return outcome.model_text

            if all(state.registry.get(str((c.get("function") or {}).get("name", ""))) is not None
                   and state.registry.get(str((c.get("function") or {}).get("name", ""))).readonly for c in calls):
                results = await asyncio.gather(*(one(c) for c in calls))
            else:
                results = [await one(c) for c in calls]
            for call, result in zip(calls, results):
                messages.append({"role": "tool", "tool_call_id": call["id"],
                                 "tool_name": (call.get("function") or {}).get("name", ""), "content": result})
        await report(status="done", progress=1.0, action=f"Finished in {steps} steps", result=text[:4000])
        return text or "(the sub-agent finished without a report)"
    except asyncio.CancelledError:
        await report(status="cancelled", action="Stopped")
        raise
    except Exception as exc:
        log.exception("sub-agent failed")
        await report(status="failed", action=str(exc)[:200])
        return f"Failed: the sub-agent hit an error: {exc}"


# ─── slash commands ──────────────────────────────────────────────────────────────────────────
HELP = """**Commands**
- `/mode ask|smart|auto|plan` — how much I check with you before acting (now: **{mode}**)
- `/plan [task]` — plan mode: I investigate and propose a plan, nothing changes until you approve
- `/undo [n]` — put back every file the last request (or last *n* requests) changed
- `/checkpoints` — list the requests that changed files
- `/cd <folder>` — set the project folder (now: `{workspace}`)
- `/init` — study the project and write a NOVA.md with its conventions
- `/compact` — summarise the conversation so far to free up context
- `/clear` — start a fresh conversation
- `/mcp` — MCP servers and their tools
- `/tools` — what I can use
- `/allowed` — tools you've allowed for this session (`/allowed clear` to forget them)

Type `@` followed by a path to attach a file or folder, e.g. `explain @src/app.py`."""

INIT_PROMPT = (
    "Study this project (folder: {workspace}) and write a NOVA.md file at its root that will help an AI coding "
    "agent work here. Look at the README, package/config files, the folder layout and a few representative "
    "source files. Cover: what the project is, how to install, build, run and test it (exact commands), the code "
    "layout, conventions you can see (naming, style, frameworks), and anything risky or surprising. Keep it under "
    "120 lines. If a NOVA.md already exists, improve it instead of replacing what is still correct.")

COMPACT_PROMPT = (
    "Summarise our conversation so far for your own future reference. Keep: what the user wants overall, decisions "
    "made and why, files touched (full paths), commands that worked, errors still unresolved and what is left to "
    "do. Use short bullet points. Reply with the summary only.")


async def handle_slash(state, conn, text: str) -> tuple[str | None, str | None]:
    """Returns (reply, new_text). reply: answer it directly. new_text: run this as the request instead."""
    parts = text.strip().split(maxsplit=1)
    cmd, arg = parts[0].lower(), (parts[1].strip() if len(parts) > 1 else "")
    flags = conn.flags
    mode = flags.get("mode", "smart")
    ws = state.env.workspace

    if cmd in ("/help", "/?"):
        return HELP.format(mode=mode, workspace=ws), None
    if cmd == "/mode":
        if not arg:
            return "Mode is **{}**. {}\nChoose with `/mode ask`, `smart`, `auto` or `plan`.".format(
                mode, MODE_TEXT[mode]), None
        if arg.lower() not in MODES:
            return f"I don't know the mode '{arg}'. Use ask, smart, auto or plan.", None
        flags["mode"] = arg.lower()
        await conn.raw_send({"type": "mode", "mode": flags["mode"]})
        return f"Mode is now **{flags['mode']}**. {MODE_TEXT[flags['mode']]}", None
    if cmd == "/plan":
        flags["mode"] = "plan"
        await conn.raw_send({"type": "mode", "mode": "plan"})
        if arg:
            return None, arg
        return "Plan mode is on. Tell me what you want done and I'll come back with a plan.", None
    if cmd == "/undo":
        from brain.tools.builtin import _checkpoints
        try:
            steps = int(arg or 1)
        except ValueError:
            steps = 1
        done = await asyncio.to_thread(_checkpoints(state.env).undo, steps)
        await conn.raw_send({"type": "checkpoints", "items": _checkpoints(state.env).history()})
        return ("Undone:\n" + "\n".join(f"- {d}" for d in done)) if done else "There's nothing to undo.", None
    if cmd == "/checkpoints":
        from brain.tools.builtin import _checkpoints
        items = _checkpoints(state.env).history()
        await conn.raw_send({"type": "checkpoints", "items": items})
        if not items:
            return "No file changes yet in this session.", None
        lines = [f"{len(items) - i}. {time.strftime('%H:%M', time.localtime(it['time']))} — "
                 f"{it['label'] or '(request)'} — {len(it['files'])} file(s)" for i, it in enumerate(items)]
        return "Requests that changed files (1 = most recent; `/undo n` goes back n):\n" + "\n".join(
            reversed(lines)), None
    if cmd == "/cd":
        if not arg:
            return f"The project folder is `{ws}`.", None
        p = Path(os.path.expandvars(arg.strip('"'))).expanduser()
        if not p.is_absolute():
            p = ws / p
        if not p.is_dir():
            return f"I can't find the folder `{p}`.", None
        p = p.resolve()
        state.env.workspace = p
        if p not in state.env.roots:
            state.env.roots.append(p)
        await conn.raw_send({"type": "workspace", "path": str(p)})
        return f"Project folder is now `{p}`.", None
    if cmd == "/init":
        return None, INIT_PROMPT.format(workspace=ws)
    if cmd == "/clear":
        conn.convo.reset()
        await conn.raw_send({"type": "reset_ok"})
        return "Fresh start: I've cleared our conversation.", None
    if cmd == "/compact":
        return await _compact(state, conn), None
    if cmd == "/mcp":
        servers = state.mcp.snapshot()
        if not servers:
            return "No MCP servers are set up. Copy `mcp.example.json` to `mcp.json` and list them there.", None
        return "\n".join(f"- **{s['name']}** ({s['transport']}): {s['status']}"
                         + (f" — {s['error']}" if s.get("error") else f", {len(s['tools'])} tools")
                         for s in servers), None
    if cmd == "/tools":
        groups: dict[str, list[str]] = {}
        for t in state.registry.tools.values():
            if not state.registry.is_disabled(t):
                groups.setdefault(t.group, []).append(t.name)
        return "\n".join(f"- **{g}** ({len(n)}): {', '.join(sorted(n)[:30])}" for g, n in sorted(groups.items())), None
    if cmd == "/allowed":
        grants = conn.grants
        if arg == "clear":
            grants.clear()
            return "Forgotten. I'll ask again before those tools.", None
        return ("Allowed for this session: " + ", ".join(sorted(grants))) if grants else \
            "You haven't allowed any tools for the whole session.", None
    return f"Unknown command `{cmd}`. Type `/help` for the list.", None


async def _compact(state, conn) -> str:
    from brain.server import ensure_model
    convo = conn.convo
    if len(convo.messages) < 4:
        return "The conversation is still short; nothing to compact."
    ok, model, err = await ensure_model(state, allow_cloud=conn.flags.get("cloud", True))
    if not ok:
        return f"I couldn't reach the brain to summarise: {err}"
    messages = convo.to_messages() + [{"role": "user", "content": COMPACT_PROMPT}]
    parts = []
    async with aclosing(state.llm.stream_chat(model, messages, None)) as stream:
        async for ev in stream:
            if ev.get("content"):
                parts.append(ev["content"])
    summary = "".join(parts).strip()
    if not summary:
        return "The summary came back empty, so I left the conversation as it was."
    before = sum(len(str(m.get("content", ""))) for m in convo.messages)
    convo.reset()
    convo.add_user("[Summary of our earlier conversation]\n" + summary)
    convo.add_assistant("Got it, I have the context.")
    return f"Compacted {before:,} characters of conversation into a {len(summary):,}-character summary."


def mode_prompt(mode: str) -> str:
    return PLAN_RULES if mode == "plan" else ""

