"""Checks Gemini Live end to end with the key in .env: connects, gets a spoken answer, and runs one tool.

Usage:  python tools/test_live.py
No microphone is used; it types two short messages and reports what came back.
"""
from __future__ import annotations

import asyncio
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from brain import live as L  # noqa: E402
from brain.actions import ActionRunner  # noqa: E402
from brain.tools import ToolEnv, build_registry  # noqa: E402
from core.config import load_config  # noqa: E402


async def main() -> int:
    cfg = load_config()
    keys = L.live_keys()
    if not keys:
        print("[FAIL] No Gemini key. Add this line to .env (next to run.py):  GEMINI_API_KEY=your-key")
        return 1
    print(f"[ OK ] {len(keys)} Gemini key(s) found (…{keys[0][-4:]})")
    log: list[dict] = []

    async def raw_send(obj: dict) -> bool:
        log.append(obj)
        return True

    env = ToolEnv(cfg)
    registry = build_registry(cfg)
    runner = ActionRunner(cfg, registry, env)
    convo = types.SimpleNamespace(add_user=lambda t: None, add_assistant=lambda t: None, messages=[])
    conn = types.SimpleNamespace(convo=convo, flags={"speak": True, "actions": True}, pending={}, raw_send=raw_send,
                                 followup=None)
    state = types.SimpleNamespace(cfg=cfg, runner=runner, registry=registry, env=env, memory=None,
                                  voice_ready=asyncio.Event(), tts_pool=None, voice=None)
    session = L.LiveSession(state, conn, set())
    print("Connecting (can take a few seconds; it tries the right model name automatically)…")
    if not await session.start():
        for m in log:
            if m.get("type") == "live_state" and m.get("text"):
                print("[FAIL]", m["text"])
        return 1
    print(f"[ OK ] Connected to Gemini Live, model: {session.model}")

    async def ask(text: str, wait: float = 30.0) -> tuple[int, str]:
        log.clear()
        await session.send_text(text)
        end = asyncio.get_running_loop().time() + wait
        audio = 0
        said = ""
        while asyncio.get_running_loop().time() < end:
            await asyncio.sleep(0.25)
            audio = sum(1 for m in log if m["type"] == "live_audio")
            said = "".join(m["text"] for m in log if m["type"] == "live_token")
            if any(m["type"] == "live_state" and m["state"] == "listening" for m in log) and audio:
                break
        return audio, said

    audio, said = await ask("Say hello in five words.")
    print(f"[{' OK ' if audio else 'FAIL'}] spoken answer: {audio} audio chunks. Transcript: {said!r}")
    audio2, said2 = await ask("What day and time is it right now? Use your tool.")
    used = any(m["type"] == "live_state" and m["state"] == "working" for m in log)
    print(f"[{' OK ' if used else ' .. '}] tool use: {'yes' if used else 'the model answered without a tool'}. "
          f"Transcript: {said2!r}")
    await session.stop()
    print("\nLive voice works." if audio else "\nNo audio came back. Check logs/brain.log.")
    return 0 if audio else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
