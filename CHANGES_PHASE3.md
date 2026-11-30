# Phase 3: app launcher with a full app registry

Unzip over your Nova folder (everything is included) and restart Nova.

## What changed
Nova can now open far more apps, and understands how you actually say them.

**1. Built-in registry (`brain/tools/apps.py`)**: about 350 apps with nicknames, spoken variants and common
mis-hearings. Examples: Windows tools (terminal, PowerShell, cmd, Task Manager, Settings and its pages, Device Manager,
Registry Editor...), browsers, Microsoft Office, code editors and developer tools (VS Code, PyCharm, Android Studio,
XAMPP, Postman, Docker...), chat and calls (WhatsApp, Telegram, Discord, Zoom, Teams...), music and video (Spotify, VLC,
OBS...), creative tools (Photoshop, Blender, Canva, GIMP...), game launchers (Steam, Epic, Minecraft...), utilities
(7-Zip, WinRAR, AnyDesk, qBittorrent, VPNs...), AI apps (ChatGPT, Claude, Gemini...) and common websites.
- "terminal" opens Windows Terminal, then PowerShell, then Command Prompt (whichever exists).
- "shell", "power shell", "شل" open PowerShell. "browser" opens your default browser.

**2. Apps installed on this PC are discovered automatically**: Start Menu, Desktop shortcuts, the Windows app list
(including Microsoft Store apps such as the WhatsApp or Sticky Notes Store versions) and the registry. So an app that is
NOT in the registry still opens by its name. Store apps are read once in the background and cached for 12 hours
(`data/apps_cache.json`). If an app was installed a minute ago, a miss triggers a quick re-scan.

**3. Fuzzy matching without blind guessing**
- Exact name or nickname: opens it.
- Close spelling or sound ("crome", "notepd", "fire fox", "pain" for Paint): opens it.
- Several apps fit about equally ("adobe prem", "note"): she lists them and asks which one.
- Not sure at all ("logiteria"): "I couldn't find it. Did you mean ...?"
- Everyday words ("what", "time", "next") never get turned into an app.
- A file path is never launched; apps open by name only.

**4. Multiple apps in one go**: "open chrome and notepad" opens both.
**5. Web fallback**: if the app is not installed but has a web version (WhatsApp, Spotify, Canva...), she opens that and
says so. Web-only services (YouTube, Gmail, Jumia...) open in the browser.
**6. New tool `list_apps`**: "what apps do I have", "do I have photoshop".
**7. Other small things**
- "open drive D" / "open D:" opens the drive in Explorer. "fungua chrome" works as "open chrome".
- Skills ("create a skill called work mode that opens vs code and chrome") now check apps with the same registry.
- The voice prompt tells Gemini Live to pass app names exactly as heard and to read out options when unsure.

## Fix (after first test): apps that are not really installed
- Netflix/WhatsApp "opened" but Windows showed "Get an app to open this link". Cause: Nova launched `netflix:` / `whatsapp:`
  links even when no app handles them. Now a link type is used only if an app has registered it; otherwise Nova opens the
  website in your browser and says "X isn't installed on this PC, so I opened it in your browser." No error box.
- Pinned Start-menu placeholders (WhatsApp, Netflix shown in Start but not installed) are ignored: Store apps now count only
  if the package is really installed (checked with Get-AppxPackage). The cache file is now `data/apps_cache_v2.json`
  (the old `apps_cache.json` can be deleted).
- "Do you have Netflix?" now gives a true answer through `list_apps` (installed / only the website / not found) instead of
  a guess, and Gemini is told to call it before claiming an app is installed.
- Gmail opens in the browser if no mail app is set up.

## Adding your own apps
- `apps.json` (copy `apps.example.json`): name, aliases, path (or a web address). Picked up automatically.
- Or in config.json: `"tools": {"app_aliases": {"my editor": "notepad"}}`.

## Check it
    python tools/test_apps.py                      # offline self-test (no app is opened)
    python tools/test_apps.py "crome" "power shell" "vs code"     # shows what each name would open
    check.bat                                      # now includes an Apps section

## Notes
- I could not run Nova on Windows here, so launching was tested with a fake Windows (startfile/popen replaced) and the
  matching with fake installed apps. Please try on your PC: "open the terminal", "open shell", "open chrome and notepad",
  "open whatsapp", "open drive d", "what apps do I have".
- Store-app launching uses `explorer.exe shell:AppsFolder\<AppID>`, the standard Windows way.
- Windows tool pages such as "bluetooth" or "display" open the matching Settings page.

## Not changed yet
Phase 4 closing apps and windows (and save-changes prompts), Phase 5 Gemini-vs-OCR vision benchmark, Phase 6 testing and
the double-confirmation cleanup.
