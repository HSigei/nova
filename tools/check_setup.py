"""Checks that everything Stage 1 needs is in place. Run via check.bat."""
from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

problems = 0


def ok(msg):
    print(f"  [ OK ] {msg}")


def bad(msg):
    global problems
    problems += 1
    print(f"  [FAIL] {msg}")


def note(msg):
    print(f"  [ .. ] {msg}")


_cfg_path = Path(__file__).resolve().parent.parent / "config.json"
print(f"Settings file in use: {_cfg_path}" + ("" if _cfg_path.exists() else "  (missing - defaults are used)"))
print("(If you edit a different copy of config.json, nothing changes. Right-click the mascot > Permissions edits the right one.)")
print("\nPython")
v = sys.version_info
(ok if v >= (3, 10) else bad)(f"Python {v.major}.{v.minor}.{v.micro} at {sys.executable} (need 3.10+)")

print("\nPackages")
for mod, pkg in [
    ("PySide6", "PySide6"),
    ("PySide6.QtWebSockets", "PySide6"),
    ("fastapi", "fastapi"),
    ("uvicorn", "uvicorn"),
    ("websockets", "websockets"),
    ("httpx", "httpx"),
    ("psutil", "psutil"),
]:
    try:
        importlib.import_module(mod)
        ok(mod)
    except Exception as exc:
        bad(f"{mod} not usable ({exc}) -> run install.bat")

from core.config import load_config

cfg = load_config()

print("\nVoice (optional - chat works without it)")
for mod, pkg in [("faster_whisper", "faster-whisper"), ("sounddevice", "sounddevice"), ("piper", "piper-tts"), ("numpy", "numpy")]:
    try:
        importlib.import_module(mod)
        ok(mod)
    except Exception as exc:
        note(f"{pkg} not usable ({exc}) -> python tools/install_voice.py")
try:
    root = Path(__file__).resolve().parent.parent
    voice_file = root / cfg["voice"]["piper_voice"]
    (ok if voice_file.exists() else note)(f"Piper voice file: {voice_file.name} ({'found' if voice_file.exists() else 'missing -> python tools/get_models.py'})")
    for label, mname in (("Speech model", cfg["voice"]["stt_model"]), ("Wake-word model", cfg["wake"]["model"])):
        folder = root / "models" / f"whisper-{mname}"
        (ok if folder.exists() else note)(f"{label}: {mname} ({'found' if folder.exists() else 'missing -> python tools/get_models.py'})")
    try:
        import sounddevice as _sd
        note("Microphone in use: " + (cfg["voice"].get("mic_device") or "Windows default") + " | default input: "
             + str(_sd.query_devices(kind="input")["name"]))
    except Exception:
        pass
    note("Wake word: " + (f"on - say 'Hey {cfg['agent_name']}'" if cfg["wake"]["enabled"] else "off")
         + "  |  to tune accuracy to your voice: python tools/tune_listening.py")
    if os.name == "nt":
        note("Windows built-in voice is the automatic fallback if Piper isn't ready")
except Exception as exc:
    note(f"could not check voice files ({exc})")

print("\nScreen & camera awareness (optional)")
for mod, pkg in [("mss", "mss"), ("PIL", "pillow"), ("cv2", "opencv-python-headless (camera only)")]:
    try:
        importlib.import_module(mod)
        ok(mod)
    except Exception as exc:
        note(f"{pkg} not usable ({exc}) -> python tools/install_vision.py")
try:
    vm = cfg["awareness"]["vision_model"]
    note(f"vision: Gemini model '{vm}' (needs GEMINI_API_KEY in .env; the picture is sent to Google for each question)")
    note("camera: " + ("enabled in config.json (asks each time)" if cfg["awareness"]["camera_enabled"] else "off (awareness.camera_enabled)"))
    note("screen watching: " + ("on at start" if cfg["awareness"]["watch_default"] else "off at start (right-click menu to turn on)"))
except Exception as exc:
    note(f"could not check awareness settings ({exc})")

print("\nMemory")
try:
    m = cfg["memory"]
    note("long-term memory: " + ("on" if m["enabled"] else "off") + " | learning while idle: "
         + ("on" if m["auto_extract"] else "off") + " | remembers last conversation: " + ("yes" if m["remember_conversation"] else "no"))
    db = Path(__file__).resolve().parent.parent / "data" / "memory.db"
    note(f"database: {db} ({'exists' if db.exists() else 'created on first run'})")
    mj = db.with_name("memory.json")
    note(f"memory copy: {mj} ({'exists' if mj.exists() else 'written on first change'}) - lets her recover memories if the database is lost")
    note("learning mode: " + ("rules only (nothing leaves the PC)" if str(m.get("learn_mode", "online")).lower() == "rules"
                              else "rules + online brain while idle"))
except Exception as exc:
    note(f"could not check memory settings ({exc})")

print("\nApps (Phase 3: app registry)")
try:
    from brain.tools import apps as _apps
    note(f"{len(_apps.BUILTIN_APPS)} apps with nicknames and spoken variants are built in (python tools/test_apps.py to test names)")
    _cat = _apps.AppCatalog(cfg["tools"].get("app_aliases"))
    _custom = _cat._load_custom()
    note(f"your own apps: {len(_custom)} in apps.json" if _custom else "your own apps: none (copy apps.example.json to apps.json to add some)")
    if os.name == "nt":
        _cat.scan(fast_only=True)
        (ok if _cat.installed else note)(f"{len(_cat.installed)} apps found in the Start Menu, Desktop and registry (Store apps are read in the background)")
    else:
        note("installed-app discovery runs on Windows only")
except Exception as exc:
    bad(f"app registry problem: {exc}")

print("\nClosing apps and windows (Phase 4)")
try:
    from brain.tools import windows as _win
    _t = cfg["tools"]
    note(f"close wait {_t.get('close_wait', 3.0)}s | tray apps: {_t.get('close_background', 'ask')} | ask before closing more than "
         f"{_t.get('close_ask_over', 2)} windows of one app (python tools/test_close.py to test offline)")
    if os.name == "nt":
        _be = _win.RealBackend()
        _wins = _be.windows()
        (ok if _wins else note)(f"{len(_wins)} app windows seen; {sum(1 for w in _wins if w.protected)} protected (me and the program I run in)")
        _prot = sorted({f"{w.exe}" for w in _wins if w.protected})
        if _prot:
            note("never closed because Nova runs in it: " + ", ".join(_prot))
    else:
        note("closing apps runs on Windows only")
except Exception as exc:
    bad(f"closing apps problem: {exc}")

print("\nReminders & skills")
try:
    note("reminders/timers: " + ("on" if cfg["schedule"]["enabled"] else "off") + " (stored in data/schedule.db; they fire only while the companion is running)")
    sk = Path(__file__).resolve().parent.parent / "skills.json"
    note("skills file: " + (str(sk) if sk.exists() else "none yet (say: create a skill called work mode that opens chrome)"))
except Exception as exc:
    note(f"could not check schedule settings ({exc})")

print("\nInstant voice (Gemini Live)")
try:
    from brain.live import live_keys
    lk = live_keys()
    lv = cfg.get("live", {})
    if not lv.get("enabled", True):
        note("live.enabled = false (turned off in config.json)")
    elif lk:
        ok(f"{len(lk)} Gemini key(s) found - they rotate if one hits its limit - test them: python tools/test_live.py")
        note(f"live voice starts automatically: {lv.get('start_on_launch', True)} | voice: {lv.get('voice', 'Aoede')} | "
             f"talk over her (headphones): {lv.get('barge_in', False)}")
    else:
        bad("no GEMINI_API_KEY in .env -> live voice and screen vision are off. Add: GEMINI_API_KEY=your-key")
except Exception as exc:
    note(f"could not check live voice ({exc})")

print("\nOnline brains (typed chat)")
try:
    from core.config import env_keys
    cl = cfg["cloud"]
    env_file = Path(__file__).resolve().parent.parent / ".env"
    note(f"cloud.enabled = {cl['enabled']} | .env file: {'found' if env_file.exists() else 'missing (see .env.example)'}")
    for name in cl["order"]:
        n = len(env_keys(name.upper()))
        note(f"{name}: " + ("no key needed" if name == "pollinations" else f"{n} key(s)") + " | test them: python tools/test_brains.py")
    note("Private content (screen text, files, camera) is sent online: " + ("YES" if cl["share_private_content"] else "no (stays on this PC)"))
except Exception as exc:
    note(f"could not check online brains ({exc})")

print()
print("Everything looks good." if problems == 0 else f"{problems} problem(s) found - fix those first.")
sys.exit(1 if problems else 0)
