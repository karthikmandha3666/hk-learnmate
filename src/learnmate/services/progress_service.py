"""Business logic service for learner progress and practical exercises."""

from __future__ import annotations

from learnmate.core.models import DashboardSummary, ExerciseStatus, TopicStatus
from learnmate.db.connection import DatabaseManager
from learnmate.db.repositories.progress_repo import ProgressRepository
from learnmate.db.repositories.settings_repo import SettingsRepository


class ProgressService:
    """Orchestrates topic study state, exercise state, and theme preferences."""

    THEME_SETTING_KEY = "ui_theme"

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._progress_repo = ProgressRepository(db_manager)
        self._settings_repo = SettingsRepository(db_manager)

    def get_dashboard_summary(self) -> DashboardSummary:
        """Return live course progress and study recommendations."""
        return self._progress_repo.get_dashboard_summary()

    def start_topic(self, topic_id: int) -> None:
        """Mark a topic as in progress and record its study timestamp."""
        self._progress_repo.set_topic_status(topic_id, TopicStatus.IN_PROGRESS)

    def complete_topic(self, topic_id: int) -> None:
        """Mark a topic as completed."""
        self._progress_repo.set_topic_status(topic_id, TopicStatus.COMPLETED)

    def reopen_topic(self, topic_id: int) -> None:
        """Reopen a completed topic back to in-progress status."""
        self._progress_repo.set_topic_status(topic_id, TopicStatus.IN_PROGRESS)

    def start_exercise(self, exercise_id: int) -> None:
        """Mark an individual practical exercise or assignment as in progress."""
        self._progress_repo.set_exercise_status(exercise_id, ExerciseStatus.IN_PROGRESS)

    def complete_exercise(self, exercise_id: int) -> None:
        """Mark an individual practical exercise or assignment as completed."""
        self._progress_repo.set_exercise_status(exercise_id, ExerciseStatus.COMPLETED)

    def reopen_exercise(self, exercise_id: int) -> None:
        """Reopen a completed exercise back to in-progress status."""
        self._progress_repo.set_exercise_status(exercise_id, ExerciseStatus.IN_PROGRESS)

    def save_exercise_notes(self, exercise_id: int, notes: str) -> None:
        """Persist personal learner notes independently for an exercise."""
        self._progress_repo.save_exercise_notes(exercise_id, notes)

    def get_theme_preference(self) -> str:
        """Return persisted UI theme ('light' or 'dark'), defaulting to 'light'."""
        record = self._settings_repo.get_value(self.THEME_SETTING_KEY)
        if record is not None and record.value in {"dark", "light"}:
            return record.value
        return "light"

    def set_theme_preference(self, theme: str) -> str:
        """Persist UI theme ('dark' or 'light') and return the normalized value."""
        normalized = "light" if theme.strip().lower() == "light" else "dark"
        self._settings_repo.set_value(self.THEME_SETTING_KEY, normalized)
        return normalized
