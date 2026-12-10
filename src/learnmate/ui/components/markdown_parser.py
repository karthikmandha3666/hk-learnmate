"""Lightweight pure-Python Markdown parser for Lesson View rendering."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class InlineSpan:
    """Formatted inline text run."""

    text: str
    bold: bool = False
    italic: bool = False
    code: bool = False


@dataclass(frozen=True, slots=True)
class HeadingBlock:
    """Markdown heading block (H1–H6)."""

    level: int
    spans: tuple[InlineSpan, ...]


@dataclass(frozen=True, slots=True)
class ParagraphBlock:
    """Regular text paragraph."""

    spans: tuple[InlineSpan, ...]


@dataclass(frozen=True, slots=True)
class ListItem:
    """Single item in an ordered or unordered list."""

    marker: str
    spans: tuple[InlineSpan, ...]


@dataclass(frozen=True, slots=True)
class ListBlock:
    """Grouped bulleted or numbered list."""

    ordered: bool
    items: tuple[ListItem, ...]


@dataclass(frozen=True, slots=True)
class CodeBlock:
    """Fenced code block."""

    language: str
    code: str


MarkdownBlock = HeadingBlock | ParagraphBlock | ListBlock | CodeBlock

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
_FENCE_RE = re.compile(r"^```([A-Za-z0-9_+\-]*)\s*$")
_BULLET_RE = re.compile(r"^\s*[-*]\s+(.*)$")
_NUMBERED_RE = re.compile(r"^\s*(\d+\.)\s+(.*)$")

_INLINE_TOKEN_RE = re.compile(
    r"(`[^`]+`"
    r"|\*\*\*[^*]+\*\*\*"
    r"|___[^_]+___"
    r"|\*\*[^*]+\*\*"
    r"|__[^_]+__"
    r"|\*[^*\n]+\*"
    r"|(?<![A-Za-z0-9])_[^_\n]+_(?![A-Za-z0-9]))"
)


def parse_inline_spans(text: str) -> tuple[InlineSpan, ...]:
    """Parse inline bold, italic, bold-italic, and inline-code spans without raw markers."""
    spans: list[InlineSpan] = []
    pos = 0

    for match in _INLINE_TOKEN_RE.finditer(text):
        start, end = match.span()
        if start > pos:
            spans.append(InlineSpan(text=text[pos:start]))

        token = match.group(0)
        if token.startswith("`") and token.endswith("`") and len(token) >= 2:
            spans.append(InlineSpan(text=token[1:-1], code=True))
        elif (token.startswith("***") and token.endswith("***")) or (
            token.startswith("___") and token.endswith("___")
        ):
            spans.append(InlineSpan(text=token[3:-3], bold=True, italic=True))
        elif (token.startswith("**") and token.endswith("**")) or (
            token.startswith("__") and token.endswith("__")
        ):
            spans.append(InlineSpan(text=token[2:-2], bold=True))
        elif (token.startswith("*") and token.endswith("*")) or (
            token.startswith("_") and token.endswith("_")
        ):
            spans.append(InlineSpan(text=token[1:-1], italic=True))
        else:
            spans.append(InlineSpan(text=token))
        pos = end

    if pos < len(text):
        spans.append(InlineSpan(text=text[pos:]))

    return tuple(spans) if spans else (InlineSpan(text=""),)


def parse_markdown(markdown_text: str) -> list[MarkdownBlock]:
    """Parse Markdown into structured blocks without leaving raw syntax tokens."""
    lines = markdown_text.splitlines()
    blocks: list[MarkdownBlock] = []
    i = 0

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        fence_match = _FENCE_RE.match(stripped)
        if fence_match:
            lang = fence_match.group(1).strip()
            code_lines: list[str] = []
            i += 1
            while i < len(lines):
                if lines[i].strip().startswith("```"):
                    i += 1
                    break
                code_lines.append(lines[i])
                i += 1
            blocks.append(CodeBlock(language=lang, code="\n".join(code_lines)))
            continue

        heading_match = _HEADING_RE.match(stripped)
        if heading_match:
            level = len(heading_match.group(1))
            content = heading_match.group(2).strip()
            blocks.append(
                HeadingBlock(level=level, spans=parse_inline_spans(content))
            )
            i += 1
            continue

        if _BULLET_RE.match(line):
            items: list[ListItem] = []
            while i < len(lines):
                b_match = _BULLET_RE.match(lines[i])
                if not b_match:
                    break
                items.append(
                    ListItem(marker="•", spans=parse_inline_spans(b_match.group(1).strip()))
                )
                i += 1
            blocks.append(ListBlock(ordered=False, items=tuple(items)))
            continue

        if _NUMBERED_RE.match(line):
            items = []
            while i < len(lines):
                n_match = _NUMBERED_RE.match(lines[i])
                if not n_match:
                    break
                items.append(
                    ListItem(
                        marker=n_match.group(1),
                        spans=parse_inline_spans(n_match.group(2).strip()),
                    )
                )
                i += 1
            blocks.append(ListBlock(ordered=True, items=tuple(items)))
            continue

        para_lines: list[str] = []
        while i < len(lines):
            cur = lines[i]
            cur_stripped = cur.strip()
            if (
                not cur_stripped
                or _FENCE_RE.match(cur_stripped)
                or _HEADING_RE.match(cur_stripped)
                or _BULLET_RE.match(cur)
                or _NUMBERED_RE.match(cur)
            ):
                break
            para_lines.append(cur_stripped)
            i += 1
        blocks.append(ParagraphBlock(spans=parse_inline_spans(" ".join(para_lines))))

    return blocks
