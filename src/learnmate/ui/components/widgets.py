"""Shared CustomTkinter widgets: headers, KPI cards, status badges, and banners."""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from learnmate.ui import theme


class StatusBadge(ctk.CTkLabel):
    """Compact pill label representing topic, exercise, or provenance status."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        text: str,
        *,
        variant: str = "not_started",
    ) -> None:
        bg_color, fg_color = theme.STATUS_COLORS.get(
            variant,
            theme.STATUS_COLORS["not_started"],
        )
        super().__init__(
            master,
            text=f"  {text}  ",
            fg_color=bg_color,
            text_color=fg_color,
            corner_radius=6,
            height=24,
            font=theme.font_small(),
        )


class SectionHeader(ctk.CTkFrame):
    """Consistent top header with view title and optional subtitle."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        title: str,
        subtitle: str = "",
        *,
        subtitle_wraplength: int = 680,
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)

        title_lbl = ctk.CTkLabel(
            self,
            text=title,
            font=theme.font_title(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        )
        title_lbl.grid(row=0, column=0, sticky="w")

        if subtitle:
            sub_lbl = ctk.CTkLabel(
                self,
                text=subtitle,
                font=theme.font_body(),
                text_color=theme.TEXT_SECONDARY,
                anchor="w",
                wraplength=subtitle_wraplength,
                justify="left",
            )
            sub_lbl.grid(row=1, column=0, sticky="w", pady=(2, 0))


class MetricCard(ctk.CTkFrame):
    """Reusable KPI card displaying a numeric figure and descriptive caption."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        label: str,
        value: str,
        caption: str = "",
    ) -> None:
        super().__init__(
            master,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self,
            text=label,
            font=theme.font_small(),
            text_color=theme.TEXT_SECONDARY,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 2))

        self.value_label = ctk.CTkLabel(
            self,
            text=value,
            font=theme.font_metric(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        )
        self.value_label.grid(row=1, column=0, sticky="w", padx=14, pady=2)

        if caption:
            ctk.CTkLabel(
                self,
                text=caption,
                font=theme.font_small(),
                text_color=theme.TEXT_MUTED,
                anchor="w",
            ).grid(row=2, column=0, sticky="w", padx=14, pady=(0, 12))


class StateBanner(ctk.CTkFrame):
    """Reusable loading, info, or error notification bar."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        message: str,
        *,
        kind: str = "info",
        action_text: str | None = None,
        on_action: Callable[[], None] | None = None,
    ) -> None:
        variant = "error" if kind == "error" else "syllabus"
        bg_color, fg_color = theme.STATUS_COLORS[variant]
        super().__init__(master, fg_color=bg_color, corner_radius=8)
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self,
            text=message,
            font=theme.font_body(),
            text_color=fg_color,
            anchor="w",
            justify="left",
            wraplength=800,
        ).grid(row=0, column=0, sticky="ew", padx=12, pady=10)

        if action_text and on_action is not None:
            ctk.CTkButton(
                self,
                text=action_text,
                width=90,
                height=28,
                command=on_action,
            ).grid(row=0, column=1, padx=(0, 12), pady=8)


def format_status_label(status_value: str) -> str:
    """Convert snake_case status values into user-facing labels."""
    return {
        "not_started": "Not Started",
        "in_progress": "In Progress",
        "completed": "Completed",
    }.get(status_value, status_value.replace("_", " ").title())
