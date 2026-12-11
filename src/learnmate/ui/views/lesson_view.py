"""Structured Lesson View separating FLM syllabus metadata from draft study notes."""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from learnmate.core.models import TopicDetail, TopicStatus
from learnmate.ui import theme
from learnmate.ui.components.markdown_viewer import MarkdownViewer
from learnmate.ui.components.widgets import StatusBadge, format_status_label


class LessonView(ctk.CTkFrame):
    """Structured lesson screen with progress actions and prev/next navigation."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        *,
        on_back: Callable[[int], None],
        on_open_topic: Callable[[int], None],
        on_mark_in_progress: Callable[[int], None],
        on_mark_completed: Callable[[int], None],
        on_reopen_topic: Callable[[int], None],
        on_ask_tutor: Callable[[int], None] | None = None,
        on_save_to_notes: Callable[[int], None] | None = None,
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self._on_back = on_back
        self._on_open_topic = on_open_topic
        self._on_mark_in_progress = on_mark_in_progress
        self._on_mark_completed = on_mark_completed
        self._on_reopen_topic = on_reopen_topic
        self._on_ask_tutor = on_ask_tutor
        self._on_save_to_notes = on_save_to_notes

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._header_bar = ctk.CTkFrame(self, fg_color="transparent")
        self._header_bar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self._header_bar.grid_columnconfigure(1, weight=1)

        self._scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        self._scroll.grid(row=1, column=0, sticky="nsew")
        self._scroll.grid_columnconfigure(0, weight=1)

        self._footer_bar = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        self._footer_bar.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        self._footer_bar.grid_columnconfigure(1, weight=1)

    def render(self, lesson: TopicDetail) -> None:
        """Populate the lesson view from a TopicDetail DTO."""
        for w in self._header_bar.winfo_children():
            w.destroy()
        for w in self._scroll.winfo_children():
            w.destroy()
        for w in self._footer_bar.winfo_children():
            w.destroy()

        # Header Bar
        ctk.CTkButton(
            self._header_bar,
            text="← Back to Module",
            width=130,
            height=32,
            fg_color="transparent",
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            command=lambda mid=lesson.module_id: self._on_back(mid),
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            self._header_bar,
            text=(
                f"Module {lesson.module_order}: {lesson.module_title}  ·  "
                f"Topic {lesson.order_index}  ·  {lesson.estimated_minutes} min"
            ),
            font=theme.font_small(),
            text_color=theme.TEXT_SECONDARY,
            anchor="w",
        ).grid(row=0, column=1, sticky="w", padx=14)

        StatusBadge(
            self._header_bar,
            format_status_label(lesson.status.value),
            variant=lesson.status.value,
        ).grid(row=0, column=2, sticky="e")

        if self._on_ask_tutor is not None:
            ctk.CTkButton(
                self._header_bar,
                text="Ask AI Tutor",
                width=102,
                height=30,
                command=lambda tid=lesson.id: self._on_ask_tutor(tid),  # type: ignore[misc]
            ).grid(row=0, column=3, sticky="e", padx=(8, 0))

        if self._on_save_to_notes is not None:
            ctk.CTkButton(
                self._header_bar,
                text="Save Note",
                width=92,
                height=30,
                fg_color="transparent",
                border_width=1,
                border_color=theme.BORDER_SUBTLE,
                text_color=theme.TEXT_PRIMARY,
                command=lambda tid=lesson.id: self._on_save_to_notes(tid),  # type: ignore[misc]
            ).grid(row=0, column=4, sticky="e", padx=(6, 0))

        # Main Scrollable Content
        row_idx = 0
        ctk.CTkLabel(
            self._scroll,
            text=lesson.title,
            font=theme.font_title(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
            wraplength=680,
            justify="left",
        ).grid(row=row_idx, column=0, sticky="w", padx=18, pady=(16, 4))
        row_idx += 1

        ctk.CTkLabel(
            self._scroll,
            text=lesson.summary,
            font=theme.font_body(),
            text_color=theme.TEXT_SECONDARY,
            anchor="w",
            wraplength=680,
            justify="left",
        ).grid(row=row_idx, column=0, sticky="w", padx=18, pady=(0, 12))
        row_idx += 1

        # Learning Objectives (labeled draft alignment)
        if lesson.learning_objectives:
            obj_box = self._section_box(
                row_idx,
                "Learning Objectives",
                badge_text="Draft Learning Material (Syllabus-Aligned)",
                badge_variant="draft",
            )
            objectives_text = "\n".join(
                f"• {obj}" for obj in lesson.learning_objectives
            )
            ctk.CTkLabel(
                obj_box,
                text=objectives_text,
                font=theme.font_body(),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
                wraplength=650,
                justify="left",
            ).grid(row=1, column=0, sticky="w", padx=14, pady=(0, 12))
            row_idx += 1

        # Key Concepts (Official FLM Syllabus verbatim items)
        if lesson.key_concepts:
            kc_box = self._section_box(
                row_idx,
                "Key Concepts (Syllabus Topics)",
                badge_text="Official FLM Syllabus",
                badge_variant="syllabus",
            )
            concepts_text = "\n".join(f"• {item}" for item in lesson.key_concepts)
            ctk.CTkLabel(
                kc_box,
                text=concepts_text,
                font=theme.font_body(),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
                wraplength=650,
                justify="left",
            ).grid(row=1, column=0, sticky="w", padx=14, pady=(0, 12))
            row_idx += 1

        # Explanation / Content Area (explicitly labeled draft material, rendered from Markdown)
        exp_box = self._section_box(
            row_idx,
            "Concept Explanation & Study Notes",
            badge_text="Draft Learning Material — Not Verbatim FLM Text",
            badge_variant="draft",
        )
        MarkdownViewer(
            exp_box,
            lesson.lesson_markdown.strip(),
            surface_pair=theme.BG_SURFACE_ALT,
        ).grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 12))
        row_idx += 1

        # Practical Exercise, Assignment & Tools (Official FLM Syllabus)
        prac_box = self._section_box(
            row_idx,
            "Practical Exercise, Assignment & Tools",
            badge_text="Official FLM Syllabus",
            badge_variant="syllabus",
        )
        parts = []
        if lesson.practical_exercise:
            parts.append(f"Live Practical / Exercise:\n{lesson.practical_exercise}")
        if lesson.assignment_info:
            parts.append(f"Module Assignment:\n{lesson.assignment_info}")
        if lesson.tools_required:
            parts.append(f"Tools Required:\n{lesson.tools_required}")
        ctk.CTkLabel(
            prac_box,
            text="\n\n".join(parts) or "No practical details specified.",
            font=theme.font_body(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
            wraplength=650,
            justify="left",
        ).grid(row=1, column=0, sticky="w", padx=14, pady=(0, 12))

        # Footer Navigation & Progress Controls
        nav_left = ctk.CTkFrame(self._footer_bar, fg_color="transparent")
        nav_left.grid(row=0, column=0, sticky="w", padx=12, pady=10)

        prev_btn = ctk.CTkButton(
            nav_left,
            text="← Previous Topic",
            width=130,
            height=34,
            state="normal" if lesson.previous_topic_id is not None else "disabled",
            command=lambda: (
                self._on_open_topic(lesson.previous_topic_id)
                if lesson.previous_topic_id is not None
                else None
            ),
        )
        prev_btn.pack(side="left", padx=(0, 8))

        next_btn = ctk.CTkButton(
            nav_left,
            text="Next Topic →",
            width=130,
            height=34,
            state="normal" if lesson.next_topic_id is not None else "disabled",
            command=lambda: (
                self._on_open_topic(lesson.next_topic_id)
                if lesson.next_topic_id is not None
                else None
            ),
        )
        next_btn.pack(side="left")

        action_right = ctk.CTkFrame(self._footer_bar, fg_color="transparent")
        action_right.grid(row=0, column=2, sticky="e", padx=12, pady=10)

        if lesson.status != TopicStatus.IN_PROGRESS and lesson.status != TopicStatus.COMPLETED:
            ctk.CTkButton(
                action_right,
                text="Mark as In Progress",
                width=150,
                height=34,
                command=lambda tid=lesson.id: self._on_mark_in_progress(tid),
            ).pack(side="left", padx=(0, 8))

        if lesson.status == TopicStatus.COMPLETED:
            ctk.CTkButton(
                action_right,
                text="Reopen Topic",
                width=130,
                height=34,
                fg_color="transparent",
                border_width=1,
                border_color=theme.BORDER_SUBTLE,
                text_color=theme.TEXT_PRIMARY,
                command=lambda tid=lesson.id: self._on_reopen_topic(tid),
            ).pack(side="left")
        else:
            ctk.CTkButton(
                action_right,
                text="Mark as Completed",
                width=150,
                height=34,
                command=lambda tid=lesson.id: self._on_mark_completed(tid),
            ).pack(side="left")

    def _section_box(
        self,
        row_idx: int,
        title: str,
        *,
        badge_text: str,
        badge_variant: str,
    ) -> ctk.CTkFrame:
        box = ctk.CTkFrame(
            self._scroll,
            fg_color=theme.BG_SURFACE_ALT,
            corner_radius=8,
        )
        box.grid(row=row_idx, column=0, sticky="ew", padx=16, pady=(0, 12))
        box.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(box, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 6))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text=title,
            font=theme.font_subheading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        StatusBadge(header, badge_text, variant=badge_variant).grid(
            row=0, column=1, sticky="e"
        )
        return box
