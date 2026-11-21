"""Tunes listening to YOUR microphone, voice and room, then picks the most accurate settings that are still fast.

It does not retrain a model (that isn't practical on a CPU). It measures instead:
  1. your microphone's noise level and volume,
  2. how many words each speech model / setting gets wrong when YOU read test sentences,
  3. how long each takes,
and then offers to save the best combination to config.json.

Usage:
  python tools/tune_listening.py              # full calibration (about 5 minutes)
  python tools/tune_listening.py --devices    # just list your microphones
  python tools/tune_listening.py --device 2   # use microphone number 2 (or part of its name)
  python tools/tune_listening.py --sentences 5
"""
from __future__ import annotations

import array
import copy
import json
import math
import shutil
import sys
import time
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from brain.voice import VoiceEngine  # noqa: E402
from brain.wakeword import wer  # noqa: E402
from core.config import load_config  # noqa: E402

RATE = 16000
BLOCK = 800
SENTENCES = [
    "Hey {name}, what time is it?",
    "Open the folder named projects and then take a screenshot.",
    "Remind me tomorrow morning to call my sister.",
    "Create a text file called shopping list with milk, bread and eggs.",
    "What is the error on my terminal about?",
    "Turn the volume down and pause the music.",
    "Set a timer for half an hour.",
    "Look at my screen and tell me what you see.",
]


def rms(block: bytes) -> float:
    a = array.array("h")
    a.frombytes(block)
    return math.sqrt(sum(x * x for x in a) / len(a)) if a else 0.0


def open_stream(device):
    import sounddevice as sd

    return sd.RawInputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=BLOCK, device=device)


def resolve_device(spec):
    import sounddevice as sd

    if spec in (None, ""):
        return None
    if str(spec).isdigit():
        return int(spec)
    for i, d in enumerate(sd.query_devices()):
        if d["max_input_channels"] > 0 and str(spec).lower() in d["name"].lower():
            return i
    sys.exit(f"No microphone matching '{spec}'. Run with --devices to see the list.")


def list_devices() -> None:
    import sounddevice as sd

    default_in = sd.default.device[0]
    print("\nMicrophones:")
    for i, d in enumerate(sd.query_devices()):
        if d["max_input_channels"] > 0:
            print(f"  {i:>2}  {d['name']}{'   <- default' if i == default_in else ''}")
    print("\nUse one with:  python tools/tune_listening.py --device <number or part of the name>")


def measure_noise(device, seconds: float = 3.0) -> list[float]:
    levels = []
    with open_stream(device) as stream:
        end = time.time() + seconds
        while time.time() < end:
            data, _ = stream.read(BLOCK)
            levels.append(rms(bytes(data)))
    return levels


def record_utterance(device, threshold: float, max_seconds: float = 12.0, silence: float = 1.2,
                     start_timeout: float = 10.0) -> bytes:
    """Waits for you to start speaking, records until you pause."""
    chunks, spoke, last_voice = [], False, 0.0
    preroll: list[bytes] = []
    t0 = time.time()
    with open_stream(device) as stream:
        while True:
            data, _ = stream.read(BLOCK)
            block = bytes(data)
            now = time.time()
            voice = rms(block) > threshold
            if not spoke:
                preroll = (preroll + [block])[-12:]
                if voice:
                    spoke, last_voice = True, now
                    chunks = list(preroll)
                elif now - t0 > start_timeout:
                    return b""
            else:
                chunks.append(block)
                if voice:
                    last_voice = now
                if now - last_voice > silence or now - t0 > max_seconds + start_timeout:
                    return b"".join(chunks)


def save_wav(path: Path, pcm: bytes) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm)


def load_models(cfg, engine: VoiceEngine):
    from faster_whisper import WhisperModel

    found = {}
    for name in ("tiny.en", "base.en", "small.en", "medium.en"):
        source, local = engine._model_source(name)
        if local:
            print(f"  loading {name} ...")
            found[name] = WhisperModel(source, device="cpu", compute_type="int8",
                                       cpu_threads=int(cfg["voice"].get("stt_threads", 4)))
    return found


def trial(engine: VoiceEngine, model, settings: dict, clips: list[tuple[str, bytes]]) -> tuple[float, float]:
    """-> (average word error rate, processing time / audio time)"""
    engine._whisper, engine.stt_ready = model, True
    engine.cfg.update(settings)
    errs, spent, audio = [], 0.0, 0.0
    for reference, pcm in clips:
        t0 = time.time()
        text = engine.transcribe_ex(pcm)["text"]
        spent += time.time() - t0
        audio += len(pcm) / 2 / RATE
        errs.append(wer(reference, text))
    return sum(errs) / len(errs), spent / max(audio, 0.1)


def main() -> None:
    args = sys.argv[1:]
    try:
        import sounddevice  # noqa: F401
        import faster_whisper  # noqa: F401
    except ImportError as exc:
        sys.exit(f"Missing a package ({exc}). Run: python tools/install_voice.py")
    if "--devices" in args:
        return list_devices()

    cfg = load_config()
    device = resolve_device(args[args.index("--device") + 1] if "--device" in args else cfg["voice"].get("mic_device"))
    count = int(args[args.index("--sentences") + 1]) if "--sentences" in args else len(SENTENCES)
    name = cfg["agent_name"]
    import sounddevice as sd

    dev_info = sd.query_devices(device if device is not None else sd.default.device[0])
    print(f"\nUsing microphone: {dev_info['name']}")

    # 1. background noise
    input("\nStep 1/3 - Stay quiet for 3 seconds so I can hear the room. Press Enter to start... ")
    levels = measure_noise(device)
    noise_avg, noise_p95 = sum(levels) / len(levels), sorted(levels)[int(len(levels) * 0.95) - 1]
    threshold = min(1800.0, max(300.0, noise_p95 * 3))
    print(f"  background noise: average {noise_avg:.0f}, loudest {noise_p95:.0f}  ->  speech threshold about {threshold:.0f}")
    if noise_p95 > 600:
        print("  The room/microphone is noisy. A headset or a quieter spot will help accuracy more than any setting.")

    # 2. your sentences
    sentences = [s.format(name=name) for s in SENTENCES][:count]
    print(f"\nStep 2/3 - I'll show {len(sentences)} sentences. Read each one aloud, naturally, then pause.")
    out_dir = ROOT / "data" / "tuning"
    out_dir.mkdir(parents=True, exist_ok=True)
    clips: list[tuple[str, bytes]] = []
    peaks = []
    for i, sentence in enumerate(sentences, 1):
        input(f"\n  [{i}/{len(sentences)}]  \"{sentence}\"\n  Press Enter, then say it... ")
        pcm = record_utterance(device, threshold)
        if len(pcm) < RATE * 2 * 0.5:
            print("  I didn't hear that one - skipping it.")
            continue
        a = array.array("h")
        a.frombytes(pcm)
        peaks.append(max(abs(x) for x in a) / 32768)
        save_wav(out_dir / f"sentence_{i}.wav", pcm)
        clips.append((sentence, pcm))
        print(f"  recorded {len(pcm) / 2 / RATE:.1f}s")
    if len(clips) < 3:
        sys.exit("\nNot enough recordings to compare settings. Check your microphone and try again.")
    peak = sum(peaks) / len(peaks)
    print(f"\n  average loudness peak: {peak:.2f} (1.00 is the maximum)")
    if peak < 0.08:
        print("  Your voice is very quiet to the PC. Raise the input volume: Settings > System > Sound > Input.")
    elif peak > 0.97:
        print("  Your voice is clipping (too loud). Lower the input volume a little.")

    # 3. compare models and settings
    print("\nStep 3/3 - Comparing speech models and settings on YOUR voice. This takes a few minutes...")
    engine = VoiceEngine(cfg)
    models = load_models(cfg, engine)
    if not models:
        sys.exit("No speech models downloaded yet. Run: python tools/get_models.py --whisper small.en")
    base = {"stt_beam_size": 5, "stt_preprocess": True, "stt_vad": True}
    rows = []
    for mname, model in models.items():
        w, rtf = trial(engine, model, base, clips)
        rows.append((mname, dict(base), w, rtf))
        print(f"  {mname:<10} beam 5, clean-up on, speech detection on   word errors {w * 100:5.1f}%   speed {rtf:4.2f}x audio length")
    ok_rows = [r for r in rows if r[3] <= 1.0] or rows
    best_model = min(ok_rows, key=lambda r: (round(r[2], 3), r[3]))[0]
    print(f"\n  Checking options on '{best_model}' ...")
    for label, changes in [("beam 1 (faster)", {"stt_beam_size": 1}), ("no audio clean-up", {"stt_preprocess": False}),
                           ("no speech detection", {"stt_vad": False})]:
        s = {**base, **changes}
        w, rtf = trial(engine, models[best_model], s, clips)
        rows.append((best_model, s, w, rtf))
        print(f"  {best_model:<10} {label:<30}  word errors {w * 100:5.1f}%   speed {rtf:4.2f}x")
    candidates = [r for r in rows if r[3] <= 1.0] or rows
    model, settings, w, rtf = min(candidates, key=lambda r: (round(r[2], 3), r[3]))

    print("\n================ Result ================")
    print(f"  best: {model}  beam {settings['stt_beam_size']}  clean-up {'on' if settings['stt_preprocess'] else 'off'}  "
          f"speech detection {'on' if settings['stt_vad'] else 'off'}")
    print(f"  word errors on your sentences: {w * 100:.1f}%   speed: {rtf:.2f}x (under 1.0 = faster than you talk)")
    if rtf > 1.0:
        print("  Every option was slower than real time on this PC; this was the most accurate one anyway.")
    recommended = {"stt_model": model, "stt_beam_size": settings["stt_beam_size"],
                   "stt_preprocess": settings["stt_preprocess"], "stt_vad": settings["stt_vad"]}
    if noise_p95 > 600:
        recommended["mic_threshold"] = int(threshold)
    if device is not None:
        recommended["mic_device"] = str(device)
    print("  would set:", json.dumps(recommended))
    if input("\nSave these to config.json? (y/n) ").strip().lower().startswith("y"):
        path = ROOT / "config.json"
        raw = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}
        shutil.copy(path, ROOT / "config.json.bak") if path.exists() else None
        raw.setdefault("voice", {}).update(recommended)
        path.write_text(json.dumps(raw, indent=2), encoding="utf-8")
        print("Saved (your old file is config.json.bak). Restart the companion to use it.")
    else:
        print("Nothing changed.")


if __name__ == "__main__":
    main()
