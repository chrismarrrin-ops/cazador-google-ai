from __future__ import annotations

from contextlib import closing
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class Storage:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self):
        return closing(sqlite3.connect(self.db_path))

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS seen_items (
                    source TEXT NOT NULL,
                    item_id TEXT NOT NULL,
                    url TEXT,
                    classification TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL,
                    PRIMARY KEY (source, item_id)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS serpapi_usage (
                    year_month TEXT PRIMARY KEY,
                    requests_count INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS alert_cooldowns (
                    topic TEXT PRIMARY KEY,
                    last_alert_at_utc TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def is_seen(self, source: str, item_id: str) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM seen_items WHERE source = ? AND item_id = ?",
                (source, item_id),
            ).fetchone()
            return row is not None

    def mark_seen(
        self, source: str, item_id: str, url: str, classification: str
    ) -> None:
        now_utc = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO seen_items (source, item_id, url, classification, created_at_utc)
                VALUES (?, ?, ?, ?, ?)
                """,
                (source, item_id, url, classification, now_utc),
            )
            conn.commit()

    def get_serpapi_monthly_usage(self, year_month: str | None = None) -> int:
        ym = year_month or datetime.now(timezone.utc).strftime("%Y-%m")
        with self._connect() as conn:
            row = conn.execute(
                "SELECT requests_count FROM serpapi_usage WHERE year_month = ?",
                (ym,),
            ).fetchone()
            return int(row[0]) if row else 0

    def increment_serpapi_usage(
        self, count: int = 1, year_month: str | None = None
    ) -> int:
        ym = year_month or datetime.now(timezone.utc).strftime("%Y-%m")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO serpapi_usage (year_month, requests_count)
                VALUES (?, ?)
                ON CONFLICT(year_month) DO UPDATE SET
                    requests_count = requests_count + excluded.requests_count
                """,
                (ym, count),
            )
            conn.commit()
            return self.get_serpapi_monthly_usage(ym)

    def get_metadata(self, key: str) -> str | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT value FROM metadata WHERE key = ?",
                (key,),
            ).fetchone()
            return str(row[0]) if row else None

    def set_metadata(self, key: str, value: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO metadata (key, value)
                VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (key, value),
            )
            conn.commit()

    # --- Enfriamiento por tema (evita alertas repetidas en 24 h) ---

    def get_last_alert_utc(self, topic: str) -> datetime | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT last_alert_at_utc FROM alert_cooldowns WHERE topic = ?",
                (topic,),
            ).fetchone()
            if not row or not row[0]:
                return None
            try:
                return datetime.fromisoformat(str(row[0]))
            except ValueError:
                return None

    def can_alert_topic(self, topic: str, cooldown_hours: int = 24) -> bool:
        last = self.get_last_alert_utc(topic)
        if last is None:
            return True
        elapsed = (datetime.now(timezone.utc) - last).total_seconds()
        return elapsed >= cooldown_hours * 3600

    def mark_alert_topic(self, topic: str) -> None:
        now_utc = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO alert_cooldowns (topic, last_alert_at_utc)
                VALUES (?, ?)
                ON CONFLICT(topic) DO UPDATE SET last_alert_at_utc = excluded.last_alert_at_utc
                """,
                (topic, now_utc),
            )
            conn.commit()
