"""Rich CustomTkinter Markdown renderer without raw Markdown syntax."""

from __future__ import annotations

import math
import tkinter as tk
import tkinter.font as tkfont

import customtkinter as ctk

from learnmate.ui import theme
from learnmate.ui.components.markdown_parser import (
    CodeBlock,
    HeadingBlock,
    InlineSpan,
    ListBlock,
    ParagraphBlock,
    parse_markdown,
)


def _pick_color(pair: tuple[str, str], mode: str) -> str:
    return pair[0] if mode == "Light" else pair[1]


class _AutoSizedRichText(tk.Text):
    """Read-only tk.Text that expands vertically to fit all wrapped lines."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        *,
        bg_color: str,
        fg_color: str,
        code_bg: str,
        code_fg: str,
    ) -> None:
        super().__init__(
            master,
            wrap="word",
            borderwidth=0,
            highlightthickness=0,
            padx=0,
            pady=0,
            relief="flat",
            bg=bg_color,
            fg=fg_color,
            insertbackground=bg_color,
            selectbackground="#2563EB",
            selectforeground="#FFFFFF",
            cursor="arrow",
            takefocus=0,
            font=("Segoe UI", 10),
            height=1,
        )
        self.tag_configure("normal", font=("Segoe UI", 10))
        self.tag_configure("bold", font=("Segoe UI", 10, "bold"))
        self.tag_configure("italic", font=("Segoe UI", 10, "italic"))
        self.tag_configure("bold_italic", font=("Segoe UI", 10, "bold italic"))
        self.tag_configure(
            "inline_code",
            font=("Consolas", 10),
            background=code_bg,
            foreground=code_fg,
        )
        self.tag_configure(
            "list_item",
            lmargin1=4,
            lmargin2=20,
            spacing1=2,
            spacing3=5,
        )
        self.tag_configure("paragraph", spacing1=2, spacing3=4)
        self._base_linespace = max(
            1, int(tkfont.Font(font=("Segoe UI", 10)).metrics("linespace"))
        )

        self.bind("<Configure>", self._schedule_resize)
        # Forward mouse wheel scrolling cleanly to outer CTkScrollableFrame
        self.bind("<MouseWheel>", self._propagate_mousewheel)
        self.after(20, self.fit_height)

    def _propagate_mousewheel(self, event: tk.Event) -> str:  # type: ignore[type-arg]
        parent = self.master
        while parent is not None:
            if hasattr(parent, "_parent_canvas"):
                parent._parent_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
                return "break"
            parent = getattr(parent, "master", None)
        return ""

    def _schedule_resize(self, _event: tk.Event | None = None) -> None:  # type: ignore[type-arg]
        self.after_idle(self.fit_height)

    def fit_height(self) -> None:
        """Adjust widget line height using exact pixel height including spacing."""
        try:
            if self.winfo_width() <= 1:
                return
            ypixels_res = self.count("1.0", "end", "ypixels")
            if ypixels_res:
                ypixels = int(ypixels_res[0])
                lines = math.ceil(ypixels / self._base_linespace)
                self.configure(height=max(1, lines))
                return
            count = self.count("1.0", "end", "displaylines")
            lines = int(count[0]) if count else 1
            self.configure(height=max(1, lines))
        except tk.TclError:
            pass

    def apply_palette(
        self,
        *,
        bg_color: str,
        fg_color: str,
        code_bg: str,
        code_fg: str,
    ) -> None:
        """Update text and inline code colors on theme change."""
        self.configure(bg=bg_color, fg=fg_color, insertbackground=bg_color)
        self.tag_configure("inline_code", background=code_bg, foreground=code_fg)


class MarkdownViewer(ctk.CTkFrame):
    """Renders Markdown blocks cleanly into headings, rich paragraphs, lists, and code blocks."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        markdown_text: str,
        *,
        surface_pair: tuple[str, str] = theme.BG_SURFACE_ALT,
        wrap_width: int = 640,
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self._surface_pair = surface_pair
        self._wrap_width = wrap_width
        self._rich_widgets: list[_AutoSizedRichText] = []
        self.grid_columnconfigure(0, weight=1)
        self.set_markdown(markdown_text)

    def _current_palette(self) -> tuple[str, str, str, str]:
        mode = ctk.get_appearance_mode()
        bg = _pick_color(self._surface_pair, mode)
        fg = _pick_color(theme.TEXT_PRIMARY, mode)
        code_bg = "#E2E8F0" if mode == "Light" else "#1E293B"
        code_fg = "#0369A1" if mode == "Light" else "#7DD3FC"
        return bg, fg, code_bg, code_fg

    def _set_appearance_mode(self, mode_string: str) -> None:
        super()._set_appearance_mode(mode_string)
        bg, fg, code_bg, code_fg = self._current_palette()
        for widget in self._rich_widgets:
            widget.apply_palette(
                bg_color=bg,
                fg_color=fg,
                code_bg=code_bg,
                code_fg=code_fg,
            )

    def set_markdown(self, markdown_text: str) -> None:
        """Parse and render the supplied Markdown content."""
        for child in self.winfo_children():
            child.destroy()
        self._rich_widgets.clear()

        blocks = parse_markdown(markdown_text)
        bg, fg, code_bg, code_fg = self._current_palette()

        for row_idx, block in enumerate(blocks):
            if isinstance(block, HeadingBlock):
                text_str = "".join(span.text for span in block.spans)
                font_size = {1: 18, 2: 16, 3: 14}.get(block.level, 13)
                lbl = ctk.CTkLabel(
                    self,
                    text=text_str,
                    font=ctk.CTkFont(family="Segoe UI", size=font_size, weight="bold"),
                    text_color=theme.TEXT_PRIMARY,
                    anchor="w",
                    justify="left",
                    wraplength=self._wrap_width,
                )
                lbl.grid(
                    row=row_idx,
                    column=0,
                    sticky="ew",
                    pady=(8 if row_idx > 0 else 2, 4),
                )
            elif isinstance(block, CodeBlock):
                code_card = ctk.CTkFrame(
                    self,
                    fg_color=theme.BG_SURFACE,
                    border_width=1,
                    border_color=theme.BORDER_SUBTLE,
                    corner_radius=8,
                )
                code_card.grid(row=row_idx, column=0, sticky="ew", pady=(4, 8))
                code_card.grid_columnconfigure(0, weight=1)

                inner_row = 0
                if block.language:
                    ctk.CTkLabel(
                        code_card,
                        text=block.language.upper(),
                        font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
                        text_color=theme.ACCENT_PRIMARY,
                        anchor="w",
                    ).grid(row=0, column=0, sticky="w", padx=12, pady=(8, 0))
                    inner_row = 1

                ctk.CTkLabel(
                    code_card,
                    text=block.code,
                    font=ctk.CTkFont(family="Consolas", size=12),
                    text_color=theme.TEXT_PRIMARY,
                    anchor="w",
                    justify="left",
                    wraplength=max(240, self._wrap_width - 40),
                ).grid(
                    row=inner_row,
                    column=0,
                    sticky="ew",
                    padx=12,
                    pady=(6 if inner_row else 10, 10),
                )
            elif isinstance(block, (ParagraphBlock, ListBlock)):
                rich = _AutoSizedRichText(
                    self,
                    bg_color=bg,
                    fg_color=fg,
                    code_bg=code_bg,
                    code_fg=code_fg,
                )
                rich.grid(row=row_idx, column=0, sticky="ew", pady=(2, 6))
                self._populate_rich_text(rich, block)
                rich.configure(state="disabled")
                rich.fit_height()
                self._rich_widgets.append(rich)

    @staticmethod
    def _populate_rich_text(
        widget: _AutoSizedRichText,
        block: ParagraphBlock | ListBlock,
    ) -> None:
        if isinstance(block, ParagraphBlock):
            for span in block.spans:
                widget.insert("end", span.text, ("paragraph", _span_tag(span)))
        else:
            for idx, item in enumerate(block.items):
                if idx > 0:
                    widget.insert("end", "\n", ("list_item",))
                widget.insert("end", f"{item.marker}  ", ("list_item", "bold"))
                for span in item.spans:
                    widget.insert("end", span.text, ("list_item", _span_tag(span)))


def _span_tag(span: InlineSpan) -> str:
    if span.code:
        return "inline_code"
    if span.bold and span.italic:
        return "bold_italic"
    if span.bold:
        return "bold"
    if span.italic:
        return "italic"
    return "normal"
