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

    # Regenerate last reply cleanly
    tutor_view._handle_regenerate_clicked()  # type: ignore[attr-defined]
    deadline = time.monotonic() + 5.0
    while tutor_view._is_streaming and time.monotonic() < deadline:  # type: ignore[attr-defined]
        app.update()
        time.sleep(0.05)
    assert tutor_view._is_streaming is False  # type: ignore[attr-defined]


def test_notes_videos_quizzes_and_settings_ui_workflows(
    app_instance,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Exercise Smart Notes, Video Learning browser fallback, Quizzes, and Settings UI flows."""
    import time

    app, curriculum, progress, _, notes_svc, video_svc, quiz_svc = app_instance
    topic = curriculum.list_topics(curriculum.list_modules()[0].id)[0]

    # Smart Notes UI CRUD + preview + export + delete
    app.navigate_to("notes")
    notes_view = app._views["notes"]
    notes_view._handle_new_note()  # type: ignore[attr-defined]
    notes_view._title_entry.insert(0, "UI Audit Note")  # type: ignore[attr-defined]
    notes_view._tags_entry.insert(0, "audit")  # type: ignore[attr-defined]
    notes_view._content_box.insert("1.0", "## Heading\n- Bullet")  # type: ignore[attr-defined]
    notes_view._handle_save_note()  # type: ignore[attr-defined]
    assert any(n.title == "UI Audit Note" for n in notes_svc.list_notes())

    exported = notes_view.export_selected_to(tmp_path / "ui_note.md")  # type: ignore[attr-defined]
    assert exported.is_file()
    notes_view._handle_delete_note()  # type: ignore[attr-defined]

    # Video Learning UI URL validation, browser fallback, transcript, summary & delete
    app.navigate_to("videos")
    video_view = app._views["videos"]
    opened_urls: list[str] = []
    monkeypatch.setattr("webbrowser.open", lambda url: opened_urls.append(url) or True)

    video_view._search_entry.delete(0, "end")  # type: ignore[attr-defined]
    video_view._search_entry.insert(0, "langchain rag")  # type: ignore[attr-defined]
    video_view._handle_browser_search()  # type: ignore[attr-defined]
    assert opened_urls and "langchain+rag" in opened_urls[0]

    video_view._url_entry.delete(0, "end")  # type: ignore[attr-defined]
    video_view._url_entry.insert(0, "not-a-valid-url")  # type: ignore[attr-defined]
    video_view._handle_save_url()  # type: ignore[attr-defined]
    assert app._banner is not None

    monkeypatch.setattr(
        video_svc._yt,
        "fetch_metadata",
        lambda vid: ("Mocked Video Title", "FLM"),
    )
    video_view._url_entry.delete(0, "end")  # type: ignore[attr-defined]
    video_view._url_entry.insert(0, "https://youtu.be/xyz12345678")  # type: ignore[attr-defined]
    video_view._handle_save_url()  # type: ignore[attr-defined]
    saved_vids = [v for v in video_svc.list_videos() if v.youtube_id == "xyz12345678"]
    assert saved_vids
    vid_id = saved_vids[0].id

    video_view._select_video(vid_id)  # type: ignore[attr-defined]
    video_view._transcript_box.insert("1.0", "Sample transcript about Python.")  # type: ignore[attr-defined]
    video_view._handle_save_manual_transcript(vid_id)  # type: ignore[attr-defined]
    video_view._toggle_watched(video_svc.get_video(vid_id))  # type: ignore[attr-defined]
    video_view._handle_save_to_notes(vid_id)  # type: ignore[attr-defined]
    video_view._handle_delete_video(vid_id)  # type: ignore[attr-defined]

    # Quizzes UI generate, submit, attempt history & delete
    app.navigate_to("quizzes")
    quizzes_view = app._views["quizzes"]
    quizzes_view._handle_generate()  # type: ignore[attr-defined]
    deadline = time.monotonic() + 5.0
    while quizzes_view._is_generating and time.monotonic() < deadline:  # type: ignore[attr-defined]
        app.update()
        time.sleep(0.05)
    assert quizzes_view._selected_quiz_id is not None  # type: ignore[attr-defined]
    qz_id = quizzes_view._selected_quiz_id  # type: ignore[attr-defined]
    for q in quiz_svc.list_questions(qz_id):
        quizzes_view._answer_vars[q.id].set(q.correct_answer)  # type: ignore[attr-defined]
    quizzes_view._handle_submit(qz_id)  # type: ignore[attr-defined]
    assert len(quiz_svc.list_attempts(qz_id)) == 1
    quizzes_view._handle_delete(qz_id)  # type: ignore[attr-defined]

    # Settings model & Light/Dark theme persistence
    app._change_ollama_model("gemma3:1b")
    app._change_theme("dark")
    assert progress.get_theme_preference() == "dark"
    app._change_theme("light")
    assert progress.get_theme_preference() == "light"


def test_dashboard_active_states_notes_ai_and_video_async_ui(
    app_instance,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Cover active Dashboard/My Learning lanes, AI Notes generation/export, and async Video flows."""
    import time

    from learnmate.core.models import TranscriptStatus, YouTubeSearchResult

    app, curriculum, progress, tutor, notes_svc, video_svc, _ = app_instance
    modules = curriculum.list_modules()
    topics_m1 = curriculum.list_topics(modules[0].id)
    topic_a, topic_b = topics_m1[0], topics_m1[1]

    # Exercise module/topic/exercise state actions and non-empty Dashboard & My Learning views
    app._select_module(modules[0].id)
    app._mark_topic_in_progress(topic_a.id)
    app._mark_topic_completed(topic_b.id)
    app.navigate_to("dashboard")
    app.navigate_to("my_learning")

    exercises = curriculum.list_exercises()
    assert exercises
    app._complete_exercise(exercises[0].exercise_id)
    app._reopen_exercise(exercises[0].exercise_id)

    app._save_tutor_message_to_notes(
        topic_a.id, None, "Tutor Takeaways", "Key AI Engineering takeaway"
    )
    assert any(n.title == "Tutor Takeaways" for n in notes_svc.list_notes())

    # Smart Notes AI generation + filedialog export single/all + search filter
    app.navigate_to("notes")
    notes_view = app._views["notes"]
    ok_status = OllamaStatus(
        available=True,
        base_url="http://localhost:11434",
        version="0.40.21",
        models=(OllamaModelInfo(name="qwen2.5:1.5b"),),
        selected_model="qwen2.5:1.5b",
        selected_model_installed=True,
    )
    monkeypatch.setattr(notes_svc._client, "health_check", lambda: ok_status)
    monkeypatch.setattr(
        notes_svc._client,
        "chat_once",
        lambda *_args, **_kwargs: ("## AI Summary\n- Generated study note", TutorMetrics()),
    )
    notes_view._handle_generate_topic_note()  # type: ignore[attr-defined]
    deadline = time.monotonic() + 5.0
    while notes_view._is_generating and time.monotonic() < deadline:  # type: ignore[attr-defined]
        app.update()
        time.sleep(0.05)
    assert notes_view._is_generating is False  # type: ignore[attr-defined]

    single_md = tmp_path / "single_export.md"
    bundle_md = tmp_path / "bundle_export.md"
    chosen_paths = iter([str(single_md), str(bundle_md)])
    monkeypatch.setattr(
        "learnmate.ui.views.notes_view.filedialog.asksaveasfilename",
        lambda **_kwargs: next(chosen_paths),
    )
    notes_view._handle_export_single()  # type: ignore[attr-defined]
    notes_view._handle_export_all()  # type: ignore[attr-defined]
    assert single_md.is_file() and bundle_md.is_file()

    notes_view._search_entry.delete(0, "end")  # type: ignore[attr-defined]
    notes_view._search_entry.insert(0, "Takeaways")  # type: ignore[attr-defined]
    notes_view._reload_notes_list()  # type: ignore[attr-defined]
    notes_view._search_entry.delete(0, "end")  # type: ignore[attr-defined]
    notes_view._reload_notes_list()  # type: ignore[attr-defined]

    # Video Learning async discovery -> save -> transcript fetch -> AI summary -> open URL
    app.navigate_to("videos")
    video_view = app._views["videos"]
    fake_result = YouTubeSearchResult(
        youtube_id="vid99999999",
        url="https://www.youtube.com/watch?v=vid99999999",
        title="Agentic Workflows Tutorial",
        channel="FLM Lab",
        duration_text="12:30",
    )
    monkeypatch.setattr(video_svc._yt, "search_tutorials", lambda _q, **_kw: [fake_result])
    monkeypatch.setattr(
        video_svc._yt,
        "fetch_transcript",
        lambda _vid: (TranscriptStatus.AVAILABLE, "Clean transcript text."),
    )
    monkeypatch.setattr(video_svc._ollama, "health_check", lambda: ok_status)
    monkeypatch.setattr(
        video_svc._ollama,
        "chat_once",
        lambda *_args, **_kwargs: ("### Video Summary\n- Concise recap", TutorMetrics()),
    )

    video_view._search_entry.delete(0, "end")  # type: ignore[attr-defined]
    video_view._search_entry.insert(0, "agentic workflows")  # type: ignore[attr-defined]
    video_view._handle_discover()  # type: ignore[attr-defined]
    deadline = time.monotonic() + 5.0
    while video_view._is_busy and time.monotonic() < deadline:  # type: ignore[attr-defined]
        app.update()
        time.sleep(0.05)
    assert video_view._search_results  # type: ignore[attr-defined]

    video_view._save_search_result(fake_result)  # type: ignore[attr-defined]
    saved_vid_id = video_view._selected_video_id  # type: ignore[attr-defined]
    assert saved_vid_id is not None

    video_view._handle_fetch_transcript(saved_vid_id)  # type: ignore[attr-defined]
    deadline = time.monotonic() + 5.0
    while video_view._is_busy and time.monotonic() < deadline:  # type: ignore[attr-defined]
        app.update()
        time.sleep(0.05)

    video_view._handle_summarize(saved_vid_id)  # type: ignore[attr-defined]
    deadline = time.monotonic() + 5.0
    while video_view._is_busy and time.monotonic() < deadline:  # type: ignore[attr-defined]
        app.update()
        time.sleep(0.05)

    opened_urls: list[str] = []
    monkeypatch.setattr("webbrowser.open", lambda u: opened_urls.append(u) or True)
    video_view._open_video_in_browser(fake_result.url)  # type: ignore[attr-defined]
    video_view._open_video_in_browser("javascript:alert(1)")  # type: ignore[attr-defined]
    assert opened_urls == [fake_result.url]
    assert tutor is not None

    video_view._handle_delete_video(saved_vid_id)  # type: ignore[attr-defined]
