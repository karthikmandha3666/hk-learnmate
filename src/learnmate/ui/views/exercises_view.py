"""Practical Exercises and Assignments view with independent per-exercise tracking."""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from learnmate.core.models import ExerciseDetail, ExerciseStatus, ExerciseType
from learnmate.ui import theme
from learnmate.ui.components.widgets import (
    SectionHeader,
    StatusBadge,
    format_status_label,
)


def _format_exercise_type(ex_type: ExerciseType) -> str:
    return {
        ExerciseType.LIVE_PRACTICAL: "Live Practical",
        ExerciseType.ASSIGNMENT: "Assignment",
        ExerciseType.FINAL_CAPSTONE: "Final Capstone",
        ExerciseType.TOPIC_EXERCISE: "Topic Exercise",
    }.get(ex_type, ex_type.value.replace("_", " ").title())


class PracticalExercisesView(ctk.CTkFrame):
    """Browse all syllabus practicals, assignments, and capstones independently."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        *,
        on_start_exercise: Callable[[int], None],
        on_complete_exercise: Callable[[int], None],
        on_reopen_exercise: Callable[[int], None],
        on_save_notes: Callable[[int, str], None],
        on_select_exercise: Callable[[int], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self._on_start = on_start_exercise
        self._on_complete = on_complete_exercise
        self._on_reopen = on_reopen_exercise
        self._on_save_notes = on_save_notes
        self._on_select = on_select_exercise

        self._filter_status = "all"
        self._exercises: list[ExerciseDetail] = []
        self._selected_exercise_id: int | None = None
        self._notes_box: ctk.CTkTextbox | None = None

        self.grid_columnconfigure(0, weight=4, uniform="ex")
        self.grid_columnconfigure(1, weight=6, uniform="ex")
        self.grid_rowconfigure(2, weight=1)

        SectionHeader(
            self,
            title="Practical Exercises & Assignments",
            subtitle="Track every FLM Live Practical, Assignment, and Final Capstone independently with personal notes (no code execution in-app).",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        self._filter_bar = ctk.CTkSegmentedButton(
            self,
            values=["All", "Not Started", "In Progress", "Completed"],
            command=self._handle_filter_change,
        )
        self._filter_bar.set("All")
        self._filter_bar.grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 12))

        self._list_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        self._list_scroll.grid(row=2, column=0, sticky="nsew", padx=(0, 10))
        self._list_scroll.grid_columnconfigure(0, weight=1)

        self._detail_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        self._detail_scroll.grid(row=2, column=1, sticky="nsew", padx=(10, 0))
        self._detail_scroll.grid_columnconfigure(0, weight=1)

    def _handle_filter_change(self, label: str) -> None:
        mapping = {
            "All": "all",
            "Not Started": ExerciseStatus.NOT_STARTED.value,
            "In Progress": ExerciseStatus.IN_PROGRESS.value,
            "Completed": ExerciseStatus.COMPLETED.value,
        }
        self._filter_status = mapping.get(label, "all")
        self.render(self._exercises, self._selected_exercise_id)

    def render(
        self,
        exercises: list[ExerciseDetail],
        selected_exercise_id: int | None,
    ) -> None:
        """Render filtered exercise list and selected exercise's independent details."""
        self._exercises = exercises
        self._selected_exercise_id = selected_exercise_id

        for w in self._list_scroll.winfo_children():
            w.destroy()
        for w in self._detail_scroll.winfo_children():
            w.destroy()

        filtered = [
            ex
            for ex in exercises
            if self._filter_status == "all" or ex.status.value == self._filter_status
        ]

        if not filtered:
            ctk.CTkLabel(
                self._list_scroll,
                text="No exercises match the selected filter.",
                font=theme.font_body(),
                text_color=theme.TEXT_SECONDARY,
            ).grid(row=0, column=0, padx=14, pady=20)
        else:
            for idx, ex in enumerate(filtered):
                is_selected = ex.exercise_id == selected_exercise_id
                card = ctk.CTkFrame(
                    self._list_scroll,
                    fg_color=theme.NAV_ACTIVE_BG if is_selected else theme.BG_SURFACE_ALT,
                    border_width=1,
                    border_color=theme.ACCENT_PRIMARY if is_selected else theme.BORDER_SUBTLE,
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
                top.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 2))
                top.grid_columnconfigure(0, weight=1)

                ctk.CTkLabel(
                    top,
                    text=f"M{ex.module_order} · {_format_exercise_type(ex.exercise_type)}",
                    font=theme.font_small(),
                    text_color=theme.ACCENT_PRIMARY,
                    anchor="w",
                ).grid(row=0, column=0, sticky="w")

                StatusBadge(
                    top,
                    format_status_label(ex.status.value),
                    variant=ex.status.value,
                ).grid(row=0, column=1, sticky="e")

                ctk.CTkLabel(
                    card,
                    text=ex.module_title,
                    font=theme.font_subheading(),
                    text_color=theme.TEXT_PRIMARY,
                    anchor="w",
                    wraplength=240,
                    justify="left",
                ).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 6))

                ctk.CTkButton(
                    card,
                    text="Selected" if is_selected else "Open Exercise",
                    width=110,
                    height=28,
                    command=lambda eid=ex.exercise_id: self._on_select(eid),
                ).grid(row=2, column=0, sticky="w", padx=12, pady=(0, 10))

        selected = next(
            (ex for ex in exercises if ex.exercise_id == selected_exercise_id),
            filtered[0] if filtered else None,
        )
        if selected is None:
            ctk.CTkLabel(
                self._detail_scroll,
                text="Select an exercise to view instructions and save notes.",
                font=theme.font_body(),
                text_color=theme.TEXT_SECONDARY,
            ).grid(row=0, column=0, padx=16, pady=24)
            return

        header = ctk.CTkFrame(self._detail_scroll, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 6))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text=selected.title,
            font=theme.font_heading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
            wraplength=460,
            justify="left",
        ).grid(row=0, column=0, sticky="w")

        StatusBadge(
            header,
            format_status_label(selected.status.value),
            variant=selected.status.value,
        ).grid(row=0, column=1, sticky="e")

        ctk.CTkLabel(
            self._detail_scroll,
            text=f"Module {selected.module_order}: {selected.module_title}  ·  ID: {selected.exercise_key}",
            font=theme.font_small(),
            text_color=theme.TEXT_SECONDARY,
            anchor="w",
            wraplength=500,
            justify="left",
        ).grid(row=1, column=0, sticky="w", padx=14, pady=(0, 8))

        badges = ctk.CTkFrame(self._detail_scroll, fg_color="transparent")
        badges.grid(row=2, column=0, sticky="w", padx=14, pady=(0, 10))
        StatusBadge(badges, "Official FLM Syllabus", variant="syllabus").pack(
            side="left", padx=(0, 8)
        )
        StatusBadge(
            badges, _format_exercise_type(selected.exercise_type), variant="not_started"
        ).pack(side="left")

        blocks = [
            ("Exercise Instructions", selected.instructions or "No instructions provided."),
            ("Tools Required", selected.tools_required or "None specified."),
        ]

        row_cursor = 3
        for heading, content in blocks:
            box = ctk.CTkFrame(
                self._detail_scroll, fg_color=theme.BG_SURFACE_ALT, corner_radius=8
            )
            box.grid(row=row_cursor, column=0, sticky="ew", padx=14, pady=(0, 10))
            box.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                box,
                text=heading,
                font=theme.font_subheading(),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=12, pady=(10, 4))

            ctk.CTkLabel(
                box,
                text=content,
                font=theme.font_body(),
                text_color=theme.TEXT_SECONDARY,
                anchor="w",
                wraplength=380,
                justify="left",
            ).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 10))
            row_cursor += 1

        actions = ctk.CTkFrame(self._detail_scroll, fg_color="transparent")
        actions.grid(row=row_cursor, column=0, sticky="w", padx=14, pady=(2, 12))
        row_cursor += 1

        if selected.status == ExerciseStatus.NOT_STARTED:
            ctk.CTkButton(
                actions,
                text="Start Exercise",
                height=34,
                command=lambda eid=selected.exercise_id: self._on_start(eid),
            ).pack(side="left", padx=(0, 8))

        if selected.status == ExerciseStatus.COMPLETED:
            ctk.CTkButton(
                actions,
                text="Reopen Exercise",
                height=34,
                fg_color="transparent",
                border_width=1,
                border_color=theme.BORDER_SUBTLE,
                text_color=theme.TEXT_PRIMARY,
                command=lambda eid=selected.exercise_id: self._on_reopen(eid),
            ).pack(side="left")
        else:
            ctk.CTkButton(
                actions,
                text="Mark Exercise Completed",
                height=34,
                command=lambda eid=selected.exercise_id: self._on_complete(eid),
            ).pack(side="left")

        notes_frame = ctk.CTkFrame(
            self._detail_scroll, fg_color=theme.BG_SURFACE_ALT, corner_radius=8
        )
        notes_frame.grid(row=row_cursor, column=0, sticky="ew", padx=14, pady=(0, 14))
        notes_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            notes_frame,
            text="Personal Exercise Notes",
            font=theme.font_subheading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(10, 4))

        self._notes_box = ctk.CTkTextbox(notes_frame, height=130, font=theme.font_body())
        self._notes_box.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))
        if selected.personal_notes:
            self._notes_box.insert("1.0", selected.personal_notes)

        ctk.CTkButton(
            notes_frame,
            text="Save Personal Notes",
            height=32,
            width=160,
            command=lambda eid=selected.exercise_id: self._save_current_notes(eid),
        ).grid(row=2, column=0, sticky="w", padx=12, pady=(0, 12))

    def _save_current_notes(self, exercise_id: int) -> None:
        if self._notes_box is None:
            return
        content = self._notes_box.get("1.0", "end-1c")
        self._on_save_notes(exercise_id, content)
