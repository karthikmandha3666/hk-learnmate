"""Shared pytest fixtures for HK LearnMate tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from learnmate.config import AppConfig, load_config
from learnmate.db.connection import DatabaseManager
from learnmate.db.migrator import initialize_database
from learnmate.logging_setup import shutdown_logging


@pytest.fixture
def test_config(tmp_path: Path) -> AppConfig:
    """Provide an isolated AppConfig pointing to temporary directories."""
    return load_config(
        base_dir=tmp_path,
        environ={
            "LEARNMATE_ENV": "test",
            "LEARNMATE_DB_PATH": str(tmp_path / "test_learnmate.db"),
            "LEARNMATE_LOG_DIR": str(tmp_path / "logs"),
            "LEARNMATE_LOG_LEVEL": "DEBUG",
        },
    )


@pytest.fixture
def db_manager(tmp_path: Path) -> DatabaseManager:
    """Provide a temporary file-backed DatabaseManager."""
    return DatabaseManager(tmp_path / "db" / "learnmate_test.db")


@pytest.fixture
def initialized_db(db_manager: DatabaseManager) -> DatabaseManager:
    """Provide an initialized temporary SQLite database with schema applied."""
    initialize_database(db_manager)
    return db_manager


@pytest.fixture(autouse=True)
def cleanup_loggers() -> None:
    """Ensure file log handlers are closed after each test on Windows."""
    yield
    shutdown_logging()
