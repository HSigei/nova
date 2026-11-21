"""Tests every online brain with the keys in .env.

Each key is tried once with a tiny message, so you learn which ones work. Keys are never shown in full.

Usage:
  python tools/test_brains.py            # every key of every provider
  python tools/test_brains.py --quick    # just the first key of each provider
"""
from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from brain.backends import BrainRouter, CloudError, OpenAICompatClient, mask  # noqa: E402
from core.config import load_config  # noqa: E402


async def main() -> None:
    cfg = load_config()
    quick = "--quick" in sys.argv
    router = BrainRouter(cfg)
    print(f"Online brains (cloud.enabled = {cfg['cloud']['enabled']}, order: {', '.join(cfg['cloud']['order'])})")
    if not router.providers:
        print("  none set up - add keys to the .env file (see .env.example)")
    total_ok = 0
    for provider in router.providers:
        keys = provider.pool.keys or [None]
        print(f"\n  {provider.name}: {len(provider.pool.keys)} key(s), models: {', '.join(provider.models) or '(auto-detect)'}")
        for key in keys[:1] if quick else keys:
            single = OpenAICompatClient(provider.name, provider.base, [key] if key else [], provider.models,
                                        required_key=provider.pool.required, headers=provider.headers, timeout=45)
            t0, text = time.time(), ""
            try:
                async for ev in single.stream([{"role": "user", "content": "Reply with exactly: OK"}], None,
                                              {"num_predict": 20, "temperature": 0}):
                    text += ev["content"]
                print(f"    [ OK ] {mask(key):<16} {time.time() - t0:4.1f}s  replied: {text.strip()[:40]!r}")
                total_ok += 1
            except CloudError as exc:
                print(f"    [FAIL] {mask(key):<16} {exc} (HTTP {exc.status}) {exc.body[:110]}")
            await single.close()
    await router.close()
    print(f"\n{total_ok} working key/provider combination(s).")
    print("A FAIL with HTTP 401 means the key is invalid; 402 = out of credit; 429 = rate-limited right now;")
    print("404 on a model = change the model name in config.json under cloud.<provider>.models.")


if __name__ == "__main__":
    asyncio.run(main())
