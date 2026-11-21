"""Builds the system prompt for the agent, adapted from Anthropic's Claude architecture."""
from __future__ import annotations

from pathlib import Path
from core.config import ROOT


class Conversation:
    def __init__(self, system_prompt: str, max_history_messages: int = 12):
        self.system_prompt = system_prompt
        self.max_history_messages = max_history_messages
        self.messages: list[dict] = []

    def add_user(self, text: str) -> None:
        self.messages.append({"role": "user", "content": text})
        self._trim()

    def add_assistant(self, text: str) -> None:
        self.messages.append({"role": "assistant", "content": text})
        self._trim()

    def drop_last_user(self) -> None:
        if self.messages and self.messages[-1]["role"] == "user":
            self.messages.pop()

    def reset(self) -> None:
        self.messages = []

    def _trim(self) -> None:
        if len(self.messages) > self.max_history_messages:
            self.messages = self.messages[-self.max_history_messages:]

    def to_messages(self) -> list[dict]:
        # The API expects the system prompt as the first message
        return [{"role": "system", "content": self.system_prompt}] + self.messages


def build_system_prompt(agent_name: str, user_name: str, can_act: bool = False, tool_context: bool = False, online: bool = True) -> str:
    """Builds the system prompt. Loads system_prompt.md if it exists."""
    
    prompt_file = ROOT / "system_prompt.md"
    
    if prompt_file.exists():
        try:
            raw = prompt_file.read_text(encoding="utf-8")
            # Replace placeholders with actual values
            prompt = raw.replace("{{agent_name}}", agent_name).replace("{{user_name}}", user_name)
            
            # Append dynamic rules based on state
            if can_act:
                prompt += "\n\n# Tool Usage\nYou have tools available. Use them to complete the task. Never claim success unless the tool output confirms it."
            if tool_context:
                prompt += "\n\n# Tool Context\nThe result of a tool is provided below. Use it to answer."
            return prompt.strip()
        except Exception as e:
            print(f"Failed to load system_prompt.md: {e}")

    # --- FALLBACK DEFAULT PROMPT ---
    prompt = f"""You are {agent_name}, an autonomous coding assistant running on {user_name}'s Windows PC. 
You are NOT a chatbot. You are a software engineer with direct access to the user's file system and terminal. 
"""
    if can_act:
        prompt += "Use your tools to complete the user's request. Never hallucinate success."
    return prompt.strip()