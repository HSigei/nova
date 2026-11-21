"""Memory beyond facts: global lessons learned from mistakes, and a map of each project.

Lessons: after a turn where checks failed, the critic rejected the work, or the task moved up a model,
Nova writes one or two general "When X, do Y" rules. The relevant ones go into later prompts.
Project maps: a compact picture of a project (stack, layout, how to run and test it), rebuilt only
when the project changes, so Nova doesn't re-explore the same folder every time.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from pathlib import Path

_WORD = re.compile(r"[a-z][a-z0-9_+#.-]{2,}")
_STOP = set("the and for with that this from into your you are was were when then than have has had not but "
            "use using used make made file files code page run runs work task tasks just only also each every "
            "about after before what which while will would should could there their them they its it's".split())


def _words(text: str) -> set[str]:
    return {w.rstrip(".") for w in _WORD.findall((text or "").lower()) if w not in _STOP}


class LessonStore:
    def __init__(self, path: Path, max_items: int = 300):
        self.path = Path(path)
        self.max_items = max_items
        self._lock = threading.Lock()
        try:
            self.items: list[dict] = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.items = []

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.items, indent=1, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)

    def add(self, text: str, source: str = "auto", context: str = "") -> dict | None:
        text = " ".join((text or "").split()).strip(" -*")
        if len(text) < 15 or len(text) > 400:
            return None
        with self._lock:
            new = _words(text)
            for it in self.items:                  # near-duplicate: strengthen the old one instead
                old = _words(it["text"])
                if new and old and len(new & old) / max(1, len(new | old)) >= 0.6:
                    it["hits"] = it.get("hits", 1) + 1
                    it["updated"] = int(time.time())
                    self._save()
                    return it
            item = {"id": hashlib.sha1(f"{text}{time.time()}".encode()).hexdigest()[:10], "text": text,
                    "source": source, "context": context[:200], "hits": 1, "used": 0,
                    "created": int(time.time()), "updated": int(time.time())}
            self.items.append(item)
            if len(self.items) > self.max_items:   # keep the most confirmed and the newest
                self.items.sort(key=lambda i: (i.get("hits", 1), i["updated"]), reverse=True)
                self.items = self.items[: self.max_items]
            self._save()
            return item

    def delete(self, lid: str) -> bool:
        with self._lock:
            n = len(self.items)
            self.items = [i for i in self.items if i["id"] != lid]
            if len(self.items) != n:
                self._save()
                return True
            return False

    def relevant(self, query: str, limit: int = 6) -> list[dict]:
        q = _words(query)
        if not q:
            return []
        scored = []
        for it in self.items:
            w = _words(it["text"] + " " + it.get("context", ""))
            overlap = len(q & w)
            if overlap:
                scored.append((overlap + 0.3 * min(it.get("hits", 1), 5), it))
        scored.sort(key=lambda s: s[0], reverse=True)
        picked = [it for score, it in scored[:limit] if score >= 1.3]
        if picked:
            with self._lock:
                for it in picked:
                    it["used"] = it.get("used", 0) + 1
                self._save()
        return picked

    def prompt_block(self, query: str, limit: int = 6) -> str:
        found = self.relevant(query, limit)
        if not found:
            return ""
        return ("\n\n# Lessons from earlier work (learned from real mistakes; follow them)\n"
                + "\n".join(f"- {i['text']}" for i in found))


LESSON_PROMPT = """You review one run of an AI agent and write lessons for next time.

The user asked: {request}

What went wrong during the run:
{problems}

Steps it took (most recent last):
{steps}

Write at most 2 lessons that would have prevented these problems on ANY similar future task. Each lesson is one
line starting with "When", saying the situation and exactly what to do, e.g. "When a Hallmark page needs images,
run theme.mjs photos before writing HTML, not after." No lessons about this specific project's names. If the
problems were bad luck (network, out of credit) rather than a mistake, reply NONE."""


def parse_lessons(reply: str) -> list[str]:
    if not reply or reply.strip().upper().startswith("NONE"):
        return []
    out = []
    for line in reply.splitlines():
        line = line.strip().lstrip("-*0123456789. ").strip()
        if line.lower().startswith("when ") and 20 <= len(line) <= 400:
            out.append(line)
    return out[:2]


# ─── project maps ────────────────────────────────────────────────────────────────────────────
MARKERS = {
    "manage.py": "Django", "pyproject.toml": "Python", "requirements.txt": "Python", "setup.py": "Python",
    "package.json": "Node", "vite.config.ts": "Vite", "vite.config.js": "Vite", "next.config.js": "Next.js",
    "Cargo.toml": "Rust", "go.mod": "Go", "pom.xml": "Java/Maven", "build.gradle": "Java/Gradle",
    "composer.json": "PHP", "Gemfile": "Ruby", "index.html": "static web", "SKILL.md": "Claude skill",
    "Dockerfile": "Docker", "pytest.ini": "pytest", "tsconfig.json": "TypeScript",
}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", ".idea", ".vscode",
             "target", ".mypy_cache", ".pytest_cache", "coverage", ".nova"}


def is_project(folder: Path) -> bool:
    try:
        return (any((folder / m).exists() for m in MARKERS) or (folder / ".git").exists()
                or any(folder.glob("test_*.py")))
    except OSError:
        return False


def find_project(path: Path, workspace: Path) -> Path | None:
    """The nearest folder at or above path (inside the workspace) that looks like a project."""
    try:
        p = Path(path).resolve()
        ws = Path(workspace).resolve()
    except OSError:
        return None
    if p.is_file():
        p = p.parent
    while True:
        if is_project(p):
            return p
        if p == ws or ws not in p.parents:
            return None
        p = p.parent


def _signature(folder: Path, limit: int = 3000) -> str:
    h = hashlib.sha1()
    n = 0
    for p in sorted(folder.rglob("*")):
        if any(part in SKIP_DIRS for part in p.relative_to(folder).parts):
            continue
        n += 1
        if n > limit:
            break
        try:
            h.update(f"{p.relative_to(folder)}|{p.stat().st_mtime_ns if p.is_file() else 0}".encode())
        except OSError:
            continue
    return h.hexdigest()


def build_map(folder: Path, max_lines: int = 60) -> dict:
    folder = Path(folder).resolve()
    stack = sorted({v for k, v in MARKERS.items() if (folder / k).exists()})
    tree: list[str] = []

    def walk(d: Path, depth: int):
        if len(tree) >= max_lines or depth > 3:
            return
        try:
            kids = sorted(d.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
        except OSError:
            return
        files = [k for k in kids if k.is_file()]
        for k in kids:
            if k.is_dir() and k.name not in SKIP_DIRS and not k.name.startswith("."):
                tree.append("  " * depth + k.name + "/")
                walk(k, depth + 1)
        shown = files[:12]
        for f in shown:
            if len(tree) >= max_lines:
                return
            tree.append("  " * depth + f.name)
        if len(files) > len(shown):
            tree.append("  " * depth + f"... {len(files) - len(shown)} more files")

    walk(folder, 0)
    commands = []
    if (folder / "manage.py").exists():
        commands += ["python manage.py runserver", "python manage.py test"]
    if (folder / "package.json").exists():
        try:
            scripts = json.loads((folder / "package.json").read_text(encoding="utf-8")).get("scripts") or {}
            commands += [f"npm run {k}" for k in list(scripts)[:6]]
        except (OSError, ValueError):
            pass
    if any((folder / f).exists() for f in ("pytest.ini", "conftest.py")) or list(folder.glob("test_*.py")) or (folder / "tests").is_dir():
        commands.append("python -m pytest -q")
    readme = ""
    for name in ("README.md", "readme.md", "README.txt", "NOVA.md"):
        p = folder / name
        if p.is_file():
            readme = " ".join(p.read_text(encoding="utf-8", errors="replace").split())[:500]
            break
    return {"path": str(folder), "stack": stack, "tree": tree, "commands": commands, "readme": readme,
            "signature": _signature(folder), "built": int(time.time())}


class ProjectMaps:
    def __init__(self, folder: Path):
        self.folder = Path(folder)

    def _file(self, project: Path) -> Path:
        return self.folder / (hashlib.sha1(str(Path(project).resolve()).lower().encode()).hexdigest()[:16] + ".json")

    def get(self, project: Path, refresh: bool = False) -> dict:
        f = self._file(project)
        cached = None
        try:
            cached = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
        if cached and not refresh and cached.get("signature") == _signature(Path(project)):
            return cached
        m = build_map(Path(project))
        if cached:
            m["notes"] = cached.get("notes", [])
        self.folder.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")
        return m

    def note(self, project: Path, text: str) -> None:
        m = self.get(project)
        notes = [n for n in m.get("notes", []) if n != text] + [text]
        m["notes"] = notes[-15:]
        self._file(project).write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")

    @staticmethod
    def render(m: dict) -> str:
        parts = [f"Project: {m['path']}" + (f"  (stack: {', '.join(m['stack'])})" if m.get("stack") else "")]
        if m.get("readme"):
            parts.append("About: " + m["readme"][:300])
        if m.get("commands"):
            parts.append("Commands: " + "; ".join(m["commands"]))
        if m.get("tree"):
            parts.append("Layout:\n" + "\n".join(m["tree"]))
        if m.get("notes"):
            parts.append("What worked here before:\n" + "\n".join(f"- {n}" for n in m["notes"]))
        return "\n".join(parts)
