"""Versioned SQLite schema migration runner."""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

from learnmate.core.exceptions import MigrationError
from learnmate.core.models import MigrationRecord
from learnmate.db.connection import DatabaseManager

logger = logging.getLogger("learnmate.db.migrator")

DEFAULT_MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


def _split_sql_statements(sql_text: str) -> list[str]:
    """Split a SQL script into executable statements without implicit commits."""
    statements: list[str] = []
    buffer: list[str] = []

    for line in sql_text.splitlines():
        stripped = line.strip()
        if not buffer and (not stripped or stripped.startswith("--")):
            continue
        buffer.append(line)
        candidate = "\n".join(buffer)
        if sqlite3.complete_statement(candidate):
            cleaned = candidate.strip()
            if cleaned:
                statements.append(cleaned)
            buffer.clear()

    leftover = "\n".join(buffer).strip()
    if leftover:
        raise MigrationError(
            "Incomplete SQL statement detected in migration script."
        )
    return statements


class MigrationRunner:
    """Discovers and applies ordered SQL migration scripts idempotently."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        migrations_dir: Path | None = None,
    ) -> None:
        self._db_manager = db_manager
        self._migrations_dir = migrations_dir or DEFAULT_MIGRATIONS_DIR

    @property
    def migrations_dir(self) -> Path:
        """Return the directory containing versioned SQL migration files."""
        return self._migrations_dir

    def discover_migrations(self) -> list[tuple[str, Path]]:
        """Return ``(version, path)`` tuples sorted lexicographically."""
        if not self._migrations_dir.is_dir():
            raise MigrationError(
                f"Migrations directory does not exist: {self._migrations_dir}"
            )
        files = sorted(self._migrations_dir.glob("*.sql"), key=lambda p: p.name)
        return [(path.stem, path) for path in files]

    def get_applied_versions(self) -> list[MigrationRecord]:
        """Return applied migrations ordered by version."""
        with self._db_manager.connection() as conn:
            self._ensure_migrations_table(conn)
            rows = conn.execute(
                """
                SELECT version, applied_at
                FROM schema_migrations
                ORDER BY version ASC;
                """
            ).fetchall()
            return [
                MigrationRecord(
                    version=str(row["version"]),
                    applied_at=str(row["applied_at"]),
                )
                for row in rows
            ]

    def apply_migrations(self) -> list[str]:
        """Apply all pending migrations atomically and return applied versions."""
        discovered = self.discover_migrations()
        applied_now: list[str] = []

        with self._db_manager.connection() as conn:
            self._ensure_migrations_table(conn)
            existing_rows = conn.execute(
                "SELECT version FROM schema_migrations;"
            ).fetchall()
            already_applied = {str(row["version"]) for row in existing_rows}

        for version, sql_path in discovered:
            if version in already_applied:
                continue

            sql_text = sql_path.read_text(encoding="utf-8")
            statements = _split_sql_statements(sql_text)

            try:
                with self._db_manager.connection() as conn:
                    self._ensure_migrations_table(conn)
                    for statement in statements:
                        conn.execute(statement)
                    conn.execute(
                        "INSERT INTO schema_migrations (version) VALUES (?);",
                        (version,),
                    )
            except Exception as exc:
                logger.error("Migration '%s' failed: %s", version, exc)
                raise MigrationError(
                    f"Failed to apply migration '{version}': {exc}"
                ) from exc

            applied_now.append(version)
            logger.info("Applied database migration: %s", version)

        return applied_now

    @staticmethod
    def _ensure_migrations_table(conn: sqlite3.Connection) -> None:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT (datetime('now'))
            );
            """
        )


def initialize_database(
    db_manager: DatabaseManager,
    migrations_dir: Path | None = None,
) -> list[str]:
    """Initialize the database schema by running any pending migrations."""
    runner = MigrationRunner(db_manager, migrations_dir=migrations_dir)
    return runner.apply_migrations()
