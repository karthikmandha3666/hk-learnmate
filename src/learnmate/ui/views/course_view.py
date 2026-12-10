"""Course Explorer view displaying all 16 FLM modules and syllabus topics."""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from learnmate.core.models import ModuleSummary, TopicOverview
from learnmate.ui import theme
from learnmate.ui.components.widgets import (
    SectionHeader,
    StatusBadge,
    format_status_label,
)


class CourseExplorerView(ctk.CTkFrame):
    """Split-pane explorer for all 16 FLM modules and their ordered topics."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        *,
        on_select_module: Callable[[int], None],
        on_open_topic: Callable[[int], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self._on_select_module = on_select_module
        self._on_open_topic = on_open_topic

        self.grid_columnconfigure(0, weight=5, uniform="explorer")
        self.grid_columnconfigure(1, weight=6, uniform="explorer")
        self.grid_rowconfigure(1, weight=1)

        SectionHeader(
            self,
            title="Course Explorer",
            subtitle="All 16 official FLM modules and topics in syllabus order.",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))

        self._modules_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        self._modules_scroll.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        self._modules_scroll.grid_columnconfigure(0, weight=1)

        self._detail_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        self._detail_scroll.grid(row=1, column=1, sticky="nsew", padx=(10, 0))
        self._detail_scroll.grid_columnconfigure(0, weight=1)

    def render(
        self,
        modules: list[ModuleSummary],
        selected_module: ModuleSummary | None,
        topics: list[TopicOverview],
    ) -> None:
        """Render the 16 modules list and the selected module's syllabus topics."""
        for child in self._modules_scroll.winfo_children():
            child.destroy()
        for child in self._detail_scroll.winfo_children():
            child.destroy()

        selected_id = selected_module.id if selected_module is not None else None

        for idx, mod in enumerate(modules):
            is_selected = mod.id == selected_id
            card = ctk.CTkFrame(
                self._modules_scroll,
                fg_color=theme.NAV_ACTIVE_BG if is_selected else theme.BG_SURFACE_ALT,
                border_width=1,
                border_color=theme.ACCENT_PRIMARY if is_selected else theme.BORDER_SUBTLE,
                corner_radius=8,
            )
            card.grid(row=idx, column=0, sticky="ew", padx=8, pady=(8 if idx == 0 else 4, 4))
            card.grid_columnconfigure(0, weight=1)

            top_row = ctk.CTkFrame(card, fg_color="transparent")
            top_row.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 2))
            top_row.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                top_row,
                text=f"Module {mod.order_index} · {mod.level.value.title()}",
                font=theme.font_small(),
                text_color=theme.ACCENT_PRIMARY,
                anchor="w",
            ).grid(row=0, column=0, sticky="w")

            StatusBadge(
                top_row,
                format_status_label(mod.status.value),
                variant=mod.status.value,
            ).grid(row=0, column=1, sticky="e")

            ctk.CTkLabel(
                card,
                text=mod.title,
                font=theme.font_subheading(),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
                wraplength=260,
                justify="left",
            ).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 4))

            ctk.CTkLabel(
                card,
                text=mod.description,
                font=theme.font_small(),
                text_color=theme.TEXT_SECONDARY,
                anchor="w",
                wraplength=260,
                justify="left",
            ).grid(row=2, column=0, sticky="w", padx=12, pady=(0, 6))

            meta_row = ctk.CTkFrame(card, fg_color="transparent")
            meta_row.grid(row=3, column=0, sticky="ew", padx=12, pady=(0, 10))
            meta_row.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                meta_row,
                text=f"{mod.completed_topics}/{mod.total_topics} topics  ({mod.completion_percent:.0f}%)",
                font=theme.font_small(),
                text_color=theme.TEXT_MUTED,
                anchor="w",
            ).grid(row=0, column=0, sticky="w")

            ctk.CTkButton(
                meta_row,
                text="Selected" if is_selected else "View Topics",
                width=96,
                height=28,
                command=lambda mid=mod.id: self._on_select_module(mid),
            ).grid(row=0, column=1, sticky="e")

        if selected_module is None:
            ctk.CTkLabel(
                self._detail_scroll,
                text="Select a module on the left to view its syllabus topics.",
                font=theme.font_body(),
                text_color=theme.TEXT_SECONDARY,
            ).grid(row=0, column=0, padx=16, pady=24)
            return

        # Right Pane: Selected Module Header + Topics in Syllabus Order
        ctk.CTkLabel(
            self._detail_scroll,
            text=f"Module {selected_module.order_index}: {selected_module.title}",
            font=theme.font_heading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
            wraplength=340,
            justify="left",
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(14, 4))

        ctk.CTkLabel(
            self._detail_scroll,
            text=selected_module.description,
            font=theme.font_body(),
            text_color=theme.TEXT_SECONDARY,
            anchor="w",
            wraplength=340,
            justify="left",
        ).grid(row=1, column=0, sticky="w", padx=14, pady=(0, 8))

        bar = ctk.CTkProgressBar(self._detail_scroll, height=10)
        bar.set(min(max(selected_module.completion_percent / 100.0, 0.0), 1.0))
        bar.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 12))

        ctk.CTkLabel(
            self._detail_scroll,
            text=f"Topics ({len(topics)})",
            font=theme.font_subheading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=3, column=0, sticky="w", padx=14, pady=(4, 6))

        for idx, topic in enumerate(topics, start=4):
            t_card = ctk.CTkFrame(
                self._detail_scroll,
                fg_color=theme.BG_SURFACE_ALT,
                corner_radius=8,
            )
            t_card.grid(row=idx, column=0, sticky="ew", padx=12, pady=(0, 8))
            t_card.grid_columnconfigure(0, weight=1)

            header = ctk.CTkFrame(t_card, fg_color="transparent")
            header.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 2))
            header.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                header,
                text=f"Topic {topic.order_index} · {topic.estimated_minutes} min",
                font=theme.font_small(),
                text_color=theme.TEXT_MUTED,
                anchor="w",
            ).grid(row=0, column=0, sticky="w")

            StatusBadge(
                header,
                format_status_label(topic.status.value),
                variant=topic.status.value,
            ).grid(row=0, column=1, sticky="e")

            ctk.CTkLabel(
                t_card,
                text=topic.title,
                font=theme.font_subheading(),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
                wraplength=320,
                justify="left",
            ).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 4))

            ctk.CTkLabel(
                t_card,
                text=topic.summary,
                font=theme.font_small(),
                text_color=theme.TEXT_SECONDARY,
                anchor="w",
                wraplength=320,
                justify="left",
            ).grid(row=2, column=0, sticky="w", padx=12, pady=(0, 8))

            ctk.CTkButton(
                t_card,
                text="Open Lesson",
                height=30,
                width=110,
                command=lambda tid=topic.id: self._on_open_topic(tid),
            ).grid(row=3, column=0, sticky="w", padx=12, pady=(0, 10))

        # Syllabus deliverables box at bottom of module view
        deliverables = ctk.CTkFrame(
            self._detail_scroll,
            fg_color=theme.BG_SURFACE_ALT,
            corner_radius=8,
        )
        deliverables.grid(
            row=4 + len(topics), column=0, sticky="ew", padx=12, pady=(8, 14)
        )
        deliverables.grid_columnconfigure(0, weight=1)

        StatusBadge(
            deliverables, "Official FLM Syllabus Deliverables", variant="syllabus"
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(10, 6))

        info_lines = []
        if selected_module.practical_exercise:
            info_lines.append(f"LIVE PRACTICAL: {selected_module.practical_exercise}")
        if selected_module.assignment_text:
            info_lines.append(f"ASSIGNMENT: {selected_module.assignment_text}")
        if selected_module.tools_required:
            info_lines.append(f"TOOLS: {selected_module.tools_required}")

        ctk.CTkLabel(
            deliverables,
            text="\n\n".join(info_lines) or "No extra deliverables listed.",
            font=theme.font_small(),
            text_color=theme.TEXT_SECONDARY,
            anchor="w",
            wraplength=320,
            justify="left",
        ).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 12))
