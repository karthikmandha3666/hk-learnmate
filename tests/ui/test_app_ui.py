"""UI smoke, navigation, independent exercises, resizing, and error-handling tests."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from learnmate.config import load_config
from learnmate.core.exceptions import LearnMateError
from learnmate.core.models import (
    ExerciseStatus,
    OllamaModelInfo,
    OllamaStatus,
    TopicStatus,
    TutorMetrics,
    TutorStreamChunk,
)
from learnmate.db.connection import DatabaseManager
from learnmate.db.migrator import initialize_database
from learnmate.db.seed import seed_curriculum
from learnmate.services.curriculum_service import CurriculumService
from learnmate.services.notes_service import NotesService
from learnmate.services.progress_service import ProgressService
from learnmate.services.quiz_service import QuizService
from learnmate.services.tutor_service import TutorService
from learnmate.services.video_service import VideoService
from learnmate.ui.app import LearnMateApp

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def app_instance(tmp_path_factory: pytest.TempPathFactory):
    """Instantiate LearnMateApp once per module with an isolated temporary DB."""
    mp = pytest.MonkeyPatch()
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
    tutor_service = TutorService(db_manager, config)
    notes_service = NotesService(db_manager, config)
    video_service = VideoService(db_manager, config)
    quiz_service = QuizService(db_manager, config)
    mp.setattr(
        tutor_service,
        "get_ollama_status",
        lambda: OllamaStatus(
            available=True,
            base_url="http://localhost:11434",
            version="0.40.21",
            models=(OllamaModelInfo(name="qwen2.5:1.5b"),),
            selected_model="qwen2.5:1.5b",
            selected_model_installed=True,
        ),
    )

    try:
        app = LearnMateApp(
            config=config,
            db_manager=db_manager,
            curriculum_service=curriculum_service,
            progress_service=progress_service,
            tutor_service=tutor_service,
            notes_service=notes_service,
            video_service=video_service,
            quiz_service=quiz_service,
        )
    except tk.TclError as exc:
        mp.undo()
        pytest.skip(f"Tk display unavailable in this environment: {exc}")

    app.withdraw()
    app.update_idletasks()
    yield app, curriculum_service, progress_service, tutor_service, notes_service, video_service, quiz_service
    app.destroy()
    mp.undo()


def test_navigation_resizing_exercises_and_lesson_actions(app_instance) -> None:
    """All views render, resize cleanly, and persist lesson, exercise, tutor, notes, videos, quizzes, and theme."""
    app, curriculum, progress, tutor, notes, videos, quizzes = app_instance

    # Verify responsive resize from 1280x800 down to 1024x680
    app.geometry("1024x680")
    app.update_idletasks()

    for route in (
        "dashboard",
        "my_learning",
        "course_explorer",
        "ai_tutor",
        "notes",
        "videos",
        "quizzes",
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

    # Open AI Tutor bound to first topic
    app.open_tutor(first_topic.id)
    app.update_idletasks()
    assert app.current_route == "ai_tutor"
    assert tutor.list_sessions(topic_id=first_topic.id)

    # Save lesson note and inspect Smart Notes view + preview + export
    app._save_lesson_to_notes(first_topic.id)
    app.navigate_to("notes")
    app.update_idletasks()
    assert app.current_route == "notes"
    saved_notes = notes.list_notes(topic_id=first_topic.id)
    assert saved_notes
    notes_view = app._views["notes"]
    notes_view._handle_view_mode_toggle("Preview")  # type: ignore[attr-defined]
    app.update_idletasks()
    notes_view._handle_view_mode_toggle("Edit")  # type: ignore[attr-defined]

    # Save video & generate offline quiz, then inspect analytics on My Progress
    videos.save_video(
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        topic_id=first_topic.id,
        title="Intro Video",
        channel="FLM",
    )
    app.navigate_to("videos")
    app.update_idletasks()
    assert app.current_route == "videos"

    quiz, qs = quizzes.generate_quiz(first_topic.id, use_ai=False)
    quizzes.submit_attempt(quiz.id, {q.id: q.correct_answer for q in qs})
    app.navigate_to("quizzes")
    app.update_idletasks()
    assert app.current_route == "quizzes"

    app.navigate_to("progress")
    app.update_idletasks()
    assert app.current_route == "progress"


def test_markdown_viewer_renders_without_raw_markers(app_instance) -> None:
    """MarkdownViewer renders headings, lists, bold/italic, inline code, and code blocks cleanly."""
    import tkinter as tk
    from learnmate.ui.components.markdown_viewer import MarkdownViewer

    app, *_ = app_instance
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
    app, _, progress, *_ = app_instance
    monkeypatch.setattr(
        progress,
        "get_dashboard_summary",
        MagicMock(side_effect=LearnMateError("Simulated SQLite read failure")),
    )

    app.navigate_to("dashboard")
    assert app._banner is not None


def test_ai_tutor_streaming_reply_persists_and_renders(
    app_instance,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Sending a prompt in AITutorView streams via worker thread and persists to SQLite."""
    import time

    app, curriculum, _, tutor, *_ = app_instance
    topic = curriculum.list_topics(curriculum.list_modules()[0].id)[0]
    app.open_tutor(topic.id)
    app.update_idletasks()

    def fake_stream(model, messages, **kwargs):
        yield TutorStreamChunk(text="**Python** variables store values.", done=False)
        yield TutorStreamChunk(
            text="",
            done=True,
            metrics=TutorMetrics(
                model_name=model,
                output_tokens=8,
                load_seconds=0.1,
                eval_seconds=0.8,
                tokens_per_second=10.0,
            ),
        )

    monkeypatch.setattr(tutor._client, "stream_chat", fake_stream)
    tutor_view = app._views["ai_tutor"]
    tutor_view._send_prompt_text("What is a variable?")  # type: ignore[attr-defined]

    deadline = time.monotonic() + 5.0
    while tutor_view._is_streaming and time.monotonic() < deadline:  # type: ignore[attr-defined]
        app.update()
        time.sleep(0.05)

    assert tutor_view._is_streaming is False  # type: ignore[attr-defined]
    sessions = tutor.list_sessions(topic_id=topic.id)
    assert sessions
    msgs = tutor.list_messages(sessions[0].id)
    assert any("Python" in m.content for m in msgs)
