"""Tests Phase 4 (closing apps and windows) with a FAKE Windows. Nothing on your PC is closed.

Usage:  python tools/test_close.py          (works on any OS)

It checks the matching ("close powershell", "crome", "this partial"), the save-changes questions
(save / don't save / cancel), force close, tray apps, "close all N windows?", and that the runner asks the
yes/no questions in the right order. The real Windows calls (brain/tools/windows.py -> RealBackend) can only be
tried on a Windows PC: say "open notepad", type something, then "close notepad".
"""
from __future__ import annotations

import asyncio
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


from brain import fastpath  # noqa: E402
from brain.actions import ActionRunner  # noqa: E402
from brain.tools import apps, windows  # noqa: E402
from brain.tools.base import NeedsChoice, Registry, Tool, ToolError  # noqa: E402
from brain.tools.windows import Closer, Dialog, Win  # noqa: E402


class FakeBackend:
    """A tiny pretend Windows. behaviour per window: closes | save | save_as | stuck | hung | unknown | tray | tabs"""

    def __init__(self):
        self.wins: list[Win] = []
        self.behaviour: dict[int, str] = {}
        self.dialogs_open: dict[int, Dialog] = {}
        self.owner: dict[int, int] = {}              # dialog hwnd -> window hwnd
        self.alive_pids: set[int] = set()
        self.fg = 0
        self.log: list[str] = []
        self.protected_pids: set[int] = set()
        self._next = 100

    def add(self, exe, title, behaviour="closes", cls="", pid=None) -> Win:
        self._next += 1
        pid = pid or self._next * 10
        w = Win(self._next, pid, exe, title, cls, 0, pid in self.protected_pids)
        self.wins.append(w)
        self.behaviour[w.hwnd] = behaviour
        self.alive_pids.add(pid)
        self.fg = self.fg or w.hwnd
        return w

    # -- Backend interface
    def windows(self): return [Win(w.hwnd, w.pid, w.exe, w.title, w.cls, w.real_pid, w.pid in self.protected_pids) for w in self.wins]
    def foreground(self): return self.fg
    def exists(self, hwnd): return any(w.hwnd == hwnd for w in self.wins)
    def hung(self, hwnd): return self.behaviour.get(hwnd) == "hung"
    def exe_of(self, pid): return next((w.exe for w in self.wins if w.pid == pid), "spotify" if pid in self.alive_pids else "")
    def own_pids(self): return set(self.protected_pids)
    def alive(self, pid): return pid in self.alive_pids
    def close_alt(self, hwnd): self.log.append(f"alt:{hwnd}")

    def _remove(self, hwnd, kill_process=True):
        w = next((x for x in self.wins if x.hwnd == hwnd), None)
        if w:
            self.wins.remove(w)
            if kill_process and self.behaviour.get(hwnd) != "tray":
                self.alive_pids.discard(w.pid)

    def post_close(self, hwnd):
        self.log.append(f"close:{hwnd}")
        b = self.behaviour.get(hwnd)
        if hwnd in self.dialogs_open:
            return
        if b in ("closes", "tray"):
            self._remove(hwnd)
        elif b in ("save", "save_as", "tabs"):
            if b == "tabs":
                self.owner[5000 + hwnd] = hwnd
                self.dialogs_open[hwnd] = Dialog(5000 + hwnd, "Windows Terminal", "Close all tabs?", ["Close all tabs", "Cancel"],
                                                 "win32", *windows.classify_dialog("Windows Terminal", "Close all tabs?", ["Close all tabs", "Cancel"]))
            else:
                btns = ["Save", "Don't save", "Cancel"]
                kind, roles = windows.classify_dialog("Notepad", "Do you want to save changes to Untitled?", btns)
                self.owner[5000 + hwnd] = hwnd
                self.dialogs_open[hwnd] = Dialog(5000 + hwnd, "Notepad", "Do you want to save changes to Untitled?", btns, "win32", kind, roles)
        elif b == "unknown":
            self.owner[5000 + hwnd] = hwnd
            self.dialogs_open[hwnd] = Dialog(5000 + hwnd, "Something", "Are you sure?", ["OK"], "win32", "other", {})

    def dialogs(self, win):
        d = self.dialogs_open.get(win.hwnd)
        return [d] if d else []

    def uia_dialog(self, win): return None

    def click(self, dlg, role):
        hwnd = self.owner.get(dlg.hwnd, dlg.hwnd)
        self.log.append(f"click:{role}")
        if role not in dlg.roles:
            return False
        if role == "cancel":
            self.dialogs_open.pop(hwnd, None)
        elif role == "save" and self.behaviour.get(hwnd) == "save_as":
            self.owner[6000 + hwnd] = hwnd
            self.dialogs_open[hwnd] = Dialog(6000 + hwnd, "Save As", "File name:", ["Save", "Cancel"], "win32", "other", {})
        else:
            self.dialogs_open.pop(hwnd, None)
            self._remove(hwnd)
        return True

    def kill_tree(self, pid):
        self.log.append(f"kill:{pid}")
        for w in [x for x in self.wins if x.pid == pid]:
            self.wins.remove(w)
        self.alive_pids.discard(pid)
        return True


def make(tmp: Path):
    cat = apps.AppCatalog(custom_path=tmp / "apps.json", cache_path=tmp / "cache.json",
                          scanners={"shortcuts": lambda: {}, "apppaths": lambda: {}, "store": lambda: {}})
    fb = FakeBackend()
    clock = [0.0]

    def sleep(s): clock[0] += s
    def now(): return clock[0]
    return fb, Closer(fb, cat, {"close_wait": 3.0}, sleep=sleep, clock=now)


async def run_with(closer: Closer, tool_name: str, args: dict, answers: list):
    """Runs a tool through the REAL ActionRunner; `answers` are the yes/no replies, in order. Returns (outcome, questions)."""
    asked: list[str] = []
    env = type("Env", (), {"closer": closer, "cfg": closer.cfg})()
    handlers = {"close_app": lambda a, e: closer.close_app(str(a.get("name", "")), a),
                "close_window": lambda a, e: closer.close_window(str(a.get("title", "")), a),
                "list_windows": lambda a, e: closer.list_open()}
    tools = [Tool(n, n, {"name": {"type": "string"}, "title": {"type": "string"}}, [], h, "apps") for n, h in handlers.items()]
    cfg = {"tools": {"permissions": {}, "workspace": "workspace"}}
    runner = ActionRunner.__new__(ActionRunner)
    runner.cfg, runner.registry, runner.env = cfg["tools"], Registry(tools), env
    from concurrent.futures import ThreadPoolExecutor
    runner.pool = ThreadPoolExecutor(1)
    runner.audit_path = Path(tempfile.gettempdir()) / "nova_test_actions.log"
    runner._search_ok_until = runner._search_no_until = 0.0
    runner._search_pending = None
    it = iter(answers)

    async def confirm(summary, tool):
        asked.append(summary)
        return next(it, False)

    async def notify(_e): return True
    out = await runner.run(tool_name, args, turn=1, taint={}, confirm=confirm, notify=notify)
    return out, asked


def main() -> int:
    failures = 0

    def check(label: str, ok: bool, extra: str = "") -> None:
        nonlocal failures
        print(safe_text(("  ok   " if ok else "  FAIL ") + label + (f"   [{extra}]" if (extra and not ok) else "")))
        failures += 0 if ok else 1

    def go(closer, tool, args, answers=()):
        return asyncio.run(run_with(closer, tool, args, list(answers)))

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)

        print("Matching and plain closing")
        fb, c = make(tmp)
        fb.add("notepad", "Untitled - Notepad")
        fb.add("chrome", "Google - Google Chrome")
        out, q = go(c, "close_app", {"name": "notepad"})
        check("close notepad", out.ok and "Closed Notepad" in out.text and not q, out.text)
        check("chrome is untouched", any(w.exe == "chrome" for w in fb.wins))
        out, q = go(c, "close_app", {"name": "crome"})
        check("mis-heard 'crome' closes Chrome", out.ok and "Chrome" in out.text, out.text)

        fb, c = make(tmp)
        fb.add("conhost", "Windows PowerShell", cls="ConsoleWindowClass")
        fb.add("notepad", "Untitled - Notepad")
        for name in ("powershell", "power shell", "shell", "terminal", "شل"):
            fb2, c2 = make(tmp)
            fb2.add("conhost", "Windows PowerShell", cls="ConsoleWindowClass")
            fb2.add("notepad", "Untitled - Notepad")
            out, q = go(c2, "close_app", {"name": name})
            check(f"'{name}' closes the PowerShell window only", out.ok and [w.exe for w in fb2.wins] == ["notepad"], out.text)

        fb, c = make(tmp)
        fb.add("conhost", "Windows PowerShell")
        fb.add("conhost", "Command Prompt")
        out, q = go(c, "close_app", {"name": "terminal"})
        check("'terminal' closes both console windows", out.ok and not fb.wins, out.text)
        fb, c = make(tmp)
        fb.add("conhost", "Windows PowerShell")
        fb.add("conhost", "Command Prompt")
        out, q = go(c, "close_app", {"name": "powershell"})
        check("'powershell' leaves cmd alone", out.ok and [w.title for w in fb.wins] == ["Command Prompt"], out.text)

        fb, c = make(tmp)
        out, q = go(c, "close_app", {"name": "photoshop"})
        check("not open -> clear message", not out.ok and "couldn't find an open window" in out.text, out.text)
        out, q = go(c, "close_app", {"name": "everything"})
        check("'everything' is refused", not out.ok and "everything at once" in out.text, out.text)

        print("Several windows")
        fb, c = make(tmp)
        for i in range(2):
            fb.add("notepad", f"doc{i} - Notepad")
        out, q = go(c, "close_app", {"name": "notepad"})
        check("2 windows: no question, both closed", out.ok and not q and not fb.wins and "all 2" in out.text, out.text)
        fb, c = make(tmp)
        for i in range(4):
            fb.add("notepad", f"doc{i} - Notepad")
        out, q = go(c, "close_app", {"name": "notepad"}, [True])
        check("4 windows: asks once, yes closes all", out.ok and len(q) == 1 and "4 Notepad" in q[0] and not fb.wins, (out.text, q))
        fb, c = make(tmp)
        for i in range(4):
            fb.add("notepad", f"doc{i} - Notepad")
        out, q = go(c, "close_app", {"name": "notepad"}, [False])
        check("4 windows: no leaves them open", len(fb.wins) == 4 and "left your Notepad windows open" in out.text, out.text)
        fb, c = make(tmp)
        fb.add("notepad", "a - Notepad")
        fb.add("chrome", "x - Google Chrome")
        out, q = go(c, "close_app", {"name": "chrome and notepad"})
        check("'chrome and notepad' closes both", out.ok and not fb.wins and "Chrome" in out.text and "Notepad" in out.text, out.text)

        print("Save-changes box")
        for answers, expect_open, word in (([True], False, "Saved"), ([False, True], False, "without saving"),
                                           ([False, False], True, "left Notepad open")):
            fb, c = make(tmp)
            fb.add("notepad", "Untitled - Notepad", "save")
            out, q = go(c, "close_app", {"name": "notepad"}, answers)
            check(f"answers {answers}: {word}", out.ok and bool(fb.wins) == expect_open and word in out.text, (out.text, q))
        fb, c = make(tmp)
        fb.add("notepad", "Untitled - Notepad", "save")
        out, q = go(c, "close_app", {"name": "notepad"}, [False, True])
        check("the two questions are in the right order", q[0].startswith("Notepad has unsaved changes") and
              q[1].startswith("Close Notepad without saving"), q)
        check("clicked Don't save only after 'yes' to the second", [x for x in fb.log if x.startswith("click")] == ["click:discard"], fb.log)
        fb, c = make(tmp)
        fb.add("notepad", "Untitled - Notepad", "save")
        out, q = go(c, "close_app", {"name": "notepad"}, [])
        check("silence (timeout) never discards: leaves it open", bool(fb.wins) and [x for x in fb.log if x.startswith("click")] == ["click:cancel"], fb.log)
        fb, c = make(tmp)
        fb.add("notepad", "Untitled - Notepad", "save_as")
        out, q = go(c, "close_app", {"name": "notepad"}, [True])
        check("Save for a new file: tells the user the Save As box needs a name", "file name" in out.text, out.text)
        fb, c = make(tmp)
        fb.add("windowsterminal", "Windows Terminal", "tabs")
        out, q = go(c, "close_app", {"name": "terminal"})
        check("a box that isn't a save box is not clicked", not any(x.startswith("click") for x in fb.log) and bool(fb.wins), (out.text, fb.log))
        fb, c = make(tmp)
        a = fb.add("notepad", "a - Notepad", "save")
        b = fb.add("notepad", "b - Notepad", "save")
        out, q = go(c, "close_app", {"name": "notepad"}, [True, False, True])
        check("two windows with their own save boxes: 2 separate questions", len(q) == 3 and not fb.wins, (q, out.text))

        print("Stuck apps and force close")
        fb, c = make(tmp)
        fb.add("calculatorapp", "Calculator", "stuck")
        out, q = go(c, "close_app", {"name": "calculator"}, [True])
        check("stuck: asks, yes force closes", out.ok and "Force closed" in out.text and not fb.wins and "Force close" in q[0], (out.text, q))
        fb, c = make(tmp)
        fb.add("calculatorapp", "Calculator", "hung")
        out, q = go(c, "close_app", {"name": "calculator"}, [False])
        check("not responding: no -> stays open, nothing killed", bool(fb.wins) and not any(x.startswith("kill") for x in fb.log) and "isn't responding" in q[0], (out.text, q, fb.log))
        fb, c = make(tmp)
        fb.add("explorer", "Downloads", "stuck", cls="CabinetWClass")
        out, q = go(c, "close_app", {"name": "file explorer"}, [True])
        check("never force-kills Explorer", not any(x.startswith("kill") for x in fb.log), fb.log)

        print("Protected windows")
        fb, c = make(tmp)
        fb.protected_pids = {5000}
        fb.add("python", "Nova", "closes", pid=5000)
        fb.add("notepad", "a - Notepad")
        out, q = go(c, "close_app", {"name": "nova"})
        check("Nova's own window is never closed", any(w.exe == "python" for w in fb.wins), out.text)
        fb, c = make(tmp)
        fb.protected_pids = {5001}
        fb.add("windowsterminal", "Windows PowerShell", "closes", pid=5001)
        out, q = go(c, "close_app", {"name": "powershell"})
        check("the terminal Nova runs in is never closed", bool(fb.wins) and "running in" in out.text, out.text)

        print("This / the front window")
        fb, c = make(tmp)
        fb.add("notepad", "a - Notepad")
        ps = fb.add("conhost", "Windows PowerShell")
        fb.fg = ps.hwnd
        out, q = go(c, "close_window", {"title": "this window"})
        check("'close this window' closes the one in front", out.ok and [w.exe for w in fb.wins] == ["notepad"] and not q, (out.text, q))
        fb, c = make(tmp)
        fb.add("notepad", "a - Notepad")
        ps = fb.add("conhost", "Windows PowerShell")
        fb.fg = ps.hwnd
        out, q = go(c, "close_app", {"name": "this partial"}, [True])
        check("'close this partial' (mis-heard) checks first", len(q) == 1 and "PowerShell" in q[0] and [w.exe for w in fb.wins] == ["notepad"], (out.text, q))
        fb, c = make(tmp)
        n = fb.add("notepad", "a - Notepad")
        out, q = go(c, "close_window", {"title": ""}, [False])
        check("a bare 'close' asks first, and 'no' closes nothing", len(q) == 1 and bool(fb.wins), (out.text, q))
        fb, c = make(tmp)
        fb.add("notepad", "Budget 2026 - Notepad")
        fb.add("notepad", "Notes - Notepad")
        out, q = go(c, "close_window", {"title": "budget"})
        check("close_window by title closes only that window", out.ok and [w.title for w in fb.wins] == ["Notes - Notepad"], out.text)

        print("Apps that stay in the tray")
        fb, c = make(tmp)
        fb.add("spotify", "Spotify Free", "tray")
        out, q = go(c, "close_app", {"name": "spotify"}, [True])
        check("tray app: asks to quit completely, yes kills it", len(q) == 1 and "background" in q[0] and "Quit Spotify" in out.text and any(x.startswith("kill") for x in fb.log), (out.text, q, fb.log))
        fb, c = make(tmp)
        fb.add("spotify", "Spotify Free", "tray")
        out, q = go(c, "close_app", {"name": "spotify"}, [False])
        check("tray app: no leaves it running", "keeps running" in out.text and not any(x.startswith("kill") for x in fb.log), (out.text, fb.log))
        fb, c = make(tmp)
        c.cfg["close_background"] = "leave"
        fb.add("spotify", "Spotify Free", "tray")
        out, q = go(c, "close_app", {"name": "spotify"})
        check("close_background=leave: no question", not q and out.ok, (out.text, q))

        print("Listing")
        fb, c = make(tmp)
        fb.add("chrome", "a - Google Chrome")
        fb.add("chrome", "b - Google Chrome")
        fb.add("notepad", "n - Notepad")
        out, q = go(c, "list_windows", {})
        check("list_windows names apps, not titles", "Chrome (2 windows)" in out.text and "Notepad" in out.text and "Untitled" not in out.text, out.text)

        print("A model cannot skip the questions")
        fb, c = make(tmp)
        fb.add("notepad", "Untitled - Notepad", "save")
        w = fb.wins[0]
        out, q = go(c, "close_app", {"name": "notepad", "_decisions": {str(w.hwnd): "discard"}}, [False, False])
        check("private '_decisions' from a model are ignored", len(q) == 2 and bool(fb.wins), (out.text, q))

    print("Voice and typed shortcuts")
    cases = {
        "close chrome": ("close_app", {"name": "chrome"}),
        "close the terminal": ("close_app", {"name": "terminal"}),
        "quit notepad": ("close_app", {"name": "notepad"}),
        "close chrome and notepad": ("close_app", {"name": "chrome and notepad"}),
        "funga chrome": ("close_app", {"name": "chrome"}),
        "close this window": ("close_window", {"title": "this window"}),
        "close it": ("close_window", {"title": "it"}),
        "close this": ("close_window", {"title": "this"}),
        "close": ("close_window", {"title": ""}),
        "close the window called budget": ("close_window", {"title": "budget"}),
        "what apps are open": ("list_windows", {}),
    }
    for text, (tool, args) in cases.items():
        m = fastpath.match(text, "Nova")
        check(f"'{text}' -> {tool}", m is not None and m.tool == tool and m.args == args, (m.tool, m.args) if m else None)
    for text in ("close the door", "close a file", "what does close mean in python"):
        check(f"'{text}' is not a command", fastpath.match(text, "Nova") is None)

    print(f"\n{'All good.' if not failures else f'{failures} check(s) FAILED.'}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
