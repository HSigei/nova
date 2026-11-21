"""The chat window that opens next to the mascot."""
from __future__ import annotations

from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtGui import QColor, QGuiApplication, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

STYLE = """
#panel { background: rgba(16, 24, 38, 238); border: 1px solid rgba(95, 243, 255, 90);
         border-radius: 16px; }
QLabel#title { color: #e8f6ff; font-weight: 600; font-size: 14px; }
QLabel#status { color: #7f95ad; font-size: 11px; }
QTextEdit { background: transparent; border: none; color: #dbe7f3; font-size: 13px;
            selection-background-color: #2a6f86; }
QLineEdit { background: rgba(255,255,255,18); border: 1px solid rgba(255,255,255,40);
            border-radius: 10px; padding: 7px 10px; color: #f0f7ff; font-size: 13px; }
QLineEdit:focus { border: 1px solid #5ff3ff; }
QPushButton { background: #1d8fa3; color: white; border: none; border-radius: 10px;
              padding: 7px 14px; font-weight: 600; }
QPushButton:hover { background: #26a7bd; }
#confirm { background: rgba(255,196,80,38); border: 1px solid rgba(255,196,80,150); border-radius: 10px; }
QLabel#confirmText { color: #ffe6b0; font-size: 12px; }
QPushButton#allow { background: #2e9d5b; } QPushButton#allow:hover { background: #38b86b; }
QPushButton#deny { background: #b8473d; } QPushButton#deny:hover { background: #d0584d; }
QPushButton#mic { background: rgba(255,255,255,22); padding: 6px 10px; font-size: 14px; }
QPushButton#mic:hover { background: rgba(255,255,255,45); }
QPushButton#close { background: transparent; color: #8aa0b6; padding: 2px 6px; font-size: 14px; }
QPushButton#close:hover { color: white; }
"""

COLOR_USER = "#8fd3ff"
COLOR_AGENT = "#5ff3ff"
COLOR_TEXT = "#dbe7f3"
COLOR_NOTE = "#8aa0b6"
COLOR_ERROR = "#ff9a8a"


class ChatPanel(QWidget):
    send_requested = Signal(str)
    mic_clicked = Signal()
    confirm_answered = Signal(bool)
    stop_requested = Signal()
    close_requested = Signal()
    activity = Signal()

    def __init__(self, agent_name: str):
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )
        self.agent_name = agent_name
        self._busy = False
        self._connected = False
        self._first_piece = True
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(340, 440)
        self.setStyleSheet(STYLE)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        frame = QFrame()
        frame.setObjectName("panel")
        outer.addWidget(frame)

        lay = QVBoxLayout(frame)
        lay.setContentsMargins(12, 10, 12, 12)
        lay.setSpacing(8)

        head = QHBoxLayout()
        title = QLabel(agent_name)
        title.setObjectName("title")
        self.status = QLabel("starting…")
        self.status.setObjectName("status")
        close = QPushButton("✕")
        close.setObjectName("close")
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.clicked.connect(lambda: self.close_requested.emit())
        head.addWidget(title)
        head.addStretch(1)
        head.addWidget(self.status)
        head.addWidget(close)
        lay.addLayout(head)

        self.log = QTextEdit()
        self.log.setReadOnly(True)
        lay.addWidget(self.log, 1)

        self.confirm = QFrame()
        self.confirm.setObjectName("confirm")
        cl = QVBoxLayout(self.confirm)
        cl.setContentsMargins(10, 8, 10, 8)
        cl.setSpacing(6)
        self.confirm_text = QLabel()
        self.confirm_text.setObjectName("confirmText")
        self.confirm_text.setWordWrap(True)
        self.confirm_text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        cl.addWidget(self.confirm_text)
        brow = QHBoxLayout()
        allow = QPushButton("Allow")
        allow.setObjectName("allow")
        deny = QPushButton("Deny")
        deny.setObjectName("deny")
        allow.clicked.connect(lambda: self._answer(True))
        deny.clicked.connect(lambda: self._answer(False))
        brow.addWidget(allow)
        brow.addWidget(deny)
        cl.addLayout(brow)
        self.confirm.hide()
        lay.addWidget(self.confirm)

        row = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText(f"Talk to {agent_name}…")
        self.input.returnPressed.connect(self._on_button)
        self.input.textEdited.connect(lambda _t: self.activity.emit())
        self.mic = QPushButton("🎤")
        self.mic.setObjectName("mic")
        self.mic.setToolTip("Click, speak, and pause - I'll listen until you stop")
        self.mic.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mic.clicked.connect(lambda: self.mic_clicked.emit())
        self.button = QPushButton("Send")
        self.button.clicked.connect(self._on_button)
        row.addWidget(self.input, 1)
        row.addWidget(self.mic)
        row.addWidget(self.button)
        lay.addLayout(row)

    # ---- state from the app -------------------------------------------------
    def set_status(self, text: str) -> None:
        self.status.setText(text)

    def set_connected(self, connected: bool) -> None:
        self._connected = connected

    def set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.button.setText("Stop" if busy else "Send")
        self.input.setEnabled(not busy)
        if not busy and self.isVisible():
            self.input.setFocus()

    def ask_confirm(self, summary: str) -> None:
        self.confirm_text.setText("May I do this?\n" + summary)
        self.confirm.show()

    def hide_confirm(self) -> None:
        self.confirm.hide()

    def _answer(self, allow: bool) -> None:
        self.confirm.hide()
        self.confirm_answered.emit(allow)

    def set_listening(self, listening: bool) -> None:
        self.mic.setText("⏹" if listening else "🎤")
        self.mic.setStyleSheet("background: #c0392b; color: white;" if listening else "")

    def clear(self) -> None:
        self.log.clear()

    def show_and_focus(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()
        self.input.setFocus()

    def place_near(self, anchor: QRect) -> None:
        screen = QGuiApplication.screenAt(anchor.center()) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        w, h = self.width(), self.height()
        x = anchor.right() + 6
        if x + w > area.right():
            x = anchor.left() - w - 6
        x = max(area.left(), min(x, area.right() - w))
        y = max(area.top(), min(anchor.bottom() - h, area.bottom() - h))
        self.move(x, y)

    # ---- transcript ---------------------------------------------------------
    def _insert(self, text: str, color: str, bold: bool = False, italic: bool = False) -> None:
        cursor = self.log.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color))
        fmt.setFontWeight(700 if bold else 400)
        fmt.setFontItalic(italic)
        cursor.insertText(text, fmt)
        self.log.setTextCursor(cursor)
        self.log.ensureCursorVisible()

    def add_user(self, text: str) -> None:
        self._insert("You: ", COLOR_USER, bold=True)
        self._insert(text + "\n", COLOR_TEXT)

    def begin_reply(self) -> None:
        self._first_piece = True
        self._insert(f"{self.agent_name}: ", COLOR_AGENT, bold=True)

    def append_reply(self, piece: str) -> None:
        if self._first_piece:
            piece = piece.lstrip()
            self._first_piece = False
        self._insert(piece, COLOR_TEXT)

    def end_reply(self) -> None:
        self._insert("\n\n", COLOR_TEXT)

    def add_note(self, text: str, error: bool = False) -> None:
        self._insert(text + "\n\n", COLOR_ERROR if error else COLOR_NOTE, italic=True)

    # ---- input --------------------------------------------------------------
    def _on_button(self) -> None:
        if self._busy:
            self.stop_requested.emit()
            return
        text = self.input.text().strip()
        if not text:
            return
        if not self._connected:
            self.add_note("I'm not connected to my brain yet - give me a moment.", error=True)
            return
        self.input.clear()
        self.send_requested.emit(text)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.close_requested.emit()
            return
        super().keyPressEvent(event)
