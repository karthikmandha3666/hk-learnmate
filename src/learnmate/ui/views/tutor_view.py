"""Interactive local AI Tutor view powered by Ollama and FLM curriculum context."""

from __future__ import annotations

import queue
import threading
from collections.abc import Callable

import customtkinter as ctk

from learnmate.core.exceptions import LearnMateError
from learnmate.core.models import (
    ChatMessageRecord,
    ChatRole,
    ChatSessionRecord,
    OllamaStatus,
    TopicOverview,
    TutorMode,
    TutorStreamChunk,
)
from learnmate.services.tutor_service import TutorService
from learnmate.ui import theme
from learnmate.ui.components.markdown_viewer import MarkdownViewer
from learnmate.ui.components.widgets import SectionHeader, StatusBadge

_MODE_LABELS: tuple[tuple[str, TutorMode], ...] = (
    ("Beginner", TutorMode.BEGINNER),
    ("Deep Technical", TutorMode.TECHNICAL),
    ("Analogy", TutorMode.ANALOGY),
    ("Python Example", TutorMode.PYTHON_EXAMPLE),
)
_LABEL_TO_MODE = {label: mode for label, mode in _MODE_LABELS}
_MODE_TO_LABEL = {mode: label for label, mode in _MODE_LABELS}


class AITutorView(ctk.CTkFrame):
    """Context-aware local AI Tutor screen with streaming replies and session history."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        *,
        tutor_service: TutorService,
        on_banner: Callable[[str, str], None],
        on_save_to_notes: Callable[[int | None, int | None, str, str], None] | None = None,
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self._tutor = tutor_service
        self._on_banner = on_banner
        self._on_save_to_notes = on_save_to_notes

        self._topics: list[TopicOverview] = []
        self._topic_label_to_id: dict[str, int | None] = {"General AI Study": None}
        self._topic_id_to_label: dict[int | None, str] = {None: "General AI Study"}
        self._sessions: list[ChatSessionRecord] = []
        self._active_session_id: int | None = None
        self._selected_topic_id: int | None = None
        self._selected_mode: TutorMode = TutorMode.BEGINNER
        self._ollama_status: OllamaStatus | None = None

        self._is_streaming = False
        self._cancel_event: threading.Event | None = None
        self._stream_queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self._stream_buffer: list[str] = []
        self._streaming_label: ctk.CTkLabel | None = None
        self._streaming_status_label: ctk.CTkLabel | None = None

        self.grid_columnconfigure(0, weight=3, uniform="tutor")
        self.grid_columnconfigure(1, weight=7, uniform="tutor")
        self.grid_rowconfigure(2, weight=1)

        self._build_header()
        self._build_controls()
        self._build_body()

    def _build_header(self) -> None:
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        top.grid_columnconfigure(0, weight=1)

        SectionHeader(
            top,
            title="AI Tutor",
            subtitle="Local Ollama tutor grounded in your active FLM module and topic.",
            subtitle_wraplength=300,
        ).grid(row=0, column=0, sticky="w", padx=(0, 8))

        status_box = ctk.CTkFrame(top, fg_color="transparent")
        status_box.grid(row=0, column=1, sticky="e")

        self._ram_badge = StatusBadge(status_box, "RAM: checking...", variant="not_started")
        self._ram_badge.pack(side="left", padx=(0, 6))

        self._ollama_badge = StatusBadge(status_box, "Ollama: checking...", variant="not_started")
        self._ollama_badge.pack(side="left", padx=(0, 6))

        self._start_ollama_btn = ctk.CTkButton(
            status_box,
            text="Start Ollama",
            width=96,
            height=28,
            command=self._handle_start_ollama,
        )
        self._start_ollama_btn.pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            status_box,
            text="Refresh",
            width=72,
            height=28,
            fg_color="transparent",
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            command=self.refresh_diagnostics,
        ).pack(side="left")

    def _build_controls(self) -> None:
        bar = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            bar,
            text="Topic:",
            font=theme.font_small(),
            text_color=theme.TEXT_SECONDARY,
        ).grid(row=0, column=0, padx=(12, 6), pady=8, sticky="w")

        self._topic_menu = ctk.CTkOptionMenu(
            bar,
            values=["General AI Study"],
            width=240,
            command=self._handle_topic_selected,
        )
        self._topic_menu.grid(row=0, column=1, padx=(0, 10), pady=8, sticky="ew")

        ctk.CTkLabel(
            bar,
            text="Mode:",
            font=theme.font_small(),
            text_color=theme.TEXT_SECONDARY,
        ).grid(row=0, column=2, padx=(0, 6), pady=8, sticky="w")

        self._mode_menu = ctk.CTkOptionMenu(
            bar,
            values=[label for label, _ in _MODE_LABELS],
            width=145,
            command=self._handle_mode_selected,
        )
        self._mode_menu.set("Beginner")
        self._mode_menu.grid(row=0, column=3, padx=(0, 10), pady=8, sticky="w")

        ctk.CTkLabel(
            bar,
            text="Model:",
            font=theme.font_small(),
            text_color=theme.TEXT_SECONDARY,
        ).grid(row=0, column=4, padx=(0, 6), pady=8, sticky="w")

        self._model_menu = ctk.CTkOptionMenu(
            bar,
            values=[self._tutor.get_selected_model()],
            width=135,
            command=self._handle_model_selected,
        )
        self._model_menu.grid(row=0, column=5, padx=(0, 12), pady=8, sticky="w")

    def _build_body(self) -> None:
        # Left pane: Session history
        left_panel = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        left_panel.grid(row=2, column=0, sticky="nsew", padx=(0, 10))
        left_panel.grid_columnconfigure(0, weight=1)
        left_panel.grid_rowconfigure(1, weight=1)

        left_top = ctk.CTkFrame(left_panel, fg_color="transparent")
        left_top.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 6))
        left_top.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            left_top,
            text="Conversations",
            font=theme.font_subheading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            left_top,
            text="+ New",
            width=64,
            height=26,
            command=self._handle_new_session,
        ).grid(row=0, column=1, sticky="e")

        self._sessions_scroll = ctk.CTkScrollableFrame(
            left_panel, fg_color="transparent"
        )
        self._sessions_scroll.grid(row=1, column=0, sticky="nsew", padx=6, pady=(0, 8))
        self._sessions_scroll.grid_columnconfigure(0, weight=1)

        # Right pane: Chat area
        right_panel = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        right_panel.grid(row=2, column=1, sticky="nsew")
        right_panel.grid_columnconfigure(0, weight=1)
        right_panel.grid_rowconfigure(1, weight=1)

        # Quick prompts bar
        chips = ctk.CTkFrame(right_panel, fg_color="transparent")
        chips.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 4))

        quick_actions = (
            ("Explain Simply", "Explain this topic in beginner-friendly terms with a clear example."),
            ("Deep Technical", "Give me a deep technical breakdown of this topic and its trade-offs."),
            ("Analogy", "Explain this concept using a simple real-world analogy."),
            ("Python Example", "Write a clean, typed Python 3.12 example for this topic and explain it."),
        )
        for idx, (btn_label, prompt_text) in enumerate(quick_actions):
            ctk.CTkButton(
                chips,
                text=btn_label,
                height=26,
                width=94,
                fg_color="transparent",
                border_width=1,
                border_color=theme.BORDER_SUBTLE,
                text_color=theme.TEXT_PRIMARY,
                font=theme.font_small(),
                command=lambda p=prompt_text: self._send_prompt_text(p),
            ).grid(row=0, column=idx, padx=(0, 6), sticky="w")

        self._chat_scroll = ctk.CTkScrollableFrame(
            right_panel, fg_color=theme.BG_SURFACE_ALT, corner_radius=8
        )
        self._chat_scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=6)
        self._chat_scroll.grid_columnconfigure(0, weight=1)

        # Composer footer
        composer = ctk.CTkFrame(right_panel, fg_color="transparent")
        composer.grid(row=2, column=0, sticky="ew", padx=10, pady=(2, 10))
        composer.grid_columnconfigure(0, weight=1)

        self._input_box = ctk.CTkTextbox(composer, height=58, font=theme.font_body())
        self._input_box.grid(row=0, column=0, rowspan=2, sticky="ew", padx=(0, 8))

        btn_top = ctk.CTkFrame(composer, fg_color="transparent")
        btn_top.grid(row=0, column=1, sticky="ne", pady=(0, 4))

        self._send_btn = ctk.CTkButton(
            btn_top,
            text="Send",
            width=86,
            height=28,
            command=self._handle_send_clicked,
        )
        self._send_btn.pack(side="left")

        btn_bottom = ctk.CTkFrame(composer, fg_color="transparent")
        btn_bottom.grid(row=1, column=1, sticky="se")

        self._regen_btn = ctk.CTkButton(
            btn_bottom,
            text="Regenerate",
            width=86,
            height=26,
            fg_color="transparent",
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            state="disabled",
            command=self._handle_regenerate_clicked,
        )
        self._regen_btn.pack(side="left", padx=(0, 6))

        self._stop_btn = ctk.CTkButton(
            btn_bottom,
            text="Stop",
            width=64,
            height=26,
            fg_color="transparent",
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            state="disabled",
            command=self._handle_stop_clicked,
        )
        self._stop_btn.pack(side="left")

    def render(self, *, topic_id: int | None = None) -> None:
        """Refresh curriculum topics, Ollama diagnostics, sessions, and active thread."""
        self._topics = self._tutor.list_all_topics()
        self._topic_label_to_id = {"General AI Study": None}
        self._topic_id_to_label = {None: "General AI Study"}
        labels = ["General AI Study"]
        for t in self._topics:
            lbl = f"M{t.module_order}.{t.order_index}: {t.title}"
            if len(lbl) > 46:
                lbl = f"{lbl[:43]}..."
            self._topic_label_to_id[lbl] = t.id
            self._topic_id_to_label[t.id] = lbl
            labels.append(lbl)
        self._topic_menu.configure(values=labels)

        if topic_id is not None:
            self._selected_topic_id = topic_id
            session = self._tutor.get_or_create_session_for_topic(
                topic_id, mode=self._selected_mode
            )
            self._active_session_id = session.id

        self.refresh_diagnostics()
        self._reload_sessions_and_messages()

    def refresh_diagnostics(self) -> None:
        """Update RAM badge, Ollama status pill, and selectable model list."""
        _, free_gb, is_low = self._tutor.get_ram_status()
        if free_gb > 0:
            self._ram_badge.configure(
                text=f"  Free RAM: {free_gb:.2f} GB  ",
                fg_color=theme.STATUS_COLORS["error" if is_low else "completed"][0],
                text_color=theme.STATUS_COLORS["error" if is_low else "completed"][1],
            )
        else:
            self._ram_badge.configure(text="  RAM: N/A  ")

        status = self._tutor.get_ollama_status()
        self._ollama_status = status
        if status.available:
            badge_variant = "completed" if status.selected_model_installed else "in_progress"
            text = (
                f"  Ollama v{status.version} Ready  "
                if status.selected_model_installed
                else f"  Ollama Ready (model missing)  "
            )
            bg, fg = theme.STATUS_COLORS[badge_variant]
            self._ollama_badge.configure(text=text, fg_color=bg, text_color=fg)
            self._start_ollama_btn.configure(state="disabled")
        else:
            bg, fg = theme.STATUS_COLORS["error"]
            self._ollama_badge.configure(text="  Ollama Offline  ", fg_color=bg, text_color=fg)
            self._start_ollama_btn.configure(state="normal")

        selected_model = self._tutor.get_selected_model()
        choices = [selected_model]
        for candidate in ("qwen2.5:1.5b", "gemma3:1b"):
            if candidate not in choices:
                choices.append(candidate)
        for m in status.models:
            if m.name not in choices:
                choices.append(m.name)
        self._model_menu.configure(values=choices)
        self._model_menu.set(selected_model)

    def _reload_sessions_and_messages(self) -> None:
        self._sessions = self._tutor.list_sessions(limit=25)
        if self._active_session_id is None and self._sessions:
            self._active_session_id = self._sessions[0].id

        for child in self._sessions_scroll.winfo_children():
            child.destroy()

        if not self._sessions:
            ctk.CTkLabel(
                self._sessions_scroll,
                text="No conversations yet. Click + New or send a question.",
                font=theme.font_small(),
                text_color=theme.TEXT_SECONDARY,
                wraplength=170,
                justify="left",
            ).grid(row=0, column=0, padx=6, pady=12, sticky="w")
        else:
            for idx, sess in enumerate(self._sessions):
                is_active = sess.id == self._active_session_id
                card = ctk.CTkFrame(
                    self._sessions_scroll,
                    fg_color=theme.NAV_ACTIVE_BG if is_active else theme.BG_SURFACE_ALT,
                    border_width=1,
                    border_color=theme.ACCENT_PRIMARY if is_active else theme.BORDER_SUBTLE,
                    corner_radius=8,
                )
                card.grid(row=idx, column=0, sticky="ew", pady=(0, 6))
                card.grid_columnconfigure(0, weight=1)

                title_btn = ctk.CTkButton(
                    card,
                    text=sess.title if len(sess.title) <= 28 else f"{sess.title[:25]}...",
                    anchor="w",
                    height=28,
                    fg_color="transparent",
                    hover_color=theme.NAV_HOVER_BG,
                    text_color=theme.TEXT_PRIMARY,
                    font=theme.font_small(),
                    command=lambda sid=sess.id: self._select_session(sid),
                )
                title_btn.grid(row=0, column=0, sticky="ew", padx=(4, 0), pady=(4, 0))

                del_btn = ctk.CTkButton(
                    card,
                    text="×",
                    width=24,
                    height=24,
                    fg_color="transparent",
                    text_color=theme.TEXT_MUTED,
                    hover_color=theme.NAV_HOVER_BG,
                    command=lambda sid=sess.id: self._delete_session(sid),
                )
                del_btn.grid(row=0, column=1, padx=(0, 4), pady=(4, 0))

                ctk.CTkLabel(
                    card,
                    text=f"{_MODE_TO_LABEL.get(sess.mode, sess.mode.value)} · {sess.message_count} msgs",
                    font=theme.font_small(),
                    text_color=theme.TEXT_MUTED,
                    anchor="w",
                ).grid(row=1, column=0, columnspan=2, sticky="w", padx=8, pady=(0, 5))

        active = (
            self._tutor.get_session(self._active_session_id)
            if self._active_session_id is not None
            else None
        )
        if active is not None:
            self._selected_topic_id = active.topic_id
            if active.mode in _MODE_TO_LABEL:
                self._selected_mode = active.mode
                self._mode_menu.set(_MODE_TO_LABEL[active.mode])
        self._topic_menu.set(
            self._topic_id_to_label.get(self._selected_topic_id, "General AI Study")
        )
        msgs = self._tutor.list_messages(active.id) if active is not None else []
        self._render_messages(msgs)
        has_user = any(m.role == ChatRole.USER for m in msgs)
        if not self._is_streaming:
            self._regen_btn.configure(state="normal" if has_user else "disabled")

    def _render_messages(self, messages: list[ChatMessageRecord]) -> None:
        for child in self._chat_scroll.winfo_children():
            child.destroy()
        self._streaming_label = None
        self._streaming_status_label = None

        if not messages:
            ctk.CTkLabel(
                self._chat_scroll,
                text=(
                    "Ask a question about your current FLM topic or click one of the quick "
                    "tutor prompts above.\n\nNote: First response loads the local model into RAM (~25s on CPU); "
                    "follow-up replies start in ~1–2s."
                ),
                font=theme.font_body(),
                text_color=theme.TEXT_SECONDARY,
                wraplength=410,
                justify="left",
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=12, pady=14)
            return

        for idx, msg in enumerate(messages):
            self._add_message_card(idx, msg)

    def _add_message_card(self, row_idx: int, msg: ChatMessageRecord) -> None:
        is_user = msg.role == ChatRole.USER
        card = ctk.CTkFrame(
            self._chat_scroll,
            fg_color=theme.NAV_ACTIVE_BG if is_user else theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=8,
        )
        card.grid(row=row_idx, column=0, sticky="ew", padx=8, pady=(6 if row_idx == 0 else 4, 4))
        card.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(card, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=10, pady=(6, 2))
        header.grid_columnconfigure(0, weight=1)

        who = "You" if is_user else f"AI Tutor ({msg.model_name or 'local'})"
        ctk.CTkLabel(
            header,
            text=who,
            font=theme.font_small(),
            text_color=theme.ACCENT_PRIMARY if not is_user else theme.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        if not is_user and self._on_save_to_notes is not None:
            ctk.CTkButton(
                header,
                text="Save Note",
                width=74,
                height=22,
                font=theme.font_small(),
                fg_color="transparent",
                border_width=1,
                border_color=theme.BORDER_SUBTLE,
                text_color=theme.TEXT_PRIMARY,
                command=lambda m=msg: self._on_save_to_notes(  # type: ignore[misc]
                    self._selected_topic_id,
                    m.id,
                    f"AI Tutor Note ({self._topic_id_to_label.get(self._selected_topic_id, 'General')})",
                    m.content,
                ),
            ).grid(row=0, column=1, sticky="e")

        if is_user:
            ctk.CTkLabel(
                card,
                text=msg.content,
                font=theme.font_body(),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
                justify="left",
                wraplength=400,
            ).grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 8))
        else:
            MarkdownViewer(
                card,
                msg.content,
                surface_pair=theme.BG_SURFACE,
                wrap_width=400,
            ).grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 8))

    def _select_session(self, session_id: int) -> None:
        if self._is_streaming:
            return
        self._active_session_id = session_id
        self._reload_sessions_and_messages()

    def _delete_session(self, session_id: int) -> None:
        if self._is_streaming:
            return
        self._tutor.delete_session(session_id)
        if self._active_session_id == session_id:
            self._active_session_id = None
        self._reload_sessions_and_messages()

    def _handle_new_session(self) -> None:
        if self._is_streaming:
            return
        sess = self._tutor.create_session(
            topic_id=self._selected_topic_id,
            mode=self._selected_mode,
        )
        self._active_session_id = sess.id
        self._reload_sessions_and_messages()

    def _handle_topic_selected(self, label: str) -> None:
        if self._is_streaming:
            return
        self._selected_topic_id = self._topic_label_to_id.get(label)
        if self._active_session_id is not None:
            self._tutor.update_session_topic(self._active_session_id, self._selected_topic_id)
            self._reload_sessions_and_messages()

    def _handle_mode_selected(self, label: str) -> None:
        mode = _LABEL_TO_MODE.get(label, TutorMode.BEGINNER)
        self._selected_mode = mode
        if self._active_session_id is not None:
            self._tutor.update_session_mode(self._active_session_id, mode)

    def _handle_model_selected(self, model_name: str) -> None:
        self._tutor.set_selected_model(model_name)
        self.refresh_diagnostics()

    def _handle_start_ollama(self) -> None:
        try:
            started = self._tutor.start_ollama_server()
            self.refresh_diagnostics()
            if started:
                self._on_banner("Local Ollama server started and ready.", "info")
            else:
                self._on_banner(
                    "Ollama did not respond in time. Try starting Ollama manually.",
                    "error",
                )
        except LearnMateError as exc:
            self._on_banner(str(exc), "error")

    def _handle_send_clicked(self) -> None:
        text = self._input_box.get("1.0", "end-1c").strip()
        if not text:
            self._on_banner("Please enter a question for the AI Tutor.", "info")
            return
        self._input_box.delete("1.0", "end")
        self._send_prompt_text(text)

    def _handle_stop_clicked(self) -> None:
        if self._cancel_event is not None:
            self._cancel_event.set()
            self._stop_btn.configure(state="disabled")

    def _handle_regenerate_clicked(self) -> None:
        if self._is_streaming or self._active_session_id is None:
            return
        session_id = self._active_session_id
        msgs = self._tutor.list_messages(session_id)
        if not any(m.role == ChatRole.USER for m in msgs):
            self._on_banner("Send a question first before regenerating.", "info")
            return
        if msgs and msgs[-1].role == ChatRole.ASSISTANT:
            msgs = msgs[:-1]
        self._render_messages(msgs)
        self._start_stream_card_and_worker(
            session_id=session_id,
            prompt_text="",
            regenerate=True,
        )

    def _send_prompt_text(self, prompt_text: str) -> None:
        if self._is_streaming:
            return

        _, free_gb, is_low = self._tutor.get_ram_status()
        if is_low:
            self._on_banner(
                f"Low free RAM ({free_gb:.2f} GB). Close Chrome or unused apps if response speed drops.",
                "error",
            )

        if self._active_session_id is None:
            sess = self._tutor.create_session(
                topic_id=self._selected_topic_id,
                mode=self._selected_mode,
            )
            self._active_session_id = sess.id

        session_id = self._active_session_id
        model_name = self._tutor.get_selected_model()

        # Append optimistic user bubble + streaming assistant card immediately
        existing = self._tutor.list_messages(session_id)
        temp_user = ChatMessageRecord(
            id=-1,
            session_id=session_id,
            role=ChatRole.USER,
            content=prompt_text,
            model_name=model_name,
            created_at="",
        )
        self._render_messages([*existing, temp_user])
        self._start_stream_card_and_worker(
            session_id=session_id,
            prompt_text=prompt_text,
            regenerate=False,
        )

    def _start_stream_card_and_worker(
        self,
        *,
        session_id: int,
        prompt_text: str,
        regenerate: bool,
    ) -> None:
        model_name = self._tutor.get_selected_model()
        existing_cards = len(self._chat_scroll.winfo_children())

        stream_card = ctk.CTkFrame(
            self._chat_scroll,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.ACCENT_PRIMARY,
            corner_radius=8,
        )
        stream_card.grid(
            row=existing_cards,
            column=0,
            sticky="ew",
            padx=8,
            pady=4,
        )
        stream_card.grid_columnconfigure(0, weight=1)

        self._streaming_status_label = ctk.CTkLabel(
            stream_card,
            text=f"AI Tutor ({model_name}) · Loading model into memory (~25s on first reply)...",
            font=theme.font_small(),
            text_color=theme.ACCENT_PRIMARY,
            anchor="w",
        )
        self._streaming_status_label.grid(row=0, column=0, sticky="w", padx=10, pady=(6, 2))

        self._streaming_label = ctk.CTkLabel(
            stream_card,
            text="...",
            font=theme.font_body(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
            justify="left",
            wraplength=400,
        )
        self._streaming_label.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 8))

        self._is_streaming = True
        self._stream_buffer = []
        self._cancel_event = threading.Event()
        self._send_btn.configure(state="disabled")
        self._regen_btn.configure(state="disabled")
        self._stop_btn.configure(state="normal")

        worker = threading.Thread(
            target=self._run_stream_worker,
            args=(session_id, prompt_text, self._selected_mode, model_name, self._cancel_event, regenerate),
            daemon=True,
        )
        worker.start()
        self.after(50, self._poll_stream_queue)

    def _run_stream_worker(
        self,
        session_id: int,
        prompt_text: str,
        mode: TutorMode,
        model_name: str,
        cancel_event: threading.Event,
        regenerate: bool = False,
    ) -> None:
        try:
            stream = (
                self._tutor.regenerate_last_reply(
                    session_id,
                    mode=mode,
                    model_name=model_name,
                    cancel_event=cancel_event,
                )
                if regenerate
                else self._tutor.stream_reply(
                    session_id,
                    prompt_text,
                    mode=mode,
                    model_name=model_name,
                    cancel_event=cancel_event,
                )
            )
            for chunk in stream:
                self._stream_queue.put(("chunk", chunk))
            self._stream_queue.put(("finished", None))
        except Exception as exc:
            self._stream_queue.put(("error", str(exc)))

    def _poll_stream_queue(self) -> None:
        if not self.winfo_exists():
            return
        updated_text = False
        done = False
        error_msg: str | None = None
        last_chunk: TutorStreamChunk | None = None

        while True:
            try:
                kind, payload = self._stream_queue.get_nowait()
            except queue.Empty:
                break

            if kind == "chunk" and isinstance(payload, TutorStreamChunk):
                if payload.text:
                    self._stream_buffer.append(payload.text)
                    updated_text = True
                if payload.done:
                    last_chunk = payload
            elif kind == "finished":
                done = True
            elif kind == "error":
                error_msg = str(payload)
                done = True

        if updated_text and self._streaming_label is not None:
            if self._streaming_status_label is not None:
                self._streaming_status_label.configure(
                    text=f"AI Tutor ({self._tutor.get_selected_model()}) · Streaming..."
                )
            self._streaming_label.configure(text="".join(self._stream_buffer))

        if done:
            self._is_streaming = False
            self._send_btn.configure(state="normal")
            self._stop_btn.configure(state="disabled")
            self._reload_sessions_and_messages()
            self.refresh_diagnostics()
            if error_msg:
                self._on_banner(error_msg, "error")
            elif last_chunk is not None and last_chunk.metrics is not None:
                m = last_chunk.metrics
                self._on_banner(
                    f"Reply complete ({m.output_tokens} tokens, {m.tokens_per_second:.1f} tok/s).",
                    "info",
                )
            return

        if self._is_streaming:
            self.after(50, self._poll_stream_queue)
