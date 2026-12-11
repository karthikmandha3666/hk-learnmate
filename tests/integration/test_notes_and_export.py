"""Integration tests for Smart Notes CRUD, AI generation, fallback, and Markdown export."""

from __future__ import annotations

from pathlib import Path

import pytest

from learnmate.config import load_config
from learnmate.core.exceptions import LearnMateError, OllamaError
from learnmate.core.models import (
    NoteSourceType,
    TutorMetrics,
    TutorMode,
    TutorStreamChunk,
)
from learnmate.db.connection import DatabaseManager
from learnmate.db.migrator import initialize_database
from learnmate.db.seed import seed_curriculum
from learnmate.integrations.ollama_client import OllamaClient
from learnmate.services.curriculum_service import CurriculumService
from learnmate.services.notes_service import NotesService
from learnmate.services.tutor_service import TutorService

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class _FakeNoteOllama(OllamaClient):
    def stream_chat(self, model, messages, **kwargs):
        yield TutorStreamChunk(text="## AI Note\n- Key takeaway.", done=False)
        yield TutorStreamChunk(
            text="",
            done=True,
            metrics=TutorMetrics(model, 10, 0.1, 1.0, 10.0),
        )


class _OfflineNoteOllama(OllamaClient):
    def stream_chat(self, model, messages, **kwargs):
        raise OllamaError("offline")


def test_notes_crud_filtering_ai_fallback_and_markdown_export(tmp_path: Path) -> None:
    db_file = tmp_path / "notes.db"
    cfg = load_config(base_dir=PROJECT_ROOT, environ={"LEARNMATE_DB_PATH": str(db_file)})
    db = DatabaseManager(db_file)
    initialize_database(db)
    seed_curriculum(db, base_dir=PROJECT_ROOT, verify_pdf=False)

    curriculum = CurriculumService(db, PROJECT_ROOT)
    mod1 = curriculum.list_modules()[0]
    topic1 = curriculum.list_topics(mod1.id)[0]

    notes_svc = NotesService(db, cfg, ollama_client=_FakeNoteOllama())

    # Empty bundle raises LearnMateError
    with pytest.raises(LearnMateError, match="No notes available"):
        notes_svc.export_notes_bundle(tmp_path / "empty.md")

    # Manual module-level note
    manual = notes_svc.create_note(
        title="Module 1 Cheat Sheet",
        content_markdown="Use `venv` for clean dependencies.",
        module_id=mod1.id,
        tags="python, setup",
    )
    assert manual.module_id == mod1.id
    assert manual.topic_id is None
    assert manual.source_type == NoteSourceType.MANUAL

    # Lesson-generated note (offline structured)
    lesson_note = notes_svc.generate_note_from_lesson(topic1.id, use_ai=False)
    assert lesson_note.source_type == NoteSourceType.LESSON
    assert lesson_note.topic_id == topic1.id
    assert topic1.title in lesson_note.content_markdown

    # Lesson-generated note (AI synthesized) + offline AI fallback
    ai_lesson_note = notes_svc.generate_note_from_lesson(topic1.id, use_ai=True)
    assert "## AI Note" in ai_lesson_note.content_markdown

    offline_notes = NotesService(db, cfg, ollama_client=_OfflineNoteOllama())
    fallback_note = offline_notes.generate_note_from_lesson(topic1.id, use_ai=True)
    assert topic1.title in fallback_note.content_markdown

    # AI Tutor conversation -> Smart Note (AI + direct message capture)
    tutor = TutorService(db, cfg, ollama_client=_FakeNoteOllama())
    sess = tutor.create_session(topic_id=topic1.id, mode=TutorMode.BEGINNER)
    with pytest.raises(LearnMateError, match="empty conversation"):
        notes_svc.generate_note_from_tutor_session(sess.id)

    list(tutor.stream_reply(sess.id, "Explain variables"))
    tutor_note = notes_svc.generate_note_from_tutor_session(sess.id, use_ai=True)
    assert tutor_note.source_type == NoteSourceType.TUTOR
    assert "## AI Note" in tutor_note.content_markdown

    msg_note = notes_svc.create_note_from_tutor_message(
        topic_id=topic1.id,
        message_id=None,
        title="Quick Snippet",
        content_markdown="Variable stores reference.",
    )
    assert msg_note.module_id == mod1.id

    # Update & search/filter + topic listing
    assert len(notes_svc.list_topics(mod1.id)) == 5
    assert len(notes_svc.list_topics()) == 39

    updated = notes_svc.update_note(
        manual.id,
        title="Module 1 Python Cheat Sheet",
        content_markdown="Use `venv` and type hints.",
        module_id=None,
        topic_id=topic1.id,
        tags="python, typing",
    )
    assert updated.topic_id == topic1.id
    assert updated.module_id == mod1.id
    assert len(notes_svc.list_notes(search_query="typing")) == 1
    assert len(notes_svc.list_notes(source_type=NoteSourceType.LESSON)) == 3
    assert len(notes_svc.list_notes(module_id=mod1.id)) == 6

    # Persistence across fresh DB connection
    db2 = DatabaseManager(db_file)
    notes_reloaded = NotesService(db2, cfg)
    assert notes_reloaded.get_note(manual.id).title == "Module 1 Python Cheat Sheet"

    # Single & bundle Markdown exports
    single_out = notes_svc.export_note_markdown(manual.id, tmp_path / "exports" / "one.md")
    assert single_out.is_file()
    single_text = single_out.read_text(encoding="utf-8")
    assert "# Module 1 Python Cheat Sheet" in single_text
    assert "Use `venv` and type hints." in single_text

    bundle_out, count = notes_svc.export_notes_bundle(
        tmp_path / "exports" / "bundle.md", module_id=mod1.id
    )
    assert count == 6
    assert "Module 1 Python Cheat Sheet" in bundle_out.read_text(encoding="utf-8")

    # Delete & missing note error
    assert notes_svc.delete_note(manual.id) is True
    with pytest.raises(LearnMateError, match="not found"):
        notes_svc.get_note(manual.id)
    with pytest.raises(LearnMateError, match="not found"):
        notes_svc.update_note(99999, title="X", content_markdown="Y")
