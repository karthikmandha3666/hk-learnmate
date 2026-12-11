"""Repository for quizzes, questions, attempts, and learning analytics."""

from __future__ import annotations

import json
import sqlite3

from learnmate.core.models import (
    LearningAnalyticsSummary,
    QuestionType,
    QuizAttemptRecord,
    QuizDifficulty,
    QuizQuestionRecord,
    QuizRecord,
)
from learnmate.db.connection import DatabaseManager
from learnmate.db.repositories.curriculum_repo import _row_to_topic_overview


def _row_to_quiz(row: sqlite3.Row) -> QuizRecord:
    return QuizRecord(
        id=int(row["id"]),
        topic_id=int(row["topic_id"]),
        title=str(row["title"]),
        difficulty=QuizDifficulty(str(row["difficulty"])),
        created_at=str(row["created_at"]),
        topic_title=str(row["topic_title"] or ""),
        module_order=int(row["module_order"]) if row["module_order"] is not None else None,
        question_count=int(row["question_count"] or 0),
        attempt_count=int(row["attempt_count"] or 0),
        best_score=float(row["best_score"]) if row["best_score"] is not None else None,
    )


def _row_to_question(row: sqlite3.Row) -> QuizQuestionRecord:
    try:
        opts = tuple(str(x) for x in json.loads(str(row["options_json"])))
    except json.JSONDecodeError:
        opts = ()
    return QuizQuestionRecord(
        id=int(row["id"]),
        quiz_id=int(row["quiz_id"]),
        question_type=QuestionType(str(row["question_type"])),
        prompt=str(row["prompt"]),
        options=opts,
        correct_answer=str(row["correct_answer"]),
        explanation=str(row["explanation"]),
    )


def _row_to_attempt(row: sqlite3.Row) -> QuizAttemptRecord:
    try:
        answers = json.loads(str(row["answers_json"]))
    except json.JSONDecodeError:
        answers = {}
    try:
        feedback = json.loads(str(row["feedback_json"]))
    except json.JSONDecodeError:
        feedback = {}
    return QuizAttemptRecord(
        id=int(row["id"]),
        quiz_id=int(row["quiz_id"]),
        score_percent=float(row["score_percent"]),
        answers=answers if isinstance(answers, dict) else {},
        feedback=feedback if isinstance(feedback, dict) else {},
        completed_at=str(row["completed_at"]),
    )


class QuizRepository:
    """Parameterized SQLite access for quizzes, attempts, and analytics."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db_manager = db_manager

    def create_quiz(
        self,
        *,
        topic_id: int,
        title: str,
        difficulty: QuizDifficulty,
        questions: list[dict[str, object]],
    ) -> QuizRecord:
        """Persist a quiz and its questions atomically."""
        with self._db_manager.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO quizzes (topic_id, title, difficulty)
                VALUES (?, ?, ?);
                """,
                (topic_id, title, difficulty.value),
            )
            quiz_id = int(cur.lastrowid)
            for q in questions:
                conn.execute(
                    """
                    INSERT INTO quiz_questions (
                        quiz_id, question_type, prompt, options_json, correct_answer, explanation
                    )
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    (
                        quiz_id,
                        str(q.get("question_type", QuestionType.MCQ.value)),
                        str(q["prompt"]),
                        json.dumps(q.get("options", []), ensure_ascii=False),
                        str(q.get("correct_answer", "")),
                        str(q.get("explanation", "")),
                    ),
                )
        quiz = self.get_quiz(quiz_id)
        if quiz is None:
            raise RuntimeError(f"Inserted quiz {quiz_id} could not be loaded.")
        return quiz

    def get_quiz(self, quiz_id: int) -> QuizRecord | None:
        """Return a quiz with aggregated question/attempt stats."""
        with self._db_manager.connection() as conn:
            row = conn.execute(
                """
                SELECT
                    q.*,
                    COALESCE(t.title, '') AS topic_title,
                    m.order_index AS module_order,
                    (SELECT COUNT(*) FROM quiz_questions qq WHERE qq.quiz_id = q.id) AS question_count,
                    (SELECT COUNT(*) FROM quiz_attempts qa WHERE qa.quiz_id = q.id) AS attempt_count,
                    (SELECT MAX(score_percent) FROM quiz_attempts qa WHERE qa.quiz_id = q.id) AS best_score
                FROM quizzes q
                LEFT JOIN topics t ON t.id = q.topic_id
                LEFT JOIN modules m ON m.id = t.module_id
                WHERE q.id = ?;
                """,
                (quiz_id,),
            ).fetchone()
        return _row_to_quiz(row) if row is not None else None

    def list_quizzes(self, *, topic_id: int | None = None) -> list[QuizRecord]:
        """List quizzes newest-first."""
        where_sql = "WHERE q.topic_id = ?" if topic_id is not None else ""
        params = (topic_id,) if topic_id is not None else ()
        with self._db_manager.connection() as conn:
            rows = conn.execute(
                f"""
                SELECT
                    q.*,
                    COALESCE(t.title, '') AS topic_title,
                    m.order_index AS module_order,
                    (SELECT COUNT(*) FROM quiz_questions qq WHERE qq.quiz_id = q.id) AS question_count,
                    (SELECT COUNT(*) FROM quiz_attempts qa WHERE qa.quiz_id = q.id) AS attempt_count,
                    (SELECT MAX(score_percent) FROM quiz_attempts qa WHERE qa.quiz_id = q.id) AS best_score
                FROM quizzes q
                LEFT JOIN topics t ON t.id = q.topic_id
                LEFT JOIN modules m ON m.id = t.module_id
                {where_sql}
                ORDER BY q.id DESC;
                """,
                params,
            ).fetchall()
        return [_row_to_quiz(row) for row in rows]

    def list_questions(self, quiz_id: int) -> list[QuizQuestionRecord]:
        """Return ordered questions for a quiz."""
        with self._db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM quiz_questions WHERE quiz_id = ? ORDER BY id ASC;",
                (quiz_id,),
            ).fetchall()
        return [_row_to_question(row) for row in rows]

    def record_attempt(
        self,
        *,
        quiz_id: int,
        topic_id: int,
        score_percent: float,
        answers: dict[str, str],
        feedback: dict[str, dict[str, str | bool]],
    ) -> QuizAttemptRecord:
        """Persist a graded quiz attempt and update topic mastery score."""
        with self._db_manager.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO quiz_attempts (quiz_id, score_percent, answers_json, feedback_json)
                VALUES (?, ?, ?, ?);
                """,
                (
                    quiz_id,
                    score_percent,
                    json.dumps(answers, ensure_ascii=False),
                    json.dumps(feedback, ensure_ascii=False),
                ),
            )
            attempt_id = int(cur.lastrowid)

            # Update mastery_score without resetting existing completion status/timestamps
            conn.execute(
                """
                INSERT INTO topic_progress (topic_id, status, mastery_score, last_studied_at)
                VALUES (?, 'in_progress', ?, datetime('now'))
                ON CONFLICT(topic_id) DO UPDATE SET
                    mastery_score = MAX(topic_progress.mastery_score, excluded.mastery_score),
                    last_studied_at = datetime('now');
                """,
                (topic_id, score_percent),
            )

            row = conn.execute(
                "SELECT * FROM quiz_attempts WHERE id = ?;",
                (attempt_id,),
            ).fetchone()
        if row is None:
            raise RuntimeError(f"Inserted attempt {attempt_id} could not be loaded.")
        return _row_to_attempt(row)

    def list_attempts(self, quiz_id: int) -> list[QuizAttemptRecord]:
        """Return past attempts for a quiz newest-first."""
        with self._db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM quiz_attempts WHERE quiz_id = ? ORDER BY id DESC;",
                (quiz_id,),
            ).fetchall()
        return [_row_to_attempt(row) for row in rows]

    def delete_quiz(self, quiz_id: int) -> bool:
        """Delete a quiz and cascade questions/attempts."""
        with self._db_manager.connection() as conn:
            cur = conn.execute("DELETE FROM quizzes WHERE id = ?;", (quiz_id,))
            return cur.rowcount > 0

    def get_learning_analytics(self) -> LearningAnalyticsSummary:
        """Compute cross-feature learning analytics and topic recommendation."""
        with self._db_manager.connection() as conn:
            qa = conn.execute(
                "SELECT COUNT(*) AS cnt, COALESCE(AVG(score_percent), 0.0) AS avg_score FROM quiz_attempts;"
            ).fetchone()
            notes_cnt = int(conn.execute("SELECT COUNT(*) FROM notes;").fetchone()[0])
            vid = conn.execute(
                "SELECT COUNT(*) AS total, SUM(CASE WHEN is_watched = 1 THEN 1 ELSE 0 END) AS watched FROM video_resources;"
            ).fetchone()

            rec_row = conn.execute(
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
                WHERE COALESCE(tp.status, 'not_started') != 'completed'
                ORDER BY COALESCE(tp.mastery_score, 0.0) ASC, m.order_index ASC, t.order_index ASC
                LIMIT 1;
                """
            ).fetchone()

        return LearningAnalyticsSummary(
            total_quizzes_taken=int(qa["cnt"] or 0),
            average_quiz_score=round(float(qa["avg_score"] or 0.0), 1),
            total_notes=notes_cnt,
            total_videos=int(vid["total"] or 0),
            watched_videos=int(vid["watched"] or 0),
            recommended_topic=_row_to_topic_overview(rec_row) if rec_row is not None else None,
        )
