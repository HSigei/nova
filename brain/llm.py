"""Shared error type for the brain.

Nova no longer runs a local language model (Ollama was removed). Chat uses the online brains in
brain/backends.py and live voice uses Gemini Live (brain/live.py).
"""
from __future__ import annotations


class BrainError(RuntimeError):
    """A problem talking to a brain, with a message fit to show the user."""
