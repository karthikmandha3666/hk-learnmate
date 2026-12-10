"""FLM syllabus PDF inspection, extraction, and validation helpers."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pypdf import PdfReader

from learnmate.core.exceptions import LearnMateError

EXPECTED_PDF_CANDIDATES = (
    "docs/reference/FLM_AI_Mastery_Syllabus.pdf",
    "docs/reference/AI_Mastery__From_Python_to_Agentic_AI__by_FLM_Dec_2026_Syllabus (1).pdf",
)

COURSE_NAME = "FLM's AI Mastery (From Python to Agentic AI) Course"


class CurriculumError(LearnMateError):
    """Raised when syllabus data is missing, invalid, or mismatched."""


@dataclass(frozen=True, slots=True)
class ExtractedModuleBlock:
    """Raw module block parsed directly from the FLM syllabus PDF."""

    module_number: int
    title: str
    raw_text: str
    live_practical: str
    assignment: str
    tools: str


def find_syllabus_pdf(base_dir: Path) -> Path | None:
    """Locate the official FLM syllabus PDF inside ``docs/reference``."""
    for rel in EXPECTED_PDF_CANDIDATES:
        candidate = (base_dir / rel).resolve()
        if candidate.is_file():
            return candidate

    ref_dir = base_dir / "docs" / "reference"
    if ref_dir.is_dir():
        matches = sorted(ref_dir.glob("*FLM*Syllabus*.pdf"))
        if matches:
            return matches[0].resolve()
    return None


def _normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _extract_section(block_text: str, label: str, next_labels: tuple[str, ...]) -> str:
    """Extract a labeled block (LIVE PRACTICAL, ASSIGNMENT, TOOLS) from page text."""
    next_pattern = "|".join(re.escape(item) for item in next_labels)
    pattern = re.compile(
        rf"{re.escape(label)}\s*:\s*(.+?)(?=(?:{next_pattern})\s*:|$)",
        flags=re.DOTALL,
    )
    match = pattern.search(block_text)
    if not match:
        return ""
    return _normalize_whitespace(match.group(1))


def extract_modules_from_pdf(pdf_path: Path) -> list[ExtractedModuleBlock]:
    """Parse all 16 module pages from the FLM syllabus PDF."""
    if not pdf_path.is_file():
        raise CurriculumError(f"FLM syllabus PDF not found: {pdf_path}")

    try:
        reader = PdfReader(str(pdf_path))
    except Exception as exc:
        raise CurriculumError(f"Unable to read syllabus PDF '{pdf_path}': {exc}") from exc

    module_blocks: list[ExtractedModuleBlock] = []
    module_header_re = re.compile(r"^MODULE\s+(\d+)\s*:\s*(.*)$")
    known_labels = ("LIVE PRACTICAL", "ASSIGNMENT", "FINAL CAPSTONE", "TOOLS")

    for page in reader.pages:
        text = page.extract_text() or ""
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        header_idx = next(
            (i for i, line in enumerate(lines) if module_header_re.match(line)),
            None,
        )
        if header_idx is None:
            continue

        header_match = module_header_re.match(lines[header_idx])
        if header_match is None:
            continue

        module_num = int(header_match.group(1))
        title_parts: list[str] = []
        inline_title = header_match.group(2).strip()
        if inline_title:
            title_parts.append(inline_title)
            cursor = header_idx + 1
        else:
            cursor = header_idx + 1
            if cursor < len(lines):
                title_parts.append(lines[cursor])
                cursor += 1

        while title_parts and title_parts[-1].endswith(("&", ",")) and cursor < len(lines):
            title_parts.append(lines[cursor])
            cursor += 1

        title = _normalize_whitespace(" ".join(title_parts))
        live_practical = _extract_section(text, "LIVE PRACTICAL", known_labels)
        assignment = _extract_section(text, "ASSIGNMENT", known_labels)
        if not assignment:
            final_capstone = _extract_section(text, "FINAL CAPSTONE", known_labels)
            if final_capstone:
                assignment = f"FINAL CAPSTONE: {final_capstone}"
        tools = _extract_section(text, "TOOLS", known_labels)

        module_blocks.append(
            ExtractedModuleBlock(
                module_number=module_num,
                title=title,
                raw_text=text,
                live_practical=live_practical,
                assignment=assignment,
                tools=tools,
            )
        )

    module_blocks.sort(key=lambda m: m.module_number)
    return module_blocks


def load_curriculum_json(json_path: Path) -> dict[str, Any]:
    """Load and validate the structured FLM curriculum JSON file."""
    if not json_path.is_file():
        raise CurriculumError(f"Curriculum JSON file not found: {json_path}")

    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CurriculumError(f"Invalid curriculum JSON: {exc}") from exc

    modules = data.get("modules")
    if not isinstance(modules, list) or len(modules) != 16:
        raise CurriculumError(
            f"Curriculum must define exactly 16 modules; found "
            f"{len(modules) if isinstance(modules, list) else 'invalid'}."
        )

    expected_numbers = list(range(1, 17))
    actual_numbers = [m.get("order_index") for m in modules]
    if actual_numbers != expected_numbers:
        raise CurriculumError(
            f"Module order indices must be 1..16; got {actual_numbers}."
        )

    for module in modules:
        topics = module.get("topics")
        if not isinstance(topics, list) or not topics:
            raise CurriculumError(
                f"Module {module.get('order_index')} has no topics."
            )
        topic_orders = [t.get("order_index") for t in topics]
        if topic_orders != list(range(1, len(topics) + 1)):
            raise CurriculumError(
                f"Module {module.get('order_index')} topic order_index must be sequential 1..N."
            )

    return data


def validate_curriculum_against_pdf(
    curriculum_data: dict[str, Any],
    pdf_path: Path,
) -> None:
    """Verify that curriculum JSON preserves all 16 PDF module titles and syllabus items."""
    pdf_modules = extract_modules_from_pdf(pdf_path)
    if len(pdf_modules) != 16:
        raise CurriculumError(
            f"Expected 16 modules in PDF '{pdf_path}', found {len(pdf_modules)}."
        )

    pdf_by_num = {m.module_number: m for m in pdf_modules}
    for mod in curriculum_data["modules"]:
        num = int(mod["order_index"])
        pdf_mod = pdf_by_num.get(num)
        if pdf_mod is None:
            raise CurriculumError(f"Module {num} missing from PDF.")
        if mod["title"] != pdf_mod.title:
            raise CurriculumError(
                f"Module {num} title mismatch: JSON='{mod['title']}' vs PDF='{pdf_mod.title}'."
            )

        normalized_pdf = _normalize_whitespace(pdf_mod.raw_text).lower()
        compact_pdf = normalized_pdf.replace("- ", "-")
        nospace_pdf = compact_pdf.replace(" ", "")
        for item in mod.get("syllabus_items", []):
            norm_item = _normalize_whitespace(item).lower()
            nospace_item = norm_item.replace(" ", "")
            if (
                norm_item not in normalized_pdf
                and norm_item not in compact_pdf
                and nospace_item not in nospace_pdf
            ):
                raise CurriculumError(
                    f"Module {num} syllabus item '{item}' not found in PDF text."
                )
