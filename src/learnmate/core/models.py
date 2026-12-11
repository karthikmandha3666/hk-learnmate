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


class TutorMode(str, Enum):
    """Supported AI Tutor explanation modes."""

    BEGINNER = "beginner"
    TECHNICAL = "technical"
    ANALOGY = "analogy"
    PYTHON_EXAMPLE = "python_example"
    STANDARD = "standard"


class ChatRole(str, Enum):
    """Message author roles in a tutor chat session."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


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


@dataclass(frozen=True, slots=True)
class ChatSessionRecord:
    """Persisted AI Tutor conversation session."""

    id: int
    topic_id: int | None
    title: str
    mode: TutorMode
    created_at: str
    topic_title: str = ""
    module_order: int | None = None
    module_title: str = ""
    message_count: int = 0


@dataclass(frozen=True, slots=True)
class ChatMessageRecord:
    """Single message within a persisted AI Tutor session."""

    id: int
    session_id: int
    role: ChatRole
    content: str
    model_name: str
    created_at: str


@dataclass(frozen=True, slots=True)
class OllamaModelInfo:
    """Metadata for an installed local Ollama model."""

    name: str
    size_bytes: int = 0
    modified_at: str = ""


@dataclass(frozen=True, slots=True)
class OllamaStatus:
    """Live health and model availability snapshot for Ollama."""

    available: bool
    base_url: str
    version: str = ""
    models: tuple[OllamaModelInfo, ...] = ()
    selected_model: str = ""
    selected_model_installed: bool = False
    error: str = ""


@dataclass(frozen=True, slots=True)
class TutorMetrics:
    """Generation telemetry returned when an AI Tutor reply finishes."""

    model_name: str
    output_tokens: int
    load_seconds: float
    eval_seconds: float
    tokens_per_second: float


@dataclass(frozen=True, slots=True)
class TutorStreamChunk:
    """Incremental or final chunk emitted during streamed AI Tutor generation."""

    text: str
    done: bool = False
    cancelled: bool = False
    metrics: TutorMetrics | None = None


@dataclass(frozen=True, slots=True)
class NoteRecord:
    """Persisted Smart Note linked optionally to an FLM module and topic."""

    id: int
    module_id: int | None
    topic_id: int | None
    source_type: NoteSourceType
    source_id: int | None
    title: str
    content_markdown: str
    tags: str
    created_at: str
    updated_at: str
    module_order: int | None = None
    module_title: str = ""
    topic_title: str = ""


@dataclass(frozen=True, slots=True)
class YouTubeSearchResult:
    """Discovered YouTube tutorial candidate."""

    youtube_id: str
    url: str
    title: str
    channel: str = ""
    duration_text: str = ""


@dataclass(frozen=True, slots=True)
class VideoResourceRecord:
    """Persisted YouTube video resource with transcript and AI summary."""

    id: int
    topic_id: int | None
    youtube_id: str
    url: str
    title: str
    channel: str
    duration_seconds: int | None
    folder_tag: str
    is_watched: bool
    transcript_status: TranscriptStatus
    transcript_text: str
    ai_summary_markdown: str
    created_at: str
    topic_title: str = ""
    module_order: int | None = None


@dataclass(frozen=True, slots=True)
class QuizRecord:
    """Persisted assessment quiz linked to an FLM topic."""

    id: int
    topic_id: int
    title: str
    difficulty: QuizDifficulty
    created_at: str
    topic_title: str = ""
    module_order: int | None = None
    question_count: int = 0
    attempt_count: int = 0
    best_score: float | None = None


@dataclass(frozen=True, slots=True)
class QuizQuestionRecord:
    """Single assessment question belonging to a quiz."""

    id: int
    quiz_id: int
    question_type: QuestionType
    prompt: str
    options: tuple[str, ...]
    correct_answer: str
    explanation: str


@dataclass(frozen=True, slots=True)
class QuizAttemptRecord:
    """Recorded learner quiz submission and graded feedback."""

    id: int
    quiz_id: int
    score_percent: float
    answers: dict[str, str]
    feedback: dict[str, dict[str, str | bool]]
    completed_at: str


@dataclass(frozen=True, slots=True)
class LearningAnalyticsSummary:
    """Aggregated analytics across quizzes, notes, videos, and recommendations."""

    total_quizzes_taken: int
    average_quiz_score: float
    total_notes: int
    total_videos: int
    watched_videos: int
    recommended_topic: TopicOverview | None
