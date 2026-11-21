"""A small speech bubble above the mascot for gentle suggestions. It never takes keyboard focus."""
from __future__ import annotations

from PySide6.QtCore import QRect, Qt, QTimer, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

STYLE = """
#bubble { background: rgba(16, 24, 38, 240); border: 1px solid rgba(255,196,80,170); border-radius: 14px; }
QLabel { color: #f2e8d0; font-size: 12px; }
QPushButton { background: #1d8fa3; color: white; border: none; border-radius: 8px; padding: 5px 10px; font-size: 12px; }
QPushButton:hover { background: #26a7bd; }
QPushButton#quiet { background: rgba(255,255,255,24); }
QPushButton#quiet:hover { background: rgba(255,255,255,50); }
"""


class SuggestionBubble(QWidget):
    answered = Signal(str, str)  # (suggestion id, "yes" | "no" | "snooze")

    def __init__(self):
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setStyleSheet(STYLE)
        self.setFixedWidth(300)
        self._sid: str | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        frame = QFrame()
        frame.setObjectName("bubble")
        outer.addWidget(frame)
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(8)
        self.label = QLabel()
        self.label.setWordWrap(True)
        lay.addWidget(self.label)
        row = QHBoxLayout()
        yes = QPushButton("Yes, take a look")
        no = QPushButton("Not now")
        no.setObjectName("quiet")
        quiet = QPushButton("Quiet 1h")
        quiet.setObjectName("quiet")
        yes.clicked.connect(lambda: self._answer("yes"))
        no.clicked.connect(lambda: self._answer("no"))
        quiet.clicked.connect(lambda: self._answer("snooze"))
        for b in (yes, no, quiet):
            row.addWidget(b)
        lay.addLayout(row)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(25_000)
        self._timer.timeout.connect(lambda: self._answer("no"))

    def show_for(self, sid: str, text: str, anchor: QRect) -> None:
        self._sid = sid
        self.label.setText(text)
        self.adjustSize()
        screen = QGuiApplication.screenAt(anchor.center()) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        x = max(area.left(), min(anchor.center().x() - self.width() // 2, area.right() - self.width()))
        y = max(area.top(), anchor.top() - self.height() - 2)
        self.move(x, y)
        self.show()
        self.raise_()
        self._timer.start()

    def reposition(self, anchor: QRect) -> None:
        if self.isVisible():
            self.move(max(0, anchor.center().x() - self.width() // 2), max(0, anchor.top() - self.height() - 2))

    def dismiss(self) -> None:
        self._timer.stop()
        self._sid = None
        self.hide()

    def _answer(self, choice: str) -> None:
        sid, self._sid = self._sid, None
        self._timer.stop()
        self.hide()
        if sid:
            self.answered.emit(sid, choice)


class ReminderBubble(QWidget):
    """A reminder or finished timer. Stays until you answer (or 10 minutes pass). Never takes focus."""

    answered = Signal(str, str)  # (reminder id, "ok" | "snooze")

    def __init__(self, snooze_minutes: int = 10):
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setStyleSheet(STYLE.replace("rgba(255,196,80,170)", "rgba(95,243,255,200)"))
        self.setFixedWidth(300)
        self._rid: str | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        frame = QFrame()
        frame.setObjectName("bubble")
        outer.addWidget(frame)
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(8)
        self.title = QLabel()
        self.title.setStyleSheet("font-weight: 700; font-size: 13px; color: #8ff0e0;")
        self.label = QLabel()
        self.label.setWordWrap(True)
        lay.addWidget(self.title)
        lay.addWidget(self.label)
        row = QHBoxLayout()
        ok = QPushButton("Got it")
        snooze = QPushButton(f"Snooze {snooze_minutes} min")
        snooze.setObjectName("quiet")
        ok.clicked.connect(lambda: self._answer("ok"))
        snooze.clicked.connect(lambda: self._answer("snooze"))
        row.addWidget(ok)
        row.addWidget(snooze)
        lay.addLayout(row)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(600_000)
        self._timer.timeout.connect(lambda: self._answer("ok"))

    def show_for(self, rid: str, text: str, kind: str, late_minutes: int, anchor: QRect) -> None:
        self._rid = rid
        self.title.setText("⏲ Timer" if kind == "timer" else "⏰ Reminder")
        self.label.setText(text + (f"\n(was due {late_minutes} min ago)" if late_minutes else ""))
        self.adjustSize()
        self.reposition(anchor)
        self.show()
        self.raise_()
        self._timer.start()

    def reposition(self, anchor: QRect) -> None:
        if not self.isVisible() and self._rid is None:
            return
        screen = QGuiApplication.screenAt(anchor.center()) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        x = max(area.left(), min(anchor.center().x() - self.width() // 2, area.right() - self.width()))
        self.move(x, max(area.top(), anchor.top() - self.height() - 2))

    def _answer(self, choice: str) -> None:
        rid, self._rid = self._rid, None
        self._timer.stop()
        self.hide()
        if rid is not None:
            self.answered.emit(str(rid), choice)
