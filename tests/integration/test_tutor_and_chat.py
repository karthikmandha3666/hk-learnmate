"""Integration tests for AI Tutor chat persistence, regeneration, context prompts, and history."""

from __future__ import annotations

from pathlib import Path

import pytest

from learnmate.config import load_config
from learnmate.core.exceptions import OllamaError
from learnmate.core.models import (
    ChatRole,
    TutorMetrics,
    TutorMode,
    TutorStreamChunk,
)
from learnmate.db.connection import DatabaseManager
from learnmate.db.migrator import initialize_database
from learnmate.db.seed import seed_curriculum
from learnmate.integrations.ollama_client import OllamaClient
from learnmate.services.curriculum_service import CurriculumService
from learnmate.services.tutor_service import TutorService

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class _FakeOllamaClient(OllamaClient):
    def __init__(self) -> None:
        super().__init__("http://localhost:11434")
        self.last_messages: list[dict[str, str]] = []
        self.call_count = 0

    def stream_chat(
        self,
        model: str,
        messages,
        *,
        num_ctx: int = 2048,
        num_predict: int = 512,
        temperature: float = 0.3,
        keep_alive: str | int = "5m",
        cancel_event=None,
    ):
        self.call_count += 1
        self.last_messages = list(messages)
        if self.call_count == 1:
            yield TutorStreamChunk(text="Tokens are ", done=False)
            yield TutorStreamChunk(text="text pieces.", done=False)
        else:
            yield TutorStreamChunk(text=f"Regenerated #{self.call_count}.", done=False)
        yield TutorStreamChunk(
            text="",
            done=True,
            metrics=TutorMetrics(
                model_name=model,
                output_tokens=12,
                load_seconds=0.1,
                eval_seconds=1.2,
                tokens_per_second=10.0,
            ),
        )


def test_tutor_session_persists_context_regenerate_and_messages(tmp_path: Path) -> None:
    db_file = tmp_path / "tutor.db"
    cfg = load_config(
        base_dir=PROJECT_ROOT,
        environ={
            "LEARNMATE_DB_PATH": str(db_file),
            "LEARNMATE_LOG_DIR": str(tmp_path / "logs"),
        },
    )
    db1 = DatabaseManager(db_file)
    initialize_database(db1)
    seed_curriculum(db1, base_dir=PROJECT_ROOT, verify_pdf=False)

    curriculum = CurriculumService(db1, PROJECT_ROOT)
    mod3 = curriculum.list_modules()[2]
    topic = curriculum.list_topics(mod3.id)[1]

    fake_client = _FakeOllamaClient()
    tutor1 = TutorService(db1, cfg, ollama_client=fake_client)
    tutor1.set_selected_model("gemma3:1b")
    assert tutor1.get_selected_model() == "gemma3:1b"

    session = tutor1.get_or_create_session_for_topic(topic.id, mode=TutorMode.ANALOGY)
    # Empty prompt rejected
    with pytest.raises(OllamaError, match="enter a question"):
        list(tutor1.stream_reply(session.id, "   "))

    chunks = list(tutor1.stream_reply(session.id, "What is a token?"))
    assert "".join(c.text for c in chunks) == "Tokens are text pieces."

    # Verify FLM module/topic context injected into system prompt
    sys_msg = fake_client.last_messages[0]
    assert sys_msg["role"] == "system"
    assert mod3.title in sys_msg["content"]
    assert topic.title in sys_msg["content"]
    assert "analogy" in sys_msg["content"]

    # Regenerate replaces trailing assistant message without duplicating user question
    regen_chunks = list(
        tutor1.regenerate_last_reply(session.id, mode=TutorMode.TECHNICAL)
    )
    assert "Regenerated #2." in "".join(c.text for c in regen_chunks)

    # Re-open DB simulating app restart
    db2 = DatabaseManager(db_file)
    tutor2 = TutorService(db2, cfg, ollama_client=fake_client)
    assert tutor2.get_selected_model() == "gemma3:1b"
    messages = tutor2.list_messages(session.id)
    assert len(messages) == 2
    assert messages[0].role == ChatRole.USER
    assert messages[0].content == "What is a token?"
    assert messages[1].role == ChatRole.ASSISTANT
    assert messages[1].content == "Regenerated #2."
    assert messages[1].model_name == "gemma3:1b"

    # Update topic & mode on session
    tutor2.update_session_topic(session.id, None)
    tutor2.update_session_mode(session.id, TutorMode.PYTHON_EXAMPLE)
    reloaded_sess = tutor2.get_session(session.id)
    assert reloaded_sess is not None
    assert reloaded_sess.topic_id is None
    assert reloaded_sess.mode == TutorMode.PYTHON_EXAMPLE

    # Delete cascades messages
    assert tutor2.delete_session(session.id) is True
    assert tutor2.get_session(session.id) is None
    assert tutor2.list_messages(session.id) == []


def test_tutor_history_window_and_interrupted_stream(tmp_path: Path) -> None:
    db_file = tmp_path / "bounded.db"
    cfg = load_config(base_dir=PROJECT_ROOT, environ={"LEARNMATE_DB_PATH": str(db_file)})
    db = DatabaseManager(db_file)
    initialize_database(db)
    seed_curriculum(db, base_dir=PROJECT_ROOT, verify_pdf=False)

    fake_client = _FakeOllamaClient()
    tutor = TutorService(db, cfg, ollama_client=fake_client)
    session = tutor.create_session(topic_id=None, mode=TutorMode.BEGINNER)

    with pytest.raises(OllamaError, match="No previous question"):
        list(tutor.regenerate_last_reply(session.id))

    for i in range(6):
        list(tutor.stream_reply(session.id, f"Question {i}"))

    # 1 system prompt + bounded MAX_HISTORY_MESSAGES (8)
    assert len(fake_client.last_messages) == 1 + tutor.MAX_HISTORY_MESSAGES

    # Interrupted stream preserves partial reply
    class _FailingStreamClient(OllamaClient):
        def stream_chat(self, model, messages, **kwargs):
            yield TutorStreamChunk(text="Partial answer", done=False)
            raise OllamaError("mid-stream disconnect")

    tutor_err = TutorService(db, cfg, ollama_client=_FailingStreamClient())
    with pytest.raises(OllamaError, match="mid-stream disconnect"):
        list(tutor_err.stream_reply(session.id, "Broken request"))

    msgs = tutor_err.list_messages(session.id)
    assert "*[Interrupted]*" in msgs[-1].content
