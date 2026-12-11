"""Main CustomTkinter desktop application shell for HK LearnMate."""

from __future__ import annotations

import logging
from typing import Literal

import customtkinter as ctk

from learnmate.config import AppConfig
from learnmate.core.exceptions import LearnMateError
from learnmate.db.connection import DatabaseManager
from learnmate.db.curriculum_extractor import find_syllabus_pdf
from learnmate.db.migrator import MigrationRunner
from learnmate.services.curriculum_service import CurriculumService
from learnmate.services.notes_service import NotesService
from learnmate.services.progress_service import ProgressService
from learnmate.services.quiz_service import QuizService
from learnmate.services.tutor_service import TutorService
from learnmate.services.video_service import VideoService
from learnmate.ui import theme
from learnmate.ui.components.widgets import StateBanner
from learnmate.ui.windowing import compute_window_geometry, get_logical_work_area
from learnmate.ui.views.course_view import CourseExplorerView
from learnmate.ui.views.dashboard_view import DashboardView
from learnmate.ui.views.exercises_view import PracticalExercisesView
from learnmate.ui.views.lesson_view import LessonView
from learnmate.ui.views.my_learning_view import MyLearningView
from learnmate.ui.views.notes_view import SmartNotesView
from learnmate.ui.views.progress_view import MyProgressView
from learnmate.ui.views.quizzes_view import QuizzesView
from learnmate.ui.views.settings_view import SettingsView
from learnmate.ui.views.tutor_view import AITutorView
from learnmate.ui.views.video_view import VideoLearningView

logger = logging.getLogger("learnmate.ui")

RouteName = Literal[
    "dashboard",
    "my_learning",
    "course_explorer",
    "ai_tutor",
    "notes",
    "videos",
    "quizzes",
    "exercises",
    "progress",
    "settings",
    "lesson",
]

NAV_ITEMS: tuple[tuple[RouteName, str], ...] = (
    ("dashboard", "Dashboard"),
    ("my_learning", "My Learning"),
    ("course_explorer", "Course Explorer"),
    ("ai_tutor", "AI Tutor"),
    ("notes", "Smart Notes"),
    ("videos", "Video Learning"),
    ("quizzes", "Quizzes"),
    ("exercises", "Practical Exercises"),
    ("progress", "My Progress"),
    ("settings", "Settings"),
)


class LearnMateApp(ctk.CTk):
    """Primary desktop window coordinating navigation, services, and state."""

    def __init__(
        self,
        *,
        config: AppConfig,
        db_manager: DatabaseManager,
        curriculum_service: CurriculumService,
        progress_service: ProgressService,
        tutor_service: TutorService | None = None,
        notes_service: NotesService | None = None,
        video_service: VideoService | None = None,
        quiz_service: QuizService | None = None,
    ) -> None:
        super().__init__()
        self._config = config
        self._db_manager = db_manager
        self._curriculum_service = curriculum_service
        self._progress_service = progress_service
        self._tutor_service = tutor_service or TutorService(db_manager, config)
        self._notes_service = notes_service or NotesService(db_manager, config)
        self._video_service = video_service or VideoService(db_manager, config)
        self._quiz_service = quiz_service or QuizService(db_manager, config)

        self._current_route: RouteName = "dashboard"
        self._selected_module_id: int | None = None
        self._selected_topic_id: int | None = None
        self._selected_exercise_id: int | None = None
        self._nav_buttons: dict[RouteName, ctk.CTkButton] = {}
        self._banner: StateBanner | None = None

        ctk.set_default_color_theme("blue")
        initial_theme = self._progress_service.get_theme_preference()
        ctk.set_appearance_mode(initial_theme)

        self.title(f"{config.app_name} — Your AI-powered learning companion.")
        work_x, work_y, work_w, work_h = get_logical_work_area(self)
        geom = compute_window_geometry(work_x, work_y, work_w, work_h)
        self.geometry(f"{geom.width}x{geom.height}+{geom.x}+{geom.y}")
        self.minsize(geom.min_width, geom.min_height)
        self.configure(fg_color=theme.BG_APP)

        self.grid_columnconfigure(0, weight=0, minsize=230)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_workspace()
        self.navigate_to("dashboard")

    @property
    def current_route(self) -> RouteName:
        """Return the currently active navigation route."""
        return self._current_route

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(
            self,
            width=230,
            corner_radius=0,
            fg_color=theme.BG_SIDEBAR,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
        )
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(12, weight=1)

        brand_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand_frame.grid(row=0, column=0, sticky="ew", padx=16, pady=(20, 18))

        ctk.CTkLabel(
            brand_frame,
            text=self._config.app_name,
            font=theme.font_title(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkLabel(
            brand_frame,
            text="Your AI-powered learning companion.",
            font=theme.font_small(),
            text_color=theme.TEXT_SECONDARY,
            anchor="w",
            wraplength=195,
            justify="left",
        ).pack(anchor="w", pady=(2, 0))

        for idx, (route, label) in enumerate(NAV_ITEMS, start=1):
            btn = ctk.CTkButton(
                sidebar,
                text=label,
                height=38,
                anchor="w",
                corner_radius=8,
                font=theme.font_body(),
                fg_color="transparent",
                hover_color=theme.NAV_HOVER_BG,
                text_color=theme.TEXT_PRIMARY,
                command=lambda r=route: self.navigate_to(r),
            )
            btn.grid(row=idx, column=0, sticky="ew", padx=12, pady=3)
            self._nav_buttons[route] = btn

        self._sidebar_footer = ctk.CTkLabel(
            sidebar,
            text=f"v{self._config.app_version} · Phase 5",
            font=theme.font_small(),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        )
        self._sidebar_footer.grid(row=13, column=0, sticky="sw", padx=16, pady=14)

    def _build_workspace(self) -> None:
        self._workspace = ctk.CTkFrame(self, fg_color="transparent")
        self._workspace.grid(row=0, column=1, sticky="nsew", padx=20, pady=18)
        self._workspace.grid_columnconfigure(0, weight=1)
        self._workspace.grid_rowconfigure(0, weight=0)
        self._workspace.grid_rowconfigure(1, weight=1)

        self._view_container = ctk.CTkFrame(self._workspace, fg_color="transparent")
        self._view_container.grid(row=1, column=0, sticky="nsew")
        self._view_container.grid_columnconfigure(0, weight=1)
        self._view_container.grid_rowconfigure(0, weight=1)

        self._views: dict[RouteName, ctk.CTkBaseClass] = {
            "dashboard": DashboardView(
                self._view_container,
                on_open_topic=self.open_lesson,
                on_navigate=self.navigate_to,
            ),
            "my_learning": MyLearningView(
                self._view_container,
                on_open_topic=self.open_lesson,
                on_navigate=self.navigate_to,
            ),
            "course_explorer": CourseExplorerView(
                self._view_container,
                on_select_module=self._select_module,
                on_open_topic=self.open_lesson,
            ),
            "ai_tutor": AITutorView(
                self._view_container,
                tutor_service=self._tutor_service,
                on_banner=lambda msg, kind: self.show_banner(msg, kind=kind),
                on_save_to_notes=self._save_tutor_message_to_notes,
            ),
            "notes": SmartNotesView(
                self._view_container,
                notes_service=self._notes_service,
                on_banner=lambda msg, kind: self.show_banner(msg, kind=kind),
            ),
            "videos": VideoLearningView(
                self._view_container,
                video_service=self._video_service,
                on_banner=lambda msg, kind: self.show_banner(msg, kind=kind),
            ),
            "quizzes": QuizzesView(
                self._view_container,
                quiz_service=self._quiz_service,
                on_banner=lambda msg, kind: self.show_banner(msg, kind=kind),
            ),
            "exercises": PracticalExercisesView(
                self._view_container,
                on_start_exercise=self._start_exercise,
                on_complete_exercise=self._complete_exercise,
                on_reopen_exercise=self._reopen_exercise,
                on_save_notes=self._save_exercise_notes,
                on_select_exercise=self._select_exercise,
            ),
            "progress": MyProgressView(
                self._view_container,
                on_open_module=self._open_module_in_explorer,
            ),
            "settings": SettingsView(
                self._view_container,
                config=self._config,
                on_change_theme=self._change_theme,
                on_change_model=self._change_ollama_model,
            ),
            "lesson": LessonView(
                self._view_container,
                on_back=self._open_module_in_explorer,
                on_open_topic=self.open_lesson,
                on_mark_in_progress=self._mark_topic_in_progress,
                on_mark_completed=self._mark_topic_completed,
                on_reopen_topic=self._reopen_topic,
                on_ask_tutor=self.open_tutor,
                on_save_to_notes=self._save_lesson_to_notes,
            ),
        }

    def show_banner(self, message: str, *, kind: str = "info") -> None:
        """Display a dismissible status or error banner at the top of the workspace."""
        self.clear_banner()
        self._banner = StateBanner(
            self._workspace,
            message,
            kind=kind,
            action_text="Dismiss",
            on_action=self.clear_banner,
        )
        self._banner.grid(row=0, column=0, sticky="ew", pady=(0, 10))

    def clear_banner(self) -> None:
        """Hide any active status or error banner."""
        if self._banner is not None:
            self._banner.grid_forget()
            self._banner.destroy()
            self._banner = None

    def navigate_to(self, route: RouteName) -> None:
        """Switch the active view and refresh its backing SQLite data."""
        self.clear_banner()
        self._current_route = route
        self._update_nav_highlight(
            "course_explorer" if route == "lesson" else route
        )

        for view_route, view in self._views.items():
            if view_route != route:
                view.grid_forget()

        try:
            if route == "dashboard":
                summary = self._progress_service.get_dashboard_summary()
                self._views["dashboard"].render(summary)  # type: ignore[attr-defined]
            elif route == "my_learning":
                summary = self._progress_service.get_dashboard_summary()
                self._views["my_learning"].render(summary)  # type: ignore[attr-defined]
            elif route == "course_explorer":
                self._render_course_explorer()
            elif route == "ai_tutor":
                self._views["ai_tutor"].render()  # type: ignore[attr-defined]
            elif route == "notes":
                self._views["notes"].render()  # type: ignore[attr-defined]
            elif route == "videos":
                self._views["videos"].render()  # type: ignore[attr-defined]
            elif route == "quizzes":
                self._views["quizzes"].render()  # type: ignore[attr-defined]
            elif route == "exercises":
                self._render_exercises()
            elif route == "progress":
                summary = self._progress_service.get_dashboard_summary()
                modules = self._curriculum_service.list_modules()
                analytics = self._quiz_service.get_learning_analytics()
                self._views["progress"].render(summary, modules, analytics)  # type: ignore[attr-defined]
            elif route == "settings":
                self._render_settings()
            elif route == "lesson" and self._selected_topic_id is not None:
                detail = self._curriculum_service.get_lesson(self._selected_topic_id)
                self._views["lesson"].render(detail)  # type: ignore[attr-defined]

            self._views[route].grid(row=0, column=0, sticky="nsew")
        except LearnMateError as exc:
            logger.error("Navigation to '%s' failed: %s", route, exc)
            self._views[route].grid(row=0, column=0, sticky="nsew")
            self.show_banner(str(exc), kind="error")
        except Exception as exc:
            logger.exception("Unexpected UI error on route '%s'", route)
            self._views[route].grid(row=0, column=0, sticky="nsew")
            self.show_banner(f"Unexpected error: {exc}", kind="error")

    def open_lesson(self, topic_id: int) -> None:
        """Open a topic in the structured Lesson View."""
        self._selected_topic_id = topic_id
        self.navigate_to("lesson")

    def _save_lesson_to_notes(self, topic_id: int) -> None:
        try:
            note = self._notes_service.generate_note_from_lesson(topic_id, use_ai=False)
            self.show_banner(f"Saved lesson note: {note.title}", kind="info")
        except Exception as exc:
            logger.exception("Failed to create note from lesson %s", topic_id)
            self.show_banner(f"Could not save lesson note: {exc}", kind="error")

    def _save_tutor_message_to_notes(
        self,
        topic_id: int | None,
        message_id: int | None,
        title: str,
        content: str,
    ) -> None:
        try:
            note = self._notes_service.create_note_from_tutor_message(
                topic_id=topic_id,
                message_id=message_id,
                title=title,
                content_markdown=content,
            )
            self.show_banner(f"Saved AI Tutor reply to Smart Notes: {note.title}", kind="info")
        except Exception as exc:
            logger.exception("Failed to save AI Tutor note")
            self.show_banner(f"Could not save AI Tutor note: {exc}", kind="error")

    def open_tutor(self, topic_id: int | None = None) -> None:
        """Open the AI Tutor view optionally pre-bound to the active FLM topic."""
        self.clear_banner()
        self._current_route = "ai_tutor"
        self._update_nav_highlight("ai_tutor")
        for view_route, view in self._views.items():
            if view_route != "ai_tutor":
                view.grid_forget()
        try:
            self._views["ai_tutor"].render(topic_id=topic_id)  # type: ignore[attr-defined]
            self._views["ai_tutor"].grid(row=0, column=0, sticky="nsew")
        except Exception as exc:
            logger.exception("Failed to open AI Tutor view")
            self._views["ai_tutor"].grid(row=0, column=0, sticky="nsew")
            self.show_banner(f"Could not open AI Tutor: {exc}", kind="error")

    def _update_nav_highlight(self, active_route: RouteName) -> None:
        for route, btn in self._nav_buttons.items():
            if route == active_route:
                btn.configure(
                    fg_color=theme.NAV_ACTIVE_BG,
                    text_color=theme.ACCENT_PRIMARY,
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=theme.TEXT_PRIMARY,
                )

    def _render_course_explorer(self) -> None:
        modules = self._curriculum_service.list_modules()
        if modules and (
            self._selected_module_id is None
            or not any(m.id == self._selected_module_id for m in modules)
        ):
            self._selected_module_id = modules[0].id

        selected = next(
            (m for m in modules if m.id == self._selected_module_id),
            None,
        )
        topics = (
            self._curriculum_service.list_topics(selected.id)
            if selected is not None
            else []
        )
        self._views["course_explorer"].render(modules, selected, topics)  # type: ignore[attr-defined]

    def _select_module(self, module_id: int) -> None:
        self._selected_module_id = module_id
        self.navigate_to("course_explorer")

    def _open_module_in_explorer(self, module_id: int) -> None:
        self._selected_module_id = module_id
        self.navigate_to("course_explorer")

    def _mark_topic_in_progress(self, topic_id: int) -> None:
        try:
            self._progress_service.start_topic(topic_id)
            self.open_lesson(topic_id)
            self.show_banner("Topic marked as In Progress.", kind="info")
        except Exception as exc:
            logger.exception("Failed to start topic %s", topic_id)
            self.show_banner(f"Could not update topic progress: {exc}", kind="error")

    def _mark_topic_completed(self, topic_id: int) -> None:
        try:
            self._progress_service.complete_topic(topic_id)
            self.open_lesson(topic_id)
            self.show_banner("Topic marked as Completed.", kind="info")
        except Exception as exc:
            logger.exception("Failed to complete topic %s", topic_id)
            self.show_banner(f"Could not complete topic: {exc}", kind="error")

    def _reopen_topic(self, topic_id: int) -> None:
        try:
            self._progress_service.reopen_topic(topic_id)
            self.open_lesson(topic_id)
            self.show_banner("Topic reopened for study.", kind="info")
        except Exception as exc:
            logger.exception("Failed to reopen topic %s", topic_id)
            self.show_banner(f"Could not reopen topic: {exc}", kind="error")

    def _render_exercises(self) -> None:
        exercises = self._curriculum_service.list_exercises()
        if exercises and (
            self._selected_exercise_id is None
            or not any(e.exercise_id == self._selected_exercise_id for e in exercises)
        ):
            self._selected_exercise_id = exercises[0].exercise_id
        self._views["exercises"].render(exercises, self._selected_exercise_id)  # type: ignore[attr-defined]

    def _select_exercise(self, exercise_id: int) -> None:
        self._selected_exercise_id = exercise_id
        self._render_exercises()

    def _start_exercise(self, exercise_id: int) -> None:
        try:
            self._progress_service.start_exercise(exercise_id)
            self._selected_exercise_id = exercise_id
            self._render_exercises()
            self.show_banner("Exercise marked as In Progress.", kind="info")
        except Exception as exc:
            logger.exception("Failed to start exercise %s", exercise_id)
            self.show_banner(f"Could not update exercise: {exc}", kind="error")

    def _complete_exercise(self, exercise_id: int) -> None:
        try:
            self._progress_service.complete_exercise(exercise_id)
            self._selected_exercise_id = exercise_id
            self._render_exercises()
            self.show_banner("Exercise marked as Completed.", kind="info")
        except Exception as exc:
            logger.exception("Failed to complete exercise %s", exercise_id)
            self.show_banner(f"Could not complete exercise: {exc}", kind="error")

    def _reopen_exercise(self, exercise_id: int) -> None:
        try:
            self._progress_service.reopen_exercise(exercise_id)
            self._selected_exercise_id = exercise_id
            self._render_exercises()
            self.show_banner("Exercise reopened.", kind="info")
        except Exception as exc:
            logger.exception("Failed to reopen exercise %s", exercise_id)
            self.show_banner(f"Could not reopen exercise: {exc}", kind="error")

    def _save_exercise_notes(self, exercise_id: int, notes: str) -> None:
        try:
            self._progress_service.save_exercise_notes(exercise_id, notes)
            self._selected_exercise_id = exercise_id
            self._render_exercises()
            self.show_banner("Personal exercise notes saved.", kind="info")
        except Exception as exc:
            logger.exception("Failed to save notes for exercise %s", exercise_id)
            self.show_banner(f"Could not save notes: {exc}", kind="error")

    def _render_settings(self) -> None:
        current_theme = self._progress_service.get_theme_preference()
        applied = [
            record.version
            for record in MigrationRunner(self._db_manager).get_applied_versions()
        ]
        pdf_verified = find_syllabus_pdf(self._config.base_dir) is not None
        ollama_status = self._tutor_service.get_ollama_status()
        selected_model = self._tutor_service.get_selected_model()
        self._views["settings"].render(  # type: ignore[attr-defined]
            current_theme,
            applied_migrations=applied,
            pdf_verified=pdf_verified,
            ollama_status=ollama_status,
            selected_model=selected_model,
        )

    def _change_ollama_model(self, model_name: str) -> None:
        try:
            saved = self._tutor_service.set_selected_model(model_name)
            self._render_settings()
            self.show_banner(f"Default AI Tutor model set to {saved}.", kind="info")
        except Exception as exc:
            logger.exception("Failed to update Ollama model preference")
            self.show_banner(f"Could not update model: {exc}", kind="error")

    def _change_theme(self, theme_name: str) -> None:
        try:
            saved = self._progress_service.set_theme_preference(theme_name)
            ctk.set_appearance_mode(saved)
            self._render_settings()
            self.show_banner(f"Appearance theme updated to {saved.title()}.", kind="info")
        except Exception as exc:
            logger.exception("Failed to change theme")
            self.show_banner(f"Could not update theme: {exc}", kind="error")
