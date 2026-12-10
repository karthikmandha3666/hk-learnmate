"""UI smoke, navigation, independent exercises, resizing, and error-handling tests."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from learnmate.config import load_config
from learnmate.core.exceptions import LearnMateError
from learnmate.core.models import ExerciseStatus, TopicStatus
from learnmate.db.connection import DatabaseManager
from learnmate.db.migrator import initialize_database
from learnmate.db.seed import seed_curriculum
from learnmate.services.curriculum_service import CurriculumService
from learnmate.services.progress_service import ProgressService
from learnmate.ui.app import LearnMateApp

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def app_instance(tmp_path_factory: pytest.TempPathFactory):
    """Instantiate LearnMateApp once per module with an isolated temporary DB."""
    tmp_path = tmp_path_factory.mktemp("ui_suite")
    config = load_config(
        base_dir=PROJECT_ROOT,
        environ={
            "LEARNMATE_ENV": "test",
            "LEARNMATE_DB_PATH": str(tmp_path / "ui_test.db"),
            "LEARNMATE_LOG_DIR": str(tmp_path / "logs"),
            "LEARNMATE_LOG_LEVEL": "INFO",
        },
    )
    db_manager = DatabaseManager(config.db_path)
    initialize_database(db_manager)
    seed_curriculum(db_manager, base_dir=PROJECT_ROOT, verify_pdf=False)

    curriculum_service = CurriculumService(db_manager, PROJECT_ROOT)
    progress_service = ProgressService(db_manager)

    try:
        app = LearnMateApp(
            config=config,
            db_manager=db_manager,
            curriculum_service=curriculum_service,
            progress_service=progress_service,
        )
    except tk.TclError as exc:
        pytest.skip(f"Tk display unavailable in this environment: {exc}")

    app.withdraw()
    app.update_idletasks()
    yield app, curriculum_service, progress_service
    app.destroy()


def test_navigation_resizing_exercises_and_lesson_actions(app_instance) -> None:
    """All 7 views render, resize cleanly, and persist lesson, exercise, and theme state."""
    app, curriculum, progress = app_instance

    # Verify responsive resize from 1280x800 down to 1024x680
    app.geometry("1024x680")
    app.update_idletasks()

    for route in (
        "dashboard",
        "my_learning",
        "course_explorer",
        "exercises",
        "progress",
        "settings",
    ):
        app.navigate_to(route)
        app.update_idletasks()
        assert app.current_route == route

    # Independent exercise actions in UI
    exercises = curriculum.list_exercises()
    assert len(exercises) == 29
    app._select_exercise(exercises[0].exercise_id)
    app._complete_exercise(exercises[0].exercise_id)
    app._save_exercise_notes(exercises[0].exercise_id, "UI note on practical")
    app._start_exercise(exercises[1].exercise_id)
    app._save_exercise_notes(exercises[1].exercise_id, "UI note on assignment")

    assert curriculum.get_exercise(exercises[0].exercise_id).status == ExerciseStatus.COMPLETED
    assert curriculum.get_exercise(exercises[0].exercise_id).personal_notes == "UI note on practical"
    assert curriculum.get_exercise(exercises[1].exercise_id).status == ExerciseStatus.IN_PROGRESS
    assert curriculum.get_exercise(exercises[1].exercise_id).personal_notes == "UI note on assignment"

    # Open first topic and test lesson state transitions
    first_topic = curriculum.list_topics(curriculum.list_modules()[0].id)[0]
    app.open_lesson(first_topic.id)
    app.update_idletasks()
    assert app.current_route == "lesson"

    app._mark_topic_completed(first_topic.id)
    assert curriculum.get_lesson(first_topic.id).status == TopicStatus.COMPLETED

    app._reopen_topic(first_topic.id)
    assert curriculum.get_lesson(first_topic.id).status == TopicStatus.IN_PROGRESS

    # Theme change persists
    app._change_theme("light")
    assert progress.get_theme_preference() == "light"


def test_markdown_viewer_renders_without_raw_markers(app_instance) -> None:
    """MarkdownViewer renders headings, lists, bold/italic, inline code, and code blocks cleanly."""
    import tkinter as tk
    from learnmate.ui.components.markdown_viewer import MarkdownViewer

    app, _, _ = app_instance
    sample_md = (
        "## Overview\n\n"
        "Use **clean** *typed* `python` code.\n\n"
        "- Item one\n"
        "1. Numbered step\n\n"
        "```python\n"
        "x = 42\n"
        "```\n"
    )
    viewer = MarkdownViewer(app, sample_md)
    app.update_idletasks()

    collected_text: list[str] = []

    def walk(widget) -> None:
        if isinstance(widget, tk.Text):
            collected_text.append(widget.get("1.0", "end-1c"))
        elif hasattr(widget, "cget"):
            try:
                val = widget.cget("text")
                if isinstance(val, str):
                    collected_text.append(val)
            except Exception:
                pass
        for child in widget.winfo_children():
            walk(child)

    walk(viewer)
    combined = "\n".join(collected_text)
    assert "Overview" in combined
    assert "Use clean typed python code." in combined
    assert "x = 42" in combined
    assert "##" not in combined
    assert "**" not in combined
    assert "```" not in combined
    assert "`" not in combined
    viewer.destroy()


def test_navigation_error_displays_banner_without_crashing(
    app_instance,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Service errors during navigation render an error banner cleanly."""
    app, _, progress = app_instance
    monkeypatch.setattr(
        progress,
        "get_dashboard_summary",
        MagicMock(side_effect=LearnMateError("Simulated SQLite read failure")),
    )

    app.navigate_to("dashboard")
    assert app._banner is not None
