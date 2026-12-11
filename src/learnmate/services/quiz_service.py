"""AI Quiz generation, grading, and learning analytics service."""

from __future__ import annotations

import json
import logging
import random
import re

from learnmate.config import AppConfig
from learnmate.core.exceptions import LearnMateError, OllamaError
from learnmate.core.models import (
    LearningAnalyticsSummary,
    QuestionType,
    QuizAttemptRecord,
    QuizDifficulty,
    QuizQuestionRecord,
    QuizRecord,
    TopicDetail,
    TopicOverview,
)
from learnmate.db.connection import DatabaseManager
from learnmate.db.repositories.curriculum_repo import CurriculumRepository
from learnmate.db.repositories.quiz_repo import QuizRepository
from learnmate.db.repositories.settings_repo import SettingsRepository
from learnmate.integrations.ollama_client import OllamaClient

logger = logging.getLogger("learnmate.services.quiz")

_JSON_ARRAY_RE = re.compile(r"\[.*\]", flags=re.DOTALL)


class QuizService:
    """Generates topic quizzes (AI + syllabus fallback), grades attempts, and computes analytics."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        config: AppConfig,
        ollama_client: OllamaClient | None = None,
    ) -> None:
        self._db_manager = db_manager
        self._config = config
        self._ollama = ollama_client or OllamaClient(config.ollama_base_url)
        self._quiz_repo = QuizRepository(db_manager)
        self._curriculum_repo = CurriculumRepository(db_manager)
        self._settings_repo = SettingsRepository(db_manager)

    def list_all_topics(self) -> list[TopicOverview]:
        """Return all 39 FLM topics in syllabus order."""
        topics: list[TopicOverview] = []
        for mod in self._curriculum_repo.list_modules_with_progress():
            topics.extend(self._curriculum_repo.list_topics_for_module(mod.id))
        return topics

    def list_quizzes(self, *, topic_id: int | None = None) -> list[QuizRecord]:
        """Return saved quizzes newest-first."""
        return self._quiz_repo.list_quizzes(topic_id=topic_id)

    def get_quiz(self, quiz_id: int) -> QuizRecord:
        """Return a quiz by ID or raise LearnMateError."""
        quiz = self._quiz_repo.get_quiz(quiz_id)
        if quiz is None:
            raise LearnMateError(f"Quiz {quiz_id} not found.")
        return quiz

    def list_questions(self, quiz_id: int) -> list[QuizQuestionRecord]:
        """Return questions belonging to a quiz."""
        return self._quiz_repo.list_questions(quiz_id)

    def list_attempts(self, quiz_id: int) -> list[QuizAttemptRecord]:
        """Return past graded attempts for a quiz."""
        return self._quiz_repo.list_attempts(quiz_id)

    def delete_quiz(self, quiz_id: int) -> bool:
        """Delete a quiz by ID."""
        return self._quiz_repo.delete_quiz(quiz_id)

    def get_learning_analytics(self) -> LearningAnalyticsSummary:
        """Return cross-feature learning analytics and topic recommendation."""
        return self._quiz_repo.get_learning_analytics()

    def _active_model(self) -> str:
        rec = self._settings_repo.get_value("preferred_ollama_model")
        if rec is not None and rec.value.strip():
            return rec.value.strip()
        return self._config.ollama_model

    def generate_quiz(
        self,
        topic_id: int,
        *,
        difficulty: QuizDifficulty = QuizDifficulty.BEGINNER,
        num_questions: int = 3,
        use_ai: bool = True,
    ) -> tuple[QuizRecord, list[QuizQuestionRecord]]:
        """Generate and persist a topic quiz using Ollama with deterministic fallback."""
        detail = self._curriculum_repo.get_topic_detail(topic_id)
        if detail is None:
            raise LearnMateError(f"Topic {topic_id} not found.")

        questions: list[dict[str, object]] = []
        if use_ai:
            questions = self._try_generate_ai_questions(
                detail, difficulty=difficulty, num_questions=num_questions
            )

        if not questions:
            questions = self._build_syllabus_questions(detail, num_questions=num_questions)

        title = f"M{detail.module_order}.{detail.order_index} Quiz — {detail.title}"
        quiz = self._quiz_repo.create_quiz(
            topic_id=detail.id,
            title=title,
            difficulty=difficulty,
            questions=questions,
        )
        return quiz, self._quiz_repo.list_questions(quiz.id)

    def _try_generate_ai_questions(
        self,
        detail: TopicDetail,
        *,
        difficulty: QuizDifficulty,
        num_questions: int,
    ) -> list[dict[str, object]]:
        concepts = ", ".join(detail.key_concepts[:6])
        prompt = (
            f"Create {num_questions} multiple-choice questions ({difficulty.value} level) "
            f"for the FLM topic '{detail.title}' (Module: {detail.module_title}). "
            f"Key concepts: {concepts}. Summary: {detail.summary}\n\n"
            "Respond ONLY with a valid JSON array where each element has: "
            '{"prompt": str, "options": [str, str, str, str], "correct_answer": str, "explanation": str}. '
            "Ensure correct_answer exactly matches one of the 4 options."
        )
        try:
            raw, _ = self._ollama.chat_once(
                self._active_model(),
                [
                    {
                        "role": "system",
                        "content": "You output strictly valid JSON arrays of multiple-choice quiz questions.",
                    },
                    {"role": "user", "content": prompt},
                ],
                num_ctx=self._config.ollama_num_ctx,
                num_predict=self._config.ollama_num_predict,
                temperature=0.2,
            )
            return self._parse_ai_questions(raw)
        except OllamaError as exc:
            logger.info("Ollama unavailable for quiz generation; using syllabus fallback: %s", exc)
            return []

    @staticmethod
    def _parse_ai_questions(raw_text: str) -> list[dict[str, object]]:
        cleaned = raw_text.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```[a-zA-Z0-9_+-]*\s*", "", cleaned)
            cleaned = re.sub(r"\s*```$", "", cleaned).strip()

        start_idx = cleaned.find("[")
        if start_idx == -1:
            return []
        try:
            parsed, _ = json.JSONDecoder().raw_decode(cleaned[start_idx:])
        except json.JSONDecodeError:
            return []
        if not isinstance(parsed, list):
            return []

        valid: list[dict[str, object]] = []
        letter_map = {"A": 0, "B": 1, "C": 2, "D": 3}
        for item in parsed:
            if not isinstance(item, dict):
                continue
            prompt = str(item.get("prompt") or "").strip()
            options = item.get("options")
            correct = str(item.get("correct_answer") or "").strip()
            explanation = str(item.get("explanation") or "").strip()
            if (
                prompt
                and isinstance(options, list)
                and len(options) >= 2
                and all(str(o).strip() for o in options)
            ):
                opt_strs = [str(o).strip() for o in options[:4]]
                resolved_correct = ""
                if correct in opt_strs:
                    resolved_correct = correct
                else:
                    lowered_map = {opt.lower(): opt for opt in opt_strs}
                    if correct.lower() in lowered_map:
                        resolved_correct = lowered_map[correct.lower()]
                    elif correct.upper() in letter_map and letter_map[correct.upper()] < len(opt_strs):
                        resolved_correct = opt_strs[letter_map[correct.upper()]]

                if not resolved_correct:
                    continue

                valid.append(
                    {
                        "question_type": QuestionType.MCQ.value,
                        "prompt": prompt,
                        "options": opt_strs,
                        "correct_answer": resolved_correct,
                        "explanation": explanation or f"Correct answer: {resolved_correct}.",
                    }
                )
        return valid

    @staticmethod
    def _build_syllabus_questions(
        detail: TopicDetail,
        *,
        num_questions: int = 3,
    ) -> list[dict[str, object]]:
        concepts = list(detail.key_concepts) or [detail.title]
        primary_concept = concepts[0]
        secondary_concept = concepts[1] if len(concepts) > 1 else detail.module_title

        raw_questions: list[dict[str, object]] = [
            {
                "question_type": QuestionType.MCQ.value,
                "prompt": f"Which module in the FLM curriculum covers '{detail.title}'?",
                "options": [
                    f"Module {detail.module_order}: {detail.module_title}",
                    "Module 99: Unlisted Elective",
                    "Hardware Firmware Maintenance",
                    "Legacy COBOL Systems",
                ],
                "correct_answer": f"Module {detail.module_order}: {detail.module_title}",
                "explanation": f"'{detail.title}' belongs to Module {detail.module_order} ({detail.module_title}).",
            },
            {
                "question_type": QuestionType.MCQ.value,
                "prompt": f"Which of the following is an official FLM syllabus concept for '{detail.title}'?",
                "options": [
                    primary_concept,
                    "3D Game Shader Compilation",
                    "Kernel Audio Driver Interrupts",
                    "Desktop BIOS Flashing",
                ],
                "correct_answer": primary_concept,
                "explanation": f"'{primary_concept}' is explicitly listed under Key Concepts for this topic.",
            },
            {
                "question_type": QuestionType.MCQ.value,
                "prompt": f"What is the primary learning focus of '{detail.title}'?",
                "options": [
                    detail.summary,
                    "Designing analog radio receivers from scratch.",
                    "Replacing SQLite with manual binary tape storage.",
                    "Configuring legacy printer spoolers only.",
                ],
                "correct_answer": detail.summary,
                "explanation": f"Topic summary: {detail.summary}",
            },
        ]

        if num_questions > 3 and detail.learning_objectives:
            raw_questions.append(
                {
                    "question_type": QuestionType.MCQ.value,
                    "prompt": f"Which outcome aligns with studying '{secondary_concept}' in this topic?",
                    "options": [
                        detail.learning_objectives[0],
                        "Avoid all automated testing and version control.",
                        "Hardcode credentials into tracked source files.",
                        "Bypass data validation across every endpoint.",
                    ],
                    "correct_answer": detail.learning_objectives[0],
                    "explanation": f"Official objective: {detail.learning_objectives[0]}",
                }
            )

        selected = raw_questions[: max(1, num_questions)]
        for idx, q in enumerate(selected):
            opts = list(q["options"])  # type: ignore[arg-type]
            random.Random(f"{detail.id}:{idx}").shuffle(opts)
            q["options"] = opts
        return selected

    def submit_attempt(
        self,
        quiz_id: int,
        answers_by_question_id: dict[int, str],
    ) -> QuizAttemptRecord:
        """Grade a submitted quiz and persist attempt + updated topic mastery score."""
        quiz = self.get_quiz(quiz_id)
        questions = self._quiz_repo.list_questions(quiz_id)
        if not questions:
            raise LearnMateError("Quiz has no questions to grade.")

        correct_count = 0
        normalized_answers: dict[str, str] = {}
        feedback: dict[str, dict[str, str | bool]] = {}

        for q in questions:
            chosen = answers_by_question_id.get(q.id, "").strip()
            is_correct = chosen == q.correct_answer.strip()
            if is_correct:
                correct_count += 1
            q_key = str(q.id)
            normalized_answers[q_key] = chosen
            feedback[q_key] = {
                "is_correct": is_correct,
                "correct_answer": q.correct_answer,
                "explanation": q.explanation,
            }

        score_pct = round((correct_count / len(questions)) * 100.0, 1)
        return self._quiz_repo.record_attempt(
            quiz_id=quiz.id,
            topic_id=quiz.topic_id,
            score_percent=score_pct,
            answers=normalized_answers,
            feedback=feedback,
        )
