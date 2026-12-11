"""Dashboard view displaying live SQLite progress metrics and study recommendations."""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from learnmate.core.models import DashboardSummary, TopicOverview
from learnmate.ui import theme
from learnmate.ui.components.widgets import (
    MetricCard,
    SectionHeader,
    StatusBadge,
    format_status_label,
)


class DashboardView(ctk.CTkScrollableFrame):
    """Main landing screen summarizing course progress from SQLite."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        *,
        on_open_topic: Callable[[int], None],
        on_navigate: Callable[[str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self._on_open_topic = on_open_topic
        self._on_navigate = on_navigate
        self.grid_columnconfigure(0, weight=1)

    def render(self, summary: DashboardSummary) -> None:
        """Rebuild the dashboard cards from fresh database metrics."""
        for child in self.winfo_children():
            child.destroy()

        SectionHeader(
            self,
            title="Welcome back to HK LearnMate",
            subtitle=f"{summary.course_name} — Track your progress across all {summary.total_modules} modules.",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 16))

        # KPI Row
        kpi_frame = ctk.CTkFrame(self, fg_color="transparent")
        kpi_frame.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        for col in range(5):
            kpi_frame.grid_columnconfigure(col, weight=1, uniform="kpi")

        metrics = [
            ("Total Modules", str(summary.total_modules), f"{summary.completed_modules} completed"),
            ("Total Topics", str(summary.total_topics), "FLM syllabus units"),
            ("Completed Topics", str(summary.completed_topics), "Marked finished"),
            ("In Progress", str(summary.in_progress_topics), "Active study"),
            ("Course Progress", f"{summary.overall_completion_percent:.1f}%", f"{summary.completed_exercises}/{summary.total_exercises} exercises done"),
        ]
        for idx, (label, val, caption) in enumerate(metrics):
            pad = (0, 8) if idx < 4 else (0, 0)
            MetricCard(kpi_frame, label, val, caption).grid(
                row=0, column=idx, sticky="nsew", padx=pad
            )

        # Overall progress bar card
        progress_card = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        progress_card.grid(row=2, column=0, sticky="ew", pady=(0, 16))
        progress_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            progress_card,
            text=f"Overall Course Completion: {summary.completed_topics} of {summary.total_topics} topics ({summary.overall_completion_percent:.1f}%)",
            font=theme.font_subheading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 8))

        bar = ctk.CTkProgressBar(progress_card, height=12)
        bar.set(min(max(summary.overall_completion_percent / 100.0, 0.0), 1.0))
        bar.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 14))

        # Split Row: Continue Learning & Next Recommended Topic
        split = ctk.CTkFrame(self, fg_color="transparent")
        split.grid(row=3, column=0, sticky="ew", pady=(0, 16))
        split.grid_columnconfigure(0, weight=1, uniform="dash_split")
        split.grid_columnconfigure(1, weight=1, uniform="dash_split")

        self._render_continue_panel(split, summary).grid(
            row=0, column=0, sticky="nsew", padx=(0, 8)
        )
        self._render_recommended_panel(split, summary.next_recommended_topic).grid(
            row=0, column=1, sticky="nsew", padx=(8, 0)
        )

        # Recently Studied Topics
        self._render_recent_panel(summary.recently_studied).grid(
            row=4, column=0, sticky="ew", pady=(0, 12)
        )

    def _render_continue_panel(
        self,
        parent: ctk.CTkFrame,
        summary: DashboardSummary,
    ) -> ctk.CTkFrame:
        card = ctk.CTkFrame(
            parent,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text="Continue Learning",
            font=theme.font_heading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 8))

        if not summary.continue_learning:
            ctk.CTkLabel(
                card,
                text="No topics are currently in progress. Start your next recommended topic or open Course Explorer.",
                font=theme.font_body(),
                text_color=theme.TEXT_SECONDARY,
                wraplength=420,
                justify="left",
                anchor="w",
            ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 12))
            ctk.CTkButton(
                card,
                text="Browse Course Explorer",
                command=lambda: self._on_navigate("course_explorer"),
                height=34,
            ).grid(row=2, column=0, sticky="w", padx=16, pady=(0, 16))
            return card

        for idx, topic in enumerate(summary.continue_learning[:3], start=1):
            row_frame = ctk.CTkFrame(
                card, fg_color=theme.BG_SURFACE_ALT, corner_radius=8
            )
            row_frame.grid(row=idx, column=0, sticky="ew", padx=14, pady=(0, 10))
            row_frame.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                row_frame,
                text=f"Module {topic.module_order}: {topic.module_title}",
                font=theme.font_small(),
                text_color=theme.TEXT_SECONDARY,
                anchor="w",
                wraplength=190,
                justify="left",
            ).grid(row=0, column=0, sticky="w", padx=12, pady=(8, 0))

            ctk.CTkLabel(
                row_frame,
                text=topic.title,
                font=theme.font_subheading(),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
                wraplength=190,
                justify="left",
            ).grid(row=1, column=0, sticky="w", padx=12, pady=(2, 8))

            ctk.CTkButton(
                row_frame,
                text="Resume",
                width=84,
                height=30,
                command=lambda tid=topic.id: self._on_open_topic(tid),
            ).grid(row=0, column=1, rowspan=2, padx=12, pady=10)

        return card

    def _render_recommended_panel(
        self,
        parent: ctk.CTkFrame,
        topic: TopicOverview | None,
    ) -> ctk.CTkFrame:
        card = ctk.CTkFrame(
            parent,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text="Next Recommended Topic (Syllabus Order)",
            font=theme.font_heading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
            wraplength=320,
            justify="left",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 8))

        if topic is None:
            ctk.CTkLabel(
                card,
                text="Congratulations — all syllabus topics have been completed!",
                font=theme.font_body(),
                text_color=theme.TEXT_SECONDARY,
                wraplength=420,
                justify="left",
                anchor="w",
            ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 16))
            return card

        ctk.CTkLabel(
            card,
            text=f"Module {topic.module_order} · {topic.module_title}",
            font=theme.font_small(),
            text_color=theme.ACCENT_PRIMARY,
            anchor="w",
        ).grid(row=1, column=0, sticky="w", padx=16, pady=(2, 2))

        ctk.CTkLabel(
            card,
            text=f"Topic {topic.order_index}: {topic.title}",
            font=theme.font_subheading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
            wraplength=310,
            justify="left",
        ).grid(row=2, column=0, sticky="w", padx=16, pady=(0, 6))

        ctk.CTkLabel(
            card,
            text=topic.summary,
            font=theme.font_body(),
            text_color=theme.TEXT_SECONDARY,
            anchor="w",
            wraplength=310,
            justify="left",
        ).grid(row=3, column=0, sticky="w", padx=16, pady=(0, 12))

        ctk.CTkButton(
            card,
            text="Open Lesson",
            height=34,
            command=lambda tid=topic.id: self._on_open_topic(tid),
        ).grid(row=4, column=0, sticky="w", padx=16, pady=(0, 16))

        return card

    def _render_recent_panel(
        self,
        recent_topics: tuple[TopicOverview, ...],
    ) -> ctk.CTkFrame:
        card = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text="Recently Studied Topics",
            font=theme.font_heading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 10))

        if not recent_topics:
            ctk.CTkLabel(
                card,
                text="No study activity recorded yet. Open any topic to begin tracking progress.",
                font=theme.font_body(),
                text_color=theme.TEXT_SECONDARY,
                anchor="w",
            ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 16))
            return card

        for idx, topic in enumerate(recent_topics, start=1):
            row = ctk.CTkFrame(card, fg_color=theme.BG_SURFACE_ALT, corner_radius=8)
            row.grid(row=idx, column=0, sticky="ew", padx=14, pady=(0, 8))
            row.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                row,
                text=f"M{topic.module_order}.{topic.order_index} — {topic.title}",
                font=theme.font_subheading(),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=12, pady=(8, 0))

            studied_text = topic.last_studied_at or "N/A"
            ctk.CTkLabel(
                row,
                text=f"{topic.module_title}  ·  Last studied: {studied_text}",
                font=theme.font_small(),
                text_color=theme.TEXT_SECONDARY,
                anchor="w",
            ).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 8))

            StatusBadge(
                row,
                format_status_label(topic.status.value),
                variant=topic.status.value,
            ).grid(row=0, column=1, rowspan=2, padx=(8, 8))

            ctk.CTkButton(
                row,
                text="Open",
                width=70,
                height=28,
                command=lambda tid=topic.id: self._on_open_topic(tid),
            ).grid(row=0, column=2, rowspan=2, padx=(0, 12))

        return card
