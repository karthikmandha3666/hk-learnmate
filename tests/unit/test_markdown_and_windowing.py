"""Unit tests for Markdown parsing and DPI-aware window geometry."""

from __future__ import annotations

from learnmate.ui.components.markdown_parser import (
    CodeBlock,
    HeadingBlock,
    ListBlock,
    ParagraphBlock,
    parse_inline_spans,
    parse_markdown,
)
from learnmate.ui.windowing import compute_window_geometry


def test_parse_inline_spans_strips_markers_and_keeps_snake_case() -> None:
    """Inline bold, italic, bold-italic, and inline code strip markers cleanly."""
    spans = parse_inline_spans(
        "Use **bold**, *italic*, ***both***, and `topic_progress` with my_var."
    )
    rendered = "".join(s.text for s in spans)
    assert rendered == "Use bold, italic, both, and topic_progress with my_var."
    assert "**" not in rendered
    assert "`" not in rendered

    bold_spans = [s for s in spans if s.bold and not s.italic]
    italic_spans = [s for s in spans if s.italic and not s.bold]
    both_spans = [s for s in spans if s.bold and s.italic]
    code_spans = [s for s in spans if s.code]

    assert [s.text for s in bold_spans] == ["bold"]
    assert [s.text for s in italic_spans] == ["italic"]
    assert [s.text for s in both_spans] == ["both"]
    assert [s.text for s in code_spans] == ["topic_progress"]


def test_parse_markdown_blocks_headings_lists_and_code() -> None:
    """Block parser handles headings, lists, paragraphs, and fenced code blocks."""
    sample = (
        "# Main Title\n"
        "### Draft Subheading\n\n"
        "Intro paragraph with *emphasis* and `x = 1`.\n\n"
        "- **First:** Bullet one\n"
        "- Bullet two\n\n"
        "1. Step one\n"
        "2. Step two\n\n"
        "```python\n"
        "def greet(name: str) -> str:\n"
        "    return f'Hello, {name}'\n"
        "```\n"
    )
    blocks = parse_markdown(sample)

    assert isinstance(blocks[0], HeadingBlock)
    assert blocks[0].level == 1
    assert blocks[0].spans[0].text == "Main Title"

    assert isinstance(blocks[1], HeadingBlock)
    assert blocks[1].level == 3
    assert blocks[1].spans[0].text == "Draft Subheading"

    assert isinstance(blocks[2], ParagraphBlock)
    assert "".join(s.text for s in blocks[2].spans) == "Intro paragraph with emphasis and x = 1."

    assert isinstance(blocks[3], ListBlock)
    assert blocks[3].ordered is False
    assert len(blocks[3].items) == 2

    assert isinstance(blocks[4], ListBlock)
    assert blocks[4].ordered is True
    assert [item.marker for item in blocks[4].items] == ["1.", "2."]

    assert isinstance(blocks[5], CodeBlock)
    assert blocks[5].language == "python"
    assert "def greet(name: str) -> str:" in blocks[5].code


def test_compute_window_geometry_respects_work_area_and_high_dpi() -> None:
    """Window geometry fits inside usable work area across standard and 150% DPI screens."""
    # Standard 1080p @ 100% (taskbar ~48px)
    standard = compute_window_geometry(0, 0, 1920, 1032)
    assert standard.width == 1280
    assert standard.height == 800
    assert standard.min_width == 1024
    assert standard.min_height == 680

    # 1080p @ 150% Windows DPI scaling (logical work area 1280x672)
    hidpi = compute_window_geometry(0, 0, 1280, 672)
    assert hidpi.width <= 1280
    assert hidpi.height + 40 <= 672
    assert hidpi.min_width == 1024
    assert hidpi.min_height <= hidpi.height
    assert hidpi.y >= 0
