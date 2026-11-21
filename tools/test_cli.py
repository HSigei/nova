"""Offline tests for the terminal's permission-scoped file commands."""
from __future__ import annotations

import asyncio
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import websockets
from brain.tools.base import ToolEnv
from tools.cli import _file_command, run


class CliFileCommandTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.env = ToolEnv({"tools": {"workspace": str(self.root), "allowed_folders": []}})
        self.output: list[str] = []
        self.prompts: list[str] = []

    def tearDown(self):
        self.temp.cleanup()

    def run_command(self, command: str, inputs: list[str] | None = None) -> bool:
        answers = iter(inputs or [])

        def input_fn(prompt: str) -> str:
            self.prompts.append(prompt)
            return next(answers)

        return _file_command(command, self.env, input_fn, self.output.append)

    def test_listing_and_reading_use_existing_file_safety_helpers(self):
        (self.root / "note.txt").write_text("private text", encoding="utf-8")

        self.run_command(":ls")
        self.run_command(":cat note.txt")

        self.assertIn("note.txt", "\n".join(self.output))
        self.assertIn("private text", "\n".join(self.output))

    def test_edit_requires_save_confirmation(self):
        target = self.root / "note.txt"
        target.write_text("before", encoding="utf-8")

        self.run_command(":edit note.txt", ["after", ".save", "no"])
        self.assertEqual(target.read_text(encoding="utf-8"), "before")

        self.run_command(":edit note.txt", ["after", ".save", "yes"])
        self.assertEqual(target.read_text(encoding="utf-8"), "after")

    def test_outside_path_requires_confirmation_then_can_be_read_and_edited(self):
        outside = self.root.parent / f"{self.root.name}-outside.txt"
        outside.write_text("before", encoding="utf-8")
        try:
            self.run_command(f":cat {outside}", ["no"])
            self.assertIn("Access denied.", "\n".join(self.output))

            self.output.clear()
            self.run_command(f":edit {outside}", ["yes", "after", ".save", "yes"])
            self.assertEqual(outside.read_text(encoding="utf-8"), "after")
            self.assertTrue(any("Save changes" in prompt for prompt in self.prompts))
        finally:
            outside.unlink(missing_ok=True)

    def test_chat_client_handles_server_confirmation(self):
        asyncio.run(self._chat_client_handles_confirmation())

    async def _chat_client_handles_confirmation(self):
        confirmations = []

        async def handler(ws):
            await ws.send(json.dumps({"type": "hello", "tools": {"folders": [str(self.root)]}}))
            await ws.recv()
            request = json.loads(await ws.recv())
            self.assertEqual(request["type"], "chat")
            await ws.send(json.dumps({"type": "confirm_request", "id": "confirm-1", "summary": "Create a file?"}))
            confirmations.append(json.loads(await ws.recv()))
            await ws.send(json.dumps({"type": "token", "text": "Done."}))
            await ws.send(json.dumps({"type": "done"}))

        async with websockets.serve(handler, "127.0.0.1", 0) as server:
            port = server.sockets[0].getsockname()[1]
            config = {"tools": {"workspace": str(self.root), "allowed_folders": []}}
            output = io.StringIO()
            with patch("builtins.input", side_effect=["Hello Nova", "yes", ":quit"]), redirect_stdout(output):
                result = await asyncio.wait_for(run("127.0.0.1", port, "test-token", config), timeout=5)

        self.assertEqual(result, 0)
        self.assertTrue(confirmations[0]["allow"])
        self.assertIn("Done.", output.getvalue())


if __name__ == "__main__":
    unittest.main()
