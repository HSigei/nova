"""The face: mascot + chat panel + voice, connected to the brain."""
from __future__ import annotations

import base64
import logging
import math
import random
import sys
import time
from pathlib import Path

from PySide6.QtCore import QLockFile, QObject, QPoint, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication, QMenu

from core.config import DATA_DIR, get_token, load_config, setup_logging
from face.audio import AudioPlayer, Recorder, WakeListener, resolve_device
from face.bubble import ReminderBubble, SuggestionBubble
from face.chat_panel import ChatPanel
from face.link import BrainLink
from face.key_manager import KeyManagerDialog
from face.live_audio import LiveAudio
from face.memory_window import MemoryWindow
from face.mascot import MascotWindow

try:
    import winsound
except ImportError:  # not on Windows
    winsound = None

log = logging.getLogger("face.app")

MIN_RECORDING_BYTES = int(16000 * 2 * 0.4)  # ignore clips shorter than 0.4 s


class CompanionApp(QObject):
    def __init__(self, cfg: dict, token: str):
        super().__init__()
        self.name = cfg["agent_name"]
        self.sleep_after = float(cfg["face"]["sleep_after_minutes"]) * 60.0
        vcfg = cfg["voice"]

        self.mascot = MascotWindow(scale=float(cfg["face"]["scale"]))
        self.panel = ChatPanel(self.name)
        self.link = BrainLink(cfg["brain"]["host"], int(cfg["brain"]["port"]), token)
        key_providers = list(dict.fromkeys([*(cfg["cloud"].get("order") or []), "gemini"]))
        self.key_dialog = KeyManagerDialog(key_providers)
        self.player = AudioPlayer()
        self.roam = bool(cfg["face"].get("roam_default", False))
        self._roam_target: QPoint | None = None
        self._roam_pause_until = 0.0
        self.snooze_minutes = int(cfg["schedule"].get("snooze_minutes", 10))
        self.bubble = SuggestionBubble()
        self.alerts = ReminderBubble(self.snooze_minutes)
        self._alert_queue: list[dict] = []
        self._alert_current: dict | None = None
        self.memwin = MemoryWindow()
        self.memory_on = False
        mic = resolve_device(vcfg.get("mic_device"))
        self.recorder = Recorder(
            silence_seconds=float(vcfg["mic_silence_seconds"]), threshold=float(vcfg["mic_threshold"]), device=mic
        )
        self.cloud_on = bool(cfg["cloud"].get("enabled", True))
        self.settings: dict = {}        # what the Permissions menu shows (from the brain)
        self.online_available = False   # are any online backup brains set up?
        self._provider: str | None = None
        self.wake_on = bool(cfg["wake"].get("enabled", True))
        lcfg = cfg.get("live", {})
        self.live_audio = LiveAudio(device=mic, barge_in=bool(lcfg.get("barge_in", False)),
                                    tail_ms=int(lcfg.get("mic_tail_ms", 600)),
                                    other_playing=lambda: self.player.pending() > 0)
        self.live_info: dict = {}       # what the brain says about Live voice (key present, auto-start...)
        self.live_wanted = False        # the user (or auto-start) asked for live voice
        self.live_on = False            # connected: mic is streaming
        self.live_muted = False
        self.live_state = "off"
        self.live_reply_open = False
        self._live_announced = False
        self.wake = WakeListener(cfg["wake"], vcfg, mic)
        self._wake_seq_pending = 0
        self._wake_resume_at = 0.0

        self.speak = bool(vcfg["speak"])
        self.actions = bool(cfg["tools"]["enabled"])
        self._confirm_id: str | None = None
        self.aware = False   # does the brain have screen features?
        self.watch = False   # watching the screen for errors
        self.dnd = False     # do not disturb
        self.busy = False            # waiting for / receiving the text of a reply
        self.speech_open = False     # the brain is still finishing the turn (e.g. voicing it)
        self.reply_started = False
        self.had_reply = False
        self.turn: int | None = None
        self._muted_turn: int | None = None
        self.model: str | None = None
        self.model_ok = False
        self.voice: dict = {"loading": True, "tts": None, "tts_note": None, "stt_ready": False, "stt_error": None}
        self._tps: float | None = None
        self._noted: set[str] = set()
        self._last_activity = time.monotonic()
        self._env: list = []
        self._env_ms = 30
        self._env_t0 = 0.0

        self.mascot.clicked.connect(self.toggle_panel)
        self.mascot.moved.connect(self._reposition_panel)
        self.bubble.answered.connect(self.on_suggestion_answer)
        self.alerts.answered.connect(self.on_alert_answer)
        self.memwin.request.connect(self.link.send)
        self.mascot.context_requested.connect(self.show_menu)
        self.panel.send_requested.connect(self.on_send)
        self.panel.stop_requested.connect(self.on_stop)
        self.panel.mic_clicked.connect(self.on_mic)
        self.panel.confirm_answered.connect(self.on_confirm_answer)
        self.panel.close_requested.connect(self.panel.hide)
        self.panel.activity.connect(self.touch)
        self.link.link_up.connect(self.on_link_up)
        self.link.link_down.connect(self.on_link_down)
        self.link.received.connect(self.on_message)
        self.key_dialog.refresh_requested.connect(lambda: self.link.send({"type": "key_status"}))
        self.key_dialog.add_key_requested.connect(self._add_api_key)
        self.key_dialog.prefer_key_requested.connect(self._prefer_api_key)
        self.player.started.connect(self._on_audio_started)
        self.player.idle.connect(self._on_audio_idle)
        self.recorder.finished.connect(self.on_recorded)
        self.live_audio.mic_chunk.connect(self.on_live_mic)
        self.live_audio.mic_level.connect(self.mascot.set_listen_level)
        self.live_audio.failed.connect(self.on_live_failed)
        self.recorder.failed.connect(self.on_record_failed)
        self.recorder.level.connect(self.mascot.set_listen_level)
        self.wake.check_requested.connect(self.on_wake_check)
        self.wake.captured.connect(self.on_wake_captured)
        self.wake.wake_heard.connect(self.on_wake_heard)
        self.wake.timed_out.connect(self.on_wake_timeout)
        self.wake.failed.connect(self.on_wake_failed)

        self._lip_timer = QTimer(self)
        self._lip_timer.setInterval(30)
        self._lip_timer.timeout.connect(self._lip_tick)
        self._live_lip_timer = QTimer(self)
        self._live_lip_timer.setInterval(30)
        self._live_lip_timer.timeout.connect(self._live_lip_tick)
        self._wake_timer = QTimer(self)
        self._wake_timer.setInterval(400)
        self._wake_timer.timeout.connect(self._wake_gate)
        self._roam_timer = QTimer(self)
        self._roam_timer.setInterval(40)
        self._roam_timer.timeout.connect(self._roam_tick)
        self._sleep_timer = QTimer(self)
        self._sleep_timer.setInterval(15_000)
        self._sleep_timer.timeout.connect(self._check_sleep)

    def start(self) -> None:
        area = QGuiApplication.primaryScreen().availableGeometry()
        self.mascot.move(
            area.right() - self.mascot.width() - 30,
            area.bottom() - self.mascot.height() - 20,
        )
        self.mascot.show()
        self.panel.set_status("● connecting…")
        self.link.start()
        self._sleep_timer.start()
        self._wake_timer.start()
        if self.roam:
            self._roam_timer.start()

    # ---- activity / sleep ---------------------------------------------------
    def touch(self) -> None:
        self._last_activity = time.monotonic()
        if self.mascot.state == "sleeping":
            self.mascot.flash_state("surprised", 900)

    def _check_sleep(self) -> None:
        if self.live_on or self.busy or self.speech_open or self.panel.isVisible() or self.mascot.state != "idle":
            return
        if time.monotonic() - self._last_activity > self.sleep_after:
            self.mascot.set_state("sleeping")

    # ---- listening for the wake word ----------------------------------------
    def _wake_gate(self) -> None:
        """Listen for 'Hey Nova' only when it makes sense: not while she's talking (she'd hear herself)."""
        if self.live_on:      # live voice owns the microphone
            if self.wake.listening:
                self.wake.stop()
            return
        now = time.monotonic()
        speaking = self.speech_open or self.player.pending() > 0
        if speaking:
            self._wake_resume_at = now + 0.8   # let the room go quiet before listening again
        ready = bool(self.voice.get("stt_ready") and self.voice.get("wake_ready"))
        want = (self.wake_on and ready and self.link.is_connected and not self.busy and not speaking
                and not self.recorder.active and not self.panel.confirm.isVisible() and now >= self._wake_resume_at)
        if want and not self.wake.listening:
            self.wake.start()
        elif not want and self.wake.listening and not self.wake.in_capture:
            self.wake.stop()

    def on_wake_check(self, seq: int, pcm: bytes) -> None:
        self.link.send({"type": "wake_check", "seq": seq, "pcm_b64": base64.b64encode(pcm).decode("ascii")})

    def on_wake_heard(self, has_command: bool, chime: bool) -> None:
        self.touch()
        self.mascot.set_state("listening")
        self.panel.set_status("● listening…")
        if chime and winsound is not None:
            try:
                winsound.MessageBeep(winsound.MB_OK)
            except Exception:
                pass

    def on_wake_captured(self, pcm: bytes, strip: bool) -> None:
        if len(pcm) < MIN_RECORDING_BYTES:
            self.mascot.set_state("idle")
            return
        if strip:   # the brain double-checks the wake phrase with the accurate model before starting a turn
            self.mascot.set_state("thinking")
            self.panel.set_status("● transcribing…")
            self.link.send({"type": "voice", "pcm_b64": base64.b64encode(pcm).decode("ascii"), "wake": "strip"})
        else:
            self._begin_turn()
            self.panel.set_status("● transcribing…")
            self.link.send({"type": "voice", "pcm_b64": base64.b64encode(pcm).decode("ascii")})

    def on_wake_timeout(self) -> None:
        self.mascot.set_state("idle")
        self._refresh_status()

    def on_wake_failed(self, message: str) -> None:
        self.wake_on = False
        self._note_once(message, error=True)

    # ---- roaming around the screen -----------------------------------------
    def set_roam(self, on: bool) -> None:
        self.roam = on
        self._roam_target = None
        if on:
            self._roam_pause_until = 0.0
            self._roam_timer.start()
        else:
            self._roam_timer.stop()

    def _roam_tick(self) -> None:
        m = self.mascot
        if (not self.roam or m.state != "idle" or m.is_pressed or self.busy or self.speech_open
                or self.panel.isVisible() or self.recorder.active or self.bubble.isVisible()
                or self.alerts.isVisible()):
            return
        now = time.monotonic()
        if now < self._roam_pause_until:
            return
        screen = QGuiApplication.screenAt(m.frameGeometry().center()) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        pos = m.pos()
        if self._roam_target is None:  # pick somewhere to wander to, mostly along the bottom
            x = random.randint(area.left() + 10, max(area.left() + 11, area.right() - m.width() - 10))
            y = area.bottom() - m.height() - random.randint(0, 30)
            if random.random() < 0.3:
                y = random.randint(area.top() + 40, max(area.top() + 41, area.bottom() - m.height() - 10))
            self._roam_target = QPoint(x, y)
        dx, dy = self._roam_target.x() - pos.x(), self._roam_target.y() - pos.y()
        dist = math.hypot(dx, dy)
        if dist < 4:
            self._roam_target = None
            self._roam_pause_until = now + random.uniform(5, 18)  # stop and rest for a while
            return
        step = min(2.5, dist)
        m.move(int(pos.x() + dx / dist * step), int(pos.y() + dy / dist * step))

    # ---- window behaviour ---------------------------------------------------
    def toggle_panel(self) -> None:
        self.touch()
        if self.panel.isVisible():
            self.panel.hide()
        else:
            self.panel.place_near(self.mascot.frameGeometry())
            self.panel.show_and_focus()

    def _reposition_panel(self) -> None:
        if self.panel.isVisible():
            self.panel.place_near(self.mascot.frameGeometry())
        self.bubble.reposition(self.mascot.frameGeometry())
        self.alerts.reposition(self.mascot.frameGeometry())

    def show_menu(self, pos: QPoint) -> None:
        self.touch()
        menu = QMenu()
        a_chat = menu.addAction("Hide chat" if self.panel.isVisible() else "Open chat")
        a_stop = menu.addAction("Stop talking")
        a_stop.setEnabled(self.busy or self.speech_open or self.player.pending() > 0)
        a_mute = menu.addAction("Unmute voice" if not self.speak else "Mute voice")
        a_actions = menu.addAction("Pause PC actions" if self.actions else "Allow PC actions")
        perm_actions: dict = {}
        if self.settings:
            perm_actions = self._build_permissions_menu(menu)
        else:
            hint = menu.addAction("Permissions (old brain running - quit and reopen)")
            hint.setEnabled(False)
        a_cloud = None
        if self.online_available:
            a_cloud = menu.addAction("Turn the online brain off (no chat)" if self.cloud_on
                                     else "Turn the online brain on")
        a_keys = menu.addAction("Manage API keys…")
        a_roam = menu.addAction("Stay in one place" if self.roam else "Roam around the screen")
        a_live = a_livemute = None
        if self.live_info.get("available"):
            a_live = menu.addAction("Live voice: turn off" if (self.live_wanted or self.live_on)
                                    else "Live voice: turn on")
            if self.live_on:
                a_livemute = menu.addAction("Unmute my microphone" if self.live_muted else "Mute my microphone")
        elif self.live_info and not self.live_info.get("has_key"):
            hint = menu.addAction("Live voice (add GEMINI_API_KEY to .env)")
            hint.setEnabled(False)
        a_wake = menu.addAction(f"Stop listening for 'Hey {self.name}'" if self.wake_on
                                else f"Listen for 'Hey {self.name}'")
        a_mem = menu.addAction("What I remember…") if self.memory_on else None
        a_watch = a_dnd = None
        if self.aware:
            a_watch = menu.addAction("Stop watching my screen" if self.watch else "Watch my screen for errors")
            a_dnd = menu.addAction("Do not disturb: turn off" if self.dnd else "Do not disturb: turn on")
        a_reset = menu.addAction("Reset conversation")
        sleeping = self.mascot.state == "sleeping"
        a_sleep = menu.addAction("Wake up" if sleeping else "Go to sleep")
        menu.addSeparator()
        a_quit = menu.addAction("Quit")
        chosen = menu.exec(pos)
        if chosen is None:
            return
        if chosen in perm_actions:
            self.link.send(perm_actions[chosen])
            return
        if chosen == a_chat:
            self.toggle_panel()
        elif chosen == a_stop:
            self.on_stop()
        elif chosen == a_mute:
            self.speak = not self.speak
            self.link.send({"type": "set", "speak": self.speak})
            if not self.speak:
                self.on_stop()
            self.panel.add_note("Voice muted." if not self.speak else "Voice on.")
        elif chosen == a_actions:
            self.actions = not self.actions
            self.link.send({"type": "set", "actions": self.actions})
            self.panel.add_note("PC actions are on." if self.actions else "PC actions are paused - I'll only chat.")
        elif a_live is not None and chosen == a_live:
            if self.live_wanted or self.live_on:
                self.stop_live()
            else:
                self.start_live()
        elif a_livemute is not None and chosen == a_livemute:
            self.set_live_muted(not self.live_muted)
        elif chosen == a_wake:
            self.wake_on = not self.wake_on
            if not self.wake_on:
                self.wake.stop()
            self.panel.add_note(f"I'm listening for 'Hey {self.name}'." if self.wake_on
                                else "I've stopped listening for the wake word.")
            self._refresh_status()
        elif a_cloud is not None and chosen == a_cloud:
            self.cloud_on = not self.cloud_on
            self.link.send({"type": "set", "cloud": self.cloud_on})
            self.panel.add_note("The online brain is on." if self.cloud_on
                                else "The online brain is off, so typed chat is paused until you turn it back on.")
        elif chosen == a_keys:
            self.key_dialog.refresh_requested.emit()
            self.key_dialog.show()
            self.key_dialog.raise_()
            self.key_dialog.activateWindow()
        elif chosen == a_roam:
            self.set_roam(not self.roam)
        elif a_mem is not None and chosen == a_mem:
            self.memwin.show()
            self.memwin.raise_()
            self.memwin.activateWindow()
            self.memwin.refresh()
        elif a_watch is not None and chosen == a_watch:
            self.watch = not self.watch
            self.link.send({"type": "set", "watch": self.watch})
            self.panel.add_note(
                "I'll keep an eye on what's on your screen, in any app, and offer help if I notice a problem. "
                "I only look when you've paused for a few seconds, and I keep nothing."
                if self.watch else "I've stopped watching your screen.")
        elif a_dnd is not None and chosen == a_dnd:
            self.dnd = not self.dnd
            self.link.send({"type": "set", "dnd": self.dnd})
            self.bubble.dismiss()
            self.panel.add_note("Do not disturb is on - I won't offer suggestions." if self.dnd else "Do not disturb is off.")
        elif chosen == a_reset:
            self.on_stop()
            self.link.send({"type": "reset"})
            self.panel.clear()
        elif chosen == a_sleep:
            if sleeping:
                self.touch()
            else:
                self.mascot.set_state("sleeping")
        elif chosen == a_quit:
            self.live_audio.stop()
            self.recorder.cancel()
            self.wake.stop()
            self.player.stop()
            self.memwin.close()
            self.alerts.hide()
            QApplication.quit()

    def _build_permissions_menu(self, menu: QMenu) -> dict:
        """A 'Permissions' submenu. Returns {action: message to send to the brain}."""
        s = self.settings
        sub = menu.addMenu("Permissions")
        actions: dict = {}

        def levels(title: str, target: str, labels: dict) -> None:
            m = sub.addMenu(f"{title}: {labels.get(s.get(target, ''), '...')}")
            for level, label in labels.items():
                act = m.addAction(label)
                act.setCheckable(True)
                act.setChecked(s.get(target) == level)
                actions[act] = {"type": "permission", "target": target, "level": level}

        ask_allow = {"deny": "Never", "confirm": "Ask me each time", "allow": "Allow without asking"}
        ask_only = {"deny": "Never", "confirm": "Ask me each time"}
        levels("Camera", "camera", ask_allow)
        levels("Reading my screen", "screen", ask_allow)
        levels("Deleting files", "delete_file", ask_allow)
        levels("Moving files", "move_file", ask_allow)
        levels("PowerShell commands (restart needed)", "powershell", ask_only)
        sub.addSeparator()
        for key, label in (("memory.auto_extract", "Learn from our conversations"),
                           ("cloud.share_private_content", "Send screen/file text to the online brain"),
                           ("cloud.share_memories", "Send my memories to the online brain")):
            act = sub.addAction(label)
            act.setCheckable(True)
            act.setChecked(bool(s.get(key)))
            actions[act] = {"type": "setting", "key": key, "value": not bool(s.get(key))}
        return actions

    def _add_api_key(self, provider: str, key: str) -> None:
        self.link.send({"type": "key_manage", "op": "add", "provider": provider, "key": key})

    def _prefer_api_key(self, provider: str, key_id: str) -> None:
        self.link.send({"type": "key_manage", "op": "prefer", "provider": provider, "key_id": key_id})

    # ---- live voice (Gemini Live) ---------------------------------------------
    def start_live(self) -> None:
        self.live_wanted = True
        self._live_announced = True
        self.panel.set_status("● connecting to Gemini Live…")
        self.link.send({"type": "live", "op": "start"})

    def stop_live(self) -> None:
        self.live_wanted = False
        self.link.send({"type": "live", "op": "stop"})
        self._live_down()
        self.panel.add_note("Live voice is off. I'm using my local brain again.")
        self._refresh_status()

    def set_live_muted(self, muted: bool) -> None:
        self.live_muted = muted
        self.live_audio.muted = muted
        self.link.send({"type": "live", "op": "mute", "value": muted})
        self.panel.add_note("Microphone muted - click the mic button to unmute." if muted else "Microphone is live.")
        self.panel.set_status("● microphone muted" if muted else "● live voice")

    def _live_up(self) -> None:
        if self.live_on:
            return
        self.recorder.cancel()
        self.wake.stop()
        self.live_audio.muted = self.live_muted
        if not self.live_audio.start():
            self.live_wanted = False
            self.link.send({"type": "live", "op": "stop"})
            return
        self.live_on = True
        self._live_lip_timer.start()
        self.panel.add_note("Live voice is on. Just talk - I'm listening. (Right-click > Live voice to turn it off.)")

    def _live_down(self) -> None:
        was = self.live_on
        self.live_on = False
        self.live_state = "off"
        self.live_audio.stop()
        self._live_lip_timer.stop()
        self.mascot.set_mouth_level(None)
        self.mascot.set_listen_level(0.0)
        if self.live_reply_open:
            self.panel.end_reply()
            self.live_reply_open = False
        if was and self.mascot.state in ("listening", "speaking", "thinking", "working"):
            self.mascot.set_state("idle")

    def on_live_mic(self, pcm: bytes) -> None:
        if self.live_on and self.link.is_connected:
            self.link.send({"type": "live_audio", "pcm_b64": base64.b64encode(pcm).decode("ascii")})

    def on_live_failed(self, message: str) -> None:
        self.panel.add_note(message, error=True)

    def _live_lip_tick(self) -> None:
        if self.live_audio.playing:
            self.mascot.set_mouth_level(self.live_audio.level)
        elif self.player.pending() == 0:
            self.mascot.set_mouth_level(None)

    def _on_live_message(self, kind: str, msg: dict) -> None:
        if kind == "live_state":
            state = msg.get("state", "off")
            self.live_state = state
            text = msg.get("text") or ""
            if state == "connecting":
                self.panel.set_status("● " + (text or "connecting to Gemini Live…"))
            elif state in ("listening", "thinking", "working", "speaking"):
                self._live_up()
                if not self.live_on:
                    return
                self.panel.set_status("● microphone muted" if self.live_muted else "● live voice")
                if not self.busy:
                    if state == "listening" and self.live_muted:
                        state = "idle"
                    self.mascot.set_state(state)
            elif state in ("off", "unavailable"):
                self._live_down()
                if state == "unavailable":
                    self.live_wanted = False
                    self.panel.add_note((text or "Live voice isn't available.") + " I'll use my local brain instead.",
                                        error=True)
                self._refresh_status()
            return
        if kind == "live_audio":
            if self.speak and self.live_on:
                try:
                    self.live_audio.play(base64.b64decode(msg.get("pcm_b64", "")), int(msg.get("rate", 24000)))
                except Exception:
                    pass
                self.touch()
            return
        if kind == "live_flush":
            self.live_audio.flush()
            return
        if kind == "live_user":
            self.touch()
            self.panel.add_user(msg.get("text", ""))
            return
        if kind == "live_token":
            if not self.live_reply_open:
                self.live_reply_open = True
                self.panel.begin_reply()
            self.panel.append_reply(msg.get("text", ""))
            return
        if kind == "live_reply_end":
            if self.live_reply_open:
                self.panel.end_reply()
                self.live_reply_open = False
            return
        if kind == "live_note":
            self.panel.add_note(msg.get("text", ""), error=bool(msg.get("error")))
            return
        if kind == "confirm_cancel":
            self.panel.hide_confirm()
            self._confirm_id = None
            return
        if kind == "confirm_request":
            self._confirm_id = msg.get("id")
            if not self.panel.isVisible():
                self.panel.place_near(self.mascot.frameGeometry())
                self.panel.show_and_focus()
            self.panel.ask_confirm(msg.get("summary", "Do something on your PC"))
            self.mascot.set_state("confused")

    # ---- turns --------------------------------------------------------------
    def _begin_turn(self) -> None:
        self.player.stop()
        self._lip_stop()
        self.turn = None          # replies of older turns are ignored from here on
        self._muted_turn = None
        self.busy = True
        self.speech_open = True
        self.reply_started = False
        self.had_reply = False
        self.panel.set_busy(True)
        self.mascot.set_state("thinking")

    def on_send(self, text: str) -> None:
        self.touch()
        if self.live_on:      # typed messages go to the live session too
            self.panel.add_user(text)
            self.link.send({"type": "chat", "text": text})
            return
        if self.busy or self.recorder.active:
            return
        self._begin_turn()
        self.panel.add_user(text)
        self.link.send({"type": "chat", "text": text})

    def _show_next_alert(self) -> None:
        if self._alert_current is not None or not self._alert_queue:
            return
        alert = self._alert_queue.pop(0)
        self._alert_current = alert
        if winsound is not None:
            try:
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
            except Exception:
                pass
        self.mascot.flash_state("surprised", 1200)
        self.alerts.show_for(str(alert.get("id")), alert.get("text", "Reminder"), alert.get("kind", "reminder"),
                             int(alert.get("late_minutes", 0)), self.mascot.frameGeometry())

    def on_alert_answer(self, rid: str, choice: str) -> None:
        alert, self._alert_current = self._alert_current, None
        if choice == "snooze" and alert:
            self.link.send({"type": "reminder_response", "id": rid, "text": alert.get("text", ""),
                            "snooze_minutes": self.snooze_minutes})
        self._show_next_alert()

    def on_suggestion_answer(self, sid: str, choice: str) -> None:
        self.touch()
        if choice == "yes":
            if self.busy or self.recorder.active:
                self.link.send({"type": "suggestion_response", "id": sid, "accept": False})
                return
            self._begin_turn()
            self.link.send({"type": "suggestion_response", "id": sid, "accept": True})
        elif choice == "snooze":
            self.link.send({"type": "suggestion_response", "id": sid, "accept": False, "snooze_minutes": 60})
        else:
            self.link.send({"type": "suggestion_response", "id": sid, "accept": False})

    def on_confirm_answer(self, allow: bool) -> None:
        if self._confirm_id:
            self.link.send({"type": "confirm_response", "id": self._confirm_id, "allow": allow})
            self._confirm_id = None
        self.mascot.set_state("working" if allow else "thinking")

    def on_stop(self) -> None:
        """Stop thinking and/or talking right now."""
        self.panel.hide_confirm()
        self._confirm_id = None
        self._muted_turn = self.turn
        self.player.stop()
        self.live_audio.flush()
        self._lip_stop()
        self.link.send({"type": "stop"})

    # ---- microphone ---------------------------------------------------------
    def on_mic(self) -> None:
        self.touch()
        if self.live_on:                  # in live voice the mic button mutes / unmutes
            self.set_live_muted(not self.live_muted)
            return
        if self.live_info.get("available") and not self.live_wanted and self.link.is_connected:
            self.start_live()             # live voice went to sleep: wake it
            return
        if self.recorder.active:
            self.recorder.finish()  # a second click means "I'm done talking"
            return
        if not self.link.is_connected or self.busy:
            return
        if self.voice.get("loading"):
            self.panel.add_note("My ears are still waking up. Give me a few seconds.")
            return
        if not self.voice.get("stt_ready"):
            reason = self.voice.get("stt_error") or "unknown reason"
            self.panel.add_note(f"Voice input isn't available: {reason}", error=True)
            return
        if self.speech_open or self.player.pending() > 0:
            self.on_stop()  # talk over her: she goes quiet and listens
        self.wake.stop()
        if self.recorder.start():
            self.mascot.set_state("listening")
            self.panel.set_listening(True)
            self.panel.set_status("● listening… (pause when you're done)")

    def on_recorded(self, pcm: bytes) -> None:
        self.panel.set_listening(False)
        if len(pcm) < MIN_RECORDING_BYTES:
            self.mascot.set_state("idle")
            self._refresh_status()
            return
        self._begin_turn()
        self.panel.set_status("● transcribing…")
        self.link.send({"type": "voice", "pcm_b64": base64.b64encode(pcm).decode("ascii")})

    def on_record_failed(self, message: str) -> None:
        self.panel.set_listening(False)
        self.panel.add_note(message, error=True)
        self.mascot.flash_state("confused", 1500)
        self._refresh_status()

    # ---- lip sync & playback ------------------------------------------------
    def _on_audio_started(self, envelope, frame_ms: int) -> None:
        self._env = envelope or []
        self._env_ms = max(10, int(frame_ms))
        self._env_t0 = time.monotonic()
        if not self._lip_timer.isActive():
            self._lip_timer.start()
        if self.mascot.state != "speaking":
            self.mascot.set_state("speaking")

    def _lip_tick(self) -> None:
        idx = int((time.monotonic() - self._env_t0) * 1000 / self._env_ms)
        level = self._env[idx] if 0 <= idx < len(self._env) else 0.0
        self.mascot.set_mouth_level(level)

    def _lip_stop(self) -> None:
        self._lip_timer.stop()
        self.mascot.set_mouth_level(None)

    def _on_audio_idle(self) -> None:
        self._lip_stop()
        self._maybe_finish_visuals()

    def _maybe_finish_visuals(self) -> None:
        if self.busy or self.speech_open or self.player.pending() > 0 or self.recorder.active:
            return
        if self.had_reply:
            self.mascot.flash_state("happy", 1600)
        elif self.mascot.state in ("thinking", "speaking"):
            self.mascot.set_state("idle")
        self.had_reply = False
        self._last_activity = time.monotonic()

    # ---- brain connection ---------------------------------------------------
    def on_link_up(self) -> None:
        self.panel.set_connected(True)
        self.panel.set_status("● connected")
        self.link.send({"type": "set", "speak": self.speak, "actions": self.actions, "dnd": self.dnd,
                        "cloud": self.cloud_on})

    def on_link_down(self) -> None:
        self.panel.set_connected(False)
        self.panel.set_status("● brain offline - reconnecting…")
        self.player.stop()
        self._lip_stop()
        self.recorder.cancel()
        self.wake.stop()
        self._live_down()
        self.panel.set_listening(False)
        self.panel.hide_confirm()
        self._confirm_id = None
        self.bubble.dismiss()
        if self.busy:
            if self.reply_started:
                self.panel.end_reply()
            self.panel.add_note("Lost the connection to my brain.", error=True)
        self.busy = False
        self.speech_open = False
        self.reply_started = False
        self.had_reply = False
        self.turn = None
        self.panel.set_busy(False)
        self.mascot.flash_state("confused", 2500)

    def _note_once(self, text: str, error: bool = True) -> None:
        if text not in self._noted:
            self._noted.add(text)
            self.panel.add_note(text, error=error)

    def _refresh_status(self) -> None:
        if not self.link.is_connected:
            return
        if not self.model_ok:
            self.panel.set_status("● Brain problem")
            return
        brain = (f"online ({self._provider})" if self._provider else "online brain") if self.model == "cloud" \
            else self.model
        bits = [f"● ready · {brain}"]
        if self._tps:
            bits.append(f"{self._tps} tok/s")
        v = self.voice
        if v.get("loading"):
            bits.append("voice loading…")
        else:
            bits.append(f"voice: {v['tts']}" if v.get("tts") else "voice: off")
            bits.append("mic: ready" if v.get("stt_ready") else "mic: off")
            if self.wake_on:
                bits.append(f"wake: on" if v.get("wake_ready") else "wake: off")
        self.panel.set_status(" · ".join(bits))

    def _report_voice(self) -> None:
        v = self.voice
        if v.get("loading"):
            return
        if v.get("tts_note"):
            self._note_once("Voice: " + v["tts_note"], error=not v.get("tts"))
        if v.get("stt_error"):
            self._note_once("Microphone input unavailable: " + v["stt_error"], error=False)
        elif v.get("stt_note"):
            self._note_once("Listening: " + v["stt_note"], error=False)
        if self.wake_on and v.get("wake_error"):
            self._note_once(f"Wake word unavailable: {v['wake_error']}", error=False)

    def on_message(self, msg: dict) -> None:
        kind = msg.get("type")
        if kind == "hello":
            self.model = msg.get("model")
            self.model_ok = bool(msg.get("brain_ok"))
            self.online_available = bool(msg.get("online_available"))
            self.settings = msg.get("settings") or {}
            self._provider = None
            self.voice.update(msg.get("voice") or {})
            if self.model_ok:
                self._noted.clear()
            else:
                self._note_once(msg.get("error") or "My brain isn't ready.")
            self._refresh_status()
            self._report_voice()
            self.memory_on = bool((msg.get("memory") or {}).get("enabled"))
            self.live_info = msg.get("live") or {}
            if (self.live_info.get("available") and self.live_info.get("auto")
                    and not self.live_wanted and not self._live_announced):
                self.start_live()
            elif self.live_wanted:       # the brain restarted: reconnect
                self.link.send({"type": "live", "op": "start"})
            aw = msg.get("awareness") or {}
            self.aware = bool(aw.get("enabled"))
            self.watch = bool(aw.get("watch"))
            tools = msg.get("tools") or {}
            if tools.get("enabled") and tools.get("names"):
                folders = ", ".join(sorted({Path(f).name for f in tools.get("folders", [])}))
                self._note_once(
                    f"I can open apps and work with files in: {folders}. "
                    "Anything risky (deleting, moving) needs your OK first.", error=False)
            return
        if kind == "voice_status":
            self.voice.update({k: v for k, v in msg.items() if k != "type"})
            self._refresh_status()
            self._report_voice()
            return
        if (kind or "").startswith("live_") or kind == "confirm_cancel" or (kind == "confirm_request" and msg.get("live")):
            self._on_live_message(kind, msg)
            return
        if kind == "reset_ok":
            self.panel.add_note("(conversation reset)")
            return

        if kind == "settings_state":
            self.settings = {k: v for k, v in msg.items() if k != "type"}
            return
        if kind == "settings_notice":
            self.panel.add_note(msg.get("text", "Settings reloaded."), error=bool(msg.get("error")))
            if isinstance(msg.get("state"), dict):
                self.settings = msg["state"]
            return
        if kind == "key_status":
            self.key_dialog.set_status(msg.get("providers") or [])
            notice = str(msg.get("notice") or "")
            if notice:
                self.panel.add_note(notice, error=bool(msg.get("error")))
            return
        if kind == "memory_list":
            self.memwin.set_items(msg.get("items") or [], msg.get("note"))
            return
        if kind == "memory_added":
            for item in msg.get("items") or []:
                self.panel.add_note(f"📝 I'll remember: {item.get('text', '')}  "
                                    "(right-click > What I remember… to review or remove it)", error=False)
            if self.memwin.isVisible():
                self.memwin.refresh()
            return
        if kind == "reminder":
            self._alert_queue.append(msg)
            self._show_next_alert()
            return
        if kind == "alert_audio":
            # a question that is waiting for your answer ("force") is spoken even while a turn is in progress
            if self.speak and (msg.get("force") or not (self.busy or self.speech_open or self.recorder.active)):
                try:
                    wav = base64.b64decode(msg.get("wav", ""))
                except Exception:
                    return
                self.player.enqueue(wav, msg.get("envelope") or [], int(msg.get("frame_ms", 30)))
            return
        if kind == "suggestion":
            if not (self.busy or self.speech_open or self.recorder.active or self.dnd):
                self.bubble.show_for(msg.get("id", ""), msg.get("text", "I noticed something."),
                                     self.mascot.frameGeometry())
                self.mascot.flash_state("surprised", 900)
            else:
                self.link.send({"type": "suggestion_response", "id": msg.get("id", ""), "accept": False})
            return

        # everything below belongs to one turn; ignore leftovers from older ones
        if kind == "wake_result":
            self.wake.deliver_result(int(msg.get("seq", -1)), bool(msg.get("wake")), bool(msg.get("command")))
            return
        if kind == "wake_rejected":   # a false alarm: it wasn't addressed to me
            if not self.busy and self.mascot.state in ("thinking", "listening"):
                self.mascot.set_state("idle")
            self._refresh_status()
            return
        if kind == "state":
            if msg.get("state") in ("transcribing", "starting") and not self.busy:
                self._begin_turn()   # the brain started a turn (e.g. from "Hey Nova ...")
            if msg.get("turn") is not None:
                self.turn = msg["turn"]
            if msg.get("state") == "transcribing":
                self.panel.set_status("● transcribing…")
            return
        if msg.get("turn") != self.turn:
            return

        if kind == "notice":
            self.panel.add_note(msg.get("text", ""), error=False)
        elif kind == "transcript":
            self.panel.add_user(msg.get("text", ""))
            self.panel.set_status("● thinking…")
        elif kind == "token":
            piece = msg.get("text", "")
            if not self.reply_started:
                self.reply_started = True
                self.had_reply = True
                self.panel.begin_reply()
                if self.mascot.state != "speaking":
                    self.mascot.set_state("speaking")
            self.panel.append_reply(piece)
            if not (self.speak and self.voice.get("tts")):
                self.mascot.pulse_mouth()
        elif kind == "tool_start":
            self.mascot.set_state("working")
        elif kind == "tool_result":
            text = (msg.get("text") or "").strip()
            if text and (not msg.get("ok", True) or "\n" in text):
                self.panel.add_note(("" if msg.get("ok", True) else "✗ ") + text[:500], error=not msg.get("ok", True))
            if self.busy:
                self.mascot.set_state("thinking")
        elif kind == "confirm_request":
            self._confirm_id = msg.get("id")
            if not self.panel.isVisible():
                self.panel.place_near(self.mascot.frameGeometry())
                self.panel.show_and_focus()
            self.panel.ask_confirm(msg.get("summary", "Do something on your PC"))
            self.mascot.set_state("confused")
        elif kind == "audio":
            if not self.speak or self.turn == self._muted_turn:
                return
            try:
                wav = base64.b64decode(msg.get("wav", ""))
            except Exception:
                return
            self.player.enqueue(wav, msg.get("envelope") or [], int(msg.get("frame_ms", 30)))
        elif kind == "error":
            if self.reply_started:
                self.panel.end_reply()
                self.reply_started = False
            self.panel.add_note(msg.get("message", "Something went wrong."), error=True)
        elif kind == "done":
            self._finish(msg)
        elif kind == "speech_end":
            self.speech_open = False
            self._maybe_finish_visuals()

    def _finish(self, msg: dict) -> None:
        self.panel.hide_confirm()
        self._confirm_id = None
        self.busy = False
        self.panel.set_busy(False)
        cancelled = bool(msg.get("cancelled"))
        if self.reply_started:
            self.panel.end_reply()
        if cancelled:
            self.panel.add_note("(stopped)")
            self.had_reply = False
        stats = msg.get("stats") or {}
        if stats.get("provider"):          # this reply came from an online brain
            self._provider, self.model, self.model_ok, self._tps = stats["provider"], "cloud", True, None
        elif stats.get("tok_per_s"):
            self._tps = stats["tok_per_s"]
        self._refresh_status()
        self.reply_started = False
        self._maybe_finish_visuals()


def main() -> int:
    cfg = load_config()
    setup_logging("face")

    def _excepthook(exc_type, exc, tb):
        logging.getLogger("face").critical("Unhandled error", exc_info=(exc_type, exc, tb))

    sys.excepthook = _excepthook

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    DATA_DIR.mkdir(exist_ok=True)
    lock = QLockFile(str(DATA_DIR / "face.lock"))
    if not lock.tryLock(100):
        log.warning("The mascot is already running - exiting.")
        return 0

    companion = CompanionApp(cfg, get_token())
    companion.start()
    code = app.exec()
    lock.unlock()
    return code


if __name__ == "__main__":
    sys.exit(main())
