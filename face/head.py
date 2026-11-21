"""Nova's floating head: a draggable, always-on-top face that lives on the desktop.

It shows up when a voice call starts (the mic button in the main window), follows the call with facial
expressions (listening, thinking, talking with the voice level), and a tap on it opens a small chat panel for
when you'd rather type. Drag it anywhere, on any screen. Right-click for the menu.

The face is face/assets/nova_head.png (a sculpted head). The sculpt has blank eyes and no brows, so the
expressions are painted on top of it: irises that follow your cursor, eyelids for blinks/squints/sleep,
soft brows, and a mouth that opens and smiles.
"""
from __future__ import annotations

import json
import math
import random
import time
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (QAction, QBrush, QColor, QCursor, QGuiApplication, QPainter, QPainterPath, QPen,
                           QPixmap, QRadialGradient)
from PySide6.QtWidgets import QMenu, QWidget

ASSET = Path(__file__).with_name("assets") / "nova_head.png"

# feature positions in the 704x862 source image
EYES = [  # centre x, centre y, half-width, half-height, iris radius
    (365.0, 397.0, 55.0, 16.0, 14.0),
    (590.0, 395.0, 42.0, 15.0, 12.0),
]
BROWS = [((302, 356), (360, 342), (425, 352)), ((545, 350), (600, 340), (642, 352))]
MOUTH = (418.0, 592.0, 684.0)          # left x, right x, lip-line y
SKIN = QColor(176, 174, 174)
AURA = {
    "idle": QColor(120, 140, 255), "listening": QColor(60, 220, 140), "user": QColor(60, 220, 140),
    "thinking": QColor(170, 110, 255), "working": QColor(255, 170, 60), "speaking": QColor(80, 170, 255),
    "happy": QColor(255, 200, 80), "surprised": QColor(255, 120, 120), "confused": QColor(255, 150, 90),
    "sleeping": QColor(90, 90, 120), "connecting": QColor(140, 140, 160),
}

# per expression: lid (0 open .. 1 closed), lower lid raise, brow lift (L, R), mouth open, smile, tilt (deg),
# pupil size, gaze override (None = follow the cursor)
EXPR = {
    "idle":      dict(lid=0.12, low=0.0, brow=(0, 0),    mouth=0.0,  smile=0.25, tilt=0.0,  pupil=1.0,  gaze=None),
    "listening": dict(lid=0.0,  low=0.0, brow=(5, 5),    mouth=0.0,  smile=0.15, tilt=-4.0, pupil=1.05, gaze=(0, 0)),
    "user":      dict(lid=0.0,  low=0.0, brow=(6, 6),    mouth=0.05, smile=0.1,  tilt=-5.0, pupil=1.1,  gaze=(0, 0)),
    "thinking":  dict(lid=0.25, low=0.1, brow=(9, -2),   mouth=0.0,  smile=-0.1, tilt=5.0,  pupil=0.95, gaze=(0.7, -0.8)),
    "working":   dict(lid=0.3,  low=0.15, brow=(-3, -3), mouth=0.0,  smile=0.0,  tilt=2.0,  pupil=0.9,  gaze=(-0.3, 0.6)),
    "speaking":  dict(lid=0.08, low=0.05, brow=(3, 3),   mouth=0.0,  smile=0.35, tilt=0.0,  pupil=1.0,  gaze=(0, 0)),
    "happy":     dict(lid=0.15, low=0.55, brow=(6, 6),   mouth=0.25, smile=1.0,  tilt=-3.0, pupil=1.05, gaze=(0, 0)),
    "surprised": dict(lid=0.0,  low=0.0, brow=(14, 14),  mouth=0.7,  smile=-0.3, tilt=0.0,  pupil=0.7,  gaze=(0, 0)),
    "confused":  dict(lid=0.2,  low=0.1, brow=(12, -4),  mouth=0.05, smile=-0.4, tilt=8.0,  pupil=0.9,  gaze=(-0.5, -0.2)),
    "sleeping":  dict(lid=1.0,  low=0.0, brow=(-2, -2),  mouth=0.08, smile=0.0,  tilt=6.0,  pupil=1.0,  gaze=(0, 0.5)),
}
EXPR["connecting"] = EXPR["idle"]
SCALE = 0.32
PAD = 26


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


class FloatingHead(QWidget):
    tapped = Signal()
    open_main = Signal()
    end_call = Signal()
    hide_requested = Signal()

    def __init__(self, scale: float = SCALE):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.Tool | Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowTitle("Nova")
        self.pix = QPixmap(str(ASSET))
        img = self.pix.toImage()
        # eyelid colour = the real skin just above each eye, so closed lids blend into the sculpt
        self.lid_colors = [img.pixelColor(int(e[0]), int(e[1] - e[3] - 14)) for e in EYES]
        self.scale = scale
        self.setFixedSize(int(self.pix.width() * scale) + PAD * 2, int(self.pix.height() * scale) + PAD * 2)
        self.state = "idle"
        self.level = 0.0                # voice level 0..1 (talking / hearing)
        self.call_on = False
        self._cur = {k: (list(v) if isinstance(v, tuple) else v) for k, v in EXPR["idle"].items()}
        self._cur["gaze"] = [0.0, 0.0]
        self._blink = 0.0               # 0..1 extra lid while blinking
        self._next_blink = time.monotonic() + 2
        self._flash_until = 0.0
        self._flash_back = "idle"
        self._t0 = time.monotonic()
        self._press: QPoint | None = None
        self._drag_from: QPoint | None = None
        self._dragged = False
        self._mouth_smooth = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(33)

    # ---- public ------------------------------------------------------------
    def set_state(self, state: str) -> None:
        if state not in EXPR:
            state = "idle"
        if time.monotonic() < self._flash_until:
            self._flash_back = state
            return
        self.state = state

    def flash(self, state: str, ms: int = 1200) -> None:
        back = self.state if time.monotonic() >= self._flash_until else self._flash_back
        self.state = state if state in EXPR else "idle"
        self._flash_until = time.monotonic() + ms / 1000
        self._flash_back = back

    def set_level(self, level: float) -> None:
        self.level = max(0.0, min(1.0, float(level or 0)))

    def place_default(self) -> None:
        area = QGuiApplication.primaryScreen().availableGeometry()
        self.move(area.right() - self.width() - 24, area.bottom() - self.height() - 12)

    # ---- animation -----------------------------------------------------------
    def _tick(self) -> None:
        now = time.monotonic()
        if self._flash_until and now >= self._flash_until:
            self._flash_until = 0.0
            self.state = self._flash_back
        target = EXPR.get(self.state, EXPR["idle"])
        k = 0.18
        for key in ("lid", "low", "mouth", "smile", "tilt", "pupil"):
            self._cur[key] = _lerp(self._cur[key], target[key], k)
        self._cur["brow"] = [_lerp(self._cur["brow"][i], target["brow"][i], k) for i in range(2)]
        # eyes: follow the cursor unless the expression looks somewhere on purpose
        if target["gaze"] is None or (self.state in ("listening", "speaking", "user") and not self.call_on):
            c = self.mapFromGlobal(QCursor.pos())
            dx = (c.x() - self.width() / 2) / 400
            dy = (c.y() - self.height() * 0.42) / 400
            g = (max(-1, min(1, dx)), max(-1, min(1, dy)))
        else:
            g = target["gaze"]
        self._cur["gaze"] = [_lerp(self._cur["gaze"][i], g[i], 0.2) for i in range(2)]
        # blinking (not while asleep)
        if self.state != "sleeping" and now >= self._next_blink:
            self._blink = 1.0
            self._next_blink = now + random.uniform(2.2, 5.5) + (0.0 if random.random() > 0.2 else -1.9)
        self._blink = max(0.0, self._blink - 0.16)
        # talking: the mouth follows the voice level, smoothed
        want = self.level if self.state in ("speaking",) else (self.level * 0.25 if self.state == "user" else 0.0)
        self._mouth_smooth = _lerp(self._mouth_smooth, want, 0.45)
        self.update()

    # ---- painting ---------------------------------------------------------------
    def paintEvent(self, _ev) -> None:
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        t = time.monotonic() - self._t0
        color = AURA.get(self.state, AURA["idle"])
        # aura behind the head (pulses with the voice level)
        cx, cy = self.width() / 2, self.height() * 0.47
        r = self.width() * (0.46 + 0.04 * math.sin(t * 2.2) + 0.08 * self.level)
        grad = QRadialGradient(QPointF(cx, cy), r)
        c1 = QColor(color); c1.setAlpha(90 if self.state != "sleeping" else 40)
        c2 = QColor(color); c2.setAlpha(0)
        grad.setColorAt(0.55, c1); grad.setColorAt(1.0, c2)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(grad))
        p.drawEllipse(QPointF(cx, cy), r, r * 1.08)

        # head transform: breathing bob + expression tilt, in source-image coordinates
        bob = math.sin(t * 1.6) * 2.0 + (math.sin(t * 9) * 1.2 * self.level if self.state == "speaking" else 0)
        p.save()
        p.translate(PAD + self.pix.width() * self.scale / 2, PAD + self.pix.height() * self.scale * 0.55 + bob)
        p.rotate(self._cur["tilt"] + math.sin(t * 0.7) * 1.2)
        p.scale(self.scale, self.scale)
        p.translate(-self.pix.width() / 2, -self.pix.height() * 0.55)
        p.drawPixmap(0, 0, self.pix)
        self._paint_brows(p)
        for i, eye in enumerate(EYES):
            self._paint_eye(p, i, *eye)
        self._paint_mouth(p)
        p.restore()

        if self.state == "sleeping":
            p.setPen(QColor(200, 200, 255, 200))
            f = p.font(); f.setBold(True)
            for i in range(3):
                ph = (t * 0.6 + i / 3) % 1.0
                f.setPointSizeF(8 + 6 * ph); p.setFont(f)
                p.setOpacity(1 - ph)
                p.drawText(QPointF(self.width() * 0.72 + 14 * ph, self.height() * 0.32 - 40 * ph), "z")
            p.setOpacity(1)
        p.end()

    def _paint_eye(self, p: QPainter, i: int, ex: float, ey: float, rx: float, ry: float, ir: float) -> None:
        eye = QPainterPath()
        eye.addEllipse(QPointF(ex, ey), rx, ry)
        p.save()
        p.setClipPath(eye)
        # iris + pupil, looking where the gaze points
        gx, gy = self._cur["gaze"]
        ix, iy = ex + gx * rx * 0.45, ey + gy * ry * 0.35
        iris = QRadialGradient(QPointF(ix, iy), ir)
        iris.setColorAt(0.0, QColor(70, 92, 120)); iris.setColorAt(0.75, QColor(48, 62, 84))
        iris.setColorAt(1.0, QColor(28, 32, 42))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(iris))
        p.drawEllipse(QPointF(ix, iy), ir, ir)
        p.setBrush(QColor(12, 12, 16))
        pr = ir * 0.45 * self._cur["pupil"] * (1 + 0.15 * self.level)
        p.drawEllipse(QPointF(ix, iy), pr, pr)
        p.setBrush(QColor(255, 255, 255, 210))
        p.drawEllipse(QPointF(ix - ir * 0.35, iy - ir * 0.35), ir * 0.18, ir * 0.18)
        # upper lid comes down, lower lid comes up (smiling eyes)
        lid = min(1.0, self._cur["lid"] + self._blink)
        top = ey - ry - 2
        edge = top + (2 * ry + 4) * lid
        p.setBrush(self.lid_colors[i])
        p.drawRect(QRectF(ex - rx - 2, top - 2, rx * 2 + 4, edge - top + 2))
        low = self._cur["low"] * (1 - lid)
        if low > 0.01:
            lo_edge = ey + ry + 2 - (2 * ry) * low * 0.6
            path = QPainterPath(QPointF(ex - rx - 2, ey + ry + 4))
            path.lineTo(ex - rx - 2, lo_edge + ry * 0.3)
            path.quadTo(QPointF(ex, lo_edge - ry * 0.5), QPointF(ex + rx + 2, lo_edge + ry * 0.3))
            path.lineTo(ex + rx + 2, ey + ry + 4)
            p.setBrush(self.lid_colors[i].darker(104))
            p.drawPath(path)
        p.setPen(QPen(QColor(70, 66, 66, 200), 3.0))
        if lid > 0.02:
            p.drawLine(QPointF(ex - rx, edge), QPointF(ex + rx, edge))
        p.restore()

    def _paint_brows(self, p: QPainter) -> None:
        pen = QPen(QColor(84, 78, 78, 150), 10.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        p.setPen(pen); p.setBrush(Qt.BrushStyle.NoBrush)
        for i, (a, m, b) in enumerate(BROWS):
            lift = self._cur["brow"][i] + (2.5 * self.level if self.state == "speaking" else 0)
            path = QPainterPath(QPointF(a[0], a[1] - lift * 1.0))
            path.quadTo(QPointF(m[0], m[1] - lift * 1.8), QPointF(b[0], b[1] - lift * 1.4))
            p.drawPath(path)

    def _paint_mouth(self, p: QPainter) -> None:
        x0, x1, y = MOUTH
        mid = (x0 + x1) / 2
        smile = self._cur["smile"]
        open_ = max(self._cur["mouth"], self._mouth_smooth * 1.1)
        corner = y - smile * 16
        p.setPen(Qt.PenStyle.NoPen)
        if open_ > 0.03:
            h = 34 * open_
            w = (x1 - x0) * (0.42 if self.state == "surprised" else 0.36 + 0.06 * smile)
            path = QPainterPath(QPointF(mid - w, corner))
            path.cubicTo(QPointF(mid - w * 0.5, y - h * 0.35), QPointF(mid + w * 0.5, y - h * 0.35), QPointF(mid + w, corner))
            path.cubicTo(QPointF(mid + w * 0.6, y + h * 1.05), QPointF(mid - w * 0.6, y + h * 1.05), QPointF(mid - w, corner))
            grad = QRadialGradient(QPointF(mid, y + h * 0.3), w)
            grad.setColorAt(0, QColor(48, 18, 24)); grad.setColorAt(1, QColor(80, 40, 46))
            p.setBrush(QBrush(grad)); p.drawPath(path)
            if open_ > 0.2:   # a hint of upper teeth
                p.save(); p.setClipPath(path)
                p.setBrush(QColor(232, 228, 222))
                p.drawRect(QRectF(mid - w, y - h * 0.4, w * 2, h * 0.32))
                p.restore()
        # the lip line, bent into a smile or a frown
        pen = QPen(QColor(92, 70, 72, 150), 3.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        p.setPen(pen); p.setBrush(Qt.BrushStyle.NoBrush)
        line = QPainterPath(QPointF(x0 + 4, corner))
        line.quadTo(QPointF(mid, y + smile * 8), QPointF(x1 - 4, corner))
        p.drawPath(line)

    # ---- drag / tap / menu ------------------------------------------------------
    def mousePressEvent(self, ev) -> None:
        if ev.button() == Qt.MouseButton.LeftButton:
            self._press = ev.globalPosition().toPoint()
            self._drag_from = self._press - self.frameGeometry().topLeft()
            self._dragged = False

    def mouseMoveEvent(self, ev) -> None:
        if self._press is None:
            return
        pos = ev.globalPosition().toPoint()
        if not self._dragged and (pos - self._press).manhattanLength() > 5:
            self._dragged = True
            self.flash("surprised", 500)
        if self._dragged:
            self.move(pos - self._drag_from)

    def mouseReleaseEvent(self, ev) -> None:
        if ev.button() != Qt.MouseButton.LeftButton or self._press is None:
            return
        tapped = not self._dragged
        self._press = None
        if tapped:
            self.flash("happy", 900)
            self.tapped.emit()

    def contextMenuEvent(self, ev) -> None:
        menu = QMenu(self)
        a_chat = QAction("Chat with Nova", menu); a_chat.triggered.connect(self.tapped.emit)
        a_main = QAction("Open the main window", menu); a_main.triggered.connect(self.open_main.emit)
        menu.addAction(a_chat); menu.addAction(a_main)
        if self.call_on:
            a_end = QAction("End the voice call", menu); a_end.triggered.connect(self.end_call.emit)
            menu.addAction(a_end)
        menu.addSeparator()
        a_hide = QAction("Hide the head", menu); a_hide.triggered.connect(self.hide_requested.emit)
        menu.addAction(a_hide)
        menu.exec(ev.globalPos())


class HeadController:
    """Runs the floating head next to the main window.

    The web UI publishes its voice-call state as window.__novaFace() (open, activity, level, busy); we poll
    it ~12x a second, show the head while a call is on, and mirror the call's activity as expressions.
    Tapping the head opens a small typed chat that talks to the brain over its own websocket.
    """

    POLL_JS = "(window.__novaFace ? JSON.stringify(window.__novaFace()) : '')"

    def __init__(self, main_window, page, host: str, port: int, token: str, agent_name: str = "Nova"):
        from face.chat_panel import ChatPanel
        from face.link import BrainLink
        self.win, self.page = main_window, page
        self.head = FloatingHead()
        self.head.place_default()
        self.panel = ChatPanel(agent_name)
        self.link = BrainLink(host, port, token)
        self.call_on = False
        self.busy = False            # a typed chat from the head panel is running
        self.reply_started = False
        self.confirm_id = None
        self.pinned = False          # opened the chat: keep the head after the call ends, until hidden
        self.head.tapped.connect(self.toggle_panel)
        self.head.open_main.connect(self.show_main)
        self.head.end_call.connect(lambda: self.page.runJavaScript("window.__novaEndLive && window.__novaEndLive()"))
        self.head.hide_requested.connect(self.hide_all)
        self.panel.send_requested.connect(self.on_send)
        self.panel.stop_requested.connect(lambda: self.link.send({"type": "stop"}))
        self.panel.close_requested.connect(self.panel.hide)
        self.panel.mic_clicked.connect(self.toggle_call)
        self.panel.confirm_answered.connect(self.on_confirm)
        self.link.received.connect(self.on_msg)
        self.link.link_up.connect(lambda: self.panel.set_connected(True))
        self.link.link_down.connect(lambda: self.panel.set_connected(False))
        self.link.start()
        self._poll = QTimer(self.head)
        self._poll.timeout.connect(lambda: self.page.runJavaScript(self.POLL_JS, 0, self._got_state))
        self._poll.start(80)
        self._follow = QTimer(self.head)          # keep the chat panel next to the head while dragging
        self._follow.timeout.connect(self._follow_head)
        self._follow.start(60)
        self._last_head_pos = self.head.pos()

    # ---- voice call state from the web UI ---------------------------------------
    def _got_state(self, raw) -> None:
        if not raw:
            return
        try:
            st = json.loads(raw)
        except Exception:
            return
        was = self.call_on
        self.call_on = bool(st.get("open"))
        self.head.call_on = self.call_on
        self.panel.set_listening(self.call_on)
        if self.call_on and not was:
            self.head.show(); self.head.raise_()
            self.head.flash("happy", 900)
        elif was and not self.call_on and not self.pinned and not self.panel.isVisible():
            self.head.flash("happy", 700)
            QTimer.singleShot(900, lambda: (not self.call_on and not self.pinned) and self.head.hide())
        if self.busy:
            return  # the typed chat drives the face
        if self.call_on:
            act = st.get("activity") or "listening"
            self.head.set_state({"agent": "speaking"}.get(act, act))
            self.head.set_level(st.get("level") or 0)
        elif st.get("busy"):
            self.head.set_state("thinking"); self.head.set_level(0)
        else:
            self.head.set_state("idle"); self.head.set_level(0)

    def toggle_call(self) -> None:
        self.page.runJavaScript("window.__novaToggleLive && window.__novaToggleLive()")

    # ---- the tap-to-chat panel ------------------------------------------------------
    def toggle_panel(self) -> None:
        if self.panel.isVisible():
            self.panel.hide()
            return
        self.pinned = True
        self.panel.place_near(self.head.frameGeometry())
        self.panel.show_and_focus()

    def hide_all(self) -> None:
        self.pinned = False
        self.panel.hide()
        self.head.hide()

    def _follow_head(self) -> None:
        if self.head.pos() != self._last_head_pos:
            self._last_head_pos = self.head.pos()
            if self.panel.isVisible():
                self.panel.place_near(self.head.frameGeometry())

    def show_main(self) -> None:
        self.win.showNormal(); self.win.raise_(); self.win.activateWindow()

    def on_send(self, text: str) -> None:
        if self.busy:
            return
        self.panel.add_user(text)
        if self.call_on:   # typed words go into the live call
            self.page.runJavaScript(f"window.__novaLiveSay && window.__novaLiveSay({json.dumps(text)})")
            return
        self.busy = True
        self.reply_started = False
        self.panel.set_busy(True)
        self.head.set_state("thinking")
        self.link.send({"type": "chat", "text": text})

    def on_confirm(self, allow: bool) -> None:
        if self.confirm_id:
            self.link.send({"type": "confirm_response", "id": self.confirm_id, "allow": allow})
            self.confirm_id = None
        self.head.set_state("working" if allow else "thinking")

    def on_msg(self, msg: dict) -> None:
        if not self.busy:
            return
        kind = msg.get("type")
        if kind == "notice":
            self.panel.add_note(msg.get("text", ""))
        elif kind == "token":
            if not self.reply_started:
                self.reply_started = True
                self.panel.begin_reply()
                self.head.set_state("speaking")
            self.panel.append_reply(msg.get("text", ""))
            self.head.set_level(0.3 + 0.45 * random.random())
        elif kind == "tool_start":
            self.head.set_state("working"); self.head.set_level(0)
        elif kind == "tool_result":
            if not msg.get("ok", True):
                self.panel.add_note("✗ " + (msg.get("text") or "")[:400], error=True)
                self.head.flash("confused", 1200)
            self.head.set_state("thinking")
        elif kind == "confirm_request":
            self.confirm_id = msg.get("id")
            if not self.panel.isVisible():
                self.toggle_panel()
            self.panel.ask_confirm(msg.get("summary", "Do something on your PC"))
            self.head.set_state("confused")
        elif kind == "error":
            if self.reply_started:
                self.panel.end_reply(); self.reply_started = False
            self.panel.add_note(msg.get("message", "Something went wrong."), error=True)
            self.head.flash("confused", 1500)
        elif kind == "done":
            if self.reply_started:
                self.panel.end_reply()
            self.panel.hide_confirm()
            self.busy = False
            self.reply_started = False
            self.panel.set_busy(False)
            self.head.set_level(0)
            self.head.set_state("idle")
            if not msg.get("cancelled") and not msg.get("error"):
                self.head.flash("happy", 1300)
