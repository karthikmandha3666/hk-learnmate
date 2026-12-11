"""Integration tests for Video Learning, AI Quizzes, and Learning Analytics."""

from __future__ import annotations

import json
from pathlib import Path

from learnmate.config import load_config
from learnmate.core.models import (
    NoteSourceType,
    QuizDifficulty,
    TranscriptStatus,
    TutorMetrics,
    TutorStreamChunk,
)
from learnmate.db.connection import DatabaseManager
from learnmate.db.migrator import initialize_database
from learnmate.db.seed import seed_curriculum
from learnmate.integrations.ollama_client import OllamaClient
from learnmate.integrations.youtube_client import YouTubeClient
from learnmate.services.curriculum_service import CurriculumService
from learnmate.services.notes_service import NotesService
from learnmate.services.quiz_service import QuizService
from learnmate.services.video_service import VideoService

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class _FakeYouTube(YouTubeClient):
    def fetch_metadata(self, youtube_id: str) -> tuple[str, str]:
        return ("Python Functions Deep Dive", "FLM Channel")

    def fetch_transcript(self, youtube_id: str) -> tuple[TranscriptStatus, str]:
        return (
            TranscriptStatus.AVAILABLE,
            "Functions accept parameters, use type hints, and return typed values.",
        )


class _FakeQuizAndVideoOllama(OllamaClient):
    def stream_chat(self, model, messages, **kwargs):
        user_msg = messages[-1]["content"]
        if "multiple-choice questions" in user_msg:
            payload = [
                {
                    "prompt": "Why use type hints in Python?",
                    "options": ["Clarity and static checks", "Faster clock speed", "Disable syntax", "Delete RAM"],
                    "correct_answer": "Clarity and static checks",
                    "explanation": "Type hints improve readability and catch bugs early.",
                },
                {
                    "prompt": "Which keyword defines a function?",
                    "options": ["def", "func", "fn", "proc"],
                    "correct_answer": "def",
                    "explanation": "Python functions start with def.",
                },
            ]
            text = f"```json\n{json.dumps(payload)}\n```"
        else:
            text = "## Video Takeaways\n- Use type hints on parameters."
        yield TutorStreamChunk(text=text, done=False)
        yield TutorStreamChunk(
            text="",
            done=True,
            metrics=TutorMetrics(model, 20, 0.1, 1.0, 20.0),
        )


def test_video_transcript_summary_and_note_export(tmp_path: Path) -> None:
    db_file = tmp_path / "video.db"
    cfg = load_config(base_dir=PROJECT_ROOT, environ={"LEARNMATE_DB_PATH": str(db_file)})
    db = DatabaseManager(db_file)
    initialize_database(db)
    seed_curriculum(db, base_dir=PROJECT_ROOT, verify_pdf=False)

    curriculum = CurriculumService(db, PROJECT_ROOT)
    topic = curriculum.list_topics(curriculum.list_modules()[0].id)[2]

    vid_svc = VideoService(
        db, cfg, youtube_client=_FakeYouTube(), ollama_client=_FakeQuizAndVideoOllama()
    )
    saved = vid_svc.save_video(
        "https://www.youtube.com/watch?v=abc12345678",
        topic_id=topic.id,
        folder_tag="python",
    )
    assert saved.title == "Python Functions Deep Dive"

    with_tx = vid_svc.fetch_transcript(saved.id)
    assert with_tx.transcript_status == TranscriptStatus.AVAILABLE
    assert "type hints" in with_tx.transcript_text

    summarized = vid_svc.summarize_video(saved.id, use_ai=True)
    assert "## Video Takeaways" in summarized.ai_summary_markdown

    vid_svc.set_watched(saved.id, True)
    assert vid_svc.get_video(saved.id).is_watched is True

    note = vid_svc.save_summary_to_notes(saved.id)
    assert note.source_type == NoteSourceType.VIDEO
    assert note.topic_id == topic.id


def test_quiz_generation_grading_and_learning_analytics(tmp_path: Path) -> None:
    db_file = tmp_path / "quiz.db"
    cfg = load_config(base_dir=PROJECT_ROOT, environ={"LEARNMATE_DB_PATH": str(db_file)})
    db = DatabaseManager(db_file)
    initialize_database(db)
    seed_curriculum(db, base_dir=PROJECT_ROOT, verify_pdf=False)

    curriculum = CurriculumService(db, PROJECT_ROOT)
    topic = curriculum.list_topics(curriculum.list_modules()[0].id)[0]

    # AI-generated quiz
    quiz_svc = QuizService(db, cfg, ollama_client=_FakeQuizAndVideoOllama())
    quiz, questions = quiz_svc.generate_quiz(
        topic.id, difficulty=QuizDifficulty.INTERMEDIATE, num_questions=2, use_ai=True
    )
    assert len(questions) == 2

    attempt = quiz_svc.submit_attempt(
        quiz.id,
        {
            questions[0].id: questions[0].correct_answer,
            questions[1].id: "wrong",
        },
    )
    assert attempt.score_percent == 50.0
    assert attempt.feedback[str(questions[0].id)]["is_correct"] is True
    assert attempt.feedback[str(questions[1].id)]["is_correct"] is False

    # Offline syllabus fallback quiz
    fallback_quiz, fallback_qs = quiz_svc.generate_quiz(
        topic.id, difficulty=QuizDifficulty.BEGINNER, num_questions=3, use_ai=False
    )
    assert len(fallback_qs) == 3
    full_attempt = quiz_svc.submit_attempt(
        fallback_quiz.id,
        {q.id: q.correct_answer for q in fallback_qs},
    )
    assert full_attempt.score_percent == 100.0

    # Add a note and check cross-feature analytics
    NotesService(db, cfg).create_note(
        title="Study Note", content_markdown="Notes", topic_id=topic.id
    )
    analytics = quiz_svc.get_learning_analytics()
    assert analytics.total_quizzes_taken == 2
    assert analytics.average_quiz_score == 75.0
    assert analytics.total_notes == 1
    assert analytics.recommended_topic is not None
