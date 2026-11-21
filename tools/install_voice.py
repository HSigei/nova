"""Install the optional voice packages one at a time, so one failure doesn't block the rest.

Usage:  python tools/install_voice.py
"""
from __future__ import annotations

import importlib
import subprocess
import sys

PACKAGES = [
    ("numpy", "numpy", "audio maths (needed by speech recognition)"),
    ("faster-whisper", "faster_whisper", "speech recognition (your voice -> text)"),
    ("sounddevice", "sounddevice", "microphone access"),
    ("piper-tts", "piper", "natural offline voice (if this fails, the Windows voice is used instead)"),
]

results = []
for pkg, module, purpose in PACKAGES:
    print(f"\n=== {pkg}: {purpose} ===")
    code = subprocess.call([sys.executable, "-m", "pip", "install", "--upgrade", pkg])
    try:
        importlib.invalidate_caches()
        importlib.import_module(module)
        ok = True
    except Exception as exc:
        ok = False
        print(f"  -> installed but cannot be imported: {exc}")
    results.append((pkg, ok and code == 0, purpose))

print("\n----- Summary -----")
for pkg, ok, purpose in results:
    print(f"  [{'OK' if ok else 'FAILED'}] {pkg}  ({purpose})")
print("\nNext: python tools/get_models.py   (downloads the voice and speech models once)")
