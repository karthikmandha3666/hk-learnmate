"""Integration tests for Video Learning, AI/Fallback Quizzes, and Learning Analytics."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from learnmate.config import load_config
from learnmate.core.exceptions import LearnMateError, OllamaError
from learnmate.core.models import (
    NoteSourceType,
    QuizDifficulty,
    TopicStatus,
    TranscriptStatus,
    TutorMetrics,
    TutorStreamChunk,
    YouTubeSearchResult,
)
from learnmate.db.connection import DatabaseManager
from learnmate.db.migrator import initialize_database
from learnmate.db.seed import seed_curriculum
from learnmate.integrations.ollama_client import OllamaClient
from learnmate.integrations.youtube_client import YouTubeClient
from learnmate.services.curriculum_service import CurriculumService
from learnmate.services.notes_service import NotesService
from learnmate.services.progress_service import ProgressService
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

    def search_tutorials(self, query: str, *, max_results: int = 8):
        return [
            YouTubeSearchResult(
                youtube_id="abc12345678",
                url="https://www.youtube.com/watch?v=abc12345678",
                title=f"Result for {query}",
                channel="FLM",
                duration_text="10:00",
            )
        ]


class _FakeQuizAndVideoOllama(OllamaClient):
    def __init__(self) -> None:
        super().__init__("http://localhost:11434")
        self.last_messages: list[dict[str, str]] = []

    def stream_chat(self, model, messages, **kwargs):
        self.last_messages = list(messages)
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
                    "correct_answer": "A",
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


class _OfflineOllama(OllamaClient):
    def stream_chat(self, model, messages, **kwargs):
        raise OllamaError("offline")


def test_video_discovery_transcript_summary_prompt_safety_and_crud(
    tmp_path: Path,
) -> None:
    db_file = tmp_path / "video.db"
    cfg = load_config(base_dir=PROJECT_ROOT, environ={"LEARNMATE_DB_PATH": str(db_file)})
    db = DatabaseManager(db_file)
    initialize_database(db)
    seed_curriculum(db, base_dir=PROJECT_ROOT, verify_pdf=False)

    curriculum = CurriculumService(db, PROJECT_ROOT)
    topic = curriculum.list_topics(curriculum.list_modules()[0].id)[2]

    fake_ollama = _FakeQuizAndVideoOllama()
    vid_svc = VideoService(
        db, cfg, youtube_client=_FakeYouTube(), ollama_client=fake_ollama
    )

    assert len(vid_svc.list_all_topics()) == 39
    found = vid_svc.discover_for_topic(topic.id)
    assert len(found) == 1
    assert len(vid_svc.search("python functions")) == 1

    saved = vid_svc.save_video(
        "https://www.youtube.com/watch?v=abc12345678",
        topic_id=topic.id,
        folder_tag="python",
    )
    assert saved.title == "Python Functions Deep Dive"

    # Summarize before transcript raises
    with pytest.raises(LearnMateError, match="No transcript available"):
        vid_svc.summarize_video(saved.id)

    with_tx = vid_svc.fetch_transcript(saved.id)
    assert with_tx.transcript_status == TranscriptStatus.AVAILABLE
    assert "type hints" in with_tx.transcript_text

    # AI summary wraps untrusted transcript in delimiters
    summarized = vid_svc.summarize_video(saved.id, use_ai=True)
    assert "## Video Takeaways" in summarized.ai_summary_markdown
    assert "<untrusted_transcript>" in fake_ollama.last_messages[-1]["content"]

    # Offline summary fallback
    offline_vid = VideoService(
        db, cfg, youtube_client=_FakeYouTube(), ollama_client=_OfflineOllama()
    )
    manual_tx = offline_vid.save_manual_transcript(
        saved.id, "Manual transcript explaining functions."
    )
    assert manual_tx.transcript_status == TranscriptStatus.AVAILABLE
    fallback_sum = offline_vid.summarize_video(saved.id, use_ai=True)
    assert "Transcript Excerpt" in fallback_sum.ai_summary_markdown

    vid_svc.set_watched(saved.id, True)
    assert vid_svc.get_video(saved.id).is_watched is True
    assert len(vid_svc.list_videos(folder_tag="PYTHON")) == 1

    note = vid_svc.save_summary_to_notes(saved.id)
    assert note.source_type == NoteSourceType.VIDEO
    assert note.topic_id == topic.id

    assert vid_svc.delete_video(saved.id) is True
    with pytest.raises(LearnMateError, match="not found"):
        vid_svc.get_video(saved.id)


def test_quiz_generation_parsing_shuffling_and_analytics(tmp_path: Path) -> None:
    db_file = tmp_path / "quiz.db"
    cfg = load_config(base_dir=PROJECT_ROOT, environ={"LEARNMATE_DB_PATH": str(db_file)})
    db = DatabaseManager(db_file)
    initialize_database(db)
    seed_curriculum(db, base_dir=PROJECT_ROOT, verify_pdf=False)

    curriculum = CurriculumService(db, PROJECT_ROOT)
    progress = ProgressService(db)
    topic = curriculum.list_topics(curriculum.list_modules()[0].id)[0]
    progress.complete_topic(topic.id)

    # AI-generated quiz (also tests letter "A" answer resolution)
    quiz_svc = QuizService(db, cfg, ollama_client=_FakeQuizAndVideoOllama())
    quiz, questions = quiz_svc.generate_quiz(
        topic.id, difficulty=QuizDifficulty.INTERMEDIATE, num_questions=2, use_ai=True
    )
    assert len(questions) == 2
    assert questions[1].correct_answer == "def"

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
    # Submitting quiz must NOT reset an already-completed topic back to in_progress
    assert curriculum.get_lesson(topic.id).status == TopicStatus.COMPLETED

    # Malformed AI JSON returns empty list cleanly
    assert quiz_svc._parse_ai_questions("not json") == []
    assert (
        quiz_svc._parse_ai_questions(
            json.dumps(
                [
                    {
                        "prompt": "Q?",
                        "options": ["one", "two"],
                        "correct_answer": "nonexistent",
                    }
                ]
            )
        )
        == []
    )

    # Offline syllabus fallback quiz (4 questions, shuffled options)
    offline_quiz_svc = QuizService(db, cfg, ollama_client=_OfflineOllama())
    fallback_quiz, fallback_qs = offline_quiz_svc.generate_quiz(
        topic.id, difficulty=QuizDifficulty.BEGINNER, num_questions=4, use_ai=True
    )
    assert len(fallback_qs) == 4
    full_attempt = offline_quiz_svc.submit_attempt(
        fallback_quiz.id,
        {q.id: q.correct_answer for q in fallback_qs},
    )
    assert full_attempt.score_percent == 100.0
    assert len(offline_quiz_svc.list_attempts(fallback_quiz.id)) == 1
    assert len(offline_quiz_svc.list_quizzes(topic_id=topic.id)) == 2

    # Add a note and check cross-feature analytics
    NotesService(db, cfg).create_note(
        title="Study Note", content_markdown="Notes", topic_id=topic.id
    )
    analytics = offline_quiz_svc.get_learning_analytics()
    assert analytics.total_quizzes_taken == 2
    assert analytics.average_quiz_score == 75.0
    assert analytics.total_notes == 1
    assert analytics.recommended_topic is not None

    assert offline_quiz_svc.delete_quiz(fallback_quiz.id) is True
    with pytest.raises(LearnMateError, match="not found"):
        offline_quiz_svc.get_quiz(fallback_quiz.id)
