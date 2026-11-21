"""The animated mascot: a small floating robot drawn with QPainter."""
from __future__ import annotations

import math
import random
import time

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

BODY_TOP = QColor("#8ff0e0")
BODY_BOTTOM = QColor("#35a9c4")
EAR = QColor("#2b8aa3")
PLATE = QColor("#10243a")
GLOW = QColor(95, 243, 255)
GREEN = QColor(120, 255, 160)
AMBER = QColor(255, 196, 80)
PINK = QColor(255, 143, 177, 120)

STATES = ("idle", "thinking", "working", "speaking", "listening", "happy", "confused", "surprised", "sleeping")
# Redraw interval per state (ms): calm states redraw rarely to stay cheap on the CPU.
INTERVALS = {
    "idle": 80,
    "thinking": 40,
    "speaking": 33,
    "listening": 40,
    "working": 40,
    "happy": 50,
    "confused": 60,
    "surprised": 60,
    "sleeping": 120,
}
LOGICAL = 200  # the mascot is drawn on a 200x200 canvas and scaled


def _pen(color: QColor, width: float) -> QPen:
    pen = QPen(color)
    pen.setWidthF(width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return pen


def _font(size: int) -> QFont:
    font = QFont("Segoe UI")
    font.setPointSize(int(size))
    font.setBold(True)
    return font


def _alpha(color: QColor, a: int) -> QColor:
    c = QColor(color)
    c.setAlpha(max(0, min(255, a)))
    return c


class MascotWindow(QWidget):
    clicked = Signal()
    moved = Signal()
    context_requested = Signal(QPoint)

    def __init__(self, scale: float = 1.0):
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._scale = max(0.5, float(scale))
        self.setFixedSize(int(LOGICAL * self._scale), int(LOGICAL * self._scale))

        self._state = "idle"
        self._flash_id = 0
        self._t0 = time.monotonic()
        self._mouth = 0.0
        self._mouth_target = 0.0
        self._eye_open = 1.0
        self._audio_mouth = False
        self._listen_level = 0.0
        self._blink_start: float | None = None
        self._next_blink = self._t0 + random.uniform(2.0, 5.0)

        self._press_global: QPoint | None = None
        self._press_window: QPoint | None = None
        self._dragged = False

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(INTERVALS["idle"])

    # ---- public API ---------------------------------------------------------
    @property
    def state(self) -> str:
        return self._state

    @property
    def is_pressed(self) -> bool:
        """True while you're holding or dragging the mascot."""
        return self._press_global is not None

    def set_state(self, state: str) -> None:
        self._flash_id += 1  # cancels any pending flash
        self._apply_state(state)

    def flash_state(self, state: str, ms: int) -> None:
        """Show `state` briefly, then go back to idle (unless something else happened)."""
        self._flash_id += 1
        flash_id = self._flash_id
        self._apply_state(state)
        QTimer.singleShot(ms, lambda: self._end_flash(flash_id))

    def pulse_mouth(self) -> None:
        """Wiggle the mouth for a moment (used when there is no audio to follow)."""
        self._mouth_target = random.uniform(0.5, 1.0)

    def set_mouth_level(self, level: float | None) -> None:
        """Drive the mouth from the audio loudness (0..1). None hands control back."""
        if level is None:
            self._audio_mouth = False
            self._mouth_target = 0.0
        else:
            self._audio_mouth = True
            self._mouth_target = max(0.0, min(1.0, float(level)))

    def set_listen_level(self, level: float) -> None:
        self._listen_level = max(0.0, min(1.0, float(level)))

    # ---- internals ----------------------------------------------------------
    def _apply_state(self, state: str) -> None:
        if state not in STATES:
            return
        self._state = state
        self._timer.setInterval(INTERVALS[state])
        self.update()

    def _end_flash(self, flash_id: int) -> None:
        if flash_id == self._flash_id:
            self._apply_state("idle")

    def _tick(self) -> None:
        now = time.monotonic()
        # mouth
        if self._audio_mouth:
            pass  # the target is set from the audio
        elif self._state == "speaking":
            self._mouth_target *= 0.82
        else:
            self._mouth_target = 0.0
        self._mouth += (self._mouth_target - self._mouth) * 0.45
        # blinking
        if self._blink_start is not None:
            prog = (now - self._blink_start) / 0.16
            if prog >= 1.0:
                self._blink_start = None
                self._next_blink = now + random.uniform(2.5, 6.0)
                self._eye_open = 1.0
            else:
                self._eye_open = 1.0 - math.sin(prog * math.pi) * 0.92
        elif now >= self._next_blink:
            self._blink_start = now
        self.update()

    # ---- drawing ------------------------------------------------------------
    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(self._scale, self._scale)

        t = time.monotonic() - self._t0
        st = self._state
        sleeping = st == "sleeping"
        bob = math.sin(t * (1.1 if sleeping else 2.2)) * (1.5 if sleeping else 3.0)
        cx, cy = 100.0, 108.0 + bob

        # soft shadow on the "floor"
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 55))
        p.drawEllipse(QPointF(cx, 184), 40 - bob * 1.2, 7)

        # antenna
        sway = math.sin(t * (4.0 if st == "thinking" else 2.5)) * (6 if st == "thinking" else 4)
        tip = QPointF(cx + sway, cy - 74)
        p.setPen(_pen(EAR, 3))
        p.drawLine(QPointF(cx, cy - 48), tip)
        if st in ("thinking", "working"):
            bulb = _alpha(AMBER, 150 + int(100 * math.sin(t * 6)))
        elif st == "listening":
            bulb = _alpha(GREEN, 170 + int(80 * math.sin(t * 8)))
        elif sleeping:
            bulb = _alpha(GLOW, 60)
        else:
            bulb = _alpha(GLOW, 230)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(_alpha(bulb, 70))
        p.drawEllipse(tip, 9, 9)
        p.setBrush(bulb)
        p.drawEllipse(tip, 5.5, 5.5)

        # ears
        p.setBrush(EAR)
        p.drawRoundedRect(QRectF(cx - 68, cy - 12, 12, 26), 5, 5)
        p.drawRoundedRect(QRectF(cx + 56, cy - 12, 12, 26), 5, 5)

        # head
        grad = QLinearGradient(0, cy - 50, 0, cy + 50)
        grad.setColorAt(0.0, BODY_TOP)
        grad.setColorAt(1.0, BODY_BOTTOM)
        p.setBrush(QBrush(grad))
        p.setPen(_pen(QColor(20, 90, 110, 120), 2))
        p.drawRoundedRect(QRectF(cx - 60, cy - 50, 120, 100), 38, 38)

        # face plate
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(PLATE)
        p.drawRoundedRect(QRectF(cx - 47, cy - 34, 94, 60), 24, 24)

        # eyes
        look_x = look_y = 0.0
        if st == "thinking":
            look_x, look_y = 5.0, -5.0
        elif st == "idle":
            look_x = math.sin(t * 0.7) * 2.5
        elif st == "working":
            look_x, look_y = -4.0, 4.0
        eye_color = _alpha(GLOW, 110) if sleeping else GLOW

        if st in ("happy", "sleeping"):
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(_pen(eye_color, 4))
            for side in (-1, 1):
                rect = QRectF(cx + side * 22 - 9, cy - 14, 18, 14)
                # happy: ^ ^ (upper arc)   sleeping: u u (lower arc)
                start = 20 if st == "happy" else 200
                p.drawArc(rect, start * 16, 140 * 16)
        else:
            rx, ry = 8.0, 10.0
            if st == "surprised":
                rx, ry = 9.5, 13.0
            elif st == "listening":
                rx, ry = 9.0, 11.0 + 5.0 * self._listen_level
            p.setPen(Qt.PenStyle.NoPen)
            for side in (-1, 1):
                ex = cx + side * 22 + look_x
                ey = cy - 10 + look_y
                this_ry = ry
                if st == "confused":
                    this_ry = ry * (1.2 if side < 0 else 0.75)
                this_ry = max(1.5, this_ry * self._eye_open)
                p.setBrush(_alpha(GLOW, 45))
                p.drawEllipse(QPointF(ex, ey), rx + 4, this_ry + 4)
                p.setBrush(GLOW)
                p.drawEllipse(QPointF(ex, ey), rx, this_ry)
                if self._eye_open > 0.5:
                    p.setBrush(QColor(255, 255, 255, 190))
                    p.drawEllipse(QPointF(ex - rx * 0.3, ey - this_ry * 0.4), 2.2, 2.2)
            if st == "confused":
                p.setPen(_pen(GLOW, 3))
                p.drawLine(QPointF(cx + 14, cy - 29), QPointF(cx + 32, cy - 34))

        # cheeks
        if st == "happy":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(PINK)
            p.drawEllipse(QPointF(cx - 34, cy + 8), 8, 5)
            p.drawEllipse(QPointF(cx + 34, cy + 8), 8, 5)

        # mouth
        my = cy + 12
        if self._mouth > 0.06:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(_alpha(GLOW, 225))
            p.drawEllipse(QPointF(cx, my + 2), 8, 1.5 + 7.5 * self._mouth)
        elif st == "surprised":
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(_pen(GLOW, 3))
            p.drawEllipse(QPointF(cx, my + 3), 5, 6)
        elif st == "confused":
            path = QPainterPath(QPointF(cx - 10, my + 3))
            path.cubicTo(QPointF(cx - 5, my - 3), QPointF(cx + 2, my + 8), QPointF(cx + 10, my))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(_pen(GLOW, 3))
            p.drawPath(path)
        elif st in ("thinking", "working"):
            p.setPen(_pen(GLOW, 3))
            p.drawLine(QPointF(cx - 6, my + 3), QPointF(cx + 6, my + 3))
        elif sleeping:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(_pen(_alpha(GLOW, 110), 2.5))
            p.drawEllipse(QPointF(cx, my + 3), 3, 2.5)
        else:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(_pen(GLOW, 3))
            p.drawArc(QRectF(cx - 11, my - 6, 22, 14), 200 * 16, 140 * 16)

        # little extras per state
        if st == "thinking":
            p.setPen(Qt.PenStyle.NoPen)
            for i in range(3):
                level = 0.5 + 0.5 * math.sin(t * 5 - i * 0.9)
                p.setBrush(_alpha(AMBER, 80 + int(175 * level)))
                p.drawEllipse(QPointF(cx + 44 + i * 10, cy - 62), 3.2, 3.2)
        elif st == "working":
            gx, gy = cx + 52, cy - 58
            angle = t * 3.0
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(_pen(AMBER, 2.5))
            p.drawEllipse(QPointF(gx, gy), 5.5, 5.5)
            for k in range(6):
                a = angle + k * math.pi / 3
                p.drawLine(QPointF(gx + 5.5 * math.cos(a), gy + 5.5 * math.sin(a)),
                           QPointF(gx + 9.5 * math.cos(a), gy + 9.5 * math.sin(a)))
        elif st == "confused":
            p.setPen(_pen(AMBER, 2))
            p.setFont(_font(20))
            p.drawText(QPointF(cx + 46 + math.sin(t * 4) * 2, cy - 50), "?")
        elif sleeping:
            p.setPen(_pen(_alpha(GLOW, 200), 1.5))
            for k in range(3):
                phase = (t * 0.6 + k / 3.0) % 1.0
                p.setPen(_pen(_alpha(GLOW, int(230 * (1 - phase))), 1.5))
                p.setFont(_font(9 + phase * 8))
                p.drawText(QPointF(cx + 40 + phase * 14, cy - 44 - phase * 26), "z")
        p.end()

    # ---- mouse: click toggles chat, drag moves, right-click opens the menu ---
    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_global = event.globalPosition().toPoint()
            self._press_window = self.frameGeometry().topLeft()
            self._dragged = False
        elif event.button() == Qt.MouseButton.RightButton:
            self.context_requested.emit(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event) -> None:
        if self._press_global is None or self._press_window is None:
            return
        delta = event.globalPosition().toPoint() - self._press_global
        if not self._dragged and delta.manhattanLength() > 6:
            self._dragged = True
        if self._dragged:
            self.move(self._press_window + delta)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._press_global is not None:
            if not self._dragged:
                self.clicked.emit()
            self._press_global = None
            self._press_window = None
            self._dragged = False

    def moveEvent(self, event) -> None:
        super().moveEvent(event)
        self.moved.emit()
