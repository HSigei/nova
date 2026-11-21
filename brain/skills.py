"""Nova's original fast-path skills (text commands -> steps)."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

# Tools that a skill step is allowed to call.
ALLOWED = {
    "open_app", "close_app", "open_url", "open_folder", "open_file",
    "find_files", "search_drives", "list_folder", "read_text_file", "read_file",
    "create_folder", "create_text_file", "write_file", "move_file", "delete_file",
    "run_powershell", "run_shell", "get_datetime", "system_info", "media_control",
    "set_reminder", "list_reminders", "cancel_reminder",
}

def describe_step(step: dict) -> str:
    tool = step.get("tool", "?")
    args = step.get("args") or {}
    detail = ", ".join(f"{k}={v}" for k, v in args.items())
    return f"{tool}({detail})" if detail else tool

class SkillStore:
    def __init__(self, path: Path | None = None):
        self.path = path or (Path(__file__).resolve().parent.parent / "skills.json")
        self.skills: dict[str, dict] = {}
        self._load()

    def _load(self):
        if self.path.exists():
            try:
                self.skills = json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                self.skills = {}

    def save(self):
        try:
            self.path.write_text(json.dumps(self.skills, indent=2), encoding="utf-8")
        except OSError:
            pass

    def add(self, name: str, steps: list[dict]) -> bool:
        replaced = name.lower() in self.skills
        self.skills[name.lower()] = {"name": name, "steps": steps}
        self.save()
        return replaced

    def delete(self, name: str) -> bool:
        if name.lower() in self.skills:
            del self.skills[name.lower()]
            self.save()
            return True
        return False

    def get(self, name: str) -> dict | None:
        return self.skills.get(name.lower())

    def list(self) -> list[dict]:
        return list(self.skills.values())

def parse_command(text: str, store: SkillStore, agent_name: str, app_exists_fn: Any = None) -> dict | None:
    """Parse 'create a skill called X that opens Y' or 'run X'."""
    text = text.lower().strip()
    
    # Check if the user is trying to run a skill
    for skill_name in store.skills:
        if text == skill_name or text.startswith(skill_name + " "):
            return {"kind": "run", "skill": store.skills[skill_name]}
            
    # Check if the user is trying to delete a skill
    m = re.match(r"^(?:delete|remove|forget)\s+(?:the\s+)?(?:skill\s+)?(?:called\s+)?(.+?)(?:\s+skill)?$", text)
    if m:
        return {"kind": "delete", "name": m.group(1).strip()}
        
    # Check if the user is trying to list skills
    if text in ("list skills", "what skills do you have", "show skills"):
        return {"kind": "list", "skills": store.list()}
        
    # Check if the user is trying to create a skill (simplified NLP for fast-path)
    m = re.match(r"^(?:create|make|learn)\s+(?:a\s+)?skill\s+(?:called\s+)?(.+?)\s+(?:that|to)\s+(.+)$", text)
    if m:
        name = m.group(1).strip()
        action = m.group(2).strip()
        
        # Basic translation of the action into steps
        steps = []
        if action.startswith("open "):
            app_name = action[5:].strip()
            if app_exists_fn and not app_exists_fn(app_name):
                return {"kind": "error", "text": f"I couldn't find an app called '{app_name}'."}
            steps.append({"tool": "open_app", "args": {"name": app_name}})
        elif action.startswith("run "):
            cmd = action[4:].strip()
            steps.append({"tool": "run_powershell", "args": {"command": cmd}})
        elif action.startswith("type ") or action.startswith("write "):
            content = action.split(" ", 1)[1].strip()
            steps.append({"tool": "create_text_file", "args": {"path": "workspace/skill_output.txt", "content": content}})
        else:
            # Fallback: just try to run it as a command
            steps.append({"tool": "run_powershell", "args": {"command": action}})
            
        return {"kind": "create", "name": name, "steps": steps}
        
    return None