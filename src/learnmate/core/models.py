"""Core domain enumerations and data records for HK LearnMate."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class DifficultyLevel(str, Enum):
    """Course module difficulty level."""

    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class TopicStatus(str, Enum):
    """Study completion status for a topic."""

    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class ExerciseStatus(str, Enum):
    """Completion status for a practical exercise or assignment."""

    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class ExerciseType(str, Enum):
    """Category of syllabus exercise."""

    LIVE_PRACTICAL = "live_practical"
    ASSIGNMENT = "assignment"
    FINAL_CAPSTONE = "final_capstone"
    TOPIC_EXERCISE = "topic_exercise"


class TranscriptStatus(str, Enum):
    """Transcript retrieval status for a video resource."""

    PENDING = "pending"
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"
    ERROR = "error"


class NoteSourceType(str, Enum):
    """Origin of a learning note."""

    MANUAL = "manual"
    TUTOR = "tutor"
    VIDEO = "video"
    LESSON = "lesson"


class QuizDifficulty(str, Enum):
    """Difficulty tier for a topic quiz."""

    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class QuestionType(str, Enum):
    """Supported assessment question formats."""

    MCQ = "mcq"
    SHORT_ANSWER = "short_answer"


@dataclass(frozen=True, slots=True)
class ModuleRecord:
    """Persisted course module representation."""

    id: int
    order_index: int
    title: str
    description: str
    level: DifficultyLevel
    created_at: str
    practical_exercise: str = ""
    assignment_text: str = ""
    tools_required: str = ""
    syllabus_items: tuple[str, ...] = ()
    source_tag: str = "flm_syllabus"


@dataclass(frozen=True, slots=True)
class TopicRecord:
    """Persisted topic representation belonging to a module."""

    id: int
    module_id: int
    order_index: int
    title: str
    summary: str
    lesson_markdown: str
    exercise_prompt: str
    estimated_minutes: int
    learning_objectives: tuple[str, ...] = ()
    key_concepts: tuple[str, ...] = ()
    assignment_info: str = ""
    tools_required: str = ""
    content_source: str = "draft_learning_material"


@dataclass(frozen=True, slots=True)
class ModuleSummary:
    """Module overview enriched with topic counts and completion progress."""

    id: int
    order_index: int
    title: str
    description: str
    level: DifficultyLevel
    total_topics: int
    completed_topics: int
    in_progress_topics: int
    completion_percent: float
    status: TopicStatus
    practical_exercise: str
    assignment_text: str
    tools_required: str


@dataclass(frozen=True, slots=True)
class TopicOverview:
    """Topic listing entry within a module or progress screen."""

    id: int
    module_id: int
    module_order: int
    module_title: str
    order_index: int
    title: str
    summary: str
    estimated_minutes: int
    status: TopicStatus
    last_studied_at: str | None
    completed_at: str | None


@dataclass(frozen=True, slots=True)
class TopicDetail:
    """Full structured lesson payload for the Lesson View."""

    id: int
    module_id: int
    module_order: int
    module_title: str
    module_level: DifficultyLevel
    order_index: int
    title: str
    summary: str
    lesson_markdown: str
    learning_objectives: tuple[str, ...]
    key_concepts: tuple[str, ...]
    practical_exercise: str
    assignment_info: str
    tools_required: str
    estimated_minutes: int
    content_source: str
    status: TopicStatus
    last_studied_at: str | None
    completed_at: str | None
    previous_topic_id: int | None
    next_topic_id: int | None


@dataclass(frozen=True, slots=True)
class ExerciseDetail:
    """Independent practical exercise, assignment, or capstone with learner progress."""

    exercise_id: int
    exercise_key: str
    module_id: int
    module_order: int
    module_title: str
    topic_id: int | None
    order_index: int
    exercise_type: ExerciseType
    title: str
    instructions: str
    tools_required: str
    status: ExerciseStatus
    personal_notes: str
    started_at: str | None
    completed_at: str | None
    updated_at: str | None


@dataclass(frozen=True, slots=True)
class DashboardSummary:
    """Aggregated SQLite metrics rendered on the Dashboard."""

    course_name: str
    total_modules: int
    completed_modules: int
    total_topics: int
    completed_topics: int
    in_progress_topics: int
    not_started_topics: int
    overall_completion_percent: float
    total_exercises: int
    completed_exercises: int
    continue_learning: tuple[TopicOverview, ...]
    next_recommended_topic: TopicOverview | None
    recently_studied: tuple[TopicOverview, ...]


@dataclass(frozen=True, slots=True)
class AppSettingRecord:
    """Key-value application setting stored in SQLite."""

    key: str
    value: str
    updated_at: str


@dataclass(frozen=True, slots=True)
class MigrationRecord:
    """Applied database schema migration record."""

    version: str
    applied_at: str
