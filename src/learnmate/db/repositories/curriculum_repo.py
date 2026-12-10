"""Repository for FLM curriculum modules, topics, and independent exercises."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from learnmate.core.models import (
    DifficultyLevel,
    ExerciseDetail,
    ExerciseStatus,
    ExerciseType,
    ModuleSummary,
    TopicDetail,
    TopicOverview,
    TopicStatus,
)
from learnmate.db.connection import DatabaseManager


def _parse_json_list(raw: str) -> tuple[str, ...]:
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return tuple(str(item) for item in parsed)
    except json.JSONDecodeError:
        pass
    return ()


def _derive_module_status(
    total_topics: int,
    completed_topics: int,
    in_progress_topics: int,
) -> TopicStatus:
    if total_topics > 0 and completed_topics == total_topics:
        return TopicStatus.COMPLETED
    if completed_topics > 0 or in_progress_topics > 0:
        return TopicStatus.IN_PROGRESS
    return TopicStatus.NOT_STARTED


def _row_to_topic_overview(row: sqlite3.Row) -> TopicOverview:
    raw_status = row["status"] or TopicStatus.NOT_STARTED.value
    return TopicOverview(
        id=int(row["id"]),
        module_id=int(row["module_id"]),
        module_order=int(row["module_order"]),
        module_title=str(row["module_title"]),
        order_index=int(row["order_index"]),
        title=str(row["title"]),
        summary=str(row["summary"]),
        estimated_minutes=int(row["estimated_minutes"]),
        status=TopicStatus(str(raw_status)),
        last_studied_at=row["last_studied_at"],
        completed_at=row["completed_at"],
    )


def _row_to_exercise_detail(row: sqlite3.Row) -> ExerciseDetail:
    return ExerciseDetail(
        exercise_id=int(row["exercise_id"]),
        exercise_key=str(row["exercise_key"]),
        module_id=int(row["module_id"]),
        module_order=int(row["module_order"]),
        module_title=str(row["module_title"]),
        topic_id=int(row["topic_id"]) if row["topic_id"] is not None else None,
        order_index=int(row["order_index"]),
        exercise_type=ExerciseType(str(row["exercise_type"])),
        title=str(row["title"]),
        instructions=str(row["instructions"]),
        tools_required=str(row["tools_required"]),
        status=ExerciseStatus(str(row["status"])),
        personal_notes=str(row["personal_notes"]),
        started_at=row["started_at"],
        completed_at=row["completed_at"],
        updated_at=row["updated_at"],
    )


def _derive_exercises_for_module(mod: dict[str, Any]) -> list[dict[str, Any]]:
    """Build exercise specs from module fields when explicit list is absent."""
    explicit = mod.get("exercises")
    if isinstance(explicit, list) and explicit:
        return explicit

    num = int(mod["order_index"])
    tools = str(mod.get("tools_required", "")).strip()
    practical = str(mod.get("practical_exercise", "")).strip()
    assignment = str(mod.get("assignment_text", "")).strip()
    derived: list[dict[str, Any]] = []
    order = 1

    if practical:
        derived.append(
            {
                "exercise_key": f"m{num:02d}_live_practical",
                "order_index": order,
                "exercise_type": ExerciseType.LIVE_PRACTICAL.value,
                "title": f"Module {num} — Live Practical",
                "instructions": practical,
                "tools_required": tools,
            }
        )
        order += 1

    if assignment:
        is_capstone = assignment.upper().startswith("FINAL CAPSTONE:")
        ex_type = (
            ExerciseType.FINAL_CAPSTONE.value
            if is_capstone
            else ExerciseType.ASSIGNMENT.value
        )
        clean_inst = (
            assignment[len("FINAL CAPSTONE:") :].strip()
            if is_capstone
            else assignment
        )
        ex_title = (
            f"Module {num} — Final Capstone"
            if is_capstone
            else f"Module {num} — Assignment"
        )
        derived.append(
            {
                "exercise_key": f"m{num:02d}_{ex_type}",
                "order_index": order,
                "exercise_type": ex_type,
                "title": ex_title,
                "instructions": clean_inst,
                "tools_required": tools,
            }
        )

    return derived


class CurriculumRepository:
    """Parameterized SQLite access for course modules, topics, and exercises."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db_manager = db_manager

    def seed_curriculum(self, curriculum_data: dict[str, Any]) -> tuple[int, int]:
        """Idempotently upsert modules, topics, and exercises without altering progress."""
        modules_upserted = 0
        topics_upserted = 0

        with self._db_manager.connection() as conn:
            for mod in curriculum_data["modules"]:
                practical = str(mod.get("practical_exercise", ""))
                assignment = str(mod.get("assignment_text", ""))
                tools = str(mod.get("tools_required", ""))
                syllabus_items_json = json.dumps(
                    mod.get("syllabus_items", []),
                    ensure_ascii=False,
                )

                conn.execute(
                    """
                    INSERT INTO modules (
                        order_index,
                        title,
                        description,
                        level,
                        practical_exercise,
                        assignment_text,
                        tools_required,
                        syllabus_items_json,
                        source_tag
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(order_index) DO UPDATE SET
                        title = excluded.title,
                        description = excluded.description,
                        level = excluded.level,
                        practical_exercise = excluded.practical_exercise,
                        assignment_text = excluded.assignment_text,
                        tools_required = excluded.tools_required,
                        syllabus_items_json = excluded.syllabus_items_json,
                        source_tag = excluded.source_tag;
                    """,
                    (
                        int(mod["order_index"]),
                        str(mod["title"]),
                        str(mod.get("description", "")),
                        str(mod.get("level", DifficultyLevel.BEGINNER.value)),
                        practical,
                        assignment,
                        tools,
                        syllabus_items_json,
                        "flm_syllabus",
                    ),
                )
                mod_row = conn.execute(
                    "SELECT id FROM modules WHERE order_index = ?;",
                    (int(mod["order_index"]),),
                ).fetchone()
                if mod_row is None:
                    continue
                module_id = int(mod_row["id"])
                modules_upserted += 1

                topic_id_by_order: dict[int, int] = {}
                for topic in mod["topics"]:
                    topic_order = int(topic["order_index"])
                    conn.execute(
                        """
                        INSERT INTO topics (
                            module_id,
                            order_index,
                            title,
                            summary,
                            lesson_markdown,
                            exercise_prompt,
                            estimated_minutes,
                            learning_objectives_json,
                            key_concepts_json,
                            assignment_info,
                            tools_required,
                            content_source
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(module_id, order_index) DO UPDATE SET
                            title = excluded.title,
                            summary = excluded.summary,
                            lesson_markdown = excluded.lesson_markdown,
                            exercise_prompt = excluded.exercise_prompt,
                            estimated_minutes = excluded.estimated_minutes,
                            learning_objectives_json = excluded.learning_objectives_json,
                            key_concepts_json = excluded.key_concepts_json,
                            assignment_info = excluded.assignment_info,
                            tools_required = excluded.tools_required,
                            content_source = excluded.content_source;
                        """,
                        (
                            module_id,
                            topic_order,
                            str(topic["title"]),
                            str(topic.get("summary", "")),
                            str(topic.get("lesson_markdown", "")),
                            practical or assignment,
                            int(topic.get("estimated_minutes", 30)),
                            json.dumps(
                                topic.get("learning_objectives", []),
                                ensure_ascii=False,
                            ),
                            json.dumps(
                                topic.get("key_concepts", []),
                                ensure_ascii=False,
                            ),
                            assignment,
                            tools,
                            "draft_learning_material",
                        ),
                    )
                    topic_row = conn.execute(
                        """
                        SELECT id FROM topics
                        WHERE module_id = ? AND order_index = ?;
                        """,
                        (module_id, topic_order),
                    ).fetchone()
                    if topic_row is not None:
                        topic_id_by_order[topic_order] = int(topic_row["id"])
                    topics_upserted += 1

                for ex_spec in _derive_exercises_for_module(mod):
                    topic_order_ref = ex_spec.get("topic_order_index")
                    linked_topic_id = (
                        topic_id_by_order.get(int(topic_order_ref))
                        if topic_order_ref is not None
                        else None
                    )
                    conn.execute(
                        """
                        INSERT INTO exercises (
                            exercise_key,
                            module_id,
                            topic_id,
                            order_index,
                            exercise_type,
                            title,
                            instructions,
                            tools_required,
                            source_tag
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(exercise_key) DO UPDATE SET
                            module_id = excluded.module_id,
                            topic_id = excluded.topic_id,
                            order_index = excluded.order_index,
                            exercise_type = excluded.exercise_type,
                            title = excluded.title,
                            instructions = excluded.instructions,
                            tools_required = excluded.tools_required,
                            source_tag = excluded.source_tag;
                        """,
                        (
                            str(ex_spec["exercise_key"]),
                            module_id,
                            linked_topic_id,
                            int(ex_spec["order_index"]),
                            str(ex_spec["exercise_type"]),
                            str(ex_spec["title"]),
                            str(ex_spec.get("instructions", "")),
                            str(ex_spec.get("tools_required", tools)),
                            "flm_syllabus",
                        ),
                    )

            self._migrate_legacy_exercise_progress(conn)

        return modules_upserted, topics_upserted

    @staticmethod
    def _migrate_legacy_exercise_progress(conn: sqlite3.Connection) -> None:
        """Migrate Phase 2 module-level exercise_progress_legacy rows safely."""
        legacy_table = conn.execute(
            """
            SELECT name FROM sqlite_master
            WHERE type = 'table' AND name = 'exercise_progress_legacy';
            """
        ).fetchone()
        if legacy_table is None:
            return

        legacy_rows = conn.execute(
            """
            SELECT module_id, status, personal_notes, started_at, completed_at, updated_at
            FROM exercise_progress_legacy;
            """
        ).fetchall()

        for row in legacy_rows:
            target_ex = conn.execute(
                """
                SELECT id FROM exercises
                WHERE module_id = ?
                ORDER BY order_index ASC
                LIMIT 1;
                """,
                (int(row["module_id"]),),
            ).fetchone()
            if target_ex is None:
                continue

            conn.execute(
                """
                INSERT INTO exercise_progress (
                    exercise_id,
                    status,
                    personal_notes,
                    started_at,
                    completed_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(exercise_id) DO NOTHING;
                """,
                (
                    int(target_ex["id"]),
                    str(row["status"]),
                    str(row["personal_notes"]),
                    row["started_at"],
                    row["completed_at"],
                    str(row["updated_at"]),
                ),
            )

        conn.execute("DROP TABLE exercise_progress_legacy;")

    def list_modules_with_progress(self) -> list[ModuleSummary]:
        """Return all modules in syllabus order with topic counts and completion %."""
        with self._db_manager.connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    m.id,
                    m.order_index,
                    m.title,
                    m.description,
                    m.level,
                    m.practical_exercise,
                    m.assignment_text,
                    m.tools_required,
                    COUNT(t.id) AS total_topics,
                    SUM(CASE WHEN tp.status = 'completed' THEN 1 ELSE 0 END) AS completed_topics,
                    SUM(CASE WHEN tp.status = 'in_progress' THEN 1 ELSE 0 END) AS in_progress_topics
                FROM modules m
                LEFT JOIN topics t ON t.module_id = m.id
                LEFT JOIN topic_progress tp ON tp.topic_id = t.id
                GROUP BY m.id
                ORDER BY m.order_index ASC;
                """
            ).fetchall()

        summaries: list[ModuleSummary] = []
        for row in rows:
            total = int(row["total_topics"] or 0)
            completed = int(row["completed_topics"] or 0)
            in_progress = int(row["in_progress_topics"] or 0)
            pct = round((completed / total) * 100.0, 1) if total > 0 else 0.0
            summaries.append(
                ModuleSummary(
                    id=int(row["id"]),
                    order_index=int(row["order_index"]),
                    title=str(row["title"]),
                    description=str(row["description"]),
                    level=DifficultyLevel(str(row["level"])),
                    total_topics=total,
                    completed_topics=completed,
                    in_progress_topics=in_progress,
                    completion_percent=pct,
                    status=_derive_module_status(total, completed, in_progress),
                    practical_exercise=str(row["practical_exercise"]),
                    assignment_text=str(row["assignment_text"]),
                    tools_required=str(row["tools_required"]),
                )
            )
        return summaries

    def get_module_summary(self, module_id: int) -> ModuleSummary | None:
        """Return a single module summary by id, or None if not found."""
        for mod in self.list_modules_with_progress():
            if mod.id == module_id:
                return mod
        return None

    def list_topics_for_module(self, module_id: int) -> list[TopicOverview]:
        """Return all topics belonging to a module ordered by syllabus index."""
        with self._db_manager.connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    t.id,
                    t.module_id,
                    m.order_index AS module_order,
                    m.title AS module_title,
                    t.order_index,
                    t.title,
                    t.summary,
                    t.estimated_minutes,
                    COALESCE(tp.status, 'not_started') AS status,
                    tp.last_studied_at,
                    tp.completed_at
                FROM topics t
                INNER JOIN modules m ON m.id = t.module_id
                LEFT JOIN topic_progress tp ON tp.topic_id = t.id
                WHERE t.module_id = ?
                ORDER BY t.order_index ASC;
                """,
                (module_id,),
            ).fetchall()
            return [_row_to_topic_overview(row) for row in rows]

    def get_topic_detail(self, topic_id: int) -> TopicDetail | None:
        """Return full lesson detail for a topic including prev/next topic IDs."""
        with self._db_manager.connection() as conn:
            row = conn.execute(
                """
                SELECT
                    t.id,
                    t.module_id,
                    m.order_index AS module_order,
                    m.title AS module_title,
                    m.level AS module_level,
                    t.order_index,
                    t.title,
                    t.summary,
                    t.lesson_markdown,
                    t.exercise_prompt,
                    t.estimated_minutes,
                    t.learning_objectives_json,
                    t.key_concepts_json,
                    t.assignment_info,
                    t.tools_required,
                    t.content_source,
                    COALESCE(tp.status, 'not_started') AS status,
                    tp.last_studied_at,
                    tp.completed_at
                FROM topics t
                INNER JOIN modules m ON m.id = t.module_id
                LEFT JOIN topic_progress tp ON tp.topic_id = t.id
                WHERE t.id = ?;
                """,
                (topic_id,),
            ).fetchone()
            if row is None:
                return None

            ordered_rows = conn.execute(
                """
                SELECT t.id
                FROM topics t
                INNER JOIN modules m ON m.id = t.module_id
                ORDER BY m.order_index ASC, t.order_index ASC;
                """
            ).fetchall()

        ordered_ids = [int(item["id"]) for item in ordered_rows]
        idx = ordered_ids.index(topic_id)
        prev_id = ordered_ids[idx - 1] if idx > 0 else None
        next_id = ordered_ids[idx + 1] if idx + 1 < len(ordered_ids) else None

        return TopicDetail(
            id=int(row["id"]),
            module_id=int(row["module_id"]),
            module_order=int(row["module_order"]),
            module_title=str(row["module_title"]),
            module_level=DifficultyLevel(str(row["module_level"])),
            order_index=int(row["order_index"]),
            title=str(row["title"]),
            summary=str(row["summary"]),
            lesson_markdown=str(row["lesson_markdown"]),
            learning_objectives=_parse_json_list(str(row["learning_objectives_json"])),
            key_concepts=_parse_json_list(str(row["key_concepts_json"])),
            practical_exercise=str(row["exercise_prompt"]),
            assignment_info=str(row["assignment_info"]),
            tools_required=str(row["tools_required"]),
            estimated_minutes=int(row["estimated_minutes"]),
            content_source=str(row["content_source"]),
            status=TopicStatus(str(row["status"])),
            last_studied_at=row["last_studied_at"],
            completed_at=row["completed_at"],
            previous_topic_id=prev_id,
            next_topic_id=next_id,
        )

    def list_exercises_with_progress(self) -> list[ExerciseDetail]:
        """Return all practical exercises, assignments, and capstones with independent progress."""
        with self._db_manager.connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    e.id AS exercise_id,
                    e.exercise_key,
                    e.module_id,
                    m.order_index AS module_order,
                    m.title AS module_title,
                    e.topic_id,
                    e.order_index,
                    e.exercise_type,
                    e.title,
                    e.instructions,
                    e.tools_required,
                    COALESCE(ep.status, 'not_started') AS status,
                    COALESCE(ep.personal_notes, '') AS personal_notes,
                    ep.started_at,
                    ep.completed_at,
                    ep.updated_at
                FROM exercises e
                INNER JOIN modules m ON m.id = e.module_id
                LEFT JOIN exercise_progress ep ON ep.exercise_id = e.id
                ORDER BY m.order_index ASC, e.order_index ASC;
                """
            ).fetchall()

        return [_row_to_exercise_detail(row) for row in rows]

    def get_exercise(self, exercise_id: int) -> ExerciseDetail | None:
        """Return a single exercise with progress by id, or None if missing."""
        with self._db_manager.connection() as conn:
            row = conn.execute(
                """
                SELECT
                    e.id AS exercise_id,
                    e.exercise_key,
                    e.module_id,
                    m.order_index AS module_order,
                    m.title AS module_title,
                    e.topic_id,
                    e.order_index,
                    e.exercise_type,
                    e.title,
                    e.instructions,
                    e.tools_required,
                    COALESCE(ep.status, 'not_started') AS status,
                    COALESCE(ep.personal_notes, '') AS personal_notes,
                    ep.started_at,
                    ep.completed_at,
                    ep.updated_at
                FROM exercises e
                INNER JOIN modules m ON m.id = e.module_id
                LEFT JOIN exercise_progress ep ON ep.exercise_id = e.id
                WHERE e.id = ?;
                """,
                (exercise_id,),
            ).fetchone()
        return _row_to_exercise_detail(row) if row is not None else None
