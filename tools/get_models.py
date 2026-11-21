"""Download the voice models once (needs internet). After this everything runs offline.

Usage:
  python tools/get_models.py
  python tools/get_models.py --voice en_US-amy-medium --whisper medium.en
  python tools/get_models.py --skip-voice            # only the speech-recognition models
Then put the same names in config.json (piper_voice / stt_model) if you changed them.
"""
from __future__ import annotations

import argparse
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main"


def download(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        print(f"  already have {dest.name}")
        return
    print(f"  downloading {dest.name} ...")
    tmp = dest.with_suffix(dest.suffix + ".part")

    def hook(blocks, size, total):
        if total > 0:
            pct = min(100, blocks * size * 100 // total)
            print(f"\r    {pct:3d}%", end="", flush=True)

    urllib.request.urlretrieve(url, tmp, hook)
    print()
    tmp.replace(dest)


def get_piper_voice(voice: str) -> None:
    # voice id looks like  en_US-lessac-medium  ->  en/en_US/lessac/medium/en_US-lessac-medium.onnx
    try:
        lang, name, quality = voice.split("-", 2)
    except ValueError:
        sys.exit(f"Voice id '{voice}' should look like en_US-lessac-medium")
    family = lang.split("_")[0]
    folder = ROOT / "voices"
    folder.mkdir(exist_ok=True)
    print(f"Piper voice: {voice}")
    for suffix in (".onnx", ".onnx.json"):
        download(f"{BASE}/{family}/{lang}/{name}/{quality}/{voice}{suffix}", folder / f"{voice}{suffix}")


def get_whisper(name: str) -> None:
    print(f"Speech recognition model: {name}")
    try:
        from faster_whisper.utils import download_model
    except ImportError:
        sys.exit("faster-whisper isn't installed. Run: python tools/install_voice.py")
    target = ROOT / "models" / f"whisper-{name}"
    target.mkdir(parents=True, exist_ok=True)
    download_model(name, output_dir=str(target))
    print(f"  saved to {target}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--voice", default="en_US-lessac-medium")
    parser.add_argument("--whisper", default="small.en", help="main speech model: tiny.en, base.en, small.en, medium.en")
    parser.add_argument("--wake-model", default="tiny.en", help="small model used to spot the wake word")
    parser.add_argument("--skip-wake", action="store_true")
    parser.add_argument("--skip-voice", action="store_true")
    parser.add_argument("--skip-whisper", action="store_true")
    args = parser.parse_args()
    try:
        if not args.skip_voice:
            get_piper_voice(args.voice)
        if not args.skip_whisper:
            get_whisper(args.whisper)
            if not args.skip_wake and args.wake_model != args.whisper:
                get_whisper(args.wake_model)
    except Exception as exc:
        sys.exit(f"\nDownload failed: {exc}\nCheck your internet connection and run it again.")
    print("\nDone. Start the companion with: python run.py")


if __name__ == "__main__":
    main()
