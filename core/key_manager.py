"""Local .env key management used by the desktop UI."""
from __future__ import annotations

import os
import re
import threading
from pathlib import Path

from core.config import ROOT, env_key_entries, load_env

_lock = threading.Lock()
_KEY_VALUE = re.compile(r"""[^\s'"]{8,512}\Z""")


def add_api_key(provider: str, key: str, providers: set[str]) -> str:
    """Append a key to .env and load it into this process without logging its value."""
    provider = str(provider).strip().lower()
    value = str(key).strip()
    if provider not in providers or not re.fullmatch(r"[a-z][a-z0-9_]*", provider):
        raise ValueError("Choose a supported provider.")
    if not _KEY_VALUE.fullmatch(value):
        raise ValueError("The key must be 8–512 characters with no spaces or quotes.")

    prefix = provider.upper()
    with _lock:
        load_env()
        if any(existing == value for _label, existing in env_key_entries(prefix)):
            raise ValueError("That key is already configured.")

        used = set(os.environ)
        env_path = ROOT / ".env"
        if env_path.exists():
            try:
                used.update(
                    line.partition("=")[0].strip()
                    for line in env_path.read_text(encoding="utf-8-sig").splitlines()
                    if "=" in line and not line.lstrip().startswith("#")
                )
            except OSError as exc:
                raise ValueError("I couldn't read .env, so I didn't add the key.") from exc

        base = f"{prefix}_API_KEY"
        index = 1
        while f"{base}_{index}" in used:
            index += 1
        variable = f"{base}_{index}"

        try:
            previous = env_path.read_text(encoding="utf-8-sig") if env_path.exists() else ""
            separator = "" if not previous or previous.endswith(("\n", "\r")) else "\n"
            with env_path.open("a", encoding="utf-8", newline="\n") as stream:
                stream.write(f"{separator}{variable}={value}\n")
        except OSError as exc:
            raise ValueError("I couldn't save .env, so the key wasn't added.") from exc

        os.environ[variable] = value
        return variable


def remove_api_key(provider: str, key_id: str, providers: set[str]) -> None:
    """Remove one key (by its label, e.g. DEEPSEEK_API_KEY_2 or DEEPSEEK_API_KEYS#1) from .env and this process."""
    provider = str(provider).strip().lower()
    if provider not in providers or not re.fullmatch(r"[a-z][a-z0-9_]*", provider):
        raise ValueError("Choose a supported provider.")
    with _lock:
        load_env()
        labels = {label for label, _key in env_key_entries(provider.upper())}
        if key_id not in labels:
            raise ValueError("That key is no longer configured.")
        variable, _, index = key_id.partition("#")
        env_path = ROOT / ".env"
        lines = env_path.read_text(encoding="utf-8-sig").splitlines() if env_path.exists() else []
        out = []
        for line in lines:
            name, eq, value = line.partition("=")
            if eq and name.strip() == variable and not line.lstrip().startswith("#"):
                if index:
                    items = [x for x in re.split(r"[,\s]+", value.strip().strip('"\'')) if x]
                    i = int(index) - 1 if index.isdigit() else -1
                    if 0 <= i < len(items):
                        items.pop(i)
                    if items:
                        out.append(f"{variable}={','.join(items)}")
                        os.environ[variable] = ",".join(items)
                        continue
                os.environ.pop(variable, None)
                continue
            out.append(line)
        try:
            env_path.write_text("\n".join(out) + ("\n" if out else ""), encoding="utf-8")
        except OSError as exc:
            raise ValueError("I couldn't save .env, so the key wasn't removed.") from exc
        if not index:
            os.environ.pop(variable, None)
