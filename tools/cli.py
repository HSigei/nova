"""Interactive terminal client with direct, permission-scoped file commands."""
from __future__ import annotations

import asyncio
import json
import sys
from typing import Callable

import websockets

from brain.tools.base import NeedsAccess, ToolEnv, ToolError
from brain.tools.builtin import TEXT_EXTENSIONS, _t_find_files, _t_list_folder, _t_read_text_file, _t_create_text_file


def _file_command(line: str, env: ToolEnv, input_fn: Callable[[str], str],
                  output_fn: Callable[[str], None]) -> bool:
    if not line.startswith(":"):
        return False
    command, _, argument = line[1:].partition(" ")
    command, argument = command.lower(), argument.strip().strip("\"'")
    try:
        if command in ("help", "h"):
            output_fn("File commands: :ls [folder], :cat <file>, :find <name>, :edit <text-file>, :help, :quit")
        elif command == "ls":
            output_fn(_t_list_folder({"folder": argument or "workspace"}, env))
        elif command == "cat":
            if not argument:
                raise ToolError("Usage: :cat <file>")
            output_fn(_t_read_text_file({"path": argument, "max_chars": 8000}, env))
        elif command == "find":
            if not argument:
                raise ToolError("Usage: :find <name>")
            output_fn(_t_find_files({"query": argument}, env))
        elif command == "edit":
            if not argument:
                raise ToolError("Usage: :edit <text-file>")
            path = env.resolve_path(argument)
            if path.suffix.lower() not in TEXT_EXTENSIONS:
                raise ToolError("I can only edit plain-text style files.")
            if path.is_dir():
                raise ToolError(f"{path.name} is a folder, not a file.")
            if path.exists() and path.stat().st_size > 100_000:
                raise ToolError("That file is too big to edit in the terminal (100 KB maximum).")
            original = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
            if original:
                output_fn(f"Current contents of {path}:\n{original}")
            output_fn("Enter the replacement text. Finish with a line containing .save; use .cancel to abort.")
            lines = []
            while True:
                entered = input_fn("")
                if entered == ".cancel":
                    output_fn("Edit cancelled.")
                    break
                if entered == ".save":
                    content = "\n".join(lines)
                    if original.endswith("\n") and content:
                        content += "\n"
                    if input_fn(f"Save changes to {path}? [y/N] ").strip().lower() in ("y", "yes"):
                        output_fn(_t_create_text_file(
                            {"path": str(path), "content": content, "overwrite": path.exists()}, env
                        ))
                    else:
                        output_fn("Edit not saved.")
                    break
                lines.append(entered)
                if sum(len(item) + 1 for item in lines) > 100_000:
                    raise ToolError("That edit exceeds the 100 KB terminal limit.")
        elif command in ("quit", "exit", "q"):
            return True
        else:
            raise ToolError(f"Unknown file command :{command}. Type :help for commands.")
    except NeedsAccess as exc:
        answer = input_fn(f"{exc.prompt()} [y/N] ")
        if answer.strip().lower() not in ("y", "yes"):
            output_fn("Access denied.")
            return False
        env.grant(exc.path)
        if not env.in_roots(exc.path.resolve()):
            output_fn("Error: Nova can't grant access to that protected location.")
            return False
        return _file_command(line, env, input_fn, output_fn)
    except (OSError, ToolError) as exc:
        output_fn(f"Error: {exc}")
    return False


async def _connect(uri: str):
    last_error: Exception | None = None
    for _attempt in range(50):
        try:
            return await websockets.connect(uri, open_timeout=2, close_timeout=2, max_size=4_000_000)
        except (OSError, TimeoutError, websockets.WebSocketException) as exc:
            last_error = exc
            await asyncio.sleep(0.2)
    if last_error is not None:
        raise last_error
    raise RuntimeError("The WebSocket connection could not be started.")


async def run(host: str, port: int, token: str, cfg: dict) -> int:
    env = ToolEnv(cfg)
    uri = f"ws://{host}:{port}/ws?token={token}"
    try:
        ws = await _connect(uri)
        async with ws:
            hello = json.loads(await ws.recv())
            roots = (hello.get("tools") or {}).get("folders") or [str(env.workspace)]
            print("Nova CLI — type :help for file commands; :quit to exit.")
            print("Usual file roots (other paths require confirmation):")
            for root in roots:
                print(f"  {root}")
            await ws.send(json.dumps({"type": "set", "speak": False, "actions": True}))
            while True:
                try:
                    line = await asyncio.to_thread(input, "You> ")
                except EOFError:
                    break
                except KeyboardInterrupt:
                    print()
                    break
                if not line.strip():
                    continue
                if _file_command(line.strip(), env, input, print):
                    break
                if line.startswith(":"):
                    continue

                await ws.send(json.dumps({"type": "chat", "text": line.strip()}))
                print("Nova> ", end="", flush=True)
                while True:
                    try:
                        message = json.loads(await ws.recv())
                    except (json.JSONDecodeError, TypeError):
                        continue
                    kind = message.get("type")
                    if kind == "token":
                        print(message.get("text", ""), end="", flush=True)
                    elif kind == "confirm_request":
                        answer = await asyncio.to_thread(
                            input, f"\nNova asks: {message.get('summary', 'Allow this action?')} [y/N] "
                        )
                        await ws.send(json.dumps({
                            "type": "confirm_response",
                            "id": message.get("id", ""),
                            "allow": answer.strip().lower() in ("y", "yes"),
                        }))
                    elif kind == "tool_result" and (not message.get("ok", True) or "\n" in message.get("text", "")):
                        print(f"\n{message.get('text', '')}")
                    elif kind == "notice":
                        print(f"\n{message.get('text', '')}")
                    elif kind == "error":
                        print(f"\nError: {message.get('message', 'The request failed.')}")
                    elif kind == "done":
                        print()
                        break
    except (OSError, TimeoutError, websockets.WebSocketException) as exc:
        print(f"Couldn't connect to Nova's brain ({type(exc).__name__}). Check that the brain is running.",
              file=sys.stderr)
        return 1
    return 0


__all__ = ["_file_command", "run"]
