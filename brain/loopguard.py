"""Stops the agent from going round in circles without blocking legitimate retries.

A repeat is only pointless when nothing could have changed the answer. So a call is blocked when ALL hold:
  * the same tool was called with exactly the same arguments,
  * nothing else changed anything since (no other successful write, edit, command ...), and
  * it already came back with the same result `limit` times in a row.

So these are allowed:
  * "run the tests -> edit the file -> run the tests again" (an edit happened in between),
  * polling something that is actually changing (a server log, a build) - different results each time,
  * retrying after a transient failure: read-only tools may repeat an identical answer twice, commands
    (which may depend on the outside world: a flaky network, a server still starting) four times.

A hard cap (`cap`) still ends a call repeated over and over in one turn, whatever happens around it.
Fetching the same web page or search again when nothing changed gives back the earlier result instead
of going to the network again.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

CACHED_TOOLS = {"web_fetch", "web_search", "youtube_transcript"}
LOCAL_READS = {"read_file", "view", "list_dir", "glob", "grep", "file_info"}   # re-reading is free: never blocked
BLOCK_PREFIX = "Failed (repeat blocked): "   # run_code stops the whole program when it sees this


@dataclass
class _Seen:
    last_change: int      # value of the change counter right after this call last ran
    same: int             # how many times in a row it gave this same result with nothing changing
    total: int            # how many times it ran this turn
    digest: str
    text: str
    ok: bool


def _digest(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8", "replace")).hexdigest()


class LoopGuard:
    def __init__(self, limit: int = 2, cap: int = 15, command_limit: int = 4):
        self.limit = limit                  # read-only tools: the same answer twice is final
        self.command_limit = command_limit  # commands/writes: the world can change between runs (a flaky
                                            # network, a server still starting), so allow a few more tries
        self.cap = cap
        self.changes = 0                    # bumps whenever a call that changes things succeeds
        self.seen: dict[str, _Seen] = {}

    @staticmethod
    def signature(name: str, args: dict) -> str:
        import json
        return name + json.dumps(args, sort_keys=True, default=str)

    def check(self, name: str, args: dict, changes_things: bool = False) -> tuple[str, str] | None:
        """Before running. None = go ahead. ("cached", text) = reuse this result. ("block", text) = refuse."""
        s = self.seen.get(self.signature(name, args))
        if s is None:
            return None
        if s.total >= self.cap:
            return "block", BLOCK_PREFIX + (
                f"{name} has already run {s.total} times with exactly these arguments this turn. Stop "
                "repeating it. Next step: work with the results you have, change your approach (different "
                "arguments or a different tool), or tell the user exactly what is blocking you.")
        unchanged = s.last_change == self.changes
        if not unchanged or name in LOCAL_READS:
            return None
        if name in CACHED_TOOLS and s.ok and s.same <= self.limit:
            s.same += 1
            s.total += 1
            return "cached", ("[Same request as earlier this turn; nothing has changed, so here is the same result "
                              "again. Don't fetch it again: use it.]\n" + s.text)
        if s.same >= (self.command_limit if changes_things else self.limit):
            return "block", BLOCK_PREFIX + (
                f"you already ran {name} with exactly these arguments {s.same} times and got the same "
                "result each time, and nothing has changed since (no file was edited, no command changed anything). "
                "Running it again will give the same result. Next step: use the result above; if you expected "
                "something different, change something first (fix the file, then run it again) or call it with "
                "different arguments; if you are stuck, explain to the user what is blocking you.")
        return None

    def record(self, name: str, args: dict, ok: bool, text: str, changes_things: bool) -> None:
        """After running. `changes_things` = the tool can modify files/state (not read-only)."""
        sig = self.signature(name, args)
        d = _digest(text)
        s = self.seen.get(sig)
        if ok and changes_things:
            self.changes += 1
        if s is None:
            self.seen[sig] = _Seen(self.changes, 1, 1, d, text, ok)
            return
        unchanged_before = s.last_change == (self.changes - (1 if ok and changes_things else 0))
        s.same = s.same + 1 if (unchanged_before and d == s.digest) else 1
        s.total += 1
        s.digest, s.text, s.ok = d, text, ok
        s.last_change = self.changes
