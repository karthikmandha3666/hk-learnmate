"""Settings view for appearance theme and read-only system diagnostics."""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from learnmate.config import AppConfig
from learnmate.core.models import OllamaStatus
from learnmate.ui import theme
from learnmate.ui.components.widgets import SectionHeader


class SettingsView(ctk.CTkScrollableFrame):
    """Application preferences and diagnostics screen."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        *,
        config: AppConfig,
        on_change_theme: Callable[[str], None],
        on_change_model: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self._config = config
        self._on_change_theme = on_change_theme
        self._on_change_model = on_change_model
        self.grid_columnconfigure(0, weight=1)

    def render(
        self,
        current_theme: str,
        *,
        applied_migrations: list[str],
        pdf_verified: bool,
        ollama_status: OllamaStatus | None = None,
        selected_model: str = "",
    ) -> None:
        """Render appearance toggle and verified runtime diagnostics."""
        for w in self.winfo_children():
            w.destroy()

        SectionHeader(
            self,
            title="Settings",
            subtitle="Customize appearance and inspect local HK LearnMate runtime configuration.",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 16))

        # Appearance Card
        theme_card = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        theme_card.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        theme_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            theme_card,
            text="Appearance Theme",
            font=theme.font_heading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 4))

        ctk.CTkLabel(
            theme_card,
            text="Choose Dark (default) or Light mode. Your preference is saved in SQLite.",
            font=theme.font_body(),
            text_color=theme.TEXT_SECONDARY,
            anchor="w",
        ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 10))

        selector = ctk.CTkSegmentedButton(
            theme_card,
            values=["Dark", "Light"],
            command=lambda val: self._on_change_theme(val.lower()),
        )
        selector.set("Light" if current_theme == "light" else "Dark")
        selector.grid(row=2, column=0, sticky="w", padx=16, pady=(0, 16))

        # System Info Card
        info_card = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        info_card.grid(row=2, column=0, sticky="ew", pady=(0, 14))
        info_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            info_card,
            text="Application & Storage Diagnostics",
            font=theme.font_heading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 8))

        ollama_summary = "Not checked"
        if ollama_status is not None:
            if ollama_status.available:
                installed_names = ", ".join(m.name for m in ollama_status.models) or "none"
                ollama_summary = f"Online (v{ollama_status.version}) · Models: {installed_names}"
            else:
                ollama_summary = f"Offline ({self._config.ollama_base_url})"

        lines = [
            f"Application: {self._config.app_name} v{self._config.app_version} ({self._config.environment})",
            f"Database Path: {self._config.db_path}",
            f"Log File: {self._config.log_file_path}",
            f"Applied Migrations: {', '.join(applied_migrations) if applied_migrations else 'None'}",
            f"FLM Syllabus PDF Verified: {'Yes' if pdf_verified else 'Loaded from local JSON'}",
            f"Ollama Endpoint: {self._config.ollama_base_url} · Status: {ollama_summary}",
        ]
        ctk.CTkLabel(
            info_card,
            text="\n".join(lines),
            font=theme.font_body(),
            text_color=theme.TEXT_SECONDARY,
            anchor="w",
            justify="left",
            wraplength=680,
        ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 12))

        if self._on_change_model is not None:
            model_row = ctk.CTkFrame(info_card, fg_color="transparent")
            model_row.grid(row=2, column=0, sticky="w", padx=16, pady=(0, 16))
            ctk.CTkLabel(
                model_row,
                text="Default AI Tutor Model:",
                font=theme.font_body(),
                text_color=theme.TEXT_PRIMARY,
            ).pack(side="left", padx=(0, 10))
            active_model = selected_model or self._config.ollama_model
            choices = [active_model]
            for preset in ("qwen2.5:1.5b", "gemma3:1b"):
                if preset not in choices:
                    choices.append(preset)
            if ollama_status is not None:
                for m in ollama_status.models:
                    if m.name not in choices:
                        choices.append(m.name)
            model_menu = ctk.CTkOptionMenu(
                model_row,
                values=choices,
                width=180,
                command=self._on_change_model,
            )
            model_menu.set(active_model)
            model_menu.pack(side="left")

        # Roadmap Note
        roadmap_card = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        roadmap_card.grid(row=3, column=0, sticky="ew")
        roadmap_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            roadmap_card,
            text="Platform Capabilities (Phases 1–5 Complete)",
            font=theme.font_heading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 6))

        ctk.CTkLabel(
            roadmap_card,
            text=(
                "HK LearnMate includes the 16-module FLM Curriculum Engine, Practical Exercises, "
                "Local AI Tutor (Ollama), Smart Notes with Markdown Export, Video Discovery & Summaries, "
                "Quizzes, and Learning Analytics."
            ),
            font=theme.font_body(),
            text_color=theme.TEXT_SECONDARY,
            anchor="w",
            justify="left",
            wraplength=680,
        ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 16))
