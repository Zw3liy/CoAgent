"""Private, local SQLite conversation history. No cloud synchronisation."""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any


class MemoryStore:
    def __init__(self, path: Path):
        self.path = path.expanduser()
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            os.chmod(self.path.parent, 0o700)
        except OSError:
            pass
        self._initialise()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.execute("PRAGMA journal_mode=DELETE")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    def _initialise(self) -> None:
        with self._connect() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS messages ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
                "payload TEXT NOT NULL)"
            )
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass

    def load(self, limit: int) -> list[dict[str, Any]]:
        if limit <= 0:
            return []
        with self._connect() as db:
            rows = db.execute(
                "SELECT payload FROM messages ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        messages: list[dict[str, Any]] = []
        for (payload,) in reversed(rows):
            try:
                value = json.loads(payload)
                if isinstance(value, dict) and value.get("role") in {"user", "assistant", "tool"}:
                    messages.append(value)
            except json.JSONDecodeError:
                continue
        return messages

    def append_many(self, messages: list[dict[str, Any]]) -> None:
        if not messages:
            return
        with self._connect() as db:
            db.executemany(
                "INSERT INTO messages(payload) VALUES (?)",
                [(json.dumps(item, ensure_ascii=False),) for item in messages],
            )
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass

    def clear(self) -> None:
        db = self._connect()
        try:
            db.execute("DELETE FROM messages")
            db.commit()
            db.execute("VACUUM")
        finally:
            db.close()

    def count(self) -> int:
        with self._connect() as db:
            return int(db.execute("SELECT COUNT(*) FROM messages").fetchone()[0])
