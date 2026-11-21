"""Saved chats (the sidebar's history), kept by the brain so they survive the window being closed.

Uses MariaDB/MySQL when NOVA_DB_URL is set in .env, e.g.
    NOVA_DB_URL=mysql://nova:secret@127.0.0.1:3307/nova
and otherwise a SQLite file in data/chats.db. Either way the UI only loads the chat list once at start-up
and saves a chat a moment after it changes, so nothing here sits on the path of a reply.

The agent's working memory (memory.db) deliberately stays in SQLite: it is read on nearly every turn and
an in-process file is faster than a round trip to a database server.
"""
from __future__ import annotations

import json
import logging
import os
import sqlite3
import threading
import time
from urllib.parse import unquote, urlparse

from core.config import DATA_DIR

log = logging.getLogger(__name__)

MAX_CHATS = 500


class ChatStore:
    def __init__(self, url: str | None = None):
        self.url = url if url is not None else os.environ.get("NOVA_DB_URL", "").strip()
        self.lock = threading.Lock()
        self.conn = None
        self.backend = "sqlite"
        self.error = ""
        if self.url.startswith(("mysql://", "mariadb://")):
            try:
                self._open_mysql()
                self.backend = "mariadb"
            except Exception as exc:  # fall back rather than lose chats
                self.error = f"MariaDB unavailable ({exc}); using data/chats.db"
                log.warning(self.error)
                self.conn = None
        if self.conn is None:
            self._open_sqlite()

    # ── connections ──
    def _open_mysql(self) -> None:
        import pymysql

        u = urlparse(self.url)
        self._mysql_args = dict(host=u.hostname or "127.0.0.1", port=u.port or 3306, user=unquote(u.username or ""),
                                password=unquote(u.password or ""), database=(u.path or "/nova").lstrip("/") or "nova",
                                charset="utf8mb4", autocommit=True, connect_timeout=5)
        self.conn = pymysql.connect(**self._mysql_args)
        with self.conn.cursor() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS chats (
                id VARCHAR(64) PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                created_at BIGINT NOT NULL,
                updated_at BIGINT NOT NULL,
                archived TINYINT NOT NULL DEFAULT 0,
                messages LONGTEXT NOT NULL,
                INDEX idx_updated (updated_at)
            ) CHARACTER SET utf8mb4""")

    def _open_sqlite(self) -> None:
        DATA_DIR.mkdir(exist_ok=True)
        self.conn = sqlite3.connect(str(DATA_DIR / "chats.db"), check_same_thread=False)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("""CREATE TABLE IF NOT EXISTS chats (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL,
            archived INTEGER NOT NULL DEFAULT 0, messages TEXT NOT NULL)""")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_updated ON chats(updated_at)")
        self.conn.commit()

    def _exec(self, sql: str, args: tuple = ()) -> list[tuple]:
        with self.lock:
            if self.backend == "mariadb":
                self.conn.ping(reconnect=True)
                with self.conn.cursor() as c:
                    c.execute(sql, args)
                    return list(c.fetchall())
            cur = self.conn.execute(sql.replace("%s", "?"), args)
            rows = cur.fetchall()
            self.conn.commit()
            return rows

    # ── API ──
    def list_all(self) -> list[dict]:
        rows = self._exec("SELECT id, title, created_at, updated_at, archived, messages FROM chats "
                          "ORDER BY updated_at DESC LIMIT %s", (MAX_CHATS,))
        out = []
        for cid, title, created, updated, archived, messages in rows:
            try:
                msgs = json.loads(messages)
            except (TypeError, ValueError):
                msgs = []
            out.append({"id": cid, "title": title, "createdAt": int(created), "lastMessageAt": int(updated),
                        "archived": bool(archived), "messages": msgs})
        return out

    def save(self, chat: dict) -> None:
        cid = str(chat.get("id") or "")[:64]
        if not cid:
            return
        now = int(time.time() * 1000)
        args = (cid, str(chat.get("title") or "Untitled")[:255], int(chat.get("createdAt") or now),
                int(chat.get("lastMessageAt") or now), 1 if chat.get("archived") else 0,
                json.dumps(chat.get("messages") or [], ensure_ascii=False))
        if self.backend == "mariadb":
            self._exec("INSERT INTO chats (id, title, created_at, updated_at, archived, messages) "
                       "VALUES (%s,%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE title=VALUES(title), "
                       "updated_at=VALUES(updated_at), archived=VALUES(archived), messages=VALUES(messages)", args)
        else:
            self._exec("INSERT INTO chats (id, title, created_at, updated_at, archived, messages) "
                       "VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET title=excluded.title, "
                       "updated_at=excluded.updated_at, archived=excluded.archived, messages=excluded.messages", args)

    def delete(self, cid: str) -> None:
        self._exec("DELETE FROM chats WHERE id=%s", (str(cid)[:64],))

    def close(self) -> None:
        try:
            self.conn.close()
        except Exception:
            pass
