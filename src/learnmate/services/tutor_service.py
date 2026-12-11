"""AI Tutor orchestration service built on Ollama and SQLite chat history."""

from __future__ import annotations

import logging
import threading
from collections.abc import Iterator

from learnmate.config import AppConfig
from learnmate.core.exceptions import OllamaError
from learnmate.core.models import (
    ChatMessageRecord,
    ChatRole,
    ChatSessionRecord,
    OllamaStatus,
    TopicDetail,
    TopicOverview,
    TutorMode,
    TutorStreamChunk,
)
from learnmate.db.connection import DatabaseManager
from learnmate.db.repositories.chat_repo import ChatRepository
from learnmate.db.repositories.curriculum_repo import CurriculumRepository
from learnmate.db.repositories.settings_repo import SettingsRepository
from learnmate.integrations.ollama_client import OllamaClient, get_system_ram_gb

logger = logging.getLogger("learnmate.services.tutor")

_MODE_INSTRUCTIONS: dict[TutorMode, str] = {
    TutorMode.BEGINNER: (
        "Explain in clear, beginner-friendly language. Avoid unexplained jargon, "
        "break ideas into short steps, and keep the explanation concise."
    ),
    TutorMode.TECHNICAL: (
        "Provide a deep, accurate technical explanation covering architecture, "
        "trade-offs, internals, and production best practices."
    ),
    TutorMode.ANALOGY: (
        "Explain the concept using one memorable real-world analogy first, then connect "
        "each part of the analogy back to how the AI/Python mechanism actually works."
    ),
    TutorMode.PYTHON_EXAMPLE: (
        "Provide a clean, runnable Python 3.12 example using type hints and brief "
        "step-by-step comments, plus a short explanation of how it works."
    ),
    TutorMode.STANDARD: (
        "Answer clearly, accurately, and concisely for an AI Engineering learner."
    ),
}


class TutorService:
    """Coordinates context-aware FLM AI tutoring, model selection, and chat history."""

    MODEL_SETTING_KEY = "preferred_ollama_model"
    LOW_RAM_THRESHOLD_GB = 1.2
    MAX_HISTORY_MESSAGES = 8

    def __init__(
        self,
        db_manager: DatabaseManager,
        config: AppConfig,
        ollama_client: OllamaClient | None = None,
    ) -> None:
        self._db_manager = db_manager
        self._config = config
        self._client = ollama_client or OllamaClient(config.ollama_base_url)
        self._chat_repo = ChatRepository(db_manager)
        self._curriculum_repo = CurriculumRepository(db_manager)
        self._settings_repo = SettingsRepository(db_manager)

    def get_selected_model(self) -> str:
        """Return the active Ollama model preference (defaulting to config)."""
        record = self._settings_repo.get_value(self.MODEL_SETTING_KEY)
        if record is not None and record.value.strip():
            return record.value.strip()
        return self._config.ollama_model

    def set_selected_model(self, model_name: str) -> str:
        """Persist the preferred Ollama model name in SQLite."""
        cleaned = model_name.strip() or self._config.ollama_model
        self._settings_repo.set_value(self.MODEL_SETTING_KEY, cleaned)
        return cleaned

    def get_ollama_status(self) -> OllamaStatus:
        """Check local Ollama reachability and installed models."""
        return self._client.health_check(selected_model=self.get_selected_model())

    def start_ollama_server(self) -> bool:
        """Attempt to start the local Ollama server in the background."""
        return self._client.start_local_server()

    def unload_active_model(self) -> None:
        """Request Ollama to unload the active model from memory."""
        self._client.unload_model(self.get_selected_model())

    def get_ram_status(self) -> tuple[float, float, bool]:
        """Return ``(total_gb, free_gb, is_low_ram)`` for pre-flight warnings."""
        total_gb, free_gb = get_system_ram_gb()
        is_low = 0.0 < free_gb < self.LOW_RAM_THRESHOLD_GB
        return total_gb, free_gb, is_low

    def list_all_topics(self) -> list[TopicOverview]:
        """Return all FLM topics across all 16 modules in syllabus order."""
        topics: list[TopicOverview] = []
        for mod in self._curriculum_repo.list_modules_with_progress():
            topics.extend(self._curriculum_repo.list_topics_for_module(mod.id))
        return topics

    def list_sessions(
        self,
        *,
        topic_id: int | None = None,
        limit: int = 30,
    ) -> list[ChatSessionRecord]:
        """List saved AI Tutor sessions newest-first."""
        return self._chat_repo.list_sessions(topic_id=topic_id, limit=limit)

    def get_session(self, session_id: int) -> ChatSessionRecord | None:
        """Return a session record by ID."""
        return self._chat_repo.get_session(session_id)

    def create_session(
        self,
        *,
        topic_id: int | None = None,
        title: str | None = None,
        mode: TutorMode = TutorMode.BEGINNER,
    ) -> ChatSessionRecord:
        """Create a new AI Tutor session optionally bound to an FLM topic."""
        resolved_title = (title or "").strip()
        if not resolved_title:
            if topic_id is not None:
                detail = self._curriculum_repo.get_topic_detail(topic_id)
                if detail is not None:
                    resolved_title = f"M{detail.module_order}.{detail.order_index}: {detail.title}"
            if not resolved_title:
                resolved_title = "General AI Tutor Chat"
        return self._chat_repo.create_session(
            topic_id=topic_id,
            title=resolved_title,
            mode=mode,
        )

    def get_or_create_session_for_topic(
        self,
        topic_id: int,
        *,
        mode: TutorMode = TutorMode.BEGINNER,
    ) -> ChatSessionRecord:
        """Return the latest session for a topic, or create a new one."""
        existing = self._chat_repo.list_sessions(topic_id=topic_id, limit=1)
        if existing:
            return existing[0]
        return self.create_session(topic_id=topic_id, mode=mode)

    def update_session_mode(self, session_id: int, mode: TutorMode) -> None:
        """Persist tutor mode changes on a session."""
        self._chat_repo.update_session_mode(session_id, mode)

    def update_session_topic(self, session_id: int, topic_id: int | None) -> None:
        """Attach or change the FLM topic context for a session."""
        self._chat_repo.update_session_topic(session_id, topic_id)

    def delete_session(self, session_id: int) -> bool:
        """Delete a chat session and all its messages."""
        return self._chat_repo.delete_session(session_id)

    def list_messages(self, session_id: int) -> list[ChatMessageRecord]:
        """Return chronological messages for a chat session."""
        return self._chat_repo.list_messages(session_id)

    @staticmethod
    def build_system_prompt(
        topic: TopicDetail | None,
        mode: TutorMode,
    ) -> str:
        """Construct a compact FLM-grounded system prompt optimized for small local models."""
        mode_guidance = _MODE_INSTRUCTIONS.get(mode, _MODE_INSTRUCTIONS[TutorMode.STANDARD])
        lines = [
            "You are HK LearnMate's local AI Tutor helping a student master AI Engineering and Agentic AI.",
            f"Teaching mode ({mode.value}): {mode_guidance}",
            "Keep answers accurate, structured with short headings or bullet points, and verify any Python code syntax carefully.",
        ]
        if topic is not None:
            concepts = ", ".join(topic.key_concepts[:10]) if topic.key_concepts else "N/A"
            objectives = "; ".join(topic.learning_objectives[:3]) if topic.learning_objectives else "N/A"
            lines.extend(
                [
                    f"Current Module: Module {topic.module_order} — {topic.module_title} ({topic.module_level.value})",
                    f"Current Topic: Topic {topic.order_index} — {topic.title}",
                    f"Topic Summary: {topic.summary}",
                    f"Key Syllabus Concepts: {concepts}",
                    f"Learning Objectives: {objectives}",
                ]
            )
        else:
            lines.append("Context: General AI Engineering & Python learning across the 16-module FLM syllabus.")
        return "\n".join(lines)

    def stream_reply(
        self,
        session_id: int,
        user_message: str,
        *,
        mode: TutorMode | None = None,
        model_name: str | None = None,
        cancel_event: threading.Event | None = None,
    ) -> Iterator[TutorStreamChunk]:
        """Persist user message, stream Ollama reply, and persist assistant response."""
        cleaned = user_message.strip()
        if not cleaned:
            raise OllamaError("Please enter a question for the AI Tutor.")

        session = self._chat_repo.get_session(session_id)
        if session is None:
            raise OllamaError(f"Tutor session {session_id} not found.")

        active_mode = mode or session.mode
        if mode is not None and mode != session.mode:
            self._chat_repo.update_session_mode(session_id, mode)

        active_model = (model_name or self.get_selected_model()).strip()

        self._chat_repo.add_message(
            session_id=session_id,
            role=ChatRole.USER,
            content=cleaned,
            model_name=active_model,
        )

        yield from self._stream_from_session_history(
            session_id=session_id,
            topic_id=session.topic_id,
            active_mode=active_mode,
            active_model=active_model,
            cancel_event=cancel_event,
        )

    def regenerate_last_reply(
        self,
        session_id: int,
        *,
        mode: TutorMode | None = None,
        model_name: str | None = None,
        cancel_event: threading.Event | None = None,
    ) -> Iterator[TutorStreamChunk]:
        """Regenerate the assistant reply for the latest user message in a session."""
        session = self._chat_repo.get_session(session_id)
        if session is None:
            raise OllamaError(f"Tutor session {session_id} not found.")

        messages = self._chat_repo.list_messages(session_id)
        if not any(m.role == ChatRole.USER for m in messages):
            raise OllamaError("No previous question found in this session to regenerate.")

        if messages and messages[-1].role == ChatRole.ASSISTANT:
            self._chat_repo.delete_message(messages[-1].id)

        active_mode = mode or session.mode
        if mode is not None and mode != session.mode:
            self._chat_repo.update_session_mode(session_id, mode)
        active_model = (model_name or self.get_selected_model()).strip()

        yield from self._stream_from_session_history(
            session_id=session_id,
            topic_id=session.topic_id,
            active_mode=active_mode,
            active_model=active_model,
            cancel_event=cancel_event,
        )

    def _stream_from_session_history(
        self,
        *,
        session_id: int,
        topic_id: int | None,
        active_mode: TutorMode,
        active_model: str,
        cancel_event: threading.Event | None,
    ) -> Iterator[TutorStreamChunk]:
        topic_detail: TopicDetail | None = None
        if topic_id is not None:
            topic_detail = self._curriculum_repo.get_topic_detail(topic_id)

        history = self._chat_repo.list_messages(session_id)
        bounded_history = history[-self.MAX_HISTORY_MESSAGES :]

        payload_messages: list[dict[str, str]] = [
            {
                "role": ChatRole.SYSTEM.value,
                "content": self.build_system_prompt(topic_detail, active_mode),
            }
        ]
        for msg in bounded_history:
            payload_messages.append({"role": msg.role.value, "content": msg.content})

        collected: list[str] = []
        saved_assistant = False
        try:
            for chunk in self._client.stream_chat(
                active_model,
                payload_messages,
                num_ctx=self._config.ollama_num_ctx,
                num_predict=self._config.ollama_num_predict,
                temperature=self._config.ollama_temperature,
                cancel_event=cancel_event,
            ):
                if chunk.text:
                    collected.append(chunk.text)
                if chunk.done:
                    full_text = "".join(collected).strip()
                    if full_text:
                        suffix = "\n\n*[Generation stopped]*" if chunk.cancelled else ""
                        self._chat_repo.add_message(
                            session_id=session_id,
                            role=ChatRole.ASSISTANT,
                            content=f"{full_text}{suffix}",
                            model_name=active_model,
                        )
                        saved_assistant = True
                yield chunk
        finally:
            if not saved_assistant and collected:
                partial = "".join(collected).strip()
                if partial:
                    self._chat_repo.add_message(
                        session_id=session_id,
                        role=ChatRole.ASSISTANT,
                        content=f"{partial}\n\n*[Interrupted]*",
                        model_name=active_model,
                    )
