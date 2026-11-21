"""Guards that stop common model slips from turning into broken work.

* strip_line_numbers - read_file shows lines as "     12\\tcode". Models sometimes paste that view back into
  write_file / edit_file, which bakes the numbers into the file (a web page then shows "1 1 2 2 ..." everywhere).
* powershell_fix - run_shell runs Windows PowerShell 5.1, but models write bash or cmd habits
  (ls -la, rm -rf, rmdir /s /q, mkdir -p, a && b). These are rewritten to the PowerShell equivalent, and the
  rewrite is reported back so the model learns the right form.
* slow_command / clone_target - network installs and clones get a longer default timeout, and a clone that is
  stopped half way doesn't leave a broken folder behind that makes the retry fail.
"""
from __future__ import annotations

import re

# ─── pasted read_file line numbers ──────────────────────────────────────────────────────────────
_NUMBERED = re.compile(r"^( *)(\d{1,7})\t")
_PADDED = re.compile(r"^(?=[ \d]{6,7}\t) *\d+\t")
_SHOWING = re.compile(r"^\(showing lines \d+-\d+ of \d+\)\s*$")


def _strip_once(lines: list[str]) -> list[str] | None:
    body = [ln for ln in lines if not _SHOWING.match(ln)]
    real = [ln for ln in body if ln.strip()]
    if len(real) < 2:
        return None
    nums = []
    for ln in body:
        m = _NUMBERED.match(ln)
        if m:
            nums.append(int(m.group(2)))
    # read_file pads numbers to 6 places ("    12<TAB>"). Only that exact padding counts, so data that really starts
    # with numbers (a TSV with an id column: "1<TAB>Alice") is never touched. A view with some lines added by hand
    # (unnumbered) is still recognised.
    padded = sum(1 for ln in body if _PADDED.match(ln))
    if padded < 2 or padded < 0.9 * len(nums) or len(nums) < 0.5 * len(body):
        return None
    rising = sum(1 for a, b in zip(nums, nums[1:]) if b == a + 1)
    if rising < 0.8 * (len(nums) - 1):
        return None
    out = []
    for ln in body:
        m = _NUMBERED.match(ln)
        out.append(ln[m.end():] if m else ln)
    return out


def strip_line_numbers(text: str) -> tuple[str, bool]:
    """Remove read_file's 'NNNNNN<TAB>' prefixes when the whole text carries them (even twice). Returns
    (text, changed). Ordinary text, TSV files and code that only has a few numbered lines are left alone."""
    if "\t" not in text:
        return text, False
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    trailing = lines and lines[-1] == ""
    if trailing:
        lines = lines[:-1]
    changed = False
    for _ in range(3):                 # a view of a view has two prefixes
        out = _strip_once(lines)
        if out is None:
            break
        lines, changed = out, True
    if not changed:
        return text, False
    return nl.join(lines) + (nl if trailing else ""), True


# ─── bash / cmd habits in PowerShell ────────────────────────────────────────────────────────────
def _split_top(command: str, seps: tuple[str, ...]) -> list[str]:
    """Split on separators that are outside quotes, braces and parentheses. Returns [part, sep, part, sep ...]."""
    out, cur, quote, depth, i = [], [], "", 0, 0
    while i < len(command):
        ch = command[i]
        if quote:
            cur.append(ch)
            if ch == quote:
                quote = ""
            i += 1
            continue
        if ch in "'\"":
            quote = ch
        elif ch in "({":
            depth += 1
        elif ch in ")}":
            depth = max(0, depth - 1)
        if depth == 0:
            hit = next((s for s in seps if command.startswith(s, i)), None)
            if hit:
                out.append("".join(cur))
                out.append(hit)
                cur = []
                i += len(hit)
                continue
        cur.append(ch)
        i += 1
    out.append("".join(cur))
    return out


def _quote(arg: str) -> str:
    if re.fullmatch(r"[\w.\-\\/:~*$]+", arg):
        return arg
    return "'" + arg.strip("'\"").replace("'", "''") + "'"


def _rewrite_simple(seg: str) -> str:
    """One command (no ; && ||). Rewrites the common bash/cmd forms PowerShell rejects."""
    lead = seg[: len(seg) - len(seg.lstrip())]
    body = seg.strip()
    if not body:
        return seg
    words = body.split()
    cmd = words[0].lower()
    flags = [w for w in words[1:] if re.fullmatch(r"-[a-zA-Z]+|/[a-zA-Z]", w)]
    args = [w for w in words[1:] if w not in flags]
    letters = "".join(f.lstrip("-/").lower() for f in flags)

    def join(*parts: str) -> str:
        return lead + " ".join(p for p in parts if p)

    paths = " ".join(_quote(a) for a in args)
    if cmd in ("ls", "dir") and flags and all(re.fullmatch(r"-[lahtrRS1]+|/[bsaw]", f) for f in flags):
        rec = "-Recurse " if ("r" in letters and cmd == "ls" and "R" in "".join(flags)) or "/s" in [f.lower() for f in flags] else ""
        name = "-Name " if "/b" in [f.lower() for f in flags] else ""
        return join("Get-ChildItem", f"-Force {rec}{name}".strip(), paths)
    if cmd in ("rm", "rmdir", "rd", "del", "erase") and flags:
        recursive = any(f.lower() in ("/s",) for f in flags) or ("r" in letters and cmd == "rm")
        return join("Remove-Item", "-Recurse -Force" if recursive else "-Force", ", ".join(_quote(a) for a in args))
    if cmd == "mkdir" and "-p" in flags:
        return join("New-Item -ItemType Directory -Force -Path", paths, "| Out-Null")
    if cmd == "touch" and args:
        return lead + "; ".join(f"if (-not (Test-Path {_quote(a)})) {{ New-Item -ItemType File -Path {_quote(a)} | Out-Null }}"
                                for a in args)
    if cmd in ("cp", "copy") and flags and cmd == "cp":
        return join("Copy-Item", "-Recurse -Force" if "r" in letters.lower() else "-Force", paths)
    if cmd == "mv" and flags:
        return join("Move-Item -Force", paths)
    if cmd in ("head", "tail") and len(words) >= 2:
        m = re.match(r"^(?:head|tail)\s+(?:-n\s*|-)(\d+)\s+(.+)$", body, re.I)
        if m:
            opt = "-TotalCount" if cmd == "head" else "-Tail"
            return join("Get-Content", _quote(m.group(2).strip()), opt, m.group(1))
    if cmd == "which" and args:
        return join(f"(Get-Command {_quote(args[0])} -ErrorAction Stop).Source")
    if cmd == "export":
        m = re.match(r"^export\s+([A-Za-z_]\w*)=(.*)$", body)
        if m:
            return lead + f"$env:{m.group(1)} = {_quote(m.group(2)) if m.group(2) else chr(39) * 2}"
    return seg


def powershell_fix(command: str) -> tuple[str, list[str]]:
    """Rewrite bash/cmd habits into Windows PowerShell 5.1. Returns (new_command, notes). Unchanged commands
    return ([], the same string)."""
    notes: list[str] = []
    parts = _split_top(command, ("&&", "||", ";"))
    # simple commands first
    for i in range(0, len(parts), 2):
        new = _rewrite_simple(parts[i])
        if new != parts[i]:
            notes.append(f"`{parts[i].strip()}` -> `{new.strip()}`")
            parts[i] = new
    if "&&" not in parts and "||" not in parts:
        return "".join(parts), notes
    # PowerShell 5.1 has no && / ||: chain with $? so later steps only run when earlier ones succeeded
    out = parts[0].strip()
    i = 1
    while i < len(parts):
        sep, nxt = parts[i], parts[i + 1].strip() if i + 1 < len(parts) else ""
        if sep == ";":
            out = f"{out}; {nxt}"
        elif sep == "&&":
            out = f"{out}; if ($?) {{ {nxt} }}" if nxt else out
        else:
            out = f"{out}; if (-not $?) {{ {nxt} }}" if nxt else out
        i += 2
    notes.append("`&&`/`||` -> `; if ($?) { ... }` (Windows PowerShell 5.1 has no && or ||)")
    return out, notes


# ─── slow commands and clones ───────────────────────────────────────────────────────────────────
SLOW = re.compile(r"\b(git\s+(clone|fetch|pull|submodule)|npm\s+(i|install|ci|create|init)\b|npx\s|pnpm\s+(i|install|add|dlx|create)|"
                  r"yarn(\s+(install|add|create))?\b|bun\s+(i|install|add|create)|pip3?\s+install|python\s+-m\s+pip\s+install|"
                  r"uv\s+(pip|sync|add)|poetry\s+install|cargo\s+(build|install)|go\s+(build|get|mod)|winget\s+install|"
                  r"choco\s+install|playwright\s+install|docker\s+(build|pull)|dotnet\s+(restore|build))", re.I)


def slow_command(command: str) -> bool:
    return bool(SLOW.search(command))


def clone_target(command: str) -> str | None:
    """The folder `git clone URL [dir]` will create, when the command is a single clone."""
    m = re.search(r"\bgit\s+clone\s+(.+)$", command.strip(), re.I)
    if not m or re.search(r"[;&|]", m.group(1)):
        return None
    words = [w.strip("'\"") for w in m.group(1).split()]
    pos, skip = [], False
    for w in words:
        if skip:
            skip = False
            continue
        if w.startswith("-"):
            if w in ("--depth", "-b", "--branch", "-o", "--origin", "--filter", "-c", "--config", "--reference", "-j", "--jobs"):
                skip = True
            continue
        pos.append(w)
    if not pos:
        return None
    if len(pos) >= 2:
        return pos[1]
    name = re.sub(r"\.git$", "", pos[0].rstrip("/\\").replace("\\", "/").split("/")[-1].split(":")[-1])
    return name or None


# ─── text the model hands to write_file ─────────────────────────────────────────────────────────
_MOJIBAKE = re.compile("Ã[\u0080-\u00bf]|Â[\u00a0-\u00bf]|â€[\u0080-\u00bf\u2018-\u203a\u20ac]")


def clean_written_text(text: str) -> tuple[str, list[str]]:
    """Fix what models get wrong when writing a file: pasted read_file line numbers, a leading byte-order mark,
    and UTF-8 that went through cp1252 ("Â·", "â€”"). Returns (text, notes)."""
    notes = []
    text, numbered = strip_line_numbers(text)
    if numbered:
        notes.append("removed read_file line numbers that were pasted into the content")
    if text.startswith("\ufeff"):
        text = text[1:]
        notes.append("dropped a byte-order mark")
    if _MOJIBAKE.search(text):
        try:
            fixed = text.encode("cp1252").decode("utf-8")
            if not _MOJIBAKE.search(fixed):
                text = fixed
                notes.append("repaired garbled characters (UTF-8 read as cp1252)")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return text, notes


# ─── "workspace/..." paths typed from inside the workspace ──────────────────────────────────────
def workspace_prefix_fix(command: str, cwd, workspace) -> tuple[str, bool]:
    """run_shell already starts in the workspace, so `python workspace/app.py` looks for workspace/workspace/app.py.
    Drop the extra 'workspace/' when the command runs in the workspace and there is no such sub-folder."""
    from pathlib import Path
    try:
        cwd, workspace = Path(cwd).resolve(), Path(workspace).resolve()
    except OSError:
        return command, False
    if cwd != workspace or (workspace / workspace.name).exists():
        return command, False
    name = re.escape(workspace.name)
    rx = re.compile(r"""(^|[\s"'=(,])(?:\.[\\/])?""" + name + r"""[\\/](?=[^\s\\/])""", re.IGNORECASE)
    new = rx.sub(lambda m: m.group(1), command)
    return new, new != command
