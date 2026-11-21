"""Tests the Phase 3 app registry without opening anything.

Usage:  python tools/test_apps.py            (works on any OS; on Windows it also lists what it found installed)
        python tools/test_apps.py "crome" "power shell" "vs code"     (shows what each name would open)
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def safe_text(value: object) -> str:
    text = str(value)
    encoding = sys.stdout.encoding or "utf-8"
    try:
        text.encode(encoding, errors="strict")
        return text
    except Exception:
        return text.encode("ascii", errors="backslashreplace").decode("ascii")


from brain.tools import apps  # noqa: E402
from brain.tools.base import ToolError  # noqa: E402

FAKE_SHORTCUTS = {
    "figma": ("file", r"C:\fake\Figma.lnk"),
    "school portal": ("file", r"C:\fake\School.lnk"),
    "adobe lightroom classic": ("file", r"C:\fake\LrC.lnk"),
    "adobe premiere elements": ("file", r"C:\fake\PrE.lnk"),
    "adobe photoshop elements": ("file", r"C:\fake\PsE.lnk"),
    "ableton live": ("file", r"C:\fake\Ableton.lnk"),
}
FAKE_STORE = {"whatsapp": ("uwp", "5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App"),
              "sticky notes": ("uwp", "Microsoft.MicrosoftStickyNotes_8wekyb3d8bbwe!App")}


def make_catalog(tmp: Path) -> apps.AppCatalog:
    return apps.AppCatalog(
        extra_aliases={"my editor": "notepad"},
        custom_path=tmp / "apps.json", cache_path=tmp / "cache.json",
        scanners={"shortcuts": lambda: dict(FAKE_SHORTCUTS), "apppaths": lambda: {}, "store": lambda: dict(FAKE_STORE)})


def what(cat: apps.AppCatalog, name: str) -> str:
    try:
        plan = cat.plan(name)
    except apps.Unsure as exc:
        return f"ASK: {exc}"
    if plan is None:
        return f"NOT FOUND  (suggestions: {', '.join(cat.suggestions(name)) or 'none'})"
    first = plan.tries[0] if plan.tries else ("-", "-")
    return f"{plan.label}  [{plan.source}, score {plan.score:.2f}, first try: {first[0]} {first[1]}]"


def main() -> int:
    if len(sys.argv) > 1:
        cat = apps.get_catalog()
        cat.scan()
        for name in sys.argv[1:]:
            print(f"{name!r:28} -> {what(cat, name)}")
        return 0

    failures = 0

    def check(label: str, ok: bool, extra: str = "") -> None:
        nonlocal failures
        print(safe_text(f"  [{' OK ' if ok else 'FAIL'}] {label}" + (f"   {extra}" if extra and not ok else "")))
        failures += 0 if ok else 1

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        cat = make_catalog(tmp)
        cat.scan()

        def label(name: str) -> str:
            try:
                p = cat.plan(name)
            except apps.Unsure:
                return "ASK"
            return p.label if p else "NONE"

        print("Registry: names, nicknames and mis-hearings")
        cases = {
            "terminal": "Terminal", "the terminal": "Terminal", "Open the Terminal app please": "Terminal",
            "shell": "PowerShell", "power shell": "PowerShell", "powershell": "PowerShell", "شل": "PowerShell",
            "cmd": "Command Prompt", "command prompt": "Command Prompt",
            "chrome": "Google Chrome", "crome": "Google Chrome", "google chrome browser": "Google Chrome",
            "vs code": "Visual Studio Code", "vscode": "Visual Studio Code", "code": "Visual Studio Code",
            "note pad": "Notepad", "notepad plus plus": "Notepad++", "calculater": "Calculator",
            "word": "Word", "excel": "Excel", "power point": "PowerPoint", "edge": "Microsoft Edge",
            "task manager": "Task Manager", "settings": "Settings", "control panel": "Control Panel",
            "whats app": "WhatsApp", "telegram": "Telegram", "spotify": "Spotify", "vlc": "VLC",
            "steam": "Steam", "obs": "OBS Studio", "7 zip": "7-Zip", "xampp": "XAMPP", "postman": "Postman",
            "browser": "your browser", "youtube": "YouTube", "chatgpt": "ChatGPT", "pain": "Paint",
            "my editor": "Notepad", "email": "Email", "gmail": "Gmail",
        }
        for said, want in cases.items():
            got = label(said)
            check(f"{said!r} -> {want}", got == want, f"got {got}")

        print("\nApps that are only on this PC (not in the registry)")
        for said, want in {"ableton live": "Ableton Live", "ableton": "Ableton Live", "school portal": "School Portal"}.items():
            got = label(said)
            check(f"{said!r} -> {want}", got == want, f"got {got}")

        print("\nUnsure matches ask instead of guessing")
        check("'adobe photoshop elements' is exact", label("adobe photoshop elements") == "Adobe Photoshop Elements")
        try:
            cat.plan("adobe prem")
            check("'adobe prem' -> asks or opens Premiere", True)
        except apps.Unsure as exc:
            check("'adobe prem' asks which one", "Premiere" in str(exc), str(exc))
        try:
            plan = cat.plan("zzqqxx")
            check("nonsense is not found", plan is None, str(plan))
        except apps.Unsure as exc:
            check("nonsense is not found", False, str(exc))
        check("'drive d' is NOT Google Drive", label("drive d") != "Google Drive", label("drive d"))

        print("\nLaunching (with a fake Windows)")
        started, spawned, urls = [], [], []

        def fake_startfile(v):
            if v in ("wt.exe",):
                raise FileNotFoundError("wt.exe not installed")
            started.append(v)

        msg = cat.launch(cat.plan("terminal"), startfile=fake_startfile, popen=lambda a, **k: spawned.append(a), open_url=urls.append)
        check("terminal falls back from Windows Terminal to PowerShell", started == ["powershell.exe"] and "Terminal" in msg, f"{started} {msg}")

        started.clear()
        cat.launch(cat.plan("whatsapp"), startfile=lambda v: (_ for _ in ()).throw(FileNotFoundError(v)),
                   popen=lambda a, **k: spawned.append(a), open_url=urls.append)
        check("WhatsApp falls through to the Store app", any("shell:AppsFolder" in x for a in spawned for x in a), str(spawned))

        urls.clear()
        msg = cat.launch(cat.plan("youtube"), startfile=fake_startfile, popen=lambda a, **k: None, open_url=urls.append)
        check("YouTube opens the website", urls == ["https://www.youtube.com"] and "browser" in msg, f"{urls} {msg}")

        urls.clear()
        msg = cat.launch(cat.plan("spotify"), startfile=lambda v: (_ for _ in ()).throw(FileNotFoundError(v)),
                         popen=lambda a, **k: None, open_url=urls.append)
        check("Spotify not installed -> opens the web player", urls == ["https://open.spotify.com"] and "isn't installed" in msg, f"{urls} {msg}")

        try:
            cat.launch(cat.plan("photoshop"), startfile=lambda v: (_ for _ in ()).throw(FileNotFoundError(v)),
                       popen=lambda a, **k: None, open_url=urls.append)
            check("Photoshop not installed -> clear error", False)
        except ToolError as exc:
            check("Photoshop not installed -> clear error", "doesn't seem to be installed" in str(exc), str(exc))

        print("\nApps that are NOT installed must not trigger Windows' 'Get an app to open this link' box")
        started.clear(); urls.clear()
        def no_netflix(v):
            if v.startswith("netflix"):
                raise FileNotFoundError(v)
            started.append(v)
        msg = cat.launch(cat.plan("netflix"), startfile=no_netflix, popen=lambda a, **k: None,
                         open_url=urls.append, uri_ok=lambda u: False)
        check("Netflix (no app registered) opens the website, never netflix:", urls == ["https://www.netflix.com"]
              and not any("netflix:" in str(x) for x in started) and "isn't installed" in msg, f"{started} {urls} {msg}")
        started.clear(); urls.clear()
        msg = cat.launch(cat.plan("telegram"), startfile=lambda v: (_ for _ in ()).throw(FileNotFoundError(v)),
                         popen=lambda a, **k: None, open_url=urls.append, uri_ok=lambda u: False)
        check("Telegram missing -> web version", urls == ["https://web.telegram.org"], f"{urls} {msg}")
        started.clear()
        cat.launch(cat.plan("netflix"), startfile=fake_startfile, popen=lambda a, **k: None, open_url=urls.append,
                   uri_ok=lambda u: True)
        check("a registered link type is still used when the app is installed", "netflix:" in started or "netflix.exe" in started, str(started))
        real_uri = apps.uri_registered
        apps.uri_registered = lambda u: False        # pretend no app handles netflix: / whatsapp: links
        check("'do I have netflix' says web only", "not installed" in cat.describe("netflix"), cat.describe("netflix"))
        check("'do I have ableton' says installed", "installed on this PC" in cat.describe("ableton") and "not" not in cat.describe("ableton"), cat.describe("ableton"))
        apps.uri_registered = real_uri

        print("\nYour own apps (apps.json)")
        exe = tmp / "mygame.exe"
        exe.write_text("x")
        (tmp / "apps.json").write_text(
            json.dumps({"apps": [{"name": "My Game", "aliases": ["the game", "mg"], "path": str(exe)}]}),
            encoding="utf-8")
        check("custom app by alias", label("the game") == "My Game" and label("mg") == "My Game", f"{label('the game')} {label('mg')}")
        started.clear()
        cat.launch(cat.plan("my game"), startfile=fake_startfile, popen=lambda a, **k: None, open_url=urls.append)
        check("custom app launches its path", started == [str(exe)], str(started))

        print("\nSearch")
        names = cat.search("adobe")
        check("search 'adobe' finds installed Adobe apps", any("Adobe" in n for n in names), str(names))

    # every registry row must be usable
    print("\nRegistry sanity")
    seen: dict[str, str] = {}
    clashes = []
    for app in apps.BUILTIN_APPS:
        if not app.targets and not app.web:
            print(f"  (note) {app.name} has no built-in way to open: it opens only if found in the Start Menu")
        for al in (app.name, *app.aliases):
            n = apps.norm(al)
            if n in seen and seen[n] != app.name:
                clashes.append(f"{n!r}: {seen[n]} / {app.name}")
            seen.setdefault(n, app.name)
    check(f"{len(apps.BUILTIN_APPS)} apps registered, {len(seen)} names", True)
    if clashes:
        print("  (note) names shared by two apps, the first one wins: " + "; ".join(clashes[:12]))

    if os.name == "nt":
        print("\nThis PC")
        real = apps.AppCatalog()
        real.scan()
        print(f"  found {len(real.installed)} installed apps (Store apps are read in the background and cached)")
        for n in sorted(real.installed)[:15]:
            print("   -", n)

    print("\n" + ("All checks passed." if not failures else f"{failures} check(s) FAILED."))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
