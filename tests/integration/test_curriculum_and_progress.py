"""Integration tests for curriculum seeding, independent exercises, and persistence."""

from __future__ import annotations

from pathlib import Path

import pytest

from learnmate.core.exceptions import LearnMateError
from learnmate.core.models import ExerciseStatus, ExerciseType, TopicStatus
from learnmate.db.connection import DatabaseManager
from learnmate.db.migrator import initialize_database
from learnmate.db.seed import seed_curriculum
from learnmate.services.curriculum_service import CurriculumService
from learnmate.services.progress_service import ProgressService

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def seeded_db(tmp_path: Path) -> DatabaseManager:
    """Create a fresh SQLite DB, apply all migrations, and seed FLM curriculum."""
    db_path = tmp_path / "learnmate_phase2.db"
    manager = DatabaseManager(db_path)
    initialize_database(manager)
    seed_curriculum(
        manager,
        base_dir=PROJECT_ROOT,
        verify_pdf=True,
    )
    return manager


def test_all_16_modules_topics_and_29_exercises_seeded(
    seeded_db: DatabaseManager,
) -> None:
    """All 16 modules, sequential topics, and 29 independent exercises are persisted."""
    curriculum = CurriculumService(seeded_db, PROJECT_ROOT)
    modules = curriculum.list_modules()

    assert len(modules) == 16
    assert [m.order_index for m in modules] == list(range(1, 17))
    assert modules[14].title == "Deployment(GCP), LLMOps & Observability"

    for mod in modules:
        topics = curriculum.list_topics(mod.id)
        assert len(topics) == mod.total_topics
        assert [t.order_index for t in topics] == list(range(1, len(topics) + 1))

    exercises = curriculum.list_exercises()
    assert len(exercises) == 29
    m1_ex = [e for e in exercises if e.module_order == 1]
    assert [e.exercise_type for e in m1_ex] == [
        ExerciseType.LIVE_PRACTICAL,
        ExerciseType.ASSIGNMENT,
    ]
    m16_ex = [e for e in exercises if e.module_order == 16]
    assert [e.exercise_type for e in m16_ex] == [
        ExerciseType.LIVE_PRACTICAL,
        ExerciseType.FINAL_CAPSTONE,
    ]


def test_curriculum_seeding_idempotency_preserves_progress(
    seeded_db: DatabaseManager,
) -> None:
    """Re-seeding curriculum does not duplicate records or erase topic/exercise progress."""
    curriculum = CurriculumService(seeded_db, PROJECT_ROOT)
    progress = ProgressService(seeded_db)

    modules = curriculum.list_modules()
    first_topic = curriculum.list_topics(modules[0].id)[0]
    m1_exercises = [e for e in curriculum.list_exercises() if e.module_order == 1]

    progress.complete_topic(first_topic.id)
    progress.complete_exercise(m1_exercises[0].exercise_id)
    progress.save_exercise_notes(m1_exercises[0].exercise_id, "Built CSV processor.")
    progress.start_exercise(m1_exercises[1].exercise_id)
    progress.save_exercise_notes(m1_exercises[1].exercise_id, "Drafting report app.")

    # Seed a second time
    seed_curriculum(seeded_db, base_dir=PROJECT_ROOT, verify_pdf=True)

    modules_after = curriculum.list_modules()
    assert len(modules_after) == 16
    assert modules_after[0].completed_topics == 1

    exercises_after = [e for e in curriculum.list_exercises() if e.module_order == 1]
    assert len(exercises_after) == 2
    assert exercises_after[0].status == ExerciseStatus.COMPLETED
    assert exercises_after[0].personal_notes == "Built CSV processor."
    assert exercises_after[1].status == ExerciseStatus.IN_PROGRESS
    assert exercises_after[1].personal_notes == "Drafting report app."

    with seeded_db.connection() as conn:
        tp_count = conn.execute(
            "SELECT COUNT(*) FROM topic_progress WHERE topic_id = ?;",
            (first_topic.id,),
        ).fetchone()[0]
        assert tp_count == 1
        ex_count = conn.execute("SELECT COUNT(*) FROM exercises;").fetchone()[0]
        assert ex_count == 29


def test_independent_exercises_and_topic_persistence(tmp_path: Path) -> None:
    """Multiple exercises per module track status and notes independently across restarts."""
    db_file = tmp_path / "persist.db"
    m1 = DatabaseManager(db_file)
    initialize_database(m1)
    seed_curriculum(m1, base_dir=PROJECT_ROOT, verify_pdf=False)

    curriculum1 = CurriculumService(m1, PROJECT_ROOT)
    progress1 = ProgressService(m1)
    assert progress1.get_theme_preference() == "light"

    mod1 = curriculum1.list_modules()[0]
    mod1_topics = curriculum1.list_topics(mod1.id)
    m1_ex = [e for e in curriculum1.list_exercises() if e.module_id == mod1.id]
    assert len(m1_ex) == 2

    # Topic progress
    progress1.start_topic(mod1_topics[0].id)
    progress1.complete_topic(mod1_topics[1].id)

    # Independent exercise progress within Module 1
    progress1.complete_exercise(m1_ex[0].exercise_id)
    progress1.save_exercise_notes(m1_ex[0].exercise_id, "Live practical passed.")
    progress1.start_exercise(m1_ex[1].exercise_id)
    progress1.save_exercise_notes(m1_ex[1].exercise_id, "Assignment in progress.")
    progress1.set_theme_preference("dark")

    # Fresh connection / service instances simulating app restart
    m2 = DatabaseManager(db_file)
    curriculum2 = CurriculumService(m2, PROJECT_ROOT)
    progress2 = ProgressService(m2)

    mod1_after = curriculum2.get_module(mod1.id)
    assert mod1_after.completed_topics == 1
    assert mod1_after.in_progress_topics == 1
    assert mod1_after.completion_percent == 20.0
    assert mod1_after.status == TopicStatus.IN_PROGRESS

    dash = progress2.get_dashboard_summary()
    assert dash.total_modules == 16
    assert dash.completed_topics == 1
    assert dash.in_progress_topics == 1
    assert dash.total_exercises == 29
    assert dash.completed_exercises == 1
    assert dash.continue_learning[0].id == mod1_topics[0].id
    assert dash.next_recommended_topic is not None
    assert dash.next_recommended_topic.id == mod1_topics[2].id
    assert len(dash.recently_studied) == 2

    # Reopen completed exercise 1 without affecting exercise 2
    progress2.reopen_exercise(m1_ex[0].exercise_id)
    ex0 = curriculum2.get_exercise(m1_ex[0].exercise_id)
    ex1 = curriculum2.get_exercise(m1_ex[1].exercise_id)
    assert ex0.status == ExerciseStatus.IN_PROGRESS
    assert ex0.personal_notes == "Live practical passed."
    assert ex1.status == ExerciseStatus.IN_PROGRESS
    assert ex1.personal_notes == "Assignment in progress."

    # Reopen completed topic -> completion drops back to 0%
    progress2.reopen_topic(mod1_topics[1].id)
    mod1_reopened = curriculum2.get_module(mod1.id)
    assert mod1_reopened.completed_topics == 0
    assert mod1_reopened.in_progress_topics == 2
    assert mod1_reopened.completion_percent == 0.0

    # Complete all topics in Module 1 -> module status becomes COMPLETED
    for t in mod1_topics:
        progress2.complete_topic(t.id)
    mod1_done = curriculum2.get_module(mod1.id)
    assert mod1_done.completion_percent == 100.0
    assert mod1_done.status == TopicStatus.COMPLETED
    assert progress2.get_theme_preference() == "dark"


def test_lesson_prev_next_and_missing_ids_raise(seeded_db: DatabaseManager) -> None:
    """Prev/next navigation spans modules in syllabus order and missing IDs raise LearnMateError."""
    curriculum = CurriculumService(seeded_db, PROJECT_ROOT)
    modules = curriculum.list_modules()
    mod1_topics = curriculum.list_topics(modules[0].id)
    mod2_topics = curriculum.list_topics(modules[1].id)

    first_lesson = curriculum.get_lesson(mod1_topics[0].id)
    assert first_lesson.previous_topic_id is None
    assert first_lesson.next_topic_id == mod1_topics[1].id
    assert first_lesson.content_source == "draft_learning_material"

    last_mod1 = curriculum.get_lesson(mod1_topics[-1].id)
    assert last_mod1.next_topic_id == mod2_topics[0].id

    with pytest.raises(LearnMateError, match="Topic 999999 not found"):
        curriculum.get_lesson(999999)
    with pytest.raises(LearnMateError, match="Exercise 999999 not found"):
        curriculum.get_exercise(999999)
