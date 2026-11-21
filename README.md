# Companion - Stage 7 (wake word + accurate listening)

A floating desktop mascot that chats through online brains (Ollama has been removed) and Gemini Live voice, speaks and
listens, acts on your PC, reads your screen on request, remembers you, and keeps time and learns routines.

## Run (terminal, venv active)
    cd D:\henry\projects\companion
    python run.py                      # or: python run.py --console
    python run.py --cli                # terminal chat + direct file commands

The CLI starts or connects to the brain and uses the same permissioned folder roots as Nova's tools. Commands:
`:ls [folder]`, `:cat <file>`, `:find <name>`, `:edit <text-file>`, `:help`, and `:quit`.
Edits are shown before saving and require confirmation. Paths outside Nova's usual folders require approval;
approval grants only that path for the session. Windows system locations and Nova's own program files remain
protected. Ordinary messages go to Nova's online chat and PC actions still use the normal confirmation flow.

## Opening apps (Phase 3)
Say it the way you'd say it to a person: "open the terminal", "open vs code", "open chrome and notepad", "open whatsapp",
"open drive d", "what apps do I have". About 350 apps are built in with nicknames and mis-hearings, and anything installed
on the PC (Start Menu, Store apps, registry) opens by name too. If she isn't sure she asks "Did you mean ...?".
Add your own in `apps.json` (see `apps.example.json`). Test names offline: `python tools/test_apps.py "crome"`.
Details: CHANGES_PHASE3.md.

## Closing apps and windows (Phase 4)
Say: "close chrome", "close the terminal", "close powershell", "close chrome and notepad", "close this window",
"close the window called budget", "what apps are open". She closes the way the X button does, never by force first.
- **Unsaved work:** if an app asks "save changes?", she asks you: "Notepad has unsaved changes. Save them before closing?"
  Yes presses Save. No -> "Close Notepad without saving?" Yes presses Don't Save, No presses Cancel and leaves it open.
  Silence never discards anything. A new file that needs a name leaves the Save As box open for you.
- **Stuck or "not responding":** "Notepad isn't responding. Force close it?" Only a yes kills the program.
- **Tray apps** (Spotify, Discord): after the window closes, "Still running in the background. Quit it completely?"
  Change with `tools.close_background`: ask (default), quit, leave.
- **Several windows:** more than 2 windows of one app asks "Close all 4 Chrome windows?" (`tools.close_ask_over`).
- **Never closed:** Nova itself, the program/terminal Nova runs in, Windows parts. "Close everything" is refused.
- A mis-heard name with "this" ("close this partial") checks first: "Do you mean the PowerShell window?"
- Skills can include closing ("focus mode: close chrome and open notepad").
Turn it off or make it always ask: `"permissions": {"close_app": "deny"}` (or "confirm") in config.json under tools.
Test offline: `python tools/test_close.py`. Details: CHANGES_PHASE4.md.

## Reminders & timers  (instant, no model needed)
- "remind me to call mom in 10 minutes"      "remind me at 5pm to drink water"
- "remind me tomorrow at 9 to submit the report"      "remind me on Friday to pay the bill"
- "remind me every weekday at 8 to stretch"      "remind me every 2 hours to stand up"
- "set a timer for 5 minutes"      "set a 20 minute timer"
- "what reminders do I have"      "cancel the reminder about mom"      "cancel all timers"
When one is due: a bubble appears above the mascot with a chime and (if voice is on) she says it.
**Got it** dismisses; **Snooze** brings it back in 10 minutes (`schedule.snooze_minutes`).
Reminders are saved (`data/schedule.db`) and survive restarts. They can only fire while the companion is
running; if one came due while it was closed, you get it on next start ("was due N min ago").
Tip: put a shortcut to run.bat in your Startup folder (Win+R, `shell:startup`) so it's always running.
"at 5" without am/pm means the next 5 o'clock; 7-11 on another day means morning, 1-6 afternoon.

## Skills (routines you teach it, in plain words)
- "create a skill called work mode that opens vscode, chrome and the folder henry"
- "when I say good morning, open youtube and volume up"
- then just say: **"work mode"** (or "start work mode") - it runs the steps.
- "list my skills"      "delete the skill called work mode"
Skills can open apps, folders, files and websites and press volume/media keys. Apps are checked to really exist
when you create the skill. Every step still goes through the normal permission system. Skills are stored in
plain text in `skills.json` (see `skills.example.json`) so you can edit them by hand too.

## What this stage does NOT do (on purpose)
- No free-form "figure out a plan and do it alone". A 3B model on a CPU isn't reliable enough; skills cover
  repeatable work instead, and each step is shown and permission-checked.
- No "watch me and learn the workflow". Teach skills in words, or edit `skills.json`.

## Everything else
Voice, PC control and safety rules, screen/camera awareness, memory ("What I remember..." in the right-click
menu): unchanged. `python tools/check_setup.py` shows what's ready; `python tools/test_screen.py` tests the screen.


## Stage 6.1 changes
- **Follow-ups**: "remind me to call lucky" -> it asks "When should I remind you?" and uses your next message
  ("in 30 seconds"). Same for "remind me in 10 minutes" -> "What should I remind you about?".
- **Natural wording**: "Okay, I'll remind you to stretch in 15 seconds." and, when due, "Time to stretch."
- **Typos are fine** in command words: "look at my sceen" works. Plenty of phrasings reach the screen:
  "can you see my screen", "what do you see on my monitor", "take a look at my screen".
- **Whole screen, any app**: "look at my screen" reads the whole screen, whatever app is in front. If there is
  hardly any text (a game, video, photo), it describes the picture with the vision model (Gemini describes the picture; needs GEMINI_API_KEY).
- **Watching (right-click menu)** now covers every app. It looks only after you've paused for ~4 seconds, at most
  once a minute outside terminals, only if the screen changed, and keeps nothing. Password managers, private-looking
  windows and full-screen apps are never scanned (`awareness.exclude_apps`, `exclude_title_words`).
  Set `"watch_apps": ["windowsterminal.exe", ...]` to limit it to specific apps instead of `["*"]`.
- **Roaming**: right-click > "Roam around the screen". She wanders along the screen edges while idle, and stops
  when you chat, drag her, or a bubble appears. (`face.roam_default` to start that way.)


## Stage 7: wake word and accurate listening
**Say "Hey Nova ..."** and she listens - no clicking. "Hey Nova, what time is it?" works in one go, or say
"Hey Nova", wait for the chime, then speak. (Right-click the mascot to turn wake-word listening on or off.)
How it works, all on this PC, nothing is recorded or kept:
1. A cheap volume check notices when someone starts speaking. It keeps only the last ~0.6 s (so the first
   syllable isn't cut off) and, once you've spoken for ~2 s or paused, sends *that clip* to a tiny speech model.
2. If it starts with "Hey Nova", the whole request is captured until you stop talking.
3. The accurate model then transcribes it and double-checks the wake phrase, so a false alarm does nothing.
She doesn't listen for the wake word while she is talking (she'd hear herself); click the mic button to interrupt.

### Getting the most accurate listening
    python tools/get_models.py            # downloads the accurate model (small.en) and the wake model (tiny.en)
    python tools/tune_listening.py        # calibrates to YOUR microphone, voice and room (~5 minutes)
The tuner measures your background noise and volume, has you read test sentences, compares models/settings by
how many words each gets wrong, and offers to save the best one that's still fast. (It measures rather than
"retrains": retraining a speech model isn't practical on a CPU.)
What improves accuracy, roughly in order: a better microphone/headset and quiet room > raising a too-quiet input
volume (Settings > System > Sound > Input) > the small.en model > the other settings below.
- `voice.stt_model`: tiny.en < base.en < small.en < medium.en (more accurate, slower, more RAM). Default small.en.
- `voice.stt_beam_size` (5 = more careful), `stt_preprocess` (cleans up the audio), `stt_vad` (ignores silence/noise).
- `voice.stt_vocabulary`: words it should expect, e.g. ["Safaricom", "VS Code"]. Your name and hers are included.
- `voice.stt_corrections`: {"note pad": "notepad"} fixes words it keeps getting wrong.
- `voice.mic_device`: microphone number or part of its name (`python tools/tune_listening.py --devices`).
- `voice.mic_silence_seconds` (default 1.2): how long a pause ends your sentence. Raise it if you get cut off.
- `voice.stt_confirm_low_confidence`: if it isn't sure it heard a *request to do something* it asks first
  ("I think you said: 'open notepad'. Is that right?") instead of guessing.
- `wake.sensitivity` (0.7): higher = fewer false wake-ups but more misses. `wake.allow_bare_name` lets plain
  "Nova" work too (more false triggers). `wake.extra_phrases`: e.g. ["computer"].
Whisper-style recognisers sometimes invent words from noise; those "phantom" phrases are filtered out.
Memory note: small.en needs roughly 0.5 GB of RAM while running. If your RAM is tight, set stt_model to base.en.

## Brains (Ollama removed)
Nova no longer uses a local Ollama model. Two online brains remain:
- **Live voice**: Gemini Live (`GEMINI_API_KEY` in `.env`), used for talking.
- **Typed chat and background jobs**: the online brains in `cloud.order` (OpenRouter -> abliteration.ai -> Pollinations).
- **Pictures** ("describe my screen", camera): Gemini (`awareness.vision_model`, default `gemini-2.5-flash`).
  The picture is sent to Google for that one question. Reading screen *text* still uses Windows' offline OCR.
- **Keys live in `.env`** (see `.env.example`). Never share that file or the zip it's in. Any number of OpenRouter
  keys: `OPENROUTER_API_KEY_1`, `_2`, ... If one is rejected or out of credit, the next is used automatically.
- **Check them**: `python tools/test_brains.py` tests every key and prints OK/FAIL (keys are masked).
- **Manage them in the interface**: right-click Nova > **Manage API keys…** to add keys, see masked runtime
  status, and choose a preferred key. A preferred key is tried first; 429/quota/auth errors still trigger
  automatic failover. Status is based on use and cooldowns, not an automatic network test.
- **Privacy**: what you and she say goes to those services. Screen text, file contents, camera views and window
  titles are NOT sent to the chat brain unless `cloud.share_private_content` is true. Memories are sent unless
  `cloud.share_memories` is false.
- **Gemini keys rotate**: put as many as you like in `.env` (`GEMINI_API_KEYS=a,b,c` or `GEMINI_API_KEY`, `GEMINI_API_KEY_2`, ...).
  Voice and vision share them. A key that hits its limit rests (1 min, then 15 min, 1 h, 6 h if it keeps happening) and the
  next key is used; a key Google rejects is skipped until restart. A key that works stays first.
- **Memory belongs to Nova, not to a brain**: everything she knows is in `data/memory.db` AND mirrored to `data/memory.json`
  after every change. Whichever brain answers gets the relevant memories in its prompt each turn, so switching brains
  loses nothing. If `memory.db` is lost, the next start rebuilds it from `memory.json`; entries you add to the JSON by
  hand are imported too (delete things from the "What I remember" window, not the file).
- **Learning from conversation** (`memory.auto_extract`): simple patterns learn instantly with no brain at all
  ("my name is...", "I like...", "I'm working on...", "I live in...", "my girlfriend is called..."). With
  `memory.learn_mode` = `"online"` (default) the online brain also picks out facts while you're idle; set it to `"rules"`
  to keep learning fully on this PC. "Remember that ..." works either way. Passwords, keys and card numbers are never stored.
- Right-click menu: "Turn the online brain off" pauses typed chat (there is no local brain to fall back on).

## Settings reload by themselves
Edit `config.json` and save: within a couple of seconds the running brain picks up the change and tells you
("Settings reloaded."). No restart is needed for things like the camera switch, permissions, privacy options,
vision/watching settings, accuracy settings and names. A few things are only read at start-up (voice models,
microphone, wake-word, window/mascot settings, which tools exist); she tells you which when you change them.
If the file has a typo (a missing comma, say) she keeps the settings she had and tells you the line number.
Changes to `.env` (keys) still need a restart.
Starting Nova also stops a brain left over from an earlier run, so you never get old code or old settings.

## Permissions in the right-click menu
Right-click the mascot > **Permissions**. Changes apply immediately AND are saved to the config.json that
Nova is actually using (so there's no editing a wrong copy):
- **Camera**: Never / Ask me each time / Allow without asking
- **Reading my screen** (screen text, "describe my screen", screenshots, which app is in front): same three choices
- **Deleting files**, **Moving files**: same three choices
- **PowerShell commands**: Never / Ask me each time (needs a restart; it never runs without asking)
- Switches: learn from our conversations; send screen/file text to the online brain; send my memories to the online brain
Other menu items: pause PC actions, watch my screen for errors, do not disturb, online brain on/off, wake word,
roaming, what I remember.
`python tools/check_setup.py` now prints which settings file is in use.


## Finding things outside the usual folders (Phase 2)
Nova normally works in Desktop, Documents, Downloads and `workspace`. When something isn't there she asks:
"I can't find the folder 'Henry' in my usual folders. Want me to search all your drives for it?" Say yes and she looks
through every drive **by name only** (never file contents), skipping Windows and Program Files. One clear match is opened or
listed straight away; several matches are listed so you can pick. Whatever she found is allowed for the rest of the session.
You can also say "find the folder Henry on drive D", "search all drives for logiteria", or "look at drive D".
Using a path outside the usual folders directly (for example `D:\\Henry`) makes her ask "Allow me to use D:\\Henry?" first.
Nothing is remembered after a restart, and her own program folder and Windows system folders can never be opened up.
Settings (config.json > tools): `search_seconds` (default 30), `search_roots` (limit which folders are searched),
and `permissions.search_drives` = `"confirm"` (ask, default), `"allow"` or `"deny"`.
