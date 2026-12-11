"""Integration tests for SQLite connection, migrations, constraints, and persistence."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from learnmate.core.exceptions import MigrationError
from learnmate.db.connection import DatabaseManager
from learnmate.db.migrator import MigrationRunner, initialize_database
from learnmate.db.repositories.settings_repo import SettingsRepository

EXPECTED_TABLES = {
    "app_settings",
    "chat_messages",
    "chat_sessions",
    "exercise_progress",
    "exercises",
    "modules",
    "notes",
    "quiz_attempts",
    "quiz_questions",
    "quizzes",
    "schema_migrations",
    "topic_progress",
    "topics",
    "video_resources",
}


def test_database_connection_enforces_wal_and_foreign_keys(
    db_manager: DatabaseManager,
) -> None:
    """File-backed SQLite connections enable WAL mode and foreign key checks."""
    assert db_manager.get_journal_mode() == "wal"
    assert db_manager.get_foreign_keys_enabled() is True


def test_database_initialization_and_idempotent_migrations(
    db_manager: DatabaseManager,
) -> None:
    """Migrations create all 14 approved tables and run idempotently."""
    first_run = initialize_database(db_manager)
    second_run = initialize_database(db_manager)

    assert first_run == [
        "001_initial",
        "002_phase2_curriculum_and_exercises",
        "003_independent_exercises",
        "004_notes_module_link",
    ]
    assert second_run == []

    tables = set(db_manager.list_tables())
    assert EXPECTED_TABLES.issubset(tables)

    runner = MigrationRunner(db_manager)
    applied = runner.get_applied_versions()
    assert [record.version for record in applied] == [
        "001_initial",
        "002_phase2_curriculum_and_exercises",
        "003_independent_exercises",
        "004_notes_module_link",
    ]


def test_migration_003_preserves_legacy_exercise_progress(tmp_path: Path) -> None:
    """Upgrading from migration 002 to 003 preserves existing exercise_progress data."""
    import shutil
    from learnmate.db.migrator import DEFAULT_MIGRATIONS_DIR
    from learnmate.db.seed import seed_curriculum

    mig_dir = tmp_path / "migs"
    mig_dir.mkdir()
    for fname in ("001_initial.sql", "002_phase2_curriculum_and_exercises.sql"):
        shutil.copy2(DEFAULT_MIGRATIONS_DIR / fname, mig_dir / fname)

    db_manager = DatabaseManager(tmp_path / "upgrade.db")
    initialize_database(db_manager, migrations_dir=mig_dir)

    with db_manager.connection() as conn:
        cur = conn.execute(
            "INSERT INTO modules (order_index, title) VALUES (?, ?);",
            (1, "Python for AI Development"),
        )
        mod_id = cur.lastrowid
        conn.execute(
            """
            INSERT INTO exercise_progress (module_id, status, personal_notes, started_at, completed_at)
            VALUES (?, 'completed', 'Legacy phase 2 notes', '2026-12-10 10:00:00', '2026-12-10 11:00:00');
            """,
            (mod_id,),
        )

    shutil.copy2(
        DEFAULT_MIGRATIONS_DIR / "003_independent_exercises.sql",
        mig_dir / "003_independent_exercises.sql",
    )
    applied = initialize_database(db_manager, migrations_dir=mig_dir)
    assert applied == ["003_independent_exercises"]

    project_root = Path(__file__).resolve().parents[2]
    seed_curriculum(db_manager, base_dir=project_root, verify_pdf=False)

    assert "exercise_progress_legacy" not in db_manager.list_tables()
    with db_manager.connection() as conn:
        rows = conn.execute(
            """
            SELECT e.exercise_key, ep.status, ep.personal_notes
            FROM exercise_progress ep
            INNER JOIN exercises e ON e.id = ep.exercise_id;
            """
        ).fetchall()
    assert len(rows) == 1
    assert rows[0]["exercise_key"] == "m01_live_practical"
    assert rows[0]["status"] == "completed"
    assert rows[0]["personal_notes"] == "Legacy phase 2 notes"


def test_foreign_key_enforcement_blocks_orphan_records(
    initialized_db: DatabaseManager,
) -> None:
    """Inserting a topic with a nonexistent module_id raises IntegrityError."""
    with pytest.raises(sqlite3.IntegrityError):
        with initialized_db.connection() as conn:
            conn.execute(
                """
                INSERT INTO topics (module_id, order_index, title)
                VALUES (?, ?, ?);
                """,
                (9999, 1, "Orphan Topic"),
            )


def test_transaction_rolls_back_on_error(initialized_db: DatabaseManager) -> None:
    """An exception inside a connection context rolls back uncommitted writes."""
    with pytest.raises(RuntimeError):
        with initialized_db.connection() as conn:
            conn.execute(
                """
                INSERT INTO app_settings (key, value)
                VALUES (?, ?);
                """,
                ("theme", "dark"),
            )
            raise RuntimeError("Simulated failure")

    repo = SettingsRepository(initialized_db)
    assert repo.get_value("theme") is None


def test_database_persistence_across_connections(tmp_path: Path) -> None:
    """Data written through repositories and tables persists across fresh managers."""
    db_file = tmp_path / "persistent.db"
    manager_one = DatabaseManager(db_file)
    initialize_database(manager_one)

    repo_one = SettingsRepository(manager_one)
    repo_one.set_value("preferred_model", "qwen2.5:7b")

    with manager_one.connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO modules (order_index, title, description, level)
            VALUES (?, ?, ?, ?);
            """,
            (1, "Test Module", "Verification module", "beginner"),
        )
        module_id = cursor.lastrowid
        conn.execute(
            """
            INSERT INTO topics (module_id, order_index, title)
            VALUES (?, ?, ?);
            """,
            (module_id, 1, "Test Topic"),
        )

    manager_two = DatabaseManager(db_file)
    repo_two = SettingsRepository(manager_two)
    setting = repo_two.get_value("preferred_model")
    assert setting is not None
    assert setting.value == "qwen2.5:7b"

    with manager_two.connection() as conn:
        row = conn.execute(
            "SELECT title FROM topics WHERE module_id = ?;",
            (module_id,),
        ).fetchone()
        assert row is not None
        assert row["title"] == "Test Topic"


def test_failed_migration_rolls_back_cleanly(tmp_path: Path) -> None:
    """A broken SQL migration rolls back partial DDL and raises MigrationError."""
    migrations_dir = tmp_path / "migrations"
    migrations_dir.mkdir()
    (migrations_dir / "001_bad.sql").write_text(
        "CREATE TABLE temp_ok (id INTEGER PRIMARY KEY);\n"
        "CREATE TABLE broken ();\n",
        encoding="utf-8",
    )

    db_manager = DatabaseManager(tmp_path / "broken.db")
    with pytest.raises(MigrationError):
        initialize_database(db_manager, migrations_dir=migrations_dir)

    assert "temp_ok" not in db_manager.list_tables()
