"""Integration tests for Phase 2 bootstrap entry point."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from main import bootstrap

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_bootstrap_initializes_config_logging_and_database(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Running bootstrap creates logs/learnmate.log, runs migrations, and seeds 16 modules."""
    monkeypatch.delenv("LEARNMATE_DB_PATH", raising=False)
    monkeypatch.delenv("LEARNMATE_LOG_DIR", raising=False)
    monkeypatch.delenv("LEARNMATE_LOG_LEVEL", raising=False)

    curriculum_dir = tmp_path / "data" / "curriculum"
    curriculum_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(
        PROJECT_ROOT / "data" / "curriculum" / "flm_syllabus.json",
        curriculum_dir / "flm_syllabus.json",
    )

    config, db_manager, applied = bootstrap(base_dir=tmp_path, verify_pdf=False)

    assert applied == [
        "001_initial",
        "002_phase2_curriculum_and_exercises",
        "003_independent_exercises",
        "004_notes_module_link",
    ]
    assert config.log_file_path.is_file()
    assert Path(config.db_path).is_file()
    assert len(db_manager.list_tables()) == 14
