"""Repository for YouTube video resources, transcripts, and AI summaries."""

from __future__ import annotations

import sqlite3

from learnmate.core.models import TranscriptStatus, VideoResourceRecord
from learnmate.db.connection import DatabaseManager


def _parse_transcript_status(raw: str) -> TranscriptStatus:
    try:
        return TranscriptStatus(raw)
    except ValueError:
        return TranscriptStatus.PENDING


def _row_to_video(row: sqlite3.Row) -> VideoResourceRecord:
    return VideoResourceRecord(
        id=int(row["id"]),
        topic_id=int(row["topic_id"]) if row["topic_id"] is not None else None,
        youtube_id=str(row["youtube_id"]),
        url=str(row["url"]),
        title=str(row["title"]),
        channel=str(row["channel"]),
        duration_seconds=(
            int(row["duration_seconds"]) if row["duration_seconds"] is not None else None
        ),
        folder_tag=str(row["folder_tag"]),
        is_watched=bool(row["is_watched"]),
        transcript_status=_parse_transcript_status(str(row["transcript_status"])),
        transcript_text=str(row["transcript_text"]),
        ai_summary_markdown=str(row["ai_summary_markdown"]),
        created_at=str(row["created_at"]),
        topic_title=str(row["topic_title"] or ""),
        module_order=int(row["module_order"]) if row["module_order"] is not None else None,
    )


class VideoRepository:
    """Parameterized SQLite CRUD access for ``video_resources``."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db_manager = db_manager

    def upsert_video(
        self,
        *,
        youtube_id: str,
        url: str,
        title: str,
        channel: str = "",
        topic_id: int | None = None,
        folder_tag: str = "general",
        duration_seconds: int | None = None,
    ) -> VideoResourceRecord:
        """Insert or update a YouTube resource by unique ``youtube_id``."""
        with self._db_manager.connection() as conn:
            conn.execute(
                """
                INSERT INTO video_resources (
                    topic_id, youtube_id, url, title, channel, duration_seconds, folder_tag
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(youtube_id) DO UPDATE SET
                    topic_id = COALESCE(excluded.topic_id, video_resources.topic_id),
                    url = excluded.url,
                    title = CASE WHEN excluded.title != '' THEN excluded.title ELSE video_resources.title END,
                    channel = CASE WHEN excluded.channel != '' THEN excluded.channel ELSE video_resources.channel END,
                    folder_tag = excluded.folder_tag;
                """,
                (
                    topic_id,
                    youtube_id,
                    url,
                    title.strip() or f"Video {youtube_id}",
                    channel.strip(),
                    duration_seconds,
                    folder_tag.strip() or "general",
                ),
            )
            row = conn.execute(
                "SELECT id FROM video_resources WHERE youtube_id = ?;",
                (youtube_id,),
            ).fetchone()
            vid_id = int(row["id"])
        rec = self.get_video(vid_id)
        if rec is None:
            raise RuntimeError(f"Saved video {vid_id} could not be loaded.")
        return rec

    def get_video(self, video_id: int) -> VideoResourceRecord | None:
        """Return a video resource by ID or None."""
        with self._db_manager.connection() as conn:
            row = conn.execute(
                """
                SELECT
                    v.*,
                    COALESCE(t.title, '') AS topic_title,
                    m.order_index AS module_order
                FROM video_resources v
                LEFT JOIN topics t ON t.id = v.topic_id
                LEFT JOIN modules m ON m.id = t.module_id
                WHERE v.id = ?;
                """,
                (video_id,),
            ).fetchone()
        return _row_to_video(row) if row is not None else None

    def list_videos(
        self,
        *,
        topic_id: int | None = None,
        folder_tag: str = "",
    ) -> list[VideoResourceRecord]:
        """List saved video resources newest-first."""
        clauses: list[str] = []
        params: list[object] = []
        if topic_id is not None:
            clauses.append("v.topic_id = ?")
            params.append(topic_id)
        if folder_tag.strip():
            clauses.append("LOWER(v.folder_tag) = ?")
            params.append(folder_tag.strip().lower())
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

        with self._db_manager.connection() as conn:
            rows = conn.execute(
                f"""
                SELECT
                    v.*,
                    COALESCE(t.title, '') AS topic_title,
                    m.order_index AS module_order
                FROM video_resources v
                LEFT JOIN topics t ON t.id = v.topic_id
                LEFT JOIN modules m ON m.id = t.module_id
                {where_sql}
                ORDER BY v.id DESC;
                """,
                tuple(params),
            ).fetchall()
        return [_row_to_video(row) for row in rows]

    def set_watched(self, video_id: int, watched: bool) -> None:
        """Toggle watched state for a saved video."""
        with self._db_manager.connection() as conn:
            conn.execute(
                "UPDATE video_resources SET is_watched = ? WHERE id = ?;",
                (1 if watched else 0, video_id),
            )

    def update_transcript(
        self,
        video_id: int,
        status: TranscriptStatus,
        transcript_text: str,
    ) -> None:
        """Persist transcript status and text for a video."""
        with self._db_manager.connection() as conn:
            conn.execute(
                """
                UPDATE video_resources
                SET transcript_status = ?, transcript_text = ?
                WHERE id = ?;
                """,
                (status.value, transcript_text, video_id),
            )

    def update_ai_summary(self, video_id: int, summary_markdown: str) -> None:
        """Persist AI-generated summary Markdown for a video."""
        with self._db_manager.connection() as conn:
            conn.execute(
                "UPDATE video_resources SET ai_summary_markdown = ? WHERE id = ?;",
                (summary_markdown, video_id),
            )

    def delete_video(self, video_id: int) -> bool:
        """Delete a video resource by ID."""
        with self._db_manager.connection() as conn:
            cur = conn.execute("DELETE FROM video_resources WHERE id = ?;", (video_id,))
            return cur.rowcount > 0
