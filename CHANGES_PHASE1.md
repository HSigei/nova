# Phase 0 + 1: Ollama removed

Unzip this over your existing Nova folder (it deliberately does NOT contain `.env`, `data/` or `logs/`,
so your keys, memories and token stay as they are). Then restart Nova.

## What changed
- Ollama is gone: `brain/llm.py` is now just `BrainError`; `BrainRouter` (brain/backends.py) uses only the
  online brains (OpenRouter -> abliteration -> Pollinations). Live voice (Gemini Live) is untouched.
- Pictures ("describe my screen", camera) now go to Gemini instead of the local moondream model
  (`awareness.vision_model`, default `gemini-2.5-flash`; uses GEMINI_API_KEY; key sent in a header, not the URL).
- `config.json`: removed the `ollama` section and `vision_keep_alive`; added `memory.learn_online` (false).
- Background "learn from conversation" used to run on the local model. It now only runs if you set
  `memory.learn_online` to true (it would then send your recent messages to the online brain).
  "Remember that ..." works either way.
- Face menu/status text no longer mention Ollama; the "turn off online brain" item now pauses typed chat.
- Removed `tools/bench.py` and `bench.bat` (they benchmarked Ollama). `check_setup`, `test_brains`,
  `test_screen`, `install_vision` updated.

## Not changed yet (later phases)
Folder search with confirmation, app launcher registry, closing apps/windows, OCR-vs-Gemini speed choice.

## Heads-up
The zip you uploaded contained a `.env` with real API keys. Treat those keys as exposed to anyone who has
that zip, and rotate them if the zip was shared.
