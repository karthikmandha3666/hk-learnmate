"""Unit and validation tests for FLM syllabus extraction and verification."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from learnmate.db.curriculum_extractor import (
    CurriculumError,
    extract_modules_from_pdf,
    find_syllabus_pdf,
    load_curriculum_json,
    validate_curriculum_against_pdf,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_real_flm_pdf_and_json_match_all_16_modules() -> None:
    """Official FLM syllabus PDF and flm_syllabus.json match across all 16 modules."""
    pdf_path = find_syllabus_pdf(PROJECT_ROOT)
    assert pdf_path is not None and pdf_path.is_file()

    data = load_curriculum_json(PROJECT_ROOT / "data/curriculum/flm_syllabus.json")
    validate_curriculum_against_pdf(data, pdf_path)

    modules = data["modules"]
    assert len(modules) == 16
    assert [m["order_index"] for m in modules] == list(range(1, 17))
    assert modules[0]["title"] == "Python for AI Development"
    assert modules[14]["title"] == "Deployment(GCP), LLMOps & Observability"
    assert modules[15]["title"] == (
        "AI-Assisted Product Building, Capstone & Career Readiness"
    )

    for mod in modules:
        covered = {k for t in mod["topics"] for k in t["key_concepts"]}
        for item in mod["syllabus_items"]:
            assert item in covered


def test_extract_modules_missing_pdf_raises(tmp_path: Path) -> None:
    """Missing PDF raises CurriculumError."""
    with pytest.raises(CurriculumError, match="not found"):
        extract_modules_from_pdf(tmp_path / "missing.pdf")


def test_extract_modules_unreadable_pdf_raises(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Corrupt or unreadable PDF raises CurriculumError cleanly."""
    bad_pdf = tmp_path / "bad.pdf"
    bad_pdf.write_bytes(b"not a pdf")
    monkeypatch.setattr(
        "learnmate.db.curriculum_extractor.PdfReader",
        MagicMock(side_effect=RuntimeError("corrupt stream")),
    )
    with pytest.raises(CurriculumError, match="Unable to read syllabus PDF"):
        extract_modules_from_pdf(bad_pdf)


def test_load_curriculum_json_rejects_wrong_module_count(tmp_path: Path) -> None:
    """Curriculum JSON with fewer than 16 modules is rejected."""
    bad_json = tmp_path / "bad.json"
    bad_json.write_text(json.dumps({"modules": [{"order_index": 1, "topics": [{"order_index": 1}]}]}), encoding="utf-8")

    with pytest.raises(CurriculumError, match="exactly 16 modules"):
        load_curriculum_json(bad_json)
