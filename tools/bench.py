"""Measure how fast a model runs on this PC.  Usage: bench.bat [model ...]"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.config import load_config

PROMPT = "In three short sentences, explain why the sky is blue."


def run_once(url: str, model: str, num_ctx: int) -> dict:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": PROMPT}],
        "stream": True,
        "keep_alive": "10m",
        "options": {"num_ctx": num_ctx, "num_predict": 120, "temperature": 0.3},
    }
    req = urllib.request.Request(
        url + "/api/chat",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    start = time.perf_counter()
    first = None
    final = {}
    with urllib.request.urlopen(req, timeout=900) as resp:
        for line in resp:
            line = line.strip()
            if not line:
                continue
            data = json.loads(line)
            if "error" in data:
                raise RuntimeError(data["error"])
            if first is None and (data.get("message") or {}).get("content"):
                first = time.perf_counter() - start
            if data.get("done"):
                final = data
    count = final.get("eval_count", 0)
    dur = final.get("eval_duration", 0) or 1
    pcount = final.get("prompt_eval_count", 0)
    pdur = final.get("prompt_eval_duration", 0) or 1
    return {
        "load_s": (final.get("load_duration", 0) or 0) / 1e9,
        "first_s": first or 0.0,
        "gen_tps": count / (dur / 1e9),
        "prompt_tps": pcount / (pdur / 1e9),
        "tokens": count,
    }


def main() -> None:
    cfg = load_config()
    parser = argparse.ArgumentParser()
    parser.add_argument("models", nargs="*", default=[cfg["ollama"]["model"]])
    parser.add_argument("--runs", type=int, default=2)
    args = parser.parse_args()
    url = cfg["ollama"]["url"].rstrip("/")
    for model in args.models:
        print(f"\n=== {model} ===")
        for i in range(args.runs):
            try:
                r = run_once(url, model, cfg["ollama"]["num_ctx"])
            except Exception as exc:
                print(f"  failed: {exc}")
                break
            tag = "(includes model load)" if i == 0 else ""
            print(
                f"  run {i + 1}: load {r['load_s']:.1f}s | first word after {r['first_s']:.1f}s | "
                f"writes {r['gen_tps']:.1f} tok/s | reads prompt {r['prompt_tps']:.0f} tok/s {tag}"
            )
    print(
        "\nRule of thumb: speech needs about 4 tok/s to keep up, so 4+ is fine, "
        "8+ is comfortable, under 3 will feel slow."
    )


if __name__ == "__main__":
    main()
