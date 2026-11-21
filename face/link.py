"""WebSocket connection from the face to the brain, with automatic reconnect."""
from __future__ import annotations

import json
import logging

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtNetwork import QAbstractSocket
from PySide6.QtWebSockets import QWebSocket

log = logging.getLogger("face.link")


class BrainLink(QObject):
    link_up = Signal()
    link_down = Signal()
    received = Signal(dict)

    def __init__(self, host: str, port: int, token: str):
        super().__init__()
        self._url = QUrl(f"ws://{host}:{port}/ws?token={token}")
        self._ws = QWebSocket()
        self._ws.connected.connect(self._on_connected)
        self._ws.disconnected.connect(self._on_disconnected)
        self._ws.textMessageReceived.connect(self._on_text)
        self._ws.errorOccurred.connect(self._on_error)
        self._up = False
        self._logged_error = False
        self._retry = QTimer(self)
        self._retry.setInterval(2000)
        self._retry.timeout.connect(self._try_connect)

    @property
    def is_connected(self) -> bool:
        return self._up

    def start(self) -> None:
        self._try_connect()
        self._retry.start()

    def send(self, obj: dict) -> None:
        if self._up:
            self._ws.sendTextMessage(json.dumps(obj))

    def _try_connect(self) -> None:
        if self._up:
            return
        if self._ws.state() == QAbstractSocket.SocketState.UnconnectedState:
            self._ws.open(self._url)

    def _on_connected(self) -> None:
        self._up = True
        self._logged_error = False
        log.info("Connected to brain")
        self.link_up.emit()

    def _on_disconnected(self) -> None:
        was_up = self._up
        self._up = False
        if was_up:
            log.info("Disconnected from brain")
            self.link_down.emit()

    def _on_error(self, _err) -> None:
        if not self._logged_error:
            self._logged_error = True
            log.warning("Brain connection problem: %s (will keep retrying)", self._ws.errorString())

    def _on_text(self, text: str) -> None:
        try:
            msg = json.loads(text)
        except json.JSONDecodeError:
            return
        if isinstance(msg, dict):
            self.received.emit(msg)
