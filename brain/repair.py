"""Repair the tool-call arguments models send.

Models often send almost-JSON: single quotes, trailing commas, unquoted keys, a ```json fence, or a
string cut off at the end of the stream. parse_args() fixes what it safely can and otherwise says
exactly what was wrong, so the model can be told and try again instead of a tool running with {}.
"""
from __future__ import annotations

import json
import re

INVALID = "__invalid_json__"


def _quotes(text: str) -> str:
    out, in_str, esc = [], False, False
    for ch in text:
        if esc:
            out.append(ch)
            esc = False
        elif ch == "\\":
            out.append(ch)
            esc = True
        elif ch == '"':
            out.append(ch)
            in_str = not in_str
        elif ch == "'" and not in_str:
            out.append('"')
        else:
            out.append(ch)
    return "".join(out)


def _close(text: str) -> str:
    """Close strings/brackets left open when a stream was cut off."""
    stack, in_str, esc = [], False, False
    for ch in text:
        if esc:
            esc = False
        elif ch == "\\":
            esc = in_str
        elif ch == '"':
            in_str = not in_str
        elif not in_str and ch in "{[":
            stack.append("}" if ch == "{" else "]")
        elif not in_str and ch in "}]" and stack:
            stack.pop()
    return text + ('"' if in_str else "") + "".join(reversed(stack))


def parse_args(raw) -> tuple[dict, str | None]:
    """(arguments, error). On error the dict holds {INVALID: raw} so callers can report it."""
    if isinstance(raw, dict):
        return raw, None
    if raw is None:
        return {}, None
    text = str(raw).strip()
    if not text:
        return {}, None
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    attempts = [text]
    fixed = re.sub(r",\s*([}\]])", r"\1", _quotes(text))
    fixed = re.sub(r"([{,]\s*)([A-Za-z_]\w*)(\s*:)", r'\1"\2"\3', fixed)
    closed = re.sub(r",\s*([}\]])", r"\1", _close(re.sub(r"[,:]\s*$", "", fixed)))
    attempts += [fixed, closed]
    err = "not valid JSON"
    for candidate in attempts:
        try:
            value = json.loads(candidate)
        except json.JSONDecodeError as exc:
            err = f"invalid JSON ({exc.msg} at position {exc.pos})"
            continue
        if isinstance(value, str):        # double-encoded: "{\"path\": ...}"
            try:
                value = json.loads(value)
            except json.JSONDecodeError:
                pass
        if isinstance(value, dict):
            return value, None
        err = "arguments must be a JSON object"
    return {INVALID: text[:2000]}, err


def coerce(args: dict, schema: dict | None) -> dict:
    """Fix types against the tool's JSON schema: "3" -> 3, "true" -> True, '["a"]' -> ["a"]."""
    props = (schema or {}).get("properties") or {}
    out = {}
    for key, value in args.items():
        kind = (props.get(key) or {}).get("type")
        if isinstance(value, str):
            v = value.strip()
            try:
                if kind == "integer" and re.fullmatch(r"-?\d+", v):
                    value = int(v)
                elif kind == "number" and re.fullmatch(r"-?\d+(\.\d+)?", v):
                    value = float(v)
                elif kind == "boolean" and v.lower() in ("true", "false", "yes", "no", "1", "0"):
                    value = v.lower() in ("true", "yes", "1")
                elif kind in ("array", "object") and v[:1] in "[{":
                    parsed = json.loads(v)
                    if isinstance(parsed, list if kind == "array" else dict):
                        value = parsed
            except (ValueError, json.JSONDecodeError):
                pass
        elif kind == "string" and isinstance(value, (int, float)) and not isinstance(value, bool):
            value = str(value)
        elif kind == "array" and isinstance(value, str):
            value = [value]
        out[key] = value
    return out
