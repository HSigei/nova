"""'What I remember': see, add, edit, pin and delete everything the companion has saved about you."""
from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

STYLE = """
QWidget { background: #101826; color: #dbe7f3; font-size: 13px; }
QTableWidget { background: #0c1420; border: 1px solid #25364d; gridline-color: #1c2b40; selection-background-color: #1d6f84; }
QHeaderView::section { background: #1a2740; color: #9fb4cc; border: none; padding: 6px; }
QPushButton { background: #1d8fa3; color: white; border: none; border-radius: 8px; padding: 7px 14px; font-weight: 600; }
QPushButton:hover { background: #26a7bd; }
QPushButton#danger { background: #b8473d; } QPushButton#danger:hover { background: #d0584d; }
QPushButton#plain { background: #2a3a55; } QPushButton#plain:hover { background: #355074; }
QLabel#hint { color: #8aa0b6; }
QLabel#note { color: #ff9a8a; }
"""
KINDS = ["fact", "preference", "project", "note"]


class MemoryWindow(QWidget):
    request = Signal(dict)  # a {"type": "memory", ...} message for the brain

    def __init__(self):
        super().__init__(None, Qt.WindowType.Window | Qt.WindowType.WindowStaysOnTopHint)
        self.setWindowTitle("What I remember")
        self.resize(640, 420)
        self.setStyleSheet(STYLE)
        self._items: list[dict] = []

        lay = QVBoxLayout(self)
        self.hint = QLabel("Everything here is stored only on this PC. Pinned items (★) are always on my mind.")
        self.hint.setObjectName("hint")
        self.hint.setWordWrap(True)
        lay.addWidget(self.hint)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["", "Type", "What I remember", "Source", "Added"])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setWordWrap(True)
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.doubleClicked.connect(lambda _i: self.edit_selected())
        lay.addWidget(self.table, 1)

        self.note = QLabel("")
        self.note.setObjectName("note")
        lay.addWidget(self.note)

        row = QHBoxLayout()
        for text, slot, name in [("Add…", self.add, ""), ("Edit…", self.edit_selected, "plain"),
                                 ("Pin / unpin", self.toggle_pin, "plain"), ("Delete", self.delete_selected, "danger"),
                                 ("Delete all…", self.delete_all, "danger"), ("Refresh", self.refresh, "plain")]:
            b = QPushButton(text)
            if name:
                b.setObjectName(name)
            b.clicked.connect(lambda _c=False, f=slot: f())
            row.addWidget(b)
        lay.addLayout(row)

    # ---- data from the brain -------------------------------------------------
    def set_items(self, items: list[dict], note: str | None = None) -> None:
        self._items = items or []
        self.table.setRowCount(len(self._items))
        for r, m in enumerate(self._items):
            cells = ["★" if m.get("pinned") else "", m.get("kind", ""), m.get("text", ""),
                     "learned" if m.get("source") == "auto" else "you told me",
                     datetime.fromtimestamp(m.get("created", 0)).strftime("%d %b %Y")]
            for c, text in enumerate(cells):
                self.table.setItem(r, c, QTableWidgetItem(text))
        self.table.resizeRowsToContents()
        self.note.setText(note or "")
        self.hint.setText(
            f"I remember {len(self._items)} thing{'s' if len(self._items) != 1 else ''}. "
            "Stored only on this PC. Pinned items (★) are always on my mind.")

    def refresh(self) -> None:
        self.request.emit({"type": "memory", "op": "list"})

    def _selected(self) -> dict | None:
        row = self.table.currentRow()
        return self._items[row] if 0 <= row < len(self._items) else None

    # ---- actions ---------------------------------------------------------------
    def add(self) -> None:
        text, ok = QInputDialog.getText(self, "Add a memory", "What should I remember?")
        if not ok or not text.strip():
            return
        kind, ok = QInputDialog.getItem(self, "Add a memory", "What kind of thing is it?", KINDS, 0, False)
        if ok:
            self.request.emit({"type": "memory", "op": "add", "text": text.strip(), "kind": kind})

    def edit_selected(self) -> None:
        m = self._selected()
        if not m:
            return
        text, ok = QInputDialog.getText(self, "Edit memory", "I remember:", text=m["text"])
        if ok and text.strip() and text.strip() != m["text"]:
            self.request.emit({"type": "memory", "op": "update", "id": m["id"], "text": text.strip()})

    def toggle_pin(self) -> None:
        m = self._selected()
        if m:
            self.request.emit({"type": "memory", "op": "update", "id": m["id"], "pinned": not m.get("pinned")})

    def delete_selected(self) -> None:
        m = self._selected()
        if not m:
            return
        if QMessageBox.question(self, "Forget this?", f"Forget:\n\n{m['text']}") == QMessageBox.StandardButton.Yes:
            self.request.emit({"type": "memory", "op": "delete", "id": m["id"]})

    def delete_all(self) -> None:
        if not self._items:
            return
        answer = QMessageBox.warning(
            self, "Forget everything?", f"Forget all {len(self._items)} memories? This can't be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Cancel)
        if answer == QMessageBox.StandardButton.Yes:
            self.request.emit({"type": "memory", "op": "clear"})
