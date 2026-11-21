"""Decides when you are talking to the companion. Pure logic (no audio, no Qt), so it can be tested.

Flow:  IDLE -> you start speaking -> SPEAKING (we keep a little audio from *before* you spoke, so the first
syllable isn't lost) -> after ~2 s of speech, or a short pause, the start of it is sent to the brain's small
wake-word model (CHECKING) -> if it was "Hey Nova ...":
    - the rest of the sentence is captured until you stop talking (CAPTURING), or
    - if you only said "Hey Nova", a short wait for your command (AWAIT -> AWAIT_CAPTURE).
Otherwise it ignores that stretch of speech until it goes quiet again (COOLDOWN).
"""
from __future__ import annotations

from collections import deque

IDLE, SPEAKING, CHECKING, CAPTURING, COOLDOWN, AWAIT, AWAIT_CAPTURE = (
    "idle", "speaking", "checking", "capturing", "cooldown", "await", "await_capture")


class WakeMachine:
    def __init__(self, block_seconds: float = 0.05, window_seconds: float = 2.2, end_silence: float = 1.2,
                 check_silence: float = 0.5, preroll_seconds: float = 0.6, threshold: float = 0.0,
                 min_threshold: float = 300.0, max_threshold: float = 1800.0, command_wait: float = 6.0,
                 max_capture: float = 20.0, grace: float = 0.4, clip_seconds: float = 3.0):
        self.block = block_seconds
        self.window = window_seconds
        self.end_silence = end_silence
        self.check_silence = check_silence
        self.preroll_blocks = max(1, int(preroll_seconds / block_seconds))
        self.fixed = float(threshold)
        self.min_thr, self.max_thr = min_threshold, max_threshold
        self.command_wait = command_wait
        self.max_capture = max_capture
        self.grace = grace
        self.clip_blocks = int(clip_seconds / block_seconds)
        self.reset()

    # ---- helpers ------------------------------------------------------------------
    def reset(self) -> None:
        self.state = IDLE
        self.preroll: deque = deque(maxlen=self.preroll_blocks)
        self.utt: list[bytes] = []
        self.noise: float | None = getattr(self, "noise", None)
        self.run = 0
        self.seq = getattr(self, "seq", 0)
        self.last_voice = 0.0
        self.voiced = 0
        self.checked = False
        self.ended = False
        self.check_index = 0
        self.voice_after_check = False
        self.await_until = 0.0

    @property
    def threshold(self) -> float:
        if self.fixed > 0:
            return self.fixed
        n = self.noise if self.noise is not None else 200.0
        return min(self.max_thr, max(self.min_thr, n * 3.0))

    def _quiet(self, rms: float) -> None:
        self.noise = rms if self.noise is None else 0.95 * self.noise + 0.05 * rms

    def _to_idle(self, now: float | None = None) -> None:
        keep = self.noise
        self.reset()
        self.noise = keep
        if now is not None:  # don't re-trigger on the tail end of what you just said
            self.state = COOLDOWN
            self.last_voice = now

    def _to_cooldown(self, now: float) -> None:
        self.utt = []
        self.state = COOLDOWN
        self.last_voice = now

    # ---- audio in -------------------------------------------------------------------
    def feed(self, block: bytes, rms: float, now: float) -> list[tuple]:
        """Give it one block of audio. Returns actions:
        ("check", seq, pcm)           - ask the brain: is this "Hey Nova ..."?
        ("captured", pcm, strip_wake) - a full request is ready to send
        ("timeout",)                  - woke up but you said nothing
        """
        actions: list[tuple] = []
        voice = rms > self.threshold
        st = self.state

        if st == IDLE:
            self.preroll.append(block)
            if voice:
                self.run += 1
            else:
                self.run = 0
                self._quiet(rms)
            if self.run >= 3:
                self.state = SPEAKING
                self.utt = list(self.preroll)
                self.preroll.clear()
                self.seq += 1
                self.checked = self.ended = self.voice_after_check = False
                self.last_voice = now
                self.voiced = self.run

        elif st in (SPEAKING, CHECKING, CAPTURING):
            self.utt.append(block)
            if voice:
                self.last_voice = now
                self.voiced += 1
                if st == CHECKING:
                    self.voice_after_check = True
            silence = now - self.last_voice
            dur = len(self.utt) * self.block
            if st == SPEAKING:
                if not self.checked and (dur >= self.window or silence >= self.check_silence):
                    if self.voiced * self.block < 0.3:  # a click or a cough, not speech
                        self._to_idle()
                        return actions
                    actions.append(("check", self.seq, b"".join(self.utt[: self.clip_blocks])))
                    self.checked = True
                    self.check_index = len(self.utt)
                    self.state = CHECKING
            elif st == CHECKING:
                if silence >= self.end_silence:
                    self.ended = True
                if dur > self.max_capture:
                    self._to_cooldown(now)
            else:  # CAPTURING
                if silence >= self.end_silence or dur >= self.max_capture:
                    actions.append(("captured", b"".join(self.utt), True))
                    self._to_idle(now)

        elif st == COOLDOWN:
            if voice:
                self.last_voice = now
            else:
                self._quiet(rms)
            if now - self.last_voice >= 0.8:
                self._to_idle()

        elif st == AWAIT:
            if now < self.await_until:
                return actions  # a short grace period (so a chime isn't recorded as your command)
            self.preroll.append(block)
            self.run = self.run + 1 if voice else 0
            if self.run >= 3:
                self.state = AWAIT_CAPTURE
                self.utt = list(self.preroll)
                self.preroll.clear()
                self.last_voice = now
            elif now >= self.await_until + self.command_wait:
                actions.append(("timeout",))
                self._to_idle()

        elif st == AWAIT_CAPTURE:
            self.utt.append(block)
            if voice:
                self.last_voice = now
            if now - self.last_voice >= self.end_silence or len(self.utt) * self.block >= self.max_capture:
                actions.append(("captured", b"".join(self.utt), False))
                self._to_idle(now)
        return actions

    # ---- the brain's answer -----------------------------------------------------------
    def deliver_result(self, seq: int, wake: bool, command: bool, now: float) -> list[tuple]:
        """("wake", has_command, chime)  - it was the wake phrase;  plus maybe an immediate capture."""
        if self.state != CHECKING or seq != self.seq:
            return []
        if not wake:
            self._to_cooldown(now)
            return []
        if command:
            if self.ended:
                pcm = b"".join(self.utt)
                self._to_idle(now)
                return [("wake", True, False), ("captured", pcm, True)]
            self.state = CAPTURING
            return [("wake", True, False)]
        # only "Hey Nova": the request comes next. If you've already started talking, keep that audio.
        if self.voice_after_check:
            self.utt = self.utt[self.check_index:]
            self.state = AWAIT_CAPTURE
            return [("wake", False, False)]
        self.utt = []
        self.preroll.clear()
        self.run = 0
        self.state = AWAIT
        self.await_until = now + self.grace
        return [("wake", False, True)]
