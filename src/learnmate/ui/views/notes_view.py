"""Smart Notes view for organizing, editing, previewing, and exporting study notes."""

from __future__ import annotations

import queue
import threading
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from learnmate.core.exceptions import LearnMateError
from learnmate.core.models import (
    ModuleSummary,
    NoteRecord,
    NoteSourceType,
    TopicOverview,
)
from learnmate.services.notes_service import NotesService
from learnmate.ui import theme
from learnmate.ui.components.markdown_viewer import MarkdownViewer
from learnmate.ui.components.widgets import SectionHeader, StatusBadge

_SOURCE_FILTERS: tuple[tuple[str, NoteSourceType | None], ...] = (
    ("All Sources", None),
    ("Manual", NoteSourceType.MANUAL),
    ("Lesson", NoteSourceType.LESSON),
    ("AI Tutor", NoteSourceType.TUTOR),
    ("Video", NoteSourceType.VIDEO),
)
_SOURCE_MAP = dict(_SOURCE_FILTERS)


class SmartNotesView(ctk.CTkFrame):
    """Manage, edit, preview, and export Markdown study notes by module and topic."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        *,
        notes_service: NotesService,
        on_banner: Callable[[str, str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self._notes_service = notes_service
        self._on_banner = on_banner

        self._modules: list[ModuleSummary] = []
        self._topics: list[TopicOverview] = []
        self._notes: list[NoteRecord] = []
        self._selected_note_id: int | None = None
        self._preview_mode = False
        self._gen_queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self._is_generating = False

        self._filter_mod_label_to_id: dict[str, int | None] = {"All Modules": None}
        self._editor_mod_label_to_id: dict[str, int | None] = {"General (No Module)": None}
        self._editor_mod_id_to_label: dict[int | None, str] = {None: "General (No Module)"}
        self._editor_topic_label_to_id: dict[str, int | None] = {"None": None}
        self._editor_topic_id_to_label: dict[int | None, str] = {None: "None"}

        self.grid_columnconfigure(0, weight=4, uniform="notes")
        self.grid_columnconfigure(1, weight=7, uniform="notes")
        self.grid_rowconfigure(2, weight=1)

        self._build_header()
        self._build_filters()
        self._build_panes()

    def _build_header(self) -> None:
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        top.grid_columnconfigure(0, weight=1)

        SectionHeader(
            top,
            title="Smart Notes",
            subtitle="Capture notes from lessons or AI Tutor chats, organize by module/topic, and export Markdown.",
            subtitle_wraplength=340,
        ).grid(row=0, column=0, sticky="w", padx=(0, 8))

        actions = ctk.CTkFrame(top, fg_color="transparent")
        actions.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            actions,
            text="+ New Note",
            width=96,
            height=30,
            command=self._handle_new_note,
        ).pack(side="left", padx=(0, 6))

        self._ai_note_btn = ctk.CTkButton(
            actions,
            text="Generate Topic Note (AI)",
            width=162,
            height=30,
            command=self._handle_generate_topic_note,
        )
        self._ai_note_btn.pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            actions,
            text="Export All (.md)",
            width=116,
            height=30,
            fg_color="transparent",
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            command=self._handle_export_all,
        ).pack(side="left")

    def _build_filters(self) -> None:
        bar = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        bar.grid_columnconfigure(2, weight=1)

        self._filter_module_menu = ctk.CTkOptionMenu(
            bar,
            values=["All Modules"],
            width=200,
            command=lambda _v: self._reload_notes_list(),
        )
        self._filter_module_menu.grid(row=0, column=0, padx=(10, 8), pady=8, sticky="w")

        self._filter_source_menu = ctk.CTkOptionMenu(
            bar,
            values=[lbl for lbl, _ in _SOURCE_FILTERS],
            width=130,
            command=lambda _v: self._reload_notes_list(),
        )
        self._filter_source_menu.set("All Sources")
        self._filter_source_menu.grid(row=0, column=1, padx=(0, 8), pady=8, sticky="w")

        self._search_entry = ctk.CTkEntry(
            bar, placeholder_text="Search notes by title, content, or tags..."
        )
        self._search_entry.grid(row=0, column=2, padx=(0, 8), pady=8, sticky="ew")

        ctk.CTkButton(
            bar,
            text="Filter",
            width=74,
            height=28,
            command=self._reload_notes_list,
        ).grid(row=0, column=3, padx=(0, 10), pady=8, sticky="e")

    def _build_panes(self) -> None:
        # Left pane: Notes list
        self._list_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        self._list_scroll.grid(row=2, column=0, sticky="nsew", padx=(0, 10))
        self._list_scroll.grid_columnconfigure(0, weight=1)

        # Right pane: Note editor & preview
        editor = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            corner_radius=10,
        )
        editor.grid(row=2, column=1, sticky="nsew")
        editor.grid_columnconfigure(0, weight=1)
        editor.grid_rowconfigure(3, weight=1)

        meta1 = ctk.CTkFrame(editor, fg_color="transparent")
        meta1.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 6))
        meta1.grid_columnconfigure(0, weight=1)

        self._title_entry = ctk.CTkEntry(
            meta1, placeholder_text="Note title...", font=theme.font_subheading()
        )
        self._title_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self._mode_toggle = ctk.CTkSegmentedButton(
            meta1,
            values=["Edit", "Preview"],
            width=130,
            command=self._handle_view_mode_toggle,
        )
        self._mode_toggle.set("Edit")
        self._mode_toggle.grid(row=0, column=1, sticky="e")

        meta2 = ctk.CTkFrame(editor, fg_color="transparent")
        meta2.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 6))
        meta2.grid_columnconfigure(0, weight=1)
        meta2.grid_columnconfigure(1, weight=1)

        self._editor_module_menu = ctk.CTkOptionMenu(
            meta2, values=["General (No Module)"], width=180
        )
        self._editor_module_menu.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self._editor_topic_menu = ctk.CTkOptionMenu(
            meta2, values=["None"], width=180
        )
        self._editor_topic_menu.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        self._tags_entry = ctk.CTkEntry(
            editor, placeholder_text="Tags (comma-separated, e.g. python, module-1)"
        )
        self._tags_entry.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 8))

        # Body container holds either editor textbox or MarkdownViewer preview
        self._body_container = ctk.CTkFrame(editor, fg_color="transparent")
        self._body_container.grid(row=3, column=0, sticky="nsew", padx=12, pady=(0, 8))
        self._body_container.grid_columnconfigure(0, weight=1)
        self._body_container.grid_rowconfigure(0, weight=1)

        self._content_box = ctk.CTkTextbox(
            self._body_container, font=theme.font_body()
        )
        self._content_box.grid(row=0, column=0, sticky="nsew")

        self._preview_scroll = ctk.CTkScrollableFrame(
            self._body_container, fg_color=theme.BG_SURFACE_ALT, corner_radius=8
        )
        self._preview_scroll.grid_columnconfigure(0, weight=1)

        footer = ctk.CTkFrame(editor, fg_color="transparent")
        footer.grid(row=4, column=0, sticky="ew", padx=12, pady=(0, 12))

        ctk.CTkButton(
            footer,
            text="Save Note",
            width=106,
            height=30,
            command=self._handle_save_note,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            footer,
            text="Export .md",
            width=100,
            height=30,
            fg_color="transparent",
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            command=self._handle_export_single,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            footer,
            text="Delete",
            width=84,
            height=30,
            fg_color="transparent",
            border_width=1,
            border_color=theme.BORDER_SUBTLE,
            text_color=theme.TEXT_PRIMARY,
            command=self._handle_delete_note,
        ).pack(side="right")

    def render(self, *, select_note_id: int | None = None) -> None:
        """Reload modules, topics, and notes list from SQLite."""
        self._modules = self._notes_service.list_modules()
        self._topics = self._notes_service.list_topics()

        filter_mod_labels = ["All Modules"]
        self._filter_mod_label_to_id = {"All Modules": None}
        editor_mod_labels = ["General (No Module)"]
        self._editor_mod_label_to_id = {"General (No Module)": None}
        self._editor_mod_id_to_label = {None: "General (No Module)"}

        for mod in self._modules:
            short = f"M{mod.order_index}: {mod.title}"
            if len(short) > 36:
                short = f"{short[:33]}..."
            filter_mod_labels.append(short)
            self._filter_mod_label_to_id[short] = mod.id
            editor_mod_labels.append(short)
            self._editor_mod_label_to_id[short] = mod.id
            self._editor_mod_id_to_label[mod.id] = short

        self._filter_module_menu.configure(values=filter_mod_labels)
        if self._filter_module_menu.get() not in self._filter_mod_label_to_id:
            self._filter_module_menu.set("All Modules")
        self._editor_module_menu.configure(values=editor_mod_labels)

        topic_labels = ["None"]
        self._editor_topic_label_to_id = {"None": None}
        self._editor_topic_id_to_label = {None: "None"}
        for t in self._topics:
            lbl = f"M{t.module_order}.{t.order_index}: {t.title}"
            if len(lbl) > 36:
                lbl = f"{lbl[:33]}..."
            topic_labels.append(lbl)
            self._editor_topic_label_to_id[lbl] = t.id
            self._editor_topic_id_to_label[t.id] = lbl
        self._editor_topic_menu.configure(values=topic_labels)

        if select_note_id is not None:
            self._selected_note_id = select_note_id

        self._reload_notes_list()

    def _reload_notes_list(self) -> None:
        mod_id = self._filter_mod_label_to_id.get(self._filter_module_menu.get())
        src_type = _SOURCE_MAP.get(self._filter_source_menu.get())
        query = self._search_entry.get().strip()

        self._notes = self._notes_service.list_notes(
            module_id=mod_id,
            source_type=src_type,
            search_query=query,
        )
        if self._selected_note_id is None and self._notes:
            self._selected_note_id = self._notes[0].id
        elif self._selected_note_id is not None and not any(
            n.id == self._selected_note_id for n in self._notes
        ):
            self._selected_note_id = self._notes[0].id if self._notes else None

        for child in self._list_scroll.winfo_children():
            child.destroy()

        if not self._notes:
            ctk.CTkLabel(
                self._list_scroll,
                text="No notes found. Click '+ New Note' or save notes from a Lesson or AI Tutor chat.",
                font=theme.font_body(),
                text_color=theme.TEXT_SECONDARY,
                wraplength=240,
                justify="left",
            ).grid(row=0, column=0, padx=12, pady=18, sticky="w")
        else:
            for idx, note in enumerate(self._notes):
                is_sel = note.id == self._selected_note_id
                card = ctk.CTkFrame(
                    self._list_scroll,
                    fg_color=theme.NAV_ACTIVE_BG if is_sel else theme.BG_SURFACE_ALT,
                    border_width=1,
                    border_color=theme.ACCENT_PRIMARY if is_sel else theme.BORDER_SUBTLE,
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
                top.grid(row=0, column=0, sticky="ew", padx=10, pady=(8, 2))
                top.grid_columnconfigure(0, weight=1)

                mod_txt = (
                    f"Module {note.module_order}" if note.module_order is not None else "General"
                )
                ctk.CTkLabel(
                    top,
                    text=mod_txt,
                    font=theme.font_small(),
                    text_color=theme.ACCENT_PRIMARY,
                    anchor="w",
                ).grid(row=0, column=0, sticky="w")

                StatusBadge(
                    top,
                    note.source_type.value.title(),
                    variant="syllabus" if note.source_type == NoteSourceType.LESSON else "draft",
                ).grid(row=0, column=1, sticky="e")

                ctk.CTkLabel(
                    card,
                    text=note.title,
                    font=theme.font_subheading(),
                    text_color=theme.TEXT_PRIMARY,
                    anchor="w",
                    wraplength=220,
                    justify="left",
                ).grid(row=1, column=0, sticky="w", padx=10, pady=(0, 6))

                ctk.CTkButton(
                    card,
                    text="Selected" if is_sel else "Open Note",
                    width=96,
                    height=26,
                    command=lambda nid=note.id: self._select_note(nid),
                ).grid(row=2, column=0, sticky="w", padx=10, pady=(0, 8))

        selected = next(
            (n for n in self._notes if n.id == self._selected_note_id),
            None,
        )
        self._populate_editor(selected)

    def _populate_editor(self, note: NoteRecord | None) -> None:
        self._title_entry.delete(0, "end")
        self._tags_entry.delete(0, "end")
        self._content_box.delete("1.0", "end")

        if note is None:
            self._editor_module_menu.set("General (No Module)")
            self._editor_topic_menu.set("None")
        else:
            self._title_entry.insert(0, note.title)
            self._tags_entry.insert(0, note.tags)
            self._content_box.insert("1.0", note.content_markdown)
            self._editor_module_menu.set(
                self._editor_mod_id_to_label.get(note.module_id, "General (No Module)")
            )
            self._editor_topic_menu.set(
                self._editor_topic_id_to_label.get(note.topic_id, "None")
            )

        if self._preview_mode:
            self._render_preview()

    def _select_note(self, note_id: int) -> None:
        self._selected_note_id = note_id
        self._reload_notes_list()

    def _handle_new_note(self) -> None:
        self._selected_note_id = None
        self._preview_mode = False
        self._mode_toggle.set("Edit")
        self._show_editor_widget()
        self._populate_editor(None)

    def _handle_view_mode_toggle(self, label: str) -> None:
        self._preview_mode = label == "Preview"
        if self._preview_mode:
            self._render_preview()
            self._content_box.grid_forget()
            self._preview_scroll.grid(row=0, column=0, sticky="nsew")
        else:
            self._show_editor_widget()

    def _show_editor_widget(self) -> None:
        self._preview_scroll.grid_forget()
        self._content_box.grid(row=0, column=0, sticky="nsew")

    def _render_preview(self) -> None:
        for child in self._preview_scroll.winfo_children():
            child.destroy()
        md_text = self._content_box.get("1.0", "end-1c").strip() or "*Empty note.*"
        MarkdownViewer(
            self._preview_scroll,
            md_text,
            surface_pair=theme.BG_SURFACE_ALT,
            wrap_width=400,
        ).grid(row=0, column=0, sticky="ew", padx=10, pady=10)

    def _handle_save_note(self) -> None:
        title = self._title_entry.get().strip() or "Untitled Note"
        content = self._content_box.get("1.0", "end-1c")
        tags = self._tags_entry.get().strip()
        mod_id = self._editor_mod_label_to_id.get(self._editor_module_menu.get())
        topic_id = self._editor_topic_label_to_id.get(self._editor_topic_menu.get())

        try:
            if self._selected_note_id is None:
                created = self._notes_service.create_note(
                    title=title,
                    content_markdown=content,
                    module_id=mod_id,
                    topic_id=topic_id,
                    tags=tags,
                )
                self._selected_note_id = created.id
                # Reset filters if active filters would hide the newly created note
                self._filter_module_menu.set("All Modules")
                self._filter_source_menu.set("All Sources")
                self._search_entry.delete(0, "end")
                self._on_banner("Smart Note created.", "info")
            else:
                self._notes_service.update_note(
                    self._selected_note_id,
                    title=title,
                    content_markdown=content,
                    module_id=mod_id,
                    topic_id=topic_id,
                    tags=tags,
                )
                self._on_banner("Smart Note saved.", "info")
            self._reload_notes_list()
        except LearnMateError as exc:
            self._on_banner(str(exc), "error")

    def _handle_generate_topic_note(self) -> None:
        if self._is_generating:
            return
        topic_id = self._editor_topic_label_to_id.get(self._editor_topic_menu.get())
        if topic_id is None and self._topics:
            topic_id = self._topics[0].id
        if topic_id is None:
            self._on_banner("Select a topic in the editor dropdown first.", "info")
            return

        self._is_generating = True
        self._ai_note_btn.configure(state="disabled")

        def worker() -> None:
            try:
                note = self._notes_service.generate_note_from_lesson(topic_id, use_ai=True)
                self._gen_queue.put(("ok", note.id))
            except Exception as exc:
                self._gen_queue.put(("error", str(exc)))

        threading.Thread(target=worker, daemon=True).start()
        self.after(60, self._poll_generate_note)

    def _poll_generate_note(self) -> None:
        if not self.winfo_exists():
            return
        try:
            kind, payload = self._gen_queue.get_nowait()
        except queue.Empty:
            if self._is_generating:
                self.after(60, self._poll_generate_note)
            return

        self._is_generating = False
        self._ai_note_btn.configure(state="normal")
        if kind == "ok":
            self._selected_note_id = int(payload)  # type: ignore[arg-type]
            self._filter_module_menu.set("All Modules")
            self._filter_source_menu.set("All Sources")
            self._search_entry.delete(0, "end")
            self._reload_notes_list()
            self._on_banner("Topic note generated and saved to Smart Notes.", "info")
        else:
            self._on_banner(f"Note generation failed: {payload}", "error")

    def _handle_delete_note(self) -> None:
        if self._selected_note_id is None:
            self._on_banner("No note selected to delete.", "info")
            return
        self._notes_service.delete_note(self._selected_note_id)
        self._selected_note_id = None
        self._reload_notes_list()
        self._on_banner("Smart Note deleted.", "info")

    def export_selected_to(self, target_path: Path) -> Path:
        """Export currently selected note to a specified Markdown file path."""
        if self._selected_note_id is None:
            raise LearnMateError("Select or save a note before exporting.")
        return self._notes_service.export_note_markdown(
            self._selected_note_id, target_path
        )

    def _handle_export_single(self) -> None:
        if self._selected_note_id is None:
            self._on_banner("Select or save a note before exporting.", "info")
            return
        chosen = filedialog.asksaveasfilename(
            title="Export Smart Note as Markdown",
            defaultextension=".md",
            filetypes=[("Markdown files", "*.md"), ("All files", "*.*")],
            initialfile="smart_note.md",
        )
        if not chosen:
            return
        try:
            saved_path = self.export_selected_to(Path(chosen))
            self._on_banner(f"Exported note to {saved_path}", "info")
        except Exception as exc:
            self._on_banner(f"Export failed: {exc}", "error")

    def _handle_export_all(self) -> None:
        chosen = filedialog.asksaveasfilename(
            title="Export All Smart Notes as Markdown",
            defaultextension=".md",
            filetypes=[("Markdown files", "*.md"), ("All files", "*.*")],
            initialfile="hk_learnmate_notes.md",
        )
        if not chosen:
            return
        try:
            mod_id = self._filter_mod_label_to_id.get(self._filter_module_menu.get())
            saved_path, count = self._notes_service.export_notes_bundle(
                Path(chosen), module_id=mod_id
            )
            self._on_banner(f"Exported {count} notes to {saved_path}", "info")
        except Exception as exc:
            self._on_banner(f"Export failed: {exc}", "error")
