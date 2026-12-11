"""Application entry point for HK LearnMate."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from learnmate.config import AppConfig, load_config  # noqa: E402
from learnmate.core.exceptions import LearnMateError  # noqa: E402
from learnmate.db.connection import DatabaseManager  # noqa: E402
from learnmate.db.migrator import initialize_database  # noqa: E402
from learnmate.db.seed import seed_curriculum  # noqa: E402
from learnmate.logging_setup import configure_logging, shutdown_logging  # noqa: E402
from learnmate.services.curriculum_service import CurriculumService  # noqa: E402
from learnmate.services.progress_service import ProgressService  # noqa: E402


def bootstrap(
    base_dir: Path | None = None,
    *,
    verify_pdf: bool = True,
) -> tuple[AppConfig, DatabaseManager, list[str]]:
    """Load configuration, configure logging, run migrations, and seed FLM curriculum."""
    resolved_base = (base_dir or PROJECT_ROOT).resolve()
    config = load_config(base_dir=resolved_base)
    logger = configure_logging(config)
    logger.info(
        "Starting %s v%s (%s)",
        config.app_name,
        config.app_version,
        config.environment,
    )
    logger.debug("Resolved configuration: %s", config.to_safe_dict())

    db_manager = DatabaseManager(config.db_path)
    applied = initialize_database(db_manager)
    modules_count, topics_count = seed_curriculum(
        db_manager,
        base_dir=resolved_base,
        verify_pdf=verify_pdf,
    )
    tables = db_manager.list_tables()
    logger.info(
        "Database ready at %s (applied migrations: %s, tables: %d, modules: %d, topics: %d)",
        config.db_path,
        applied or "none pending",
        len(tables),
        modules_count,
        topics_count,
    )
    return config, db_manager, applied


def main(argv: list[str] | None = None) -> int:
    """Bootstrap HK LearnMate and launch the CustomTkinter desktop UI."""
    parser = argparse.ArgumentParser(description="HK LearnMate desktop application.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Initialize database and verify curriculum without opening the GUI window.",
    )
    args = parser.parse_args(argv)

    try:
        config, db_manager, applied = bootstrap()
        if args.check:
            tables = db_manager.list_tables()
            print(
                f"{config.app_name} v{config.app_version} — Ready.\n"
                f"Database: {config.db_path} ({len(tables)} tables, "
                f"journal_mode={db_manager.get_journal_mode()}, "
                f"foreign_keys={db_manager.get_foreign_keys_enabled()})\n"
                f"Newly applied migrations: {applied or 'none'}"
            )
            return 0

        from learnmate.services.notes_service import NotesService
        from learnmate.services.quiz_service import QuizService
        from learnmate.services.tutor_service import TutorService
        from learnmate.services.video_service import VideoService
        from learnmate.ui.app import LearnMateApp

        curriculum_service = CurriculumService(db_manager, config.base_dir)
        progress_service = ProgressService(db_manager)
        tutor_service = TutorService(db_manager, config)
        notes_service = NotesService(db_manager, config)
        video_service = VideoService(db_manager, config)
        quiz_service = QuizService(db_manager, config)
        app = LearnMateApp(
            config=config,
            db_manager=db_manager,
            curriculum_service=curriculum_service,
            progress_service=progress_service,
            tutor_service=tutor_service,
            notes_service=notes_service,
            video_service=video_service,
            quiz_service=quiz_service,
        )
        app.mainloop()
        return 0
    except LearnMateError as exc:
        print(f"Startup failed: {exc}", file=sys.stderr)
        return 1
    finally:
        shutdown_logging()


if __name__ == "__main__":
    raise SystemExit(main())
