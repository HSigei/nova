"""Audio on the face side: play the brain's speech and record the microphone."""
from __future__ import annotations

import array
import collections
import logging
import math
import queue
import threading
import time

from PySide6.QtCore import QObject, QTimer, Signal

from face.wake import AWAIT_CAPTURE, CAPTURING, WakeMachine

try:  # Windows only; it is part of Python, so nothing to install
    import winsound
except ImportError:  # pragma: no cover
    winsound = None

log = logging.getLogger("face.audio")


def resolve_device(spec):
    """'' -> the default microphone; '3' -> device number 3; 'Realtek' -> the first input whose name contains it."""
    spec = str(spec or "").strip()
    if not spec:
        return None
    if spec.isdigit():
        return int(spec)
    try:
        import sounddevice as sd

        for i, d in enumerate(sd.query_devices()):
            if d["max_input_channels"] > 0 and spec.lower() in d["name"].lower():
                return i
    except Exception:
        pass
    return None


class AudioPlayer(QObject):
    """Plays WAV clips one after another on a worker thread (so the UI never blocks)."""

    started = Signal(object, int)  # (loudness envelope, frame_ms) when a clip starts
    idle = Signal()                # the queue has played out completely

    def __init__(self):
        super().__init__()
        self._q: queue.Queue = queue.Queue()
        self._lock = threading.Lock()
        self._gen = 0
        self._pending = 0
        threading.Thread(target=self._run, name="audio-player", daemon=True).start()

    @property
    def available(self) -> bool:
        return winsound is not None

    def pending(self) -> int:
        with self._lock:
            return self._pending

    def enqueue(self, wav: bytes, envelope: list, frame_ms: int) -> None:
        if winsound is None:
            return
        with self._lock:
            self._pending += 1
            gen = self._gen
        self._q.put((gen, wav, envelope, frame_ms))

    def stop(self) -> None:
        """Silence everything now and forget whatever was queued."""
        with self._lock:
            self._gen += 1
            self._pending = 0
        try:
            while True:
                self._q.get_nowait()
        except queue.Empty:
            pass
        if winsound is not None:
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass

    def _run(self) -> None:
        while True:
            gen, wav, envelope, frame_ms = self._q.get()
            with self._lock:
                if gen != self._gen:
                    continue
            self.started.emit(envelope, frame_ms)
            try:
                winsound.PlaySound(wav, winsound.SND_MEMORY)  # blocks until the clip ends
            except Exception:
                log.exception("playback failed")
            with self._lock:
                if gen != self._gen:
                    continue
                self._pending = max(0, self._pending - 1)
                finished = self._pending == 0
            if finished:
                self.idle.emit()


class Recorder(QObject):
    """Records the mic until you stop talking (or click again), then hands over 16 kHz PCM."""

    finished = Signal(bytes)
    failed = Signal(str)
    level = Signal(float)

    RATE = 16000

    def __init__(self, silence_seconds: float = 1.2, threshold: float = 0.0, max_seconds: float = 20.0, device=None):
        super().__init__()
        self.device = device
        self.silence = float(silence_seconds)
        self.fixed_threshold = float(threshold)
        self.max_seconds = float(max_seconds)
        self.active = False
        self._stream = None
        self._chunks: list[bytes] = []
        self._rms = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(50)
        self._timer.timeout.connect(self._poll)

    def start(self) -> bool:
        try:
            import sounddevice as sd
        except Exception:
            self.failed.emit("Microphone support isn't installed. Run: python tools/install_voice.py")
            return False
        self._chunks = []
        self._rms = 0.0
        try:
            self._stream = sd.RawInputStream(
                samplerate=self.RATE, channels=1, dtype="int16", blocksize=800, device=self.device,
                callback=self._callback
            )
            self._stream.start()
        except Exception as exc:
            self._stream = None
            self.failed.emit(
                f"I couldn't open the microphone ({exc}). In Windows Settings > Privacy & security > "
                "Microphone, allow desktop apps to use it."
            )
            return False
        self.active = True
        self._t0 = time.monotonic()
        self._noise: float | None = None
        self._spoke = False
        self._last_voice = self._t0
        self._timer.start()
        return True

    def finish(self) -> None:
        self._stop(emit=True)

    def cancel(self) -> None:
        self._stop(emit=False)

    def _callback(self, indata, frames, time_info, status) -> None:  # audio thread
        data = bytes(indata)
        self._chunks.append(data)
        samples = array.array("h")
        samples.frombytes(data)
        if samples:
            self._rms = math.sqrt(sum(x * x for x in samples) / len(samples))

    def _stop(self, emit: bool) -> None:
        if not self.active:
            return
        self.active = False
        self._timer.stop()
        stream, self._stream = self._stream, None
        try:
            stream.stop()
            stream.close()
        except Exception:
            pass
        data = b"".join(self._chunks)
        self._chunks = []
        if emit:
            self.finished.emit(data)

    def _poll(self) -> None:
        now = time.monotonic()
        elapsed = now - self._t0
        rms = self._rms
        self.level.emit(min(1.0, rms / 3000.0))
        if elapsed < 0.35:  # learn the room's background level first
            self._noise = rms if self._noise is None else self._noise * 0.7 + rms * 0.3
            return
        if self.fixed_threshold > 0:
            threshold = self.fixed_threshold
        else:
            threshold = max(300.0, min((self._noise or 0.0) * 2.5, 1500.0))
        if rms > threshold:
            self._spoke = True
            self._last_voice = now
        if self._spoke and now - self._last_voice > self.silence:
            self._stop(emit=True)
        elif not self._spoke and elapsed > 6.0:
            self._stop(emit=False)
            self.failed.emit("I didn't hear anything.")
        elif elapsed > self.max_seconds:
            self._stop(emit=True)


class WakeListener(QObject):
    """Listens for "Hey <name>" all the time. Audio never leaves this PC and nothing is saved: it keeps only the
    last fraction of a second, and only sends speech to the brain when someone starts talking."""

    check_requested = Signal(int, bytes)   # (sequence number, start of the utterance)
    captured = Signal(bytes, bool)         # (a full request, wake phrase still in it?)
    wake_heard = Signal(bool, bool)        # (command already included?, play a chime?)
    timed_out = Signal()
    failed = Signal(str)

    RATE = 16000
    BLOCK = 800

    def __init__(self, wake_cfg: dict, voice_cfg: dict, device=None):
        super().__init__()
        self.device = device
        self._machine_args = dict(
            window_seconds=float(wake_cfg.get("window_seconds", 2.2)),
            end_silence=float(voice_cfg.get("mic_silence_seconds", 1.2)),
            threshold=float(voice_cfg.get("mic_threshold", 0)),
            command_wait=float(wake_cfg.get("command_wait_seconds", 6.0)),
        )
        self.machine = WakeMachine(**self._machine_args)
        self._stream = None
        self._queue: collections.deque = collections.deque(maxlen=600)
        self._clock = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(50)
        self._timer.timeout.connect(self._drain)

    @property
    def listening(self) -> bool:
        return self._stream is not None

    @property
    def in_capture(self) -> bool:
        return self.machine.state in (CAPTURING, AWAIT_CAPTURE)

    def start(self) -> bool:
        if self._stream is not None:
            return True
        try:
            import sounddevice as sd

            self._queue.clear()
            self.machine.reset()
            self._stream = sd.RawInputStream(samplerate=self.RATE, channels=1, dtype="int16", blocksize=self.BLOCK,
                                             device=self.device, callback=self._callback)
            self._stream.start()
        except Exception as exc:
            self._stream = None
            self.failed.emit(f"I couldn't start listening for the wake word ({exc}).")
            return False
        self._timer.start()
        return True

    def stop(self) -> None:
        self._timer.stop()
        stream, self._stream = self._stream, None
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:
                pass
        self._queue.clear()
        self.machine.reset()

    def deliver_result(self, seq: int, wake: bool, command: bool) -> None:
        self._handle(self.machine.deliver_result(seq, wake, command, self._clock))

    def _callback(self, indata, frames, time_info, status) -> None:  # audio thread
        data = bytes(indata)
        samples = array.array("h")
        samples.frombytes(data)
        rms = math.sqrt(sum(x * x for x in samples) / len(samples)) if samples else 0.0
        self._queue.append((data, rms))

    def _drain(self) -> None:
        while self._queue:
            data, rms = self._queue.popleft()
            self._clock += self.BLOCK / self.RATE   # time follows the audio, not the screen's timer
            self._handle(self.machine.feed(data, rms, self._clock))

    def _handle(self, actions) -> None:
        for act in actions:
            kind = act[0]
            if kind == "check":
                self.check_requested.emit(act[1], act[2])
            elif kind == "captured":
                self.captured.emit(act[1], bool(act[2]))
            elif kind == "wake":
                self.wake_heard.emit(bool(act[1]), bool(act[2]))
            elif kind == "timeout":
                self.timed_out.emit()
