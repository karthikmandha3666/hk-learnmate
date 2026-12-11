"""Repository for persisted Smart Notes organized by FLM module and topic."""

from __future__ import annotations

import sqlite3

from learnmate.core.models import NoteRecord, NoteSourceType
from learnmate.db.connection import DatabaseManager


def _parse_source_type(raw: str) -> NoteSourceType:
    try:
        return NoteSourceType(raw)
    except ValueError:
        return NoteSourceType.MANUAL


def _row_to_note(row: sqlite3.Row) -> NoteRecord:
    return NoteRecord(
        id=int(row["id"]),
        module_id=int(row["module_id"]) if row["module_id"] is not None else None,
        topic_id=int(row["topic_id"]) if row["topic_id"] is not None else None,
        source_type=_parse_source_type(str(row["source_type"])),
        source_id=int(row["source_id"]) if row["source_id"] is not None else None,
        title=str(row["title"]),
        content_markdown=str(row["content_markdown"]),
        tags=str(row["tags"]),
        created_at=str(row["created_at"]),
        updated_at=str(row["updated_at"]),
        module_order=int(row["module_order"]) if row["module_order"] is not None else None,
        module_title=str(row["module_title"] or ""),
        topic_title=str(row["topic_title"] or ""),
    )


class NoteRepository:
    """Parameterized SQLite CRUD access for the ``notes`` table."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db_manager = db_manager

    def create_note(
        self,
        *,
        title: str,
        content_markdown: str,
        module_id: int | None = None,
        topic_id: int | None = None,
        source_type: NoteSourceType = NoteSourceType.MANUAL,
        source_id: int | None = None,
        tags: str = "",
    ) -> NoteRecord:
        """Create and return a new Smart Note."""
        resolved_module_id = module_id
        with self._db_manager.connection() as conn:
            if resolved_module_id is None and topic_id is not None:
                t_row = conn.execute(
                    "SELECT module_id FROM topics WHERE id = ?;",
                    (topic_id,),
                ).fetchone()
                if t_row is not None:
                    resolved_module_id = int(t_row["module_id"])

            cur = conn.execute(
                """
                INSERT INTO notes (
                    module_id, topic_id, source_type, source_id, title, content_markdown, tags
                )
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    resolved_module_id,
                    topic_id,
                    source_type.value,
                    source_id,
                    title.strip() or "Untitled Note",
                    content_markdown,
                    tags.strip(),
                ),
            )
            note_id = int(cur.lastrowid)
        note = self.get_note(note_id)
        if note is None:
            raise RuntimeError(f"Inserted note {note_id} could not be loaded.")
        return note

    def get_note(self, note_id: int) -> NoteRecord | None:
        """Return a single note enriched with module/topic metadata, or None."""
        with self._db_manager.connection() as conn:
            row = conn.execute(
                """
                SELECT
                    n.id,
                    COALESCE(n.module_id, t.module_id) AS module_id,
                    n.topic_id,
                    n.source_type,
                    n.source_id,
                    n.title,
                    n.content_markdown,
                    n.tags,
                    n.created_at,
                    n.updated_at,
                    m.order_index AS module_order,
                    COALESCE(m.title, '') AS module_title,
                    COALESCE(t.title, '') AS topic_title
                FROM notes n
                LEFT JOIN topics t ON t.id = n.topic_id
                LEFT JOIN modules m ON m.id = COALESCE(n.module_id, t.module_id)
                WHERE n.id = ?;
                """,
                (note_id,),
            ).fetchone()
        return _row_to_note(row) if row is not None else None

    def list_notes(
        self,
        *,
        module_id: int | None = None,
        topic_id: int | None = None,
        source_type: NoteSourceType | None = None,
        search_query: str = "",
    ) -> list[NoteRecord]:
        """List notes matching optional module, topic, source, and text filters."""
        clauses: list[str] = []
        params: list[object] = []

        if module_id is not None:
            clauses.append("COALESCE(n.module_id, t.module_id) = ?")
            params.append(module_id)
        if topic_id is not None:
            clauses.append("n.topic_id = ?")
            params.append(topic_id)
        if source_type is not None:
            clauses.append("n.source_type = ?")
            params.append(source_type.value)
        cleaned_query = search_query.strip().lower()
        if cleaned_query:
            like = f"%{cleaned_query}%"
            clauses.append(
                "(LOWER(n.title) LIKE ? OR LOWER(n.content_markdown) LIKE ? OR LOWER(n.tags) LIKE ?)"
            )
            params.extend([like, like, like])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._db_manager.connection() as conn:
            rows = conn.execute(
                f"""
                SELECT
                    n.id,
                    COALESCE(n.module_id, t.module_id) AS module_id,
                    n.topic_id,
                    n.source_type,
                    n.source_id,
                    n.title,
                    n.content_markdown,
                    n.tags,
                    n.created_at,
                    n.updated_at,
                    m.order_index AS module_order,
                    COALESCE(m.title, '') AS module_title,
                    COALESCE(t.title, '') AS topic_title
                FROM notes n
                LEFT JOIN topics t ON t.id = n.topic_id
                LEFT JOIN modules m ON m.id = COALESCE(n.module_id, t.module_id)
                {where_sql}
                ORDER BY n.updated_at DESC, n.id DESC;
                """,
                tuple(params),
            ).fetchall()
        return [_row_to_note(row) for row in rows]

    def update_note(
        self,
        note_id: int,
        *,
        title: str,
        content_markdown: str,
        module_id: int | None = None,
        topic_id: int | None = None,
        tags: str = "",
    ) -> NoteRecord | None:
        """Update an existing Smart Note and refresh its ``updated_at`` timestamp."""
        resolved_module_id = module_id
        with self._db_manager.connection() as conn:
            if resolved_module_id is None and topic_id is not None:
                t_row = conn.execute(
                    "SELECT module_id FROM topics WHERE id = ?;",
                    (topic_id,),
                ).fetchone()
                if t_row is not None:
                    resolved_module_id = int(t_row["module_id"])

            conn.execute(
                """
                UPDATE notes
                SET
                    module_id = ?,
                    topic_id = ?,
                    title = ?,
                    content_markdown = ?,
                    tags = ?,
                    updated_at = datetime('now')
                WHERE id = ?;
                """,
                (
                    resolved_module_id,
                    topic_id,
                    title.strip() or "Untitled Note",
                    content_markdown,
                    tags.strip(),
                    note_id,
                ),
            )
        return self.get_note(note_id)

    def delete_note(self, note_id: int) -> bool:
        """Delete a note by ID and return True if a row was removed."""
        with self._db_manager.connection() as conn:
            cur = conn.execute("DELETE FROM notes WHERE id = ?;", (note_id,))
            return cur.rowcount > 0
