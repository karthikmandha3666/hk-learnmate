"""Business logic service for course curriculum navigation."""

from __future__ import annotations

from pathlib import Path

from learnmate.core.exceptions import LearnMateError
from learnmate.core.models import ExerciseDetail, ModuleSummary, TopicDetail, TopicOverview
from learnmate.db.connection import DatabaseManager
from learnmate.db.repositories.curriculum_repo import CurriculumRepository
from learnmate.db.seed import seed_curriculum


class CurriculumService:
    """Provides module, topic, lesson, and exercise views from SQLite."""

    def __init__(self, db_manager: DatabaseManager, base_dir: Path) -> None:
        self._db_manager = db_manager
        self._base_dir = base_dir
        self._repo = CurriculumRepository(db_manager)

    def ensure_seeded(self, *, verify_pdf: bool = True) -> tuple[int, int]:
        """Seed or refresh official FLM curriculum records idempotently."""
        return seed_curriculum(
            self._db_manager,
            base_dir=self._base_dir,
            verify_pdf=verify_pdf,
        )

    def list_modules(self) -> list[ModuleSummary]:
        """Return all 16 modules with topic counts and completion progress."""
        return self._repo.list_modules_with_progress()

    def get_module(self, module_id: int) -> ModuleSummary:
        """Return a module summary or raise LearnMateError if missing."""
        module = self._repo.get_module_summary(module_id)
        if module is None:
            raise LearnMateError(f"Module {module_id} not found.")
        return module

    def list_topics(self, module_id: int) -> list[TopicOverview]:
        """Return topics belonging to the specified module in syllabus order."""
        return self._repo.list_topics_for_module(module_id)

    def get_lesson(self, topic_id: int) -> TopicDetail:
        """Return full lesson details for a topic or raise LearnMateError if missing."""
        detail = self._repo.get_topic_detail(topic_id)
        if detail is None:
            raise LearnMateError(f"Topic {topic_id} not found.")
        return detail

    def list_exercises(self) -> list[ExerciseDetail]:
        """Return practical exercises, assignments, and capstones across all modules."""
        return self._repo.list_exercises_with_progress()

    def get_exercise(self, exercise_id: int) -> ExerciseDetail:
        """Return an individual exercise or raise LearnMateError if missing."""
        exercise = self._repo.get_exercise(exercise_id)
        if exercise is None:
            raise LearnMateError(f"Exercise {exercise_id} not found.")
        return exercise
