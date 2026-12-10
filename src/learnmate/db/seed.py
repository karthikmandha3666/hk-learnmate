"""Idempotent curriculum seeding for HK LearnMate."""

from __future__ import annotations

import logging
from pathlib import Path

from learnmate.db.connection import DatabaseManager
from learnmate.db.curriculum_extractor import (
    find_syllabus_pdf,
    load_curriculum_json,
    validate_curriculum_against_pdf,
)
from learnmate.db.repositories.curriculum_repo import CurriculumRepository

logger = logging.getLogger("learnmate.db.seed")

DEFAULT_CURRICULUM_PATH = Path("data/curriculum/flm_syllabus.json")


def seed_curriculum(
    db_manager: DatabaseManager,
    *,
    base_dir: Path | None = None,
    curriculum_path: Path | None = None,
    verify_pdf: bool = True,
) -> tuple[int, int]:
    """Load, verify against the FLM PDF when present, and seed curriculum idempotently."""
    resolved_base = (base_dir or Path.cwd()).resolve()
    json_path = curriculum_path or (resolved_base / DEFAULT_CURRICULUM_PATH)
    data = load_curriculum_json(json_path)

    if verify_pdf:
        pdf_path = find_syllabus_pdf(resolved_base)
        if pdf_path is not None:
            validate_curriculum_against_pdf(data, pdf_path)
            logger.info("Verified curriculum JSON against PDF: %s", pdf_path.name)
        else:
            logger.warning(
                "FLM syllabus PDF not found under %s; seeded from validated JSON only.",
                resolved_base / "docs" / "reference",
            )

    repo = CurriculumRepository(db_manager)
    modules_count, topics_count = repo.seed_curriculum(data)
    logger.info(
        "Curriculum seed complete: %d modules, %d topics upserted.",
        modules_count,
        topics_count,
    )
    return modules_count, topics_count
