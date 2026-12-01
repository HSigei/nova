# Phase 2: drive search with confirmation, Gemini key rotation, memory that survives brain changes

Unzip over your Nova folder. This zip now includes .env (with the two new Gemini keys), config.json, data/ and logs/.
settings and memories stay as they are. Restart Nova afterwards.

## 1. Folder/file search across drives (asks first)
- New tool `search_drives` (asks you each time). Searches every drive by name only, skipping Windows/Program Files.
- If `list_folder`, `open_folder`, `open_file`, `read_text_file` or `find_files` can't find something in the usual
  folders, Nova asks: "I can't find ... Want me to search all your drives?" Yes -> search; one clear match carries on
  with what you asked (e.g. lists the folder), several matches are listed.
- A path outside the usual folders ("D:\Example") now asks "Allow me to use ... for this session?" instead of refusing.
- Works the same for typed chat, instant commands and Gemini Live voice (all go through the same confirm flow).
- Voice shortcuts: "find the folder Example on drive D", "search all drives for X", "look at drive D", "look at folder Example".
- Your own program folder and Windows system folders can never be opened up this way.

## 2. Gemini keys rotate (voice + vision)
- All keys in `.env` are used: `GEMINI_API_KEYS=a,b,c`, `GEMINI_API_KEY`, `GEMINI_API_KEY_2`, ...
- Key hits its limit (429/quota) -> it rests (1 min, 15 min, 1 h, 6 h if repeated) and the next key is used, also
  mid-session for live voice. Rejected keys are skipped until restart. Last working key is tried first next time.

## 3. Memory independent of the brain
- Everything is mirrored to `data/memory.json` after each change; `memory.db` is rebuilt from it if lost.
- Pattern learning works with no brain at all (also for live voice). `memory.learn_mode`: "online" (default, also uses
  the online brain when idle) or "rules" (nothing leaves the PC). Replaces the old `memory.learn_online` setting.

## Housekeeping
- Removed leftover `tools/bench.py` and `bench.bat` (Ollama benchmark), stray `config.json.tmp/.bak`.

## Not changed yet
Phase 3 app registry, Phase 4 closing apps/windows, Phase 5 Gemini-vs-OCR benchmark, Phase 6 double-confirmation cleanup.

## Update: spoken confirmations
- The question is now spoken (even while a turn is in progress, so it works with the chat panel hidden) and ends
  with "Say yes or no". If voice output isn't set up, a note says so instead of staying silent.
- Answers: "<noise> Yes." and similar now count. Only a short, clear yes or no is accepted; Nova's own "say yes or
  no" picked up by the mic is ignored.
- Asked once: overlapping drive-search requests share one question; after "yes" no re-asking for 2 minutes;
  after "no" no re-asking for 30 seconds.

- Confirmation questions are now spoken by Gemini Live itself (no local voice engine needed); local voice is only a fallback.
