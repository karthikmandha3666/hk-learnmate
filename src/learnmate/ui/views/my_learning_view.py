"""My Learning active study hub view."""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from learnmate.core.models import DashboardSummary
from learnmate.ui import theme
from learnmate.ui.components.widgets import (
    SectionHeader,
    StatusBadge,
    format_status_label,
)


class MyLearningView(ctk.CTkScrollableFrame):
    """Focused study queue showing active, next-up, and recent lessons."""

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
        """Render active study lanes from current SQLite state."""
        for child in self.winfo_children():
            child.destroy()

        SectionHeader(
            self,
            title="My Learning",
            subtitle="Resume topics in progress or start the next lesson in FLM syllabus order.",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 16))

        # Active In-Progress Topics
        active_card = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        active_card.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        active_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            active_card,
            text="Active Lessons (In Progress)",
            font=theme.font_heading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 10))

        if not summary.continue_learning:
            ctk.CTkLabel(
                active_card,
                text="You have no active topics right now.",
                font=theme.font_body(),
                text_color=theme.TEXT_SECONDARY,
                anchor="w",
            ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 14))
        else:
            for idx, topic in enumerate(summary.continue_learning, start=1):
                item = ctk.CTkFrame(
                    active_card, fg_color=theme.BG_SURFACE_ALT, corner_radius=8
                )
                item.grid(row=idx, column=0, sticky="ew", padx=14, pady=(0, 10))
                item.grid_columnconfigure(0, weight=1)

                ctk.CTkLabel(
                    item,
                    text=f"Module {topic.module_order}: {topic.module_title}",
                    font=theme.font_small(),
                    text_color=theme.TEXT_SECONDARY,
                    anchor="w",
                ).grid(row=0, column=0, sticky="w", padx=12, pady=(8, 0))

                ctk.CTkLabel(
                    item,
                    text=f"Topic {topic.order_index}: {topic.title}",
                    font=theme.font_subheading(),
                    text_color=theme.TEXT_PRIMARY,
                    anchor="w",
                ).grid(row=1, column=0, sticky="w", padx=12, pady=(2, 8))

                ctk.CTkButton(
                    item,
                    text="Continue Lesson",
                    width=130,
                    height=32,
                    command=lambda tid=topic.id: self._on_open_topic(tid),
                ).grid(row=0, column=1, rowspan=2, padx=12, pady=10)

        # Next Up in Syllabus
        next_card = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        next_card.grid(row=2, column=0, sticky="ew", pady=(0, 16))
        next_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            next_card,
            text="Next Up in Syllabus Order",
            font=theme.font_heading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 8))

        rec = summary.next_recommended_topic
        if rec is None:
            ctk.CTkLabel(
                next_card,
                text="All syllabus topics are complete. Review any module in Course Explorer or complete Practical Exercises.",
                font=theme.font_body(),
                text_color=theme.TEXT_SECONDARY,
                anchor="w",
            ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 14))
        else:
            ctk.CTkLabel(
                next_card,
                text=f"Module {rec.module_order}: {rec.module_title}  ·  Est. {rec.estimated_minutes} min",
                font=theme.font_small(),
                text_color=theme.ACCENT_PRIMARY,
                anchor="w",
            ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 2))

            ctk.CTkLabel(
                next_card,
                text=f"Topic {rec.order_index}: {rec.title}",
                font=theme.font_subheading(),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            ).grid(row=2, column=0, sticky="w", padx=16, pady=(0, 4))

            ctk.CTkLabel(
                next_card,
                text=rec.summary,
                font=theme.font_body(),
                text_color=theme.TEXT_SECONDARY,
                wraplength=680,
                justify="left",
                anchor="w",
            ).grid(row=3, column=0, sticky="w", padx=16, pady=(0, 12))

            btn_row = ctk.CTkFrame(next_card, fg_color="transparent")
            btn_row.grid(row=4, column=0, sticky="w", padx=16, pady=(0, 16))

            ctk.CTkButton(
                btn_row,
                text="Open Lesson",
                height=34,
                command=lambda tid=rec.id: self._on_open_topic(tid),
            ).pack(side="left", padx=(0, 10))

            ctk.CTkButton(
                btn_row,
                text="Explore All 16 Modules",
                height=34,
                fg_color="transparent",
                border_width=1,
                border_color=theme.BORDER_SUBTLE,
                text_color=theme.TEXT_PRIMARY,
                command=lambda: self._on_navigate("course_explorer"),
            ).pack(side="left")

        # Recently Studied History
        recent_card = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        recent_card.grid(row=3, column=0, sticky="ew")
        recent_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            recent_card,
            text="Recent Study Activity",
            font=theme.font_heading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 10))

        if not summary.recently_studied:
            ctk.CTkLabel(
                recent_card,
                text="No lessons studied yet.",
                font=theme.font_body(),
                text_color=theme.TEXT_SECONDARY,
                anchor="w",
            ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 14))
        else:
            for idx, topic in enumerate(summary.recently_studied, start=1):
                row = ctk.CTkFrame(
                    recent_card, fg_color=theme.BG_SURFACE_ALT, corner_radius=8
                )
                row.grid(row=idx, column=0, sticky="ew", padx=14, pady=(0, 8))
                row.grid_columnconfigure(0, weight=1)

                ctk.CTkLabel(
                    row,
                    text=f"Module {topic.module_order}.{topic.order_index}: {topic.title}",
                    font=theme.font_body(),
                    text_color=theme.TEXT_PRIMARY,
                    anchor="w",
                ).grid(row=0, column=0, sticky="w", padx=12, pady=8)

                StatusBadge(
                    row,
                    format_status_label(topic.status.value),
                    variant=topic.status.value,
                ).grid(row=0, column=1, padx=8, pady=8)

                ctk.CTkButton(
                    row,
                    text="Open",
                    width=70,
                    height=28,
                    command=lambda tid=topic.id: self._on_open_topic(tid),
                ).grid(row=0, column=2, padx=(0, 12), pady=8)
