"""Repository for learner topic and independent exercise progress."""

from __future__ import annotations

from learnmate.core.models import (
    DashboardSummary,
    ExerciseStatus,
    TopicOverview,
    TopicStatus,
)
from learnmate.db.connection import DatabaseManager
from learnmate.db.curriculum_extractor import COURSE_NAME
from learnmate.db.repositories.curriculum_repo import (
    CurriculumRepository,
    _row_to_topic_overview,
)


class ProgressRepository:
    """Parameterized persistence for topic progress, exercise progress, and dashboard metrics."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db_manager = db_manager
        self._curriculum_repo = CurriculumRepository(db_manager)

    def set_topic_status(self, topic_id: int, status: TopicStatus) -> None:
        """Persist topic progress without creating duplicate rows."""
        with self._db_manager.connection() as conn:
            if status == TopicStatus.COMPLETED:
                conn.execute(
                    """
                    INSERT INTO topic_progress (
                        topic_id, status, mastery_score, last_studied_at, completed_at
                    )
                    VALUES (?, 'completed', 100.0, datetime('now'), datetime('now'))
                    ON CONFLICT(topic_id) DO UPDATE SET
                        status = 'completed',
                        mastery_score = 100.0,
                        last_studied_at = datetime('now'),
                        completed_at = datetime('now');
                    """,
                    (topic_id,),
                )
            elif status == TopicStatus.IN_PROGRESS:
                conn.execute(
                    """
                    INSERT INTO topic_progress (
                        topic_id, status, mastery_score, last_studied_at, completed_at
                    )
                    VALUES (?, 'in_progress', 0.0, datetime('now'), NULL)
                    ON CONFLICT(topic_id) DO UPDATE SET
                        status = 'in_progress',
                        mastery_score = 0.0,
                        last_studied_at = datetime('now'),
                        completed_at = NULL;
                    """,
                    (topic_id,),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO topic_progress (
                        topic_id, status, mastery_score, last_studied_at, completed_at
                    )
                    VALUES (?, 'not_started', 0.0, NULL, NULL)
                    ON CONFLICT(topic_id) DO UPDATE SET
                        status = 'not_started',
                        mastery_score = 0.0,
                        completed_at = NULL;
                    """,
                    (topic_id,),
                )

    def set_exercise_status(
        self,
        exercise_id: int,
        status: ExerciseStatus,
    ) -> None:
        """Persist status for an individual exercise without duplicating rows."""
        with self._db_manager.connection() as conn:
            if status == ExerciseStatus.COMPLETED:
                conn.execute(
                    """
                    INSERT INTO exercise_progress (
                        exercise_id, status, started_at, completed_at, updated_at
                    )
                    VALUES (?, 'completed', datetime('now'), datetime('now'), datetime('now'))
                    ON CONFLICT(exercise_id) DO UPDATE SET
                        status = 'completed',
                        started_at = COALESCE(exercise_progress.started_at, datetime('now')),
                        completed_at = datetime('now'),
                        updated_at = datetime('now');
                    """,
                    (exercise_id,),
                )
            elif status == ExerciseStatus.IN_PROGRESS:
                conn.execute(
                    """
                    INSERT INTO exercise_progress (
                        exercise_id, status, started_at, completed_at, updated_at
                    )
                    VALUES (?, 'in_progress', datetime('now'), NULL, datetime('now'))
                    ON CONFLICT(exercise_id) DO UPDATE SET
                        status = 'in_progress',
                        started_at = COALESCE(exercise_progress.started_at, datetime('now')),
                        completed_at = NULL,
                        updated_at = datetime('now');
                    """,
                    (exercise_id,),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO exercise_progress (
                        exercise_id, status, started_at, completed_at, updated_at
                    )
                    VALUES (?, 'not_started', NULL, NULL, datetime('now'))
                    ON CONFLICT(exercise_id) DO UPDATE SET
                        status = 'not_started',
                        completed_at = NULL,
                        updated_at = datetime('now');
                    """,
                    (exercise_id,),
                )

    def save_exercise_notes(self, exercise_id: int, notes: str) -> None:
        """Save personal notes independently for a specific exercise."""
        with self._db_manager.connection() as conn:
            conn.execute(
                """
                INSERT INTO exercise_progress (
                    exercise_id, personal_notes, updated_at
                )
                VALUES (?, ?, datetime('now'))
                ON CONFLICT(exercise_id) DO UPDATE SET
                    personal_notes = excluded.personal_notes,
                    updated_at = datetime('now');
                """,
                (exercise_id, notes),
            )

    def get_dashboard_summary(self) -> DashboardSummary:
        """Compute live Dashboard metrics directly from SQLite."""
        modules = self._curriculum_repo.list_modules_with_progress()
        exercises = self._curriculum_repo.list_exercises_with_progress()

        total_modules = len(modules)
        completed_modules = sum(1 for m in modules if m.status == TopicStatus.COMPLETED)
        total_topics = sum(m.total_topics for m in modules)
        completed_topics = sum(m.completed_topics for m in modules)
        in_progress_topics = sum(m.in_progress_topics for m in modules)
        not_started_topics = max(0, total_topics - completed_topics - in_progress_topics)
        overall_pct = (
            round((completed_topics / total_topics) * 100.0, 1)
            if total_topics > 0
            else 0.0
        )
        total_exercises = len(exercises)
        completed_exercises = sum(
            1 for ex in exercises if ex.status == ExerciseStatus.COMPLETED
        )

        with self._db_manager.connection() as conn:
            continue_rows = conn.execute(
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
                INNER JOIN topic_progress tp ON tp.topic_id = t.id
                WHERE tp.status = 'in_progress'
                ORDER BY tp.last_studied_at DESC, m.order_index ASC, t.order_index ASC
                LIMIT 5;
                """
            ).fetchall()

            recent_rows = conn.execute(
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
                INNER JOIN topic_progress tp ON tp.topic_id = t.id
                WHERE tp.last_studied_at IS NOT NULL
                ORDER BY tp.last_studied_at DESC, m.order_index ASC, t.order_index ASC
                LIMIT 6;
                """
            ).fetchall()

            next_not_started_row = conn.execute(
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
                WHERE COALESCE(tp.status, 'not_started') = 'not_started'
                ORDER BY m.order_index ASC, t.order_index ASC
                LIMIT 1;
                """
            ).fetchone()

        continue_learning = tuple(_row_to_topic_overview(row) for row in continue_rows)
        recently_studied = tuple(_row_to_topic_overview(row) for row in recent_rows)

        next_recommended: TopicOverview | None = None
        if next_not_started_row is not None:
            next_recommended = _row_to_topic_overview(next_not_started_row)
        elif continue_learning:
            next_recommended = continue_learning[0]

        return DashboardSummary(
            course_name=COURSE_NAME,
            total_modules=total_modules,
            completed_modules=completed_modules,
            total_topics=total_topics,
            completed_topics=completed_topics,
            in_progress_topics=in_progress_topics,
            not_started_topics=not_started_topics,
            overall_completion_percent=overall_pct,
            total_exercises=total_exercises,
            completed_exercises=completed_exercises,
            continue_learning=continue_learning,
            next_recommended_topic=next_recommended,
            recently_studied=recently_studied,
        )
