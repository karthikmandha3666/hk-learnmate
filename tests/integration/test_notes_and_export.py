"""Integration tests for Smart Notes CRUD, lesson/tutor capture, and Markdown export."""

from __future__ import annotations

from pathlib import Path

import pytest

from learnmate.config import load_config
from learnmate.core.exceptions import LearnMateError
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


def test_notes_crud_filtering_and_markdown_export(tmp_path: Path) -> None:
    db_file = tmp_path / "notes.db"
    cfg = load_config(base_dir=PROJECT_ROOT, environ={"LEARNMATE_DB_PATH": str(db_file)})
    db = DatabaseManager(db_file)
    initialize_database(db)
    seed_curriculum(db, base_dir=PROJECT_ROOT, verify_pdf=False)

    curriculum = CurriculumService(db, PROJECT_ROOT)
    mod1 = curriculum.list_modules()[0]
    topic1 = curriculum.list_topics(mod1.id)[0]

    notes_svc = NotesService(db, cfg, ollama_client=_FakeNoteOllama())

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

    # Lesson-generated note (AI synthesized)
    ai_lesson_note = notes_svc.generate_note_from_lesson(topic1.id, use_ai=True)
    assert "## AI Note" in ai_lesson_note.content_markdown

    # AI Tutor conversation -> Smart Note
    tutor = TutorService(db, cfg, ollama_client=_FakeNoteOllama())
    sess = tutor.create_session(topic_id=topic1.id, mode=TutorMode.BEGINNER)
    list(tutor.stream_reply(sess.id, "Explain variables"))
    tutor_note = notes_svc.generate_note_from_tutor_session(sess.id, use_ai=False)
    assert tutor_note.source_type == NoteSourceType.TUTOR
    assert "Explain variables" in tutor_note.content_markdown

    # Update & search/filter
    updated = notes_svc.update_note(
        manual.id,
        title="Module 1 Python Cheat Sheet",
        content_markdown="Use `venv` and type hints.",
        module_id=mod1.id,
        topic_id=topic1.id,
        tags="python, typing",
    )
    assert updated.topic_id == topic1.id
    assert len(notes_svc.list_notes(search_query="typing")) == 1
    assert len(notes_svc.list_notes(source_type=NoteSourceType.LESSON)) == 2
    assert len(notes_svc.list_notes(module_id=mod1.id)) == 4

    # Single & bundle Markdown exports
    single_out = notes_svc.export_note_markdown(manual.id, tmp_path / "exports" / "one.md")
    assert single_out.is_file()
    single_text = single_out.read_text(encoding="utf-8")
    assert "# Module 1 Python Cheat Sheet" in single_text
    assert "Use `venv` and type hints." in single_text

    bundle_out, count = notes_svc.export_notes_bundle(
        tmp_path / "exports" / "bundle.md", module_id=mod1.id
    )
    assert count == 4
    assert "Module 1 Python Cheat Sheet" in bundle_out.read_text(encoding="utf-8")

    # Delete & missing note error
    assert notes_svc.delete_note(manual.id) is True
    with pytest.raises(LearnMateError, match="not found"):
        notes_svc.get_note(manual.id)
