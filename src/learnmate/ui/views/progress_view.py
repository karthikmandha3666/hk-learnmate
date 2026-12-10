"""My Progress analytics view showing module-by-module completion."""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from learnmate.core.models import DashboardSummary, ModuleSummary
from learnmate.ui import theme
from learnmate.ui.components.widgets import (
    MetricCard,
    SectionHeader,
    StatusBadge,
    format_status_label,
)


class MyProgressView(ctk.CTkScrollableFrame):
    """Displays overall course completion and all 16 module progress bars."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        *,
        on_open_module: Callable[[int], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self._on_open_module = on_open_module
        self.grid_columnconfigure(0, weight=1)

    def render(
        self,
        summary: DashboardSummary,
        modules: list[ModuleSummary],
    ) -> None:
        """Render course-wide and per-module completion figures from SQLite."""
        for w in self.winfo_children():
            w.destroy()

        SectionHeader(
            self,
            title="My Progress",
            subtitle="Live completion tracking across modules, topics, and practical exercises.",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 14))

        kpi = ctk.CTkFrame(self, fg_color="transparent")
        kpi.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        for col in range(4):
            kpi.grid_columnconfigure(col, weight=1, uniform="prog_kpi")

        cards = [
            ("Overall Completion", f"{summary.overall_completion_percent:.1f}%", f"{summary.completed_topics}/{summary.total_topics} topics"),
            ("Modules Completed", f"{summary.completed_modules}/{summary.total_modules}", "All 16 FLM modules"),
            ("In Progress", str(summary.in_progress_topics), f"{summary.not_started_topics} not started"),
            ("Exercises Completed", f"{summary.completed_exercises}/{summary.total_exercises}", "Practicals & assignments"),
        ]
        for idx, (label, val, cap) in enumerate(cards):
            pad = (0, 8) if idx < 3 else (0, 0)
            MetricCard(kpi, label, val, cap).grid(
                row=0, column=idx, sticky="nsew", padx=pad
            )

        list_card = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        list_card.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        list_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            list_card,
            text="Module-by-Module Progress",
            font=theme.font_heading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 10))

        for idx, mod in enumerate(modules, start=1):
            row = ctk.CTkFrame(
                list_card, fg_color=theme.BG_SURFACE_ALT, corner_radius=8
            )
            row.grid(row=idx, column=0, sticky="ew", padx=14, pady=(0, 8))
            row.grid_columnconfigure(0, weight=1)

            top = ctk.CTkFrame(row, fg_color="transparent")
            top.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 4))
            top.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                top,
                text=f"Module {mod.order_index}: {mod.title}",
                font=theme.font_subheading(),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            ).grid(row=0, column=0, sticky="w")

            StatusBadge(
                top,
                format_status_label(mod.status.value),
                variant=mod.status.value,
            ).grid(row=0, column=1, padx=(8, 8))

            ctk.CTkButton(
                top,
                text="Open",
                width=70,
                height=26,
                command=lambda mid=mod.id: self._on_open_module(mid),
            ).grid(row=0, column=2)

            bottom = ctk.CTkFrame(row, fg_color="transparent")
            bottom.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 10))
            bottom.grid_columnconfigure(0, weight=1)

            bar = ctk.CTkProgressBar(bottom, height=9)
            bar.set(min(max(mod.completion_percent / 100.0, 0.0), 1.0))
            bar.grid(row=0, column=0, sticky="ew", padx=(0, 12))

            ctk.CTkLabel(
                bottom,
                text=f"{mod.completed_topics}/{mod.total_topics} topics ({mod.completion_percent:.0f}%)",
                font=theme.font_small(),
                text_color=theme.TEXT_SECONDARY,
                anchor="e",
            ).grid(row=0, column=1, sticky="e")
