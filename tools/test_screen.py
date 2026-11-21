"""Checks each screen/camera piece separately and says exactly what is wrong.

Usage:
  python tools/test_screen.py             # packages, window info, screenshot, text reading
  python tools/test_screen.py --vision    # also asks the vision model about your screen (slow)
  python tools/test_screen.py --camera    # also takes one photo (camera must be enabled in config.json)
"""
from __future__ import annotations

import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from brain.screen import ScreenTools  # noqa: E402
from brain.tools.base import ToolError  # noqa: E402
from core.config import load_config  # noqa: E402

cfg = load_config()
aw = cfg["awareness"]
screen = ScreenTools(cfg)

try:
    from brain.backends import BrainRouter  # noqa: E402
    _router = BrainRouter(cfg)
    screen.brain_router = _router
    _providers = ", ".join(_router.provider_names) or "none"
except Exception as _exc:
    _router = None
    _providers = f"unavailable ({_exc})"


def ok(m): print(f"  [ OK ] {m}")
def bad(m): print(f"  [FAIL] {m}")
def info(m): print(f"  [ .. ] {m}")


print("Settings")
(ok if aw["enabled"] else bad)(f"awareness.enabled = {aw['enabled']} (must be true)")
info(f"camera_enabled = {aw['camera_enabled']}, vision_model = {aw['vision_model']}")
info(f"cloud vision providers: {_providers}")
info("In the mascot's right-click menu, 'Pause PC actions' must NOT be active, or screen commands are skipped.")

print("\nPackages")
for mod, pkg in [("mss", "mss"), ("PIL", "pillow"), ("cv2", "opencv-python-headless (camera only)")]:
    try:
        __import__(mod)
        ok(mod)
    except Exception as exc:
        bad(f"{pkg} missing ({exc}) -> python tools/install_vision.py")

print("\nWindow in front (this is the terminal you ran this from)")
w = screen.foreground_info()
if w:
    ok(f"{screen.label(w)} | full-screen: {w['fullscreen']}")
else:
    bad("could not read the front window")

print("\nScreenshot")
png = None
try:
    png = screen.capture_png()
    out = ROOT / "workspace" / "screenshots"
    out.mkdir(parents=True, exist_ok=True)
    path = out / "diagnostic.png"
    path.write_bytes(png)
    ok(f"captured {len(png) // 1024} KB -> {path}  (open it: is it your real screen, not black?)")
except ToolError as exc:
    bad(str(exc))

print("\nReading text from the screenshot (Windows built-in OCR)")
if png:
    t0 = time.time()
    try:
        text = screen.ocr_png(png).strip()
        if text:
            ok(f"read {len(text)} characters in {time.time() - t0:.1f}s. Start of it:")
            print("        " + text[:300].replace("\n", "\n        "))
        else:
            bad("OCR ran but found no text. Is the screenshot black/blank? Is a text-recognition language "
                "installed (Settings > Time & language > Language & region)?")
    except ToolError as exc:
        bad(str(exc))
else:
    info("skipped (no screenshot)")

model = aw["vision_model"]
print("\nVision")
from core.config import env_keys  # noqa: E402

gemini_have = bool(env_keys("GEMINI") or env_keys("GOOGLE"))
openrouter_have = bool(env_keys("OPENROUTER"))
info(f"model '{model}'; Gemini key: {'yes' if gemini_have else 'no'}; OpenRouter key: {'yes' if openrouter_have else 'no'}")

if "--vision" in sys.argv and png:
    if _router is not None:
        print("\nAsking the cloud brain (router) about your screen...")
    else:
        print("\nAsking Gemini about your screen...")
    t0 = time.time()
    try:
        answer = screen.ask_vision(png, "Describe this computer screen in two sentences.")
        print(f"  -> {answer}  ({time.time() - t0:.1f}s)")
    except ToolError as exc:
        bad(str(exc))
elif "--vision" in sys.argv and not png:
    info("skipped (no screenshot)")

if "--camera" in sys.argv:
    print("\nCamera")
    try:
        jpg = screen.camera_jpeg()
        ok(f"took a photo ({len(jpg) // 1024} KB)")
    except ToolError as exc:
        bad(str(exc))
print()