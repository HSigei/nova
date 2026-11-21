"""Live voice audio on the face side: stream the microphone out and play the answer as it arrives."""
from __future__ import annotations

import array
import logging
import math
import threading
import time

from PySide6.QtCore import QObject, Signal

log = logging.getLogger("face.live_audio")

MIC_RATE = 16000
OUT_RATE = 24000


def _rms(buf: bytes) -> float:
    if not buf:
        return 0.0
    samples = array.array("h")
    samples.frombytes(buf[: len(buf) // 2 * 2])
    if not samples:
        return 0.0
    return math.sqrt(sum(s * s for s in samples) / len(samples)) / 32768.0


class LiveAudio(QObject):
    """Full-duplex audio. By default the microphone is paused while she speaks, so she can't hear herself
    (speakers feed the mic). With barge_in on (headphones!) you can talk over her."""

    mic_chunk = Signal(bytes)     # 16 kHz mono int16, about 40 ms each
    mic_level = Signal(float)
    failed = Signal(str)

    def __init__(self, device=None, barge_in: bool = False, tail_ms: int = 600, other_playing=None):
        super().__init__()
        self.device = device
        self.barge_in = bool(barge_in)
        self.tail = max(0, int(tail_ms)) / 1000.0
        self.muted = False
        self.other_playing = other_playing    # callable -> True while some other sound (a spoken question) plays
        self._lock = threading.Lock()
        self._buf = bytearray()
        self._rate = OUT_RATE
        self._last_play = 0.0
        self._level = 0.0
        self._in = None
        self._out = None
        self.active = False

    # ---- state ------------------------------------------------------------
    @property
    def speaking(self) -> bool:
        with self._lock:
            has = len(self._buf) > 0
        if has:
            return True
        if self.other_playing is not None:
            try:
                if self.other_playing():
                    return True
            except Exception:
                pass
        return (time.monotonic() - self._last_play) < self.tail

    @property
    def playing(self) -> bool:
        with self._lock:
            return len(self._buf) > 0

    @property
    def level(self) -> float:
        with self._lock:
            lv = self._level
        return min(1.0, lv * 4.0)

    # ---- open / close -------------------------------------------------------
    def start(self) -> bool:
        if self.active:
            return True
        try:
            import sounddevice as sd
        except Exception:
            self.failed.emit("Microphone support isn't installed. Run: python tools/install_voice.py")
            return False
        try:
            self._in = sd.RawInputStream(samplerate=MIC_RATE, channels=1, dtype="int16", blocksize=640,
                                         device=self.device, callback=self._mic_cb)
            self._out = sd.RawOutputStream(samplerate=self._rate, channels=1, dtype="int16", blocksize=0,
                                           latency="low", callback=self._out_cb)
            self._in.start()
            self._out.start()
        except Exception as exc:
            self._close()
            self.failed.emit(f"I couldn't open the microphone or speakers ({exc}).")
            return False
        self.active = True
        return True

    def stop(self) -> None:
        self.active = False
        self._close()
        self.flush()

    def _close(self) -> None:
        for s in (self._in, self._out):
            if s is not None:
                try:
                    s.stop()
                    s.close()
                except Exception:
                    pass
        self._in = self._out = None

    # ---- playback -------------------------------------------------------------
    def play(self, pcm: bytes, rate: int = OUT_RATE) -> None:
        if not self.active or not pcm:
            return
        if rate != self._rate:
            self._reopen_output(rate)
        with self._lock:
            self._buf.extend(pcm)
            self._last_play = time.monotonic()

    def _reopen_output(self, rate: int) -> None:
        try:
            import sounddevice as sd

            old = self._out
            self._rate = rate
            self._out = sd.RawOutputStream(samplerate=rate, channels=1, dtype="int16", blocksize=0,
                                           latency="low", callback=self._out_cb)
            self._out.start()
            if old is not None:
                old.stop()
                old.close()
        except Exception:
            log.exception("couldn't change the playback rate")

    def flush(self) -> None:
        with self._lock:
            self._buf.clear()
            self._level = 0.0
            self._last_play = 0.0

    def _out_cb(self, outdata, frames, time_info, status) -> None:      # audio thread
        need = frames * 2
        with self._lock:
            chunk = bytes(self._buf[:need])
            del self._buf[:need]
            if chunk:
                self._last_play = time.monotonic()
                self._level = 0.6 * self._level + 0.4 * _rms(chunk)
            else:
                self._level *= 0.8
        if len(chunk) < need:
            chunk += b"\x00" * (need - len(chunk))
        outdata[:] = chunk

    # ---- microphone ---------------------------------------------------------
    def _mic_cb(self, indata, frames, time_info, status) -> None:      # audio thread
        data = bytes(indata)
        level = min(1.0, _rms(data) * 6.0)
        if self.muted:
            return
        if not self.barge_in and self.speaking:
            return
        self.mic_level.emit(level)
        self.mic_chunk.emit(data)
