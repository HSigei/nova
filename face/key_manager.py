"""Masked API-key status and preferred-key controls."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QInputDialog,
    QListWidgetItem,
)


class KeyManagerDialog(QDialog):
    refresh_requested = Signal()
    add_key_requested = Signal(str, str)
    prefer_key_requested = Signal(str, str)

    def __init__(self, providers: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nova API keys")
        self.setMinimumWidth(440)
        self._data: dict[str, dict] = {}

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Keys stay in your local .env file. Full values are never shown; Ready means not yet tested."
        ))
        self.provider = QComboBox()
        self.provider.currentTextChanged.connect(self._show_provider)
        layout.addWidget(self.provider)
        self.summary = QLabel("Loading key status…")
        layout.addWidget(self.summary)
        self.keys = QListWidget()
        layout.addWidget(self.keys)

        buttons = QHBoxLayout()
        self.refresh = QPushButton("Refresh")
        self.add = QPushButton("Add key…")
        self.prefer = QPushButton("Prefer selected")
        close = QPushButton("Close")
        self.refresh.clicked.connect(self.refresh_requested.emit)
        self.add.clicked.connect(self._add_key)
        self.prefer.clicked.connect(self._prefer_selected)
        close.clicked.connect(self.close)
        for button in (self.refresh, self.add, self.prefer, close):
            buttons.addWidget(button)
        layout.addLayout(buttons)
        self.provider.addItems(providers)
        self.keys.currentRowChanged.connect(self._update_buttons)
        self._update_buttons()

    def set_status(self, providers: list[dict]) -> None:
        selected = self.provider.currentText()
        self._data = {item["provider"]: item for item in providers if item.get("provider")}
        names = list(self._data)
        self.provider.blockSignals(True)
        self.provider.clear()
        self.provider.addItems(names)
        if selected in names:
            self.provider.setCurrentText(selected)
        self.provider.blockSignals(False)
        self._show_provider(self.provider.currentText())

    def _show_provider(self, name: str) -> None:
        item = self._data.get(name) or {}
        self.keys.clear()
        if name == "gemini":
            label = "Gemini Live and vision"
        else:
            label = name
        self.summary.setText(f"{label} · " + ("active provider" if item.get("active") else "not currently active"))
        for key in item.get("keys") or []:
            status = key.get("status", "ready")
            remaining = int(key.get("cooldown_seconds") or 0)
            if status == "cooling":
                status += f" ({remaining}s left)"
            marks = []
            if key.get("preferred"):
                marks.append("preferred")
            if key.get("last_used"):
                marks.append("last used")
            suffix = f" · {', '.join(marks)}" if marks else ""
            row = f"{key.get('id', 'key')} · {key.get('masked', '')} · {status}{suffix}"
            entry = QListWidgetItem(row)
            entry.setData(Qt.ItemDataRole.UserRole, key.get("id", ""))
            self.keys.addItem(entry)
        if not self.keys.count():
            self.keys.addItem("No keys configured. Use Add key… to add one.")
        self._update_buttons()

    def _update_buttons(self, _row: int = -1) -> None:
        current = self.keys.currentItem()
        selected_id = current.data(Qt.ItemDataRole.UserRole) if current is not None else ""
        self.prefer.setEnabled(bool(selected_id))

    def _add_key(self) -> None:
        provider = self.provider.currentText()
        if not provider:
            return
        key, accepted = QInputDialog.getText(
            self, "Add API key", f"Key for {provider} (stored in local .env):",
            QLineEdit.EchoMode.Password,
        )
        if accepted and key.strip():
            self.add_key_requested.emit(provider, key.strip())

    def _prefer_selected(self) -> None:
        current = self.keys.currentItem()
        key_id = current.data(Qt.ItemDataRole.UserRole) if current is not None else ""
        if key_id:
            self.prefer_key_requested.emit(self.provider.currentText(), key_id)
