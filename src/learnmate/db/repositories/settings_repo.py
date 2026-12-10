"""Repository for persisted key-value application settings."""

from __future__ import annotations

from learnmate.core.models import AppSettingRecord
from learnmate.db.connection import DatabaseManager


class SettingsRepository:
    """Parameterized CRUD access for the ``app_settings`` table."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db_manager = db_manager

    def set_value(self, key: str, value: str) -> None:
        """Insert or update an application setting."""
        with self._db_manager.connection() as conn:
            conn.execute(
                """
                INSERT INTO app_settings (key, value, updated_at)
                VALUES (?, ?, datetime('now'))
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value,
                    updated_at = datetime('now');
                """,
                (key, value),
            )

    def get_value(self, key: str) -> AppSettingRecord | None:
        """Fetch an application setting by key, or None if absent."""
        with self._db_manager.connection() as conn:
            row = conn.execute(
                """
                SELECT key, value, updated_at
                FROM app_settings
                WHERE key = ?;
                """,
                (key,),
            ).fetchone()
            if row is None:
                return None
            return AppSettingRecord(
                key=str(row["key"]),
                value=str(row["value"]),
                updated_at=str(row["updated_at"]),
            )

    def list_all(self) -> list[AppSettingRecord]:
        """Return all persisted settings ordered by key."""
        with self._db_manager.connection() as conn:
            rows = conn.execute(
                """
                SELECT key, value, updated_at
                FROM app_settings
                ORDER BY key ASC;
                """
            ).fetchall()
            return [
                AppSettingRecord(
                    key=str(row["key"]),
                    value=str(row["value"]),
                    updated_at=str(row["updated_at"]),
                )
                for row in rows
            ]
