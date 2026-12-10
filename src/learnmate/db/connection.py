"""SQLite connection manager with WAL mode and foreign key enforcement."""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from learnmate.core.exceptions import DatabaseError

logger = logging.getLogger("learnmate.db")


class DatabaseManager:
    """Manages SQLite connections with consistent PRAGMAs and transactions."""

    def __init__(self, db_path: Path | str, timeout: float = 10.0) -> None:
        self._raw_path = str(db_path)
        self._db_path: Path | str = (
            ":memory:" if self._raw_path == ":memory:" else Path(db_path)
        )
        self._timeout = timeout

    @property
    def db_path(self) -> Path | str:
        """Return the configured database path or ``:memory:``."""
        return self._db_path

    @property
    def is_memory(self) -> bool:
        """Return True when backed by an in-memory SQLite database."""
        return self._db_path == ":memory:"

    def ensure_parent_dir(self) -> None:
        """Ensure the parent directory exists for file-backed databases."""
        if isinstance(self._db_path, Path):
            self._db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        """Yield a context-managed SQLite connection with FK & WAL enabled."""
        try:
            self.ensure_parent_dir()
            conn = sqlite3.connect(
                str(self._db_path),
                timeout=self._timeout,
                isolation_level=None,
            )
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            if not self.is_memory:
                conn.execute("PRAGMA journal_mode = WAL;")
                conn.execute("PRAGMA synchronous = NORMAL;")
        except sqlite3.Error as exc:
            logger.error("Failed to open SQLite connection: %s", exc)
            raise DatabaseError(f"Unable to connect to database: {exc}") from exc

        try:
            conn.execute("BEGIN;")
            yield conn
            conn.commit()
        except sqlite3.IntegrityError:
            conn.rollback()
            raise
        except sqlite3.Error as exc:
            conn.rollback()
            logger.error("Database transaction failed and rolled back: %s", exc)
            raise DatabaseError(f"Database operation failed: {exc}") from exc
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def get_journal_mode(self) -> str:
        """Return the active SQLite journal mode."""
        with self.connection() as conn:
            row = conn.execute("PRAGMA journal_mode;").fetchone()
            return str(row[0]).lower() if row is not None else ""

    def get_foreign_keys_enabled(self) -> bool:
        """Return True when SQLite foreign key enforcement is active."""
        with self.connection() as conn:
            row = conn.execute("PRAGMA foreign_keys;").fetchone()
            return bool(row[0]) if row is not None else False

    def list_tables(self) -> list[str]:
        """Return sorted user table names present in the database."""
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = ? AND name NOT LIKE ?
                ORDER BY name ASC;
                """,
                ("table", "sqlite_%"),
            ).fetchall()
            return [str(row["name"]) for row in rows]
