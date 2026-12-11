"""Video Learning view for YouTube discovery, transcripts, and AI summaries."""

from __future__ import annotations

import queue
import threading
import urllib.parse
import webbrowser
from collections.abc import Callable

import customtkinter as ctk

from learnmate.core.exceptions import LearnMateError
from learnmate.core.models import (
    TopicOverview,
    VideoResourceRecord,
    YouTubeSearchResult,
)
from learnmate.services.video_service import VideoService
from learnmate.ui import theme
from learnmate.ui.components.markdown_viewer import MarkdownViewer
from learnmate.ui.components.widgets import SectionHeader, StatusBadge


class VideoLearningView(ctk.CTkFrame):
    """Discover YouTube tutorials, fetch transcripts, and summarize into Smart Notes."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        *,
        video_service: VideoService,
        on_banner: Callable[[str, str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self._video_service = video_service
        self._on_banner = on_banner

        self._topics: list[TopicOverview] = []
        self._topic_label_to_id: dict[str, int | None] = {"General": None}
        self._videos: list[VideoResourceRecord] = []
        self._search_results: list[YouTubeSearchResult] = []
        self._selected_video_id: int | None = None
        self._work_queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self._is_busy = False

        self.grid_columnconfigure(0, weight=4, uniform="vid")
        self.grid_columnconfigure(1, weight=7, uniform="vid")
        self.grid_rowconfigure(3, weight=1)

        self._build_header()
        self._build_bars()
        self._build_panes()

    def _build_header(self) -> None:
        SectionHeader(
            self,
            title="Video Learning",
            subtitle="Discover YouTube tutorials by FLM topic, fetch transcripts, and generate AI study summaries.",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))

    def _build_bars(self) -> None:
        # Row 1: Discovery bar
        disc = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        disc.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        disc.grid_columnconfigure(1, weight=1)

        self._topic_menu = ctk.CTkOptionMenu(disc, values=["General"], width=210)
        self._topic_menu.grid(row=0, column=0, padx=(10, 6), pady=7, sticky="w")

        self._search_entry = ctk.CTkEntry(
            disc, placeholder_text="Search YouTube tutorials (or leave blank to search selected topic)..."
        )
        self._search_entry.grid(row=0, column=1, padx=(0, 6), pady=7, sticky="ew")

        self._search_btn = ctk.CTkButton(
            disc, text="Discover", width=86, height=28, command=self._handle_discover
        )
        self._search_btn.grid(row=0, column=2, padx=(0, 6), pady=7, sticky="e")

        ctk.CTkButton(
            disc,
            text="Browser",
            width=76,
            height=28,
            fg_color="transparent",
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            command=self._handle_browser_search,
        ).grid(row=0, column=3, padx=(0, 10), pady=7, sticky="e")

        # Row 2: Add URL bar
        add_bar = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        add_bar.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        add_bar.grid_columnconfigure(0, weight=1)

        self._url_entry = ctk.CTkEntry(
            add_bar, placeholder_text="Paste YouTube URL or 11-char video ID to save..."
        )
        self._url_entry.grid(row=0, column=0, padx=(10, 6), pady=7, sticky="ew")

        self._folder_entry = ctk.CTkEntry(add_bar, width=110, placeholder_text="Folder tag")
        self._folder_entry.insert(0, "general")
        self._folder_entry.grid(row=0, column=1, padx=(0, 6), pady=7, sticky="w")

        ctk.CTkButton(
            add_bar, text="Save Video", width=96, height=28, command=self._handle_save_url
        ).grid(row=0, column=2, padx=(0, 10), pady=7, sticky="e")

    def _build_panes(self) -> None:
        self._left_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        self._left_scroll.grid(row=3, column=0, sticky="nsew", padx=(0, 10))
        self._left_scroll.grid_columnconfigure(0, weight=1)

        self._detail_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        self._detail_scroll.grid(row=3, column=1, sticky="nsew")
        self._detail_scroll.grid_columnconfigure(0, weight=1)

    def render(self) -> None:
        """Load FLM topics and saved video resources."""
        self._topics = self._video_service.list_all_topics()
        labels = ["General"]
        self._topic_label_to_id = {"General": None}
        for t in self._topics:
            lbl = f"M{t.module_order}.{t.order_index}: {t.title}"
            if len(lbl) > 36:
                lbl = f"{lbl[:33]}..."
            labels.append(lbl)
            self._topic_label_to_id[lbl] = t.id
        self._topic_menu.configure(values=labels)
        if self._topic_menu.get() not in self._topic_label_to_id:
            self._topic_menu.set("General")

        self._reload_library()

    def _reload_library(self) -> None:
        self._videos = self._video_service.list_videos()
        if self._selected_video_id is None and self._videos:
            self._selected_video_id = self._videos[0].id
        elif self._selected_video_id is not None and not any(
            v.id == self._selected_video_id for v in self._videos
        ):
            self._selected_video_id = self._videos[0].id if self._videos else None

        for child in self._left_scroll.winfo_children():
            child.destroy()

        row_idx = 0
        if self._search_results:
            ctk.CTkLabel(
                self._left_scroll,
                text=f"Discovered Tutorials ({len(self._search_results)})",
                font=theme.font_subheading(),
                text_color=theme.ACCENT_PRIMARY,
                anchor="w",
            ).grid(row=row_idx, column=0, sticky="w", padx=8, pady=(8, 4))
            row_idx += 1

            for res in self._search_results:
                rc = ctk.CTkFrame(
                    self._left_scroll, fg_color=theme.BG_SURFACE_ALT, corner_radius=8
                )
                rc.grid(row=row_idx, column=0, sticky="ew", padx=8, pady=(0, 6))
                rc.grid_columnconfigure(0, weight=1)
                ctk.CTkLabel(
                    rc,
                    text=res.title,
                    font=theme.font_small(),
                    text_color=theme.TEXT_PRIMARY,
                    wraplength=220,
                    justify="left",
                    anchor="w",
                ).grid(row=0, column=0, sticky="w", padx=8, pady=(6, 2))
                ctk.CTkButton(
                    rc,
                    text="Add to Library",
                    width=106,
                    height=24,
                    command=lambda r=res: self._save_search_result(r),
                ).grid(row=1, column=0, sticky="w", padx=8, pady=(0, 6))
                row_idx += 1

        ctk.CTkLabel(
            self._left_scroll,
            text=f"Saved Video Library ({len(self._videos)})",
            font=theme.font_subheading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=row_idx, column=0, sticky="w", padx=8, pady=(8, 6))
        row_idx += 1

        if not self._videos:
            ctk.CTkLabel(
                self._left_scroll,
                text="No saved videos yet. Search above or paste a YouTube URL.",
                font=theme.font_small(),
                text_color=theme.TEXT_SECONDARY,
                wraplength=220,
                justify="left",
            ).grid(row=row_idx, column=0, sticky="w", padx=8, pady=8)
        else:
            for vid in self._videos:
                is_sel = vid.id == self._selected_video_id
                card = ctk.CTkFrame(
                    self._left_scroll,
                    fg_color=theme.NAV_ACTIVE_BG if is_sel else theme.BG_SURFACE_ALT,
                    border_width=1,
                    border_color=theme.ACCENT_PRIMARY if is_sel else theme.BORDER_SUBTLE,
                    corner_radius=8,
                )
                card.grid(row=row_idx, column=0, sticky="ew", padx=8, pady=(0, 6))
                card.grid_columnconfigure(0, weight=1)

                top = ctk.CTkFrame(card, fg_color="transparent")
                top.grid(row=0, column=0, sticky="ew", padx=8, pady=(6, 2))
                top.grid_columnconfigure(0, weight=1)
                ctk.CTkLabel(
                    top,
                    text=f"#{vid.folder_tag}",
                    font=theme.font_small(),
                    text_color=theme.ACCENT_PRIMARY,
                ).grid(row=0, column=0, sticky="w")
                StatusBadge(
                    top,
                    "Watched" if vid.is_watched else "Unwatched",
                    variant="completed" if vid.is_watched else "not_started",
                ).grid(row=0, column=1, sticky="e")

                ctk.CTkLabel(
                    card,
                    text=vid.title,
                    font=theme.font_small(),
                    text_color=theme.TEXT_PRIMARY,
                    wraplength=220,
                    justify="left",
                    anchor="w",
                ).grid(row=1, column=0, sticky="w", padx=8, pady=(0, 6))

                ctk.CTkButton(
                    card,
                    text="Selected" if is_sel else "Open",
                    width=84,
                    height=24,
                    command=lambda vid_id=vid.id: self._select_video(vid_id),
                ).grid(row=2, column=0, sticky="w", padx=8, pady=(0, 6))
                row_idx += 1

        self._render_detail()

    def _render_detail(self) -> None:
        for child in self._detail_scroll.winfo_children():
            child.destroy()

        selected = next(
            (v for v in self._videos if v.id == self._selected_video_id),
            None,
        )
        if selected is None:
            ctk.CTkLabel(
                self._detail_scroll,
                text="Select a saved video to view transcript and generate AI study notes.",
                font=theme.font_body(),
                text_color=theme.TEXT_SECONDARY,
                wraplength=380,
                justify="left",
            ).grid(row=0, column=0, padx=14, pady=20, sticky="w")
            return

        ctk.CTkLabel(
            self._detail_scroll,
            text=selected.title,
            font=theme.font_heading(),
            text_color=theme.TEXT_PRIMARY,
            wraplength=420,
            justify="left",
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 2))

        ctk.CTkLabel(
            self._detail_scroll,
            text=f"{selected.channel or 'YouTube'}  ·  {selected.url}",
            font=theme.font_small(),
            text_color=theme.TEXT_SECONDARY,
            wraplength=420,
            justify="left",
            anchor="w",
        ).grid(row=1, column=0, sticky="w", padx=14, pady=(0, 8))

        btns = ctk.CTkFrame(self._detail_scroll, fg_color="transparent")
        btns.grid(row=2, column=0, sticky="w", padx=14, pady=(0, 10))

        ctk.CTkButton(
            btns,
            text="Unwatched" if selected.is_watched else "Watched",
            width=84,
            height=28,
            command=lambda v=selected: self._toggle_watched(v),
        ).pack(side="left", padx=(0, 5))

        ctk.CTkButton(
            btns,
            text="Transcript",
            width=86,
            height=28,
            command=lambda vid=selected.id: self._handle_fetch_transcript(vid),
        ).pack(side="left", padx=(0, 5))

        ctk.CTkButton(
            btns,
            text="Summarize",
            width=86,
            height=28,
            command=lambda vid=selected.id: self._handle_summarize(vid),
        ).pack(side="left", padx=(0, 5))

        ctk.CTkButton(
            btns,
            text="Save Note",
            width=84,
            height=28,
            fg_color="transparent",
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            command=lambda vid=selected.id: self._handle_save_to_notes(vid),
        ).pack(side="left", padx=(0, 5))

        ctk.CTkButton(
            btns,
            text="Open",
            width=64,
            height=28,
            fg_color="transparent",
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            command=lambda url=selected.url: self._open_video_in_browser(url),
        ).pack(side="left")

        ctk.CTkLabel(
            self._detail_scroll,
            text=f"Transcript ({selected.transcript_status.value}):",
            font=theme.font_subheading(),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=3, column=0, sticky="w", padx=14, pady=(4, 4))

        self._transcript_box = ctk.CTkTextbox(
            self._detail_scroll, height=130, font=theme.font_small()
        )
        self._transcript_box.grid(row=4, column=0, sticky="ew", padx=14, pady=(0, 6))
        if selected.transcript_text:
            self._transcript_box.insert("1.0", selected.transcript_text)

        t_actions = ctk.CTkFrame(self._detail_scroll, fg_color="transparent")
        t_actions.grid(row=5, column=0, sticky="w", padx=14, pady=(0, 10))
        ctk.CTkButton(
            t_actions,
            text="Save Edited Transcript",
            width=150,
            height=26,
            fg_color="transparent",
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            command=lambda vid=selected.id: self._handle_save_manual_transcript(vid),
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            t_actions,
            text="Delete Video",
            width=96,
            height=26,
            fg_color="transparent",
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            command=lambda vid=selected.id: self._handle_delete_video(vid),
        ).pack(side="left")

        if selected.ai_summary_markdown.strip():
            ctk.CTkLabel(
                self._detail_scroll,
                text="AI Study Summary",
                font=theme.font_subheading(),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            ).grid(row=6, column=0, sticky="w", padx=14, pady=(4, 4))

            MarkdownViewer(
                self._detail_scroll,
                selected.ai_summary_markdown,
                surface_pair=theme.BG_SURFACE,
                wrap_width=400,
            ).grid(row=7, column=0, sticky="ew", padx=14, pady=(0, 12))

    def _select_video(self, video_id: int) -> None:
        self._selected_video_id = video_id
        self._reload_library()

    def _save_search_result(self, res: YouTubeSearchResult) -> None:
        topic_id = self._topic_label_to_id.get(self._topic_menu.get())
        folder = self._folder_entry.get().strip() or "general"
        saved = self._video_service.save_video(
            res.url,
            topic_id=topic_id,
            folder_tag=folder,
            title=res.title,
            channel=res.channel,
        )
        self._selected_video_id = saved.id
        self._reload_library()
        self._on_banner(f"Saved tutorial: {saved.title}", "info")

    def _handle_save_url(self) -> None:
        raw = self._url_entry.get().strip()
        if not raw:
            self._on_banner("Paste a YouTube URL or 11-character video ID first.", "info")
            return
        topic_id = self._topic_label_to_id.get(self._topic_menu.get())
        folder = self._folder_entry.get().strip() or "general"
        try:
            saved = self._video_service.save_video(raw, topic_id=topic_id, folder_tag=folder)
            self._url_entry.delete(0, "end")
            self._selected_video_id = saved.id
            self._reload_library()
            self._on_banner(f"Saved video: {saved.title}", "info")
        except LearnMateError as exc:
            self._on_banner(str(exc), "error")

    def _toggle_watched(self, vid: VideoResourceRecord) -> None:
        self._video_service.set_watched(vid.id, not vid.is_watched)
        self._reload_library()

    def _handle_save_manual_transcript(self, video_id: int) -> None:
        text = self._transcript_box.get("1.0", "end-1c")
        self._video_service.save_manual_transcript(video_id, text)
        self._reload_library()
        self._on_banner("Transcript saved.", "info")

    def _handle_save_to_notes(self, video_id: int) -> None:
        try:
            note = self._video_service.save_summary_to_notes(video_id)
            self._on_banner(f"Saved video notes: {note.title}", "info")
        except LearnMateError as exc:
            self._on_banner(str(exc), "error")

    def _handle_delete_video(self, video_id: int) -> None:
        self._video_service.delete_video(video_id)
        if self._selected_video_id == video_id:
            self._selected_video_id = None
        self._reload_library()
        self._on_banner("Video removed from library.", "info")

    def _run_async(self, task_fn: Callable[[], tuple[str, object]]) -> None:
        if self._is_busy:
            return
        self._is_busy = True

        def worker() -> None:
            try:
                self._work_queue.put(task_fn())
            except Exception as exc:
                self._work_queue.put(("error", str(exc)))

        threading.Thread(target=worker, daemon=True).start()
        self.after(60, self._poll_queue)

    def _poll_queue(self) -> None:
        if not self.winfo_exists():
            return
        try:
            kind, payload = self._work_queue.get_nowait()
        except queue.Empty:
            if self._is_busy:
                self.after(60, self._poll_queue)
            return

        self._is_busy = False
        if kind == "error":
            self._on_banner(str(payload), "error")
        elif kind == "search":
            results = payload if isinstance(payload, list) else []
            self._search_results = results
            self._reload_library()
            self._on_banner(f"Found {len(results)} YouTube tutorial(s).", "info")
        elif kind == "transcript":
            self._reload_library()
            self._on_banner("Transcript updated.", "info")
        elif kind == "summary":
            self._reload_library()
            self._on_banner("Video summary generated.", "info")

    def _handle_browser_search(self) -> None:
        query = self._search_entry.get().strip()
        if not query:
            label = self._topic_menu.get()
            query = label if label != "General" else "AI Engineering Python"
        search_url = (
            "https://www.youtube.com/results?"
            + urllib.parse.urlencode({"search_query": query})
        )
        webbrowser.open(search_url)
        self._on_banner("Opened YouTube search in your default browser.", "info")

    def _open_video_in_browser(self, url: str) -> None:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in {"https", "http"}:
            self._on_banner("Blocked invalid video URL scheme.", "error")
            return
        webbrowser.open(url)

    def _handle_discover(self) -> None:
        query = self._search_entry.get().strip()
        topic_id = self._topic_label_to_id.get(self._topic_menu.get())
        if not query and topic_id is None:
            self._on_banner("Select an FLM topic or enter a search query.", "info")
            return

        def task() -> tuple[str, object]:
            if query:
                return ("search", self._video_service.search(query))
            return ("search", self._video_service.discover_for_topic(topic_id))  # type: ignore[arg-type]

        self._run_async(task)

    def _handle_fetch_transcript(self, video_id: int) -> None:
        self._run_async(lambda: ("transcript", self._video_service.fetch_transcript(video_id)))

    def _handle_summarize(self, video_id: int) -> None:
        self._run_async(lambda: ("summary", self._video_service.summarize_video(video_id, use_ai=True)))
