"""Skill library: reads .md files that contain expert instructions for the model.

A skill is a Markdown file with a title, an optional short description, and instructions.
The model finds one with `find_skill`, then loads it with `use_skill` and follows it.

Layout (Luhen compatible):
    skills/
        debugging/
            run-tests.md        # -> skill name "run-tests"
        frontend/
            react-ui.md         # -> skill name "react-ui"
        gmail-send.md           # -> skill name "gmail-send"

The top-level folder name is not used in the skill name; skills from different
sub-folders are merged, and duplicate names collide (the first one wins).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

from core.config import ROOT


def parse_front_matter(text: str) -> tuple[dict, str]:
    """Split '---\\nyaml\\n---\\nbody'. Bad YAML is ignored (the whole text is then the body)."""
    t = text.lstrip("﻿")
    if t.startswith("---"):
        end = t.find("\n---", 3)
        if end != -1:
            try:
                meta = yaml.safe_load(t[3:end]) or {}
            except yaml.YAMLError:
                meta = {}
            if isinstance(meta, dict):
                return meta, t[end + 4:].lstrip("\r\n")
    return {}, t


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9._-]+", "-", name.strip().lower()).strip("-") or "skill"


def _as_list(v) -> list[str]:
    if not v:
        return []
    if isinstance(v, str):
        return [v]
    return [str(x) for x in v] if isinstance(v, (list, tuple)) else [str(v)]


class SkillStore:
    def __init__(self, root: Path | None = None):
        self.root = Path(root) if root else ROOT / "skills"
        self._cache: dict[str, dict] | None = None
        self._ensure_scaffold()

    def _ensure_scaffold(self) -> None:
        """Create the skills folder with starter templates if it doesn't exist."""
        if self.root.exists():
            return
        self.root.mkdir(parents=True, exist_ok=True)
        
        starter_skills = {
            "debugging": {
                "debug-error.md": "# Debug Error\n\n> Systematically find and fix the root cause of an error.\n\n1. Read the full error message and stack trace.\n2. Identify the file and line number.\n3. Read the surrounding code to understand the context.\n4. Form a hypothesis about the cause.\n5. Make a small edit to test the hypothesis.\n6. Run the code again. Repeat until fixed."
            },
            "frontend": {
                "react-ui.md": "# React UI\n\n> Build clean, accessible, and responsive React components.\n\n1. Use functional components and hooks.\n2. Keep components small and focused.\n3. Use semantic HTML.\n4. Ensure WCAG AA contrast ratios.\n5. Use CSS modules or Tailwind."
            },
            "planning": {
                "task-breakdown.md": "# Task Breakdown\n\n> Break a large request into actionable steps.\n\n1. Understand the final goal.\n2. List every necessary step.\n3. Order them by dependency.\n4. Estimate the effort for each.\n5. Start with the first step."
            },
            "testing": {
                "run-tests.md": "# Run Tests\n\n> Verify code correctness.\n\n1. Identify the test command (e.g., `pytest`, `npm test`, `cargo test`).\n2. Run the test suite.\n3. If tests fail, read the failure output carefully.\n4. Fix the code, not the test (unless the test is wrong).\n5. Run tests again until green."
            },
            "gmail-send.md": "# Gmail Send\n\n> Send an email safely.\n\n1. Confirm the recipient, subject, and body.\n2. Ask the user for approval before sending.\n3. Do not send without explicit confirmation."
        }

        for folder, files in starter_skills.items():
            if folder.endswith(".md"):
                (self.root / folder).write_text(files, encoding="utf-8")
                continue
            folder_path = self.root / folder
            folder_path.mkdir(exist_ok=True)
            for name, content in files.items():
                (folder_path / name).write_text(content, encoding="utf-8")

    def _scan(self) -> dict[str, dict]:
        """Two formats: Claude-style skill folders (<dir>/SKILL.md with YAML front matter, plus scripts and
        references beside it) and plain one-file skills (<name>.md). Folder skills win name clashes."""
        skills: dict[str, dict] = {}
        if not self.root.is_dir():
            return skills
        disabled = self.disabled()
        folders: set[Path] = set()
        for path in sorted(self.root.rglob("SKILL.md")):
            rel = path.relative_to(self.root).parts
            if any(p.startswith(".") for p in rel):
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            meta, body = parse_front_matter(text)
            name = _slug(str(meta.get("name") or path.parent.name))
            folders.add(path.parent)
            if name in skills:
                continue
            title, desc = self._parse_heading(body, name)
            skills[name] = {
                "name": name, "title": str(meta.get("title") or title), "format": "folder",
                "description": " ".join(str(meta.get("description") or desc).split()),
                "path": path, "dir": path.parent, "full": text, "body": body, "meta": meta,
                "source": "installed" if rel[0] == "installed" else ("learned" if rel[0] == "learned" else "built-in"),
                "checks": _as_list(meta.get("checks") or (meta.get("nova") or {}).get("checks")),
                "roles": _as_list(meta.get("roles") or (meta.get("nova") or {}).get("roles")),
                "enabled": name not in disabled,
            }
        for path in sorted(self.root.rglob("*.md")):
            rel = path.relative_to(self.root).parts
            if any(p.startswith(".") for p in rel) or path.name == "SKILL.md":
                continue
            if any(f == path.parent or f in path.parents for f in folders):
                continue                      # a reference file inside a folder skill, not a skill of its own
            text = path.read_text(encoding="utf-8", errors="replace")
            meta, body = parse_front_matter(text)
            name = _slug(str(meta.get("name") or path.stem))
            title, description = self._parse_heading(body, name)
            skills.setdefault(name, {
                "name": name, "title": title, "format": "file",
                "description": " ".join(str(meta.get("description") or description).split()),
                "path": path, "dir": None, "full": text, "body": body, "meta": meta,
                "source": "learned" if rel[0] == "learned" else "built-in",
                "checks": _as_list(meta.get("checks")), "roles": _as_list(meta.get("roles")),
                "enabled": name not in disabled,
            })
        return skills

    # ── enabling, files and the always-loaded index ────────────────────────────────────────
    def disabled(self) -> set[str]:
        try:
            return set(json.loads((self.root / ".disabled.json").read_text(encoding="utf-8")))
        except (OSError, ValueError):
            return set()

    def set_enabled(self, name: str, on: bool) -> bool:
        if name not in self.list():
            return False
        off = self.disabled()
        (off.discard(name) if on else off.add(name))
        (self.root / ".disabled.json").write_text(json.dumps(sorted(off)), encoding="utf-8")
        self.reload()
        return True

    def enabled(self) -> dict[str, dict]:
        return {k: v for k, v in self.list().items() if v.get("enabled", True)}

    def files(self, name: str, limit: int = 60) -> list[str]:
        """Files bundled with a folder skill (scripts, references, assets), relative to its folder."""
        skill = self.get(name)
        if not skill or not skill.get("dir"):
            return []
        out = []
        for p in sorted(skill["dir"].rglob("*")):
            rel = p.relative_to(skill["dir"])
            if p.is_file() and p.name != "SKILL.md" and not any(x.startswith(".") or x in ("node_modules", "__pycache__")
                                                                for x in rel.parts):
                out.append(rel.as_posix())
                if len(out) >= limit:
                    break
        return out

    def file_path(self, name: str, rel: str) -> Path:
        """A file inside a folder skill; refuses anything that escapes the folder."""
        skill = self.get(name)
        if not skill or not skill.get("dir"):
            raise ValueError(f"'{name}' has no bundled files.")
        base = skill["dir"].resolve()
        p = (base / rel.replace("\\", "/").lstrip("/")).resolve()
        if p != base and base not in p.parents:
            raise ValueError("That path is outside the skill's folder.")
        return p

    def index_text(self, max_chars: int = 16000, desc_chars: int = 300) -> str:
        """Stage 1: one line per enabled skill (name + when to use it). ~40 tokens a skill."""
        lines = []
        for s in sorted(self.enabled().values(), key=lambda s: s["name"]):
            d = s["description"]
            lines.append(f"- {s['name']}: {d[:desc_chars] + ('…' if len(d) > desc_chars else '')}")
        text = "\n".join(lines)
        return text if len(text) <= max_chars else text[:max_chars].rsplit("\n", 1)[0] + "\n- … (more: find_skill)"

    def _parse_heading(self, text: str, name: str) -> tuple[str, str]:
        title, description = name, ""
        for line in text.splitlines()[:8]:
            m = re.match(r"^#\s+(.+?)\s*$", line)
            if m and title == name:
                title = m.group(1).strip()
                continue
            m = re.match(r"^>\s*(.+?)\s*$", line)
            if m and not description:
                description = m.group(1).strip()
                continue
            if line.strip() and not line.startswith("#"):
                if not description:
                    description = line.strip()
                break
        return title, description

    def list(self) -> dict[str, dict]:
        if self._cache is None:
            self._cache = self._scan()
        return self._cache

    def get(self, name: str) -> dict | None:
        return self.list().get(name)

    def find(self, query: str, limit: int = 5) -> list[dict]:
        q = query.lower().strip()
        if not q:
            return []
        words = re.findall(r"\w+", q)
        scored: list[tuple[int, dict]] = []
        for skill in self.enabled().values():
            haystack = (skill["name"] + " " + skill["title"] + " " + skill["description"]).lower()
            hits = sum(1 for w in words if w in haystack)
            if hits:
                scored.append((hits, skill))
        scored.sort(key=lambda t: -t[0])
        return [s for _h, s in scored[:limit]]

    def reload(self) -> None:
        self._cache = None


def discover_skills(root: Path | None = None) -> SkillStore:
    """Called once at startup and again by the skill tool after a change."""
    return SkillStore(root)