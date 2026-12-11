"""Interactive AI Quizzes and Assessment view."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from collections.abc import Callable

import customtkinter as ctk

from learnmate.core.exceptions import LearnMateError
from learnmate.core.models import (
    QuizAttemptRecord,
    QuizDifficulty,
    QuizQuestionRecord,
    QuizRecord,
    TopicOverview,
)
from learnmate.services.quiz_service import QuizService
from learnmate.ui import theme
from learnmate.ui.components.widgets import SectionHeader, StatusBadge

_DIFF_MAP = {
    "Beginner": QuizDifficulty.BEGINNER,
    "Intermediate": QuizDifficulty.INTERMEDIATE,
    "Advanced": QuizDifficulty.ADVANCED,
}


class QuizzesView(ctk.CTkFrame):
    """Generate topic quizzes, take interactive MCQs, and view graded feedback."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        *,
        quiz_service: QuizService,
        on_banner: Callable[[str, str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self._quiz_service = quiz_service
        self._on_banner = on_banner

        self._topics: list[TopicOverview] = []
        self._topic_label_to_id: dict[str, int] = {}
        self._quizzes: list[QuizRecord] = []
        self._selected_quiz_id: int | None = None
        self._answer_vars: dict[int, tk.StringVar] = {}
        self._last_attempt: QuizAttemptRecord | None = None
        self._work_queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self._is_generating = False

        self.grid_columnconfigure(0, weight=4, uniform="quiz")
        self.grid_columnconfigure(1, weight=7, uniform="quiz")
        self.grid_rowconfigure(2, weight=1)

        self._build_header()
        self._build_generator_bar()
        self._build_panes()

    def _build_header(self) -> None:
        SectionHeader(
            self,
            title="Quizzes & Assessments",
            subtitle="Test mastery on any FLM topic with AI-generated or syllabus-grounded quizzes.",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))

    def _build_generator_bar(self) -> None:
        bar = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        bar.grid_columnconfigure(0, weight=1)

        self._topic_menu = ctk.CTkOptionMenu(bar, values=["Select topic..."], width=280)
        self._topic_menu.grid(row=0, column=0, padx=(10, 8), pady=8, sticky="ew")

        self._diff_menu = ctk.CTkOptionMenu(
            bar, values=["Beginner", "Intermediate", "Advanced"], width=140
        )
        self._diff_menu.set("Beginner")
        self._diff_menu.grid(row=0, column=1, padx=(0, 8), pady=8, sticky="w")

        self._gen_btn = ctk.CTkButton(
            bar, text="Generate Quiz", width=124, height=28, command=self._handle_generate
        )
        self._gen_btn.grid(row=0, column=2, padx=(0, 10), pady=8, sticky="e")

    def _build_panes(self) -> None:
        self._list_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        self._list_scroll.grid(row=2, column=0, sticky="nsew", padx=(0, 10))
        self._list_scroll.grid_columnconfigure(0, weight=1)

        self._runner_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        self._runner_scroll.grid(row=2, column=1, sticky="nsew")
        self._runner_scroll.grid_columnconfigure(0, weight=1)

    def render(self, *, topic_id: int | None = None) -> None:
        """Load FLM topics and persisted quizzes."""
        self._topics = self._quiz_service.list_all_topics()
        self._topic_label_to_id = {}
        labels: list[str] = []
        selected_lbl = None
        for t in self._topics:
            lbl = f"M{t.module_order}.{t.order_index}: {t.title}"
            if len(lbl) > 42:
                lbl = f"{lbl[:39]}..."
            labels.append(lbl)
            self._topic_label_to_id[lbl] = t.id
            if topic_id is not None and t.id == topic_id:
                selected_lbl = lbl

        if labels:
            self._topic_menu.configure(values=labels)
            if selected_lbl:
                self._topic_menu.set(selected_lbl)
            elif self._topic_menu.get() not in self._topic_label_to_id:
                self._topic_menu.set(labels[0])

        self._reload_quizzes()

    def _reload_quizzes(self) -> None:
        self._quizzes = self._quiz_service.list_quizzes()
        if self._selected_quiz_id is None and self._quizzes:
            self._selected_quiz_id = self._quizzes[0].id
        elif self._selected_quiz_id is not None and not any(
            q.id == self._selected_quiz_id for q in self._quizzes
        ):
            self._selected_quiz_id = self._quizzes[0].id if self._quizzes else None

        for child in self._list_scroll.winfo_children():
            child.destroy()

        if not self._quizzes:
            ctk.CTkLabel(
                self._list_scroll,
                text="No quizzes generated yet. Choose a topic above and click 'Generate Quiz'.",
                font=theme.font_body(),
                text_color=theme.TEXT_SECONDARY,
                wraplength=220,
                justify="left",
            ).grid(row=0, column=0, padx=12, pady=18, sticky="w")
        else:
            for idx, qz in enumerate(self._quizzes):
                is_sel = qz.id == self._selected_quiz_id
                card = ctk.CTkFrame(
                    self._list_scroll,
                    fg_color=theme.NAV_ACTIVE_BG if is_sel else theme.BG_SURFACE_ALT,
                    border_width=1,
                    border_color=theme.ACCENT_PRIMARY if is_sel else theme.BORDER_SUBTLE,
                    corner_radius=8,
                )
                card.grid(
                    row=idx,
                    column=0,
                    sticky="ew",
                    padx=8,
                    pady=(8 if idx == 0 else 4, 4),
                )
                card.grid_columnconfigure(0, weight=1)

                top = ctk.CTkFrame(card, fg_color="transparent")
                top.grid(row=0, column=0, sticky="ew", padx=8, pady=(6, 2))
                top.grid_columnconfigure(0, weight=1)
                ctk.CTkLabel(
                    top,
                    text=f"{qz.difficulty.value.title()} · {qz.question_count} Qs",
                    font=theme.font_small(),
                    text_color=theme.ACCENT_PRIMARY,
                ).grid(row=0, column=0, sticky="w")

                score_txt = (
                    f"Best {qz.best_score:.0f}%" if qz.best_score is not None else "New"
                )
                StatusBadge(
                    top,
                    score_txt,
                    variant="completed" if qz.best_score is not None else "not_started",
                ).grid(row=0, column=1, sticky="e")

                ctk.CTkLabel(
                    card,
                    text=qz.title,
                    font=theme.font_small(),
                    text_color=theme.TEXT_PRIMARY,
                    wraplength=220,
                    justify="left",
                    anchor="w",
                ).grid(row=1, column=0, sticky="w", padx=8, pady=(0, 6))

                ctk.CTkButton(
                    card,
                    text="Selected" if is_sel else "Take Quiz",
                    width=92,
                    height=24,
                    command=lambda qid=qz.id: self._select_quiz(qid),
                ).grid(row=2, column=0, sticky="w", padx=8, pady=(0, 6))

        self._render_quiz_runner()

    def _render_quiz_runner(self) -> None:
        for child in self._runner_scroll.winfo_children():
            child.destroy()
        self._answer_vars.clear()

        selected = next(
            (q for q in self._quizzes if q.id == self._selected_quiz_id),
            None,
        )
        if selected is None:
            ctk.CTkLabel(
                self._runner_scroll,
                text="Generate or select a quiz to start practicing.",
                font=theme.font_body(),
                text_color=theme.TEXT_SECONDARY,
            ).grid(row=0, column=0, padx=14, pady=20, sticky="w")
            return

        questions = self._quiz_service.list_questions(selected.id)

        ctk.CTkLabel(
            self._runner_scroll,
            text=selected.title,
            font=theme.font_heading(),
            text_color=theme.TEXT_PRIMARY,
            wraplength=420,
            justify="left",
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 4))

        row_idx = 1
        if self._last_attempt is not None and self._last_attempt.quiz_id == selected.id:
            score_banner = ctk.CTkFrame(
                self._runner_scroll, fg_color=theme.NAV_ACTIVE_BG, corner_radius=8
            )
            score_banner.grid(row=row_idx, column=0, sticky="ew", padx=14, pady=(0, 10))
            ctk.CTkLabel(
                score_banner,
                text=f"Latest Score: {self._last_attempt.score_percent:.1f}%",
                font=theme.font_subheading(),
                text_color=theme.ACCENT_PRIMARY,
            ).pack(anchor="w", padx=12, pady=8)
            row_idx += 1

        for idx, q in enumerate(questions, start=1):
            q_card = ctk.CTkFrame(
                self._runner_scroll, fg_color=theme.BG_SURFACE_ALT, corner_radius=8
            )
            q_card.grid(row=row_idx, column=0, sticky="ew", padx=14, pady=(0, 10))
            q_card.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                q_card,
                text=f"Q{idx}. {q.prompt}",
                font=theme.font_subheading(),
                text_color=theme.TEXT_PRIMARY,
                wraplength=400,
                justify="left",
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=12, pady=(10, 6))

            var = tk.StringVar(value="")
            if self._last_attempt is not None and self._last_attempt.quiz_id == selected.id:
                prev_ans = self._last_attempt.answers.get(str(q.id), "")
                if prev_ans:
                    var.set(prev_ans)
            self._answer_vars[q.id] = var

            opt_row = 1
            for opt in q.options:
                ctk.CTkRadioButton(
                    q_card,
                    text=opt,
                    variable=var,
                    value=opt,
                    font=theme.font_body(),
                ).grid(row=opt_row, column=0, sticky="w", padx=16, pady=3)
                opt_row += 1

            if self._last_attempt is not None and self._last_attempt.quiz_id == selected.id:
                fb = self._last_attempt.feedback.get(str(q.id))
                if fb:
                    is_ok = bool(fb.get("is_correct"))
                    fb_txt = (
                        f"{'Correct!' if is_ok else 'Incorrect.'} {fb.get('explanation', '')}"
                    )
                    ctk.CTkLabel(
                        q_card,
                        text=fb_txt,
                        font=theme.font_small(),
                        text_color=theme.STATUS_COLORS["completed" if is_ok else "error"][1],
                        wraplength=390,
                        justify="left",
                        anchor="w",
                    ).grid(row=opt_row, column=0, sticky="w", padx=12, pady=(4, 10))
                else:
                    ctk.CTkLabel(q_card, text="").grid(row=opt_row, column=0, pady=2)
            else:
                ctk.CTkLabel(q_card, text="").grid(row=opt_row, column=0, pady=2)

            row_idx += 1

        actions = ctk.CTkFrame(self._runner_scroll, fg_color="transparent")
        actions.grid(row=row_idx, column=0, sticky="w", padx=14, pady=(2, 14))
        ctk.CTkButton(
            actions,
            text="Submit Quiz",
            width=124,
            height=32,
            command=lambda qid=selected.id: self._handle_submit(qid),
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            actions,
            text="Delete Quiz",
            width=100,
            height=32,
            fg_color="transparent",
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            command=lambda qid=selected.id: self._handle_delete(qid),
        ).pack(side="left")

        attempts = self._quiz_service.list_attempts(selected.id)
        if attempts:
            hist_card = ctk.CTkFrame(
                self._runner_scroll, fg_color=theme.BG_SURFACE_ALT, corner_radius=8
            )
            hist_card.grid(row=row_idx + 1, column=0, sticky="ew", padx=14, pady=(0, 14))
            hist_card.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                hist_card,
                text=f"Attempt History ({len(attempts)})",
                font=theme.font_subheading(),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=12, pady=(8, 4))

            hist_lines = [
                f"Attempt #{len(attempts) - idx}: {att.score_percent:.1f}%  ({att.completed_at})"
                for idx, att in enumerate(attempts[:5])
            ]
            ctk.CTkLabel(
                hist_card,
                text="\n".join(hist_lines),
                font=theme.font_small(),
                text_color=theme.TEXT_SECONDARY,
                anchor="w",
                justify="left",
            ).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 10))

    def _select_quiz(self, quiz_id: int) -> None:
        self._selected_quiz_id = quiz_id
        attempts = self._quiz_service.list_attempts(quiz_id)
        self._last_attempt = attempts[0] if attempts else None
        self._reload_quizzes()

    def _handle_generate(self) -> None:
        if self._is_generating:
            return
        topic_id = self._topic_label_to_id.get(self._topic_menu.get())
        if topic_id is None:
            self._on_banner("Select a topic first.", "info")
            return
        diff = _DIFF_MAP.get(self._diff_menu.get(), QuizDifficulty.BEGINNER)
        self._is_generating = True
        self._gen_btn.configure(state="disabled")

        def worker() -> None:
            try:
                quiz, _ = self._quiz_service.generate_quiz(
                    topic_id, difficulty=diff, num_questions=3, use_ai=True
                )
                self._work_queue.put(("ok", quiz.id))
            except Exception as exc:
                self._work_queue.put(("error", str(exc)))

        threading.Thread(target=worker, daemon=True).start()
        self.after(60, self._poll_generate)

    def _poll_generate(self) -> None:
        if not self.winfo_exists():
            return
        try:
            kind, payload = self._work_queue.get_nowait()
        except queue.Empty:
            if self._is_generating:
                self.after(60, self._poll_generate)
            return

        self._is_generating = False
        self._gen_btn.configure(state="normal")
        if kind == "ok":
            self._selected_quiz_id = int(payload)  # type: ignore[arg-type]
            self._last_attempt = None
            self._reload_quizzes()
            self._on_banner("Quiz generated and ready.", "info")
        else:
            self._on_banner(f"Quiz generation failed: {payload}", "error")

    def _handle_submit(self, quiz_id: int) -> None:
        answers = {qid: var.get() for qid, var in self._answer_vars.items()}
        try:
            attempt = self._quiz_service.submit_attempt(quiz_id, answers)
            self._last_attempt = attempt
            self._reload_quizzes()
            self._on_banner(
                f"Quiz submitted — Score: {attempt.score_percent:.1f}%",
                "info",
            )
        except LearnMateError as exc:
            self._on_banner(str(exc), "error")

    def _handle_delete(self, quiz_id: int) -> None:
        self._quiz_service.delete_quiz(quiz_id)
        if self._selected_quiz_id == quiz_id:
            self._selected_quiz_id = None
            self._last_attempt = None
        self._reload_quizzes()
        self._on_banner("Quiz deleted.", "info")
