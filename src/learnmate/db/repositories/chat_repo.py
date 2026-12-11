"""Repository for persisted AI Tutor chat sessions and messages."""

from __future__ import annotations

import sqlite3

from learnmate.core.models import (
    ChatMessageRecord,
    ChatRole,
    ChatSessionRecord,
    TutorMode,
)
from learnmate.db.connection import DatabaseManager


def _parse_mode(raw: str) -> TutorMode:
    try:
        return TutorMode(raw)
    except ValueError:
        return TutorMode.STANDARD


def _row_to_session(row: sqlite3.Row) -> ChatSessionRecord:
    return ChatSessionRecord(
        id=int(row["id"]),
        topic_id=int(row["topic_id"]) if row["topic_id"] is not None else None,
        title=str(row["title"]),
        mode=_parse_mode(str(row["mode"])),
        created_at=str(row["created_at"]),
        topic_title=str(row["topic_title"] or ""),
        module_order=int(row["module_order"]) if row["module_order"] is not None else None,
        module_title=str(row["module_title"] or ""),
        message_count=int(row["message_count"] or 0),
    )


def _row_to_message(row: sqlite3.Row) -> ChatMessageRecord:
    return ChatMessageRecord(
        id=int(row["id"]),
        session_id=int(row["session_id"]),
        role=ChatRole(str(row["role"])),
        content=str(row["content"]),
        model_name=str(row["model_name"]),
        created_at=str(row["created_at"]),
    )


class ChatRepository:
    """Parameterized SQLite CRUD access for ``chat_sessions`` and ``chat_messages``."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db_manager = db_manager

    def create_session(
        self,
        *,
        topic_id: int | None,
        title: str,
        mode: TutorMode = TutorMode.BEGINNER,
    ) -> ChatSessionRecord:
        """Create and return a new AI Tutor chat session."""
        with self._db_manager.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO chat_sessions (topic_id, title, mode)
                VALUES (?, ?, ?);
                """,
                (topic_id, title.strip() or "New Tutor Session", mode.value),
            )
            session_id = int(cur.lastrowid)
        session = self.get_session(session_id)
        if session is None:
            raise RuntimeError(f"Inserted chat session {session_id} could not be loaded.")
        return session

    def get_session(self, session_id: int) -> ChatSessionRecord | None:
        """Return a chat session enriched with module/topic metadata, or None."""
        with self._db_manager.connection() as conn:
            row = conn.execute(
                """
                SELECT
                    s.id,
                    s.topic_id,
                    s.title,
                    s.mode,
                    s.created_at,
                    COALESCE(t.title, '') AS topic_title,
                    m.order_index AS module_order,
                    COALESCE(m.title, '') AS module_title,
                    (
                        SELECT COUNT(*)
                        FROM chat_messages cm
                        WHERE cm.session_id = s.id
                    ) AS message_count
                FROM chat_sessions s
                LEFT JOIN topics t ON t.id = s.topic_id
                LEFT JOIN modules m ON m.id = t.module_id
                WHERE s.id = ?;
                """,
                (session_id,),
            ).fetchone()
        return _row_to_session(row) if row is not None else None

    def list_sessions(
        self,
        *,
        topic_id: int | None = None,
        limit: int = 30,
    ) -> list[ChatSessionRecord]:
        """List recent chat sessions ordered newest-first."""
        with self._db_manager.connection() as conn:
            if topic_id is not None:
                rows = conn.execute(
                    """
                    SELECT
                        s.id,
                        s.topic_id,
                        s.title,
                        s.mode,
                        s.created_at,
                        COALESCE(t.title, '') AS topic_title,
                        m.order_index AS module_order,
                        COALESCE(m.title, '') AS module_title,
                        (
                            SELECT COUNT(*)
                            FROM chat_messages cm
                            WHERE cm.session_id = s.id
                        ) AS message_count
                    FROM chat_sessions s
                    LEFT JOIN topics t ON t.id = s.topic_id
                    LEFT JOIN modules m ON m.id = t.module_id
                    WHERE s.topic_id = ?
                    ORDER BY s.id DESC
                    LIMIT ?;
                    """,
                    (topic_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT
                        s.id,
                        s.topic_id,
                        s.title,
                        s.mode,
                        s.created_at,
                        COALESCE(t.title, '') AS topic_title,
                        m.order_index AS module_order,
                        COALESCE(m.title, '') AS module_title,
                        (
                            SELECT COUNT(*)
                            FROM chat_messages cm
                            WHERE cm.session_id = s.id
                        ) AS message_count
                    FROM chat_sessions s
                    LEFT JOIN topics t ON t.id = s.topic_id
                    LEFT JOIN modules m ON m.id = t.module_id
                    ORDER BY s.id DESC
                    LIMIT ?;
                    """,
                    (limit,),
                ).fetchall()
        return [_row_to_session(row) for row in rows]

    def update_session_mode(self, session_id: int, mode: TutorMode) -> None:
        """Persist the active tutor mode for a session."""
        with self._db_manager.connection() as conn:
            conn.execute(
                "UPDATE chat_sessions SET mode = ? WHERE id = ?;",
                (mode.value, session_id),
            )

    def update_session_topic(self, session_id: int, topic_id: int | None) -> None:
        """Attach or change the topic linked to a chat session."""
        with self._db_manager.connection() as conn:
            conn.execute(
                "UPDATE chat_sessions SET topic_id = ? WHERE id = ?;",
                (topic_id, session_id),
            )

    def delete_session(self, session_id: int) -> bool:
        """Delete a session and cascade its messages; return True if deleted."""
        with self._db_manager.connection() as conn:
            cur = conn.execute(
                "DELETE FROM chat_sessions WHERE id = ?;",
                (session_id,),
            )
            return cur.rowcount > 0

    def add_message(
        self,
        *,
        session_id: int,
        role: ChatRole,
        content: str,
        model_name: str = "",
    ) -> ChatMessageRecord:
        """Append a message to an existing chat session."""
        with self._db_manager.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO chat_messages (session_id, role, content, model_name)
                VALUES (?, ?, ?, ?);
                """,
                (session_id, role.value, content, model_name),
            )
            msg_id = int(cur.lastrowid)
            row = conn.execute(
                """
                SELECT id, session_id, role, content, model_name, created_at
                FROM chat_messages
                WHERE id = ?;
                """,
                (msg_id,),
            ).fetchone()
        if row is None:
            raise RuntimeError(f"Inserted chat message {msg_id} could not be loaded.")
        return _row_to_message(row)

    def list_messages(self, session_id: int) -> list[ChatMessageRecord]:
        """Return all messages in a session in chronological order."""
        with self._db_manager.connection() as conn:
            rows = conn.execute(
                """
                SELECT id, session_id, role, content, model_name, created_at
                FROM chat_messages
                WHERE session_id = ?
                ORDER BY id ASC;
                """,
                (session_id,),
            ).fetchall()
        return [_row_to_message(row) for row in rows]

    def delete_message(self, message_id: int) -> bool:
        """Delete a single chat message by ID."""
        with self._db_manager.connection() as conn:
            cur = conn.execute(
                "DELETE FROM chat_messages WHERE id = ?;",
                (message_id,),
            )
            return cur.rowcount > 0
