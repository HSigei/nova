"""Install the packages for screen and camera awareness.

Usage:
  python tools/install_vision.py

Pictures are described by Gemini (needs GEMINI_API_KEY in .env); nothing is downloaded locally.
"""
from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

PACKAGES = [
    ("mss", "mss", "screenshots (needed to read your screen)"),
    ("pillow", "PIL", "shrinks pictures so they upload faster"),
    ("opencv-python-headless", "cv2", "camera access (optional - only for 'what am I wearing' etc.)"),
]
results = []
for pkg, module, purpose in PACKAGES:
    print(f"\n=== {pkg}: {purpose} ===")
    code = subprocess.call([sys.executable, "-m", "pip", "install", "--upgrade", pkg])
    try:
        importlib.invalidate_caches()
        importlib.import_module(module)
        ok = code == 0
    except Exception as exc:
        ok = False
        print(f"  -> installed but cannot be imported: {exc}")
    results.append((pkg, ok, purpose))

print("\n----- Summary -----")
for pkg, ok, purpose in results:
    print(f"  [{'OK' if ok else 'FAILED'}] {pkg}  ({purpose})")

print("\nFor 'describe my screen' and camera questions, make sure GEMINI_API_KEY is in the .env file.")
print("(Reading the screen's text and the error-watching need no key.)")
