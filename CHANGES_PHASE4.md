# Phase 4: closing apps and windows

Unzip over your Nova folder (everything is included) and restart Nova.

## What you can say
- "close chrome", "close the terminal", "close powershell", "close chrome and notepad", "funga chrome"
- "close this window" / "close this" / "close it": the window in front (never Nova's own)
- "close the window called budget": just that one window
- "what apps are open": app names only (no window titles)

## How it closes (brain/tools/windows.py, new)
1. Finds the windows. Names work like the launcher (nicknames, spoken variants, mis-hearings, "شل") but are matched
   against what is RUNNING: program name, registry names and the window title. Console windows (PowerShell, cmd,
   Windows Terminal) are recognised from their title, so "close powershell" leaves your cmd window alone.
2. Asks the window to close like the X button. Then:
   - closed: done.
   - **"Save changes?" box** (Win32 boxes, and boxes drawn inside the window such as Windows 11 Notepad or Word, read
     with UI Automation): Nova asks two plain yes/no questions, spoken or on screen:
       "Notepad has unsaved changes. Save them before closing?"  yes -> presses Save
       "Close Notepad without saving? Your changes will be lost."  yes -> presses Don't Save, no -> presses Cancel
     A silence or timeout counts as no, so nothing is ever discarded without a clear yes.
     If Save needs a file name, the Save As box is left open and she tells you.
   - a box that is NOT a save box is never clicked blindly: she says it is asking something and leaves it for you.
   - stuck / "not responding": "Force close it? Anything unsaved will be lost." Only a yes kills it.
3. Tray apps (Spotify, Discord, WhatsApp...): "X is still running in the background. Quit it completely?"

## Safety
- Never closes Nova, or the program/terminal Nova is running in (closing it would close Nova). If Nova runs inside
  Windows Terminal, every Windows Terminal window counts as protected.
- Never closes or kills Windows parts (Explorer shell, taskbar, system services). File Explorer folder windows can be
  closed, never force-killed.
- "Close everything / all apps" is refused. More than 2 windows of one app asks first ("Close all 4 Chrome windows?").
- The private notes tools pass to themselves between questions (keys starting with "_") are stripped from anything a
  model sends, so a model can't answer the save question for you.

## One question mechanism for everything (brain/actions.py, base.py)
New `NeedsChoice`: a tool can stop and ask a series of yes/no questions, then continue with the answer. It reuses the
existing yes/no flow (spoken by Gemini Live, buttons on screen, typed), so there is no second confirmation box.

## New settings (config.json > tools), all optional
    "close_wait": 3.0            seconds to wait for a window to close before asking about force close
    "close_background": "ask"    ask | quit | leave (apps that stay in the tray)
    "close_ask_over": 2          ask "close all N windows?" when an app has more windows than this
    "permissions": {"close_app": "confirm"}    ask every time (or "deny" to switch closing off)

## Also changed
- New tools: close_app, close_window, list_windows (Gemini Live gets them automatically; its instructions were updated).
- Instant commands for closing and listing (brain/fastpath.py). Skills may now include closing (brain/skills.py).
- check.bat has a "Closing apps and windows" section. `python tools/test_close.py` tests everything with a fake Windows.

## Check it on your PC (I could not run Windows here)
Offline tests pass (`python tools/test_close.py`: 60+ checks, including the real runner asking the questions in order).
The real Windows calls (window enumeration, WM_CLOSE, button clicks, UI Automation) were written carefully but could
only be tried against a fake Windows. Please try, in this order:
1. "open notepad", type something, "close notepad" -> expect the save questions. Try yes, then no/yes, then no/no.
2. "open powershell", then "close powershell" and "close this partial".
3. "open spotify", "close spotify" -> tray question.
4. "close this window" with a window in front.
If a save box isn't recognised for some app, run `python tools/test_close.py` and send me the app name and what the
box looked like.

## Not changed yet
Phase 5 Gemini-vs-OCR vision benchmark, Phase 6 testing and the double-confirmation cleanup.
