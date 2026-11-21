"""Install skills from a GitHub URL, a local folder or a .zip into skills/installed/<name>/.

A source can hold one skill (SKILL.md at its top) or many (any SKILL.md below it, e.g. skills/*/SKILL.md).
Nothing in a skill is run while installing; its scripts only run later when a task uses the skill.
"""
from __future__ import annotations

import io
import json
import re
import shutil
import tempfile
import time
import zipfile
from pathlib import Path

import httpx

from brain.tools.luhen_skills import SkillStore, _slug, parse_front_matter

MAX_BYTES = 60 * 1024 * 1024          # whole download
MAX_SKILL_BYTES = 25 * 1024 * 1024    # one installed skill folder
SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", ".github"}
_GH = re.compile(r"^https://github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?(?:/tree/([^/]+)(/.*)?)?/?$")


class InstallError(Exception):
    pass


def _sources_file(store: SkillStore) -> Path:
    return store.root / "installed" / ".sources.json"


def sources(store: SkillStore) -> dict:
    try:
        return json.loads(_sources_file(store).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _download_github(url: str, dest: Path) -> Path:
    m = _GH.match(url.strip())
    if not m:
        raise InstallError("That isn't a GitHub repository link (https://github.com/owner/repo).")
    owner, repo, ref, sub = m.group(1), m.group(2), m.group(3), (m.group(4) or "").strip("/")
    refs = [ref] if ref else ["HEAD", "main", "master"]
    last = ""
    for r in refs:
        zurl = f"https://codeload.github.com/{owner}/{repo}/zip/{'refs/heads/' + r if r not in ('HEAD',) else r}"
        try:
            with httpx.Client(follow_redirects=True, timeout=60) as c:
                resp = c.get(zurl)
            if resp.status_code == 200:
                if len(resp.content) > MAX_BYTES:
                    raise InstallError("That repository is too large to install as a skill (over 60 MB).")
                root = _unzip(resp.content, dest)
                return (root / sub) if sub else root
            last = f"HTTP {resp.status_code}"
        except httpx.HTTPError as exc:
            last = str(exc)
    raise InstallError(f"Couldn't download {owner}/{repo} from GitHub ({last}). Check the link and that the repo is public.")


def _unzip(data: bytes, dest: Path) -> Path:
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise InstallError("That file isn't a valid zip.")
    total = 0
    base = dest.resolve()
    for info in zf.infolist():
        total += info.file_size
        if total > MAX_BYTES:
            raise InstallError("The zip unpacks to more than 60 MB, which is too large for a skill.")
        target = (dest / info.filename).resolve()
        if base not in target.parents and target != base:
            raise InstallError("The zip contains unsafe paths, so I didn't install it.")
    zf.extractall(dest)
    tops = [p for p in dest.iterdir() if not p.name.startswith("__MACOSX")]
    return tops[0] if len(tops) == 1 and tops[0].is_dir() else dest


def find_skill_dirs(root: Path) -> list[Path]:
    found = []
    for p in sorted(root.rglob("SKILL.md")):
        if any(part in SKIP for part in p.relative_to(root).parts):
            continue
        if any(f in p.parents for f in found):
            continue                      # a nested example inside a skill already found
        found.append(p.parent)
    return found


def _size(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def install(store: SkillStore, source: str, replace: bool = True) -> dict:
    """Returns {"installed": [names], "skipped": [reasons]}; raises InstallError with a plain reason."""
    source = (source or "").strip().strip('"')
    if not source:
        raise InstallError("Give me a GitHub link, a folder or a .zip file.")
    target_root = store.root / "installed"
    target_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="nova-skill-") as tmp:
        tmpdir = Path(tmp)
        if source.startswith("https://github.com/"):
            root = _download_github(source, tmpdir)
        elif source.startswith(("http://", "https://")) and source.lower().split("?")[0].endswith(".zip"):
            with httpx.Client(follow_redirects=True, timeout=60) as c:
                resp = c.get(source)
            if resp.status_code != 200:
                raise InstallError(f"Couldn't download the zip (HTTP {resp.status_code}).")
            root = _unzip(resp.content, tmpdir)
        else:
            p = Path(source).expanduser()
            if p.is_file() and p.suffix.lower() == ".zip":
                root = _unzip(p.read_bytes(), tmpdir)
            elif p.is_dir():
                root = p
            elif p.is_file() and p.name == "SKILL.md":
                root = p.parent
            else:
                raise InstallError(f"I can't find '{source}'. Use a GitHub link, a folder or a .zip file.")
        if not root.exists():
            raise InstallError("That folder isn't in the repository.")
        dirs = find_skill_dirs(root)
        if not dirs:
            raise InstallError("There's no SKILL.md in that source, so it isn't a skill (Claude skill format).")
        installed, skipped = [], []
        srcs = sources(store)
        for d in dirs:
            meta, _ = parse_front_matter((d / "SKILL.md").read_text(encoding="utf-8", errors="replace"))
            name = _slug(str(meta.get("name") or d.name))
            if not meta.get("description"):
                skipped.append(f"{name}: SKILL.md has no description, so Nova couldn't tell when to use it")
                continue
            if _size(d) > MAX_SKILL_BYTES:
                skipped.append(f"{name}: larger than 25 MB")
                continue
            existing = store.get(name)
            if existing and existing.get("source") != "installed":
                skipped.append(f"{name}: a built-in or learned skill already has this name")
                continue
            dest = target_root / name
            if dest.exists():
                if not replace:
                    skipped.append(f"{name}: already installed")
                    continue
                shutil.rmtree(dest)
            shutil.copytree(d, dest, ignore=shutil.ignore_patterns(*SKIP))
            srcs[name] = {"source": source, "installed": int(time.time())}
            installed.append(name)
        _sources_file(store).write_text(json.dumps(srcs, indent=1), encoding="utf-8")
    store.reload()
    return {"installed": installed, "skipped": skipped}


def remove(store: SkillStore, name: str) -> bool:
    skill = store.get(name)
    if not skill or skill.get("source") != "installed" or not skill.get("dir"):
        return False
    shutil.rmtree(skill["dir"], ignore_errors=True)
    srcs = sources(store)
    srcs.pop(name, None)
    _sources_file(store).write_text(json.dumps(srcs, indent=1), encoding="utf-8")
    store.reload()
    return True


def listing(store: SkillStore) -> list[dict]:
    srcs = sources(store)
    out = []
    for s in sorted(store.list().values(), key=lambda s: (s["source"] != "installed", s["name"])):
        out.append({"name": s["name"], "title": s["title"], "description": s["description"][:400],
                    "source": s["source"], "enabled": s.get("enabled", True), "format": s.get("format"),
                    "files": len(store.files(s["name"])) if s.get("dir") else 0,
                    "origin": (srcs.get(s["name"]) or {}).get("source", "")})
    return out
