"""Design tokens, typography, and color palettes for HK LearnMate."""

from __future__ import annotations

import customtkinter as ctk

# Color tuples follow CustomTkinter's (light_mode, dark_mode) convention.
BG_APP = ("#F1F5F9", "#0B1120")
BG_SIDEBAR = ("#FFFFFF", "#111827")
BG_SURFACE = ("#FFFFFF", "#1E293B")
BG_SURFACE_ALT = ("#E2E8F0", "#0F172A")
BORDER_SUBTLE = ("#CBD5E1", "#334155")

TEXT_PRIMARY = ("#0F172A", "#F8FAFC")
TEXT_SECONDARY = ("#475569", "#94A3B8")
TEXT_MUTED = ("#64748B", "#64748B")

ACCENT_PRIMARY = ("#0284C7", "#38BDF8")
ACCENT_HOVER = ("#0369A1", "#0EA5E9")
ACCENT_TEXT = ("#FFFFFF", "#082F49")

NAV_ACTIVE_BG = ("#E0F2FE", "#1E3A5F")
NAV_HOVER_BG = ("#F1F5F9", "#1F2937")

STATUS_COLORS: dict[str, tuple[tuple[str, str], tuple[str, str]]] = {
    "not_started": (("#E2E8F0", "#334155"), ("#334155", "#CBD5E1")),
    "in_progress": (("#FEF3C7", "#451A03"), ("#92400E", "#FCD34D")),
    "completed": (("#DCFCE7", "#052E16"), ("#166534", "#86EFAC")),
    "syllabus": (("#E0F2FE", "#0C4A6E"), ("#0369A1", "#7DD3FC")),
    "draft": (("#F3E8FF", "#3B0764"), ("#6B21A8", "#D8B4FE")),
    "error": (("#FEE2E2", "#450A0A"), ("#991B1B", "#FCA5A5")),
}


def font_title() -> ctk.CTkFont:
    """Primary page heading font."""
    return ctk.CTkFont(family="Segoe UI", size=22, weight="bold")


def font_heading() -> ctk.CTkFont:
    """Section heading font."""
    return ctk.CTkFont(family="Segoe UI", size=16, weight="bold")


def font_subheading() -> ctk.CTkFont:
    """Card title / subheading font."""
    return ctk.CTkFont(family="Segoe UI", size=14, weight="bold")


def font_body() -> ctk.CTkFont:
    """Standard body copy font."""
    return ctk.CTkFont(family="Segoe UI", size=13)


def font_small() -> ctk.CTkFont:
    """Secondary label and caption font."""
    return ctk.CTkFont(family="Segoe UI", size=12)


def font_metric() -> ctk.CTkFont:
    """Dashboard KPI figure font."""
    return ctk.CTkFont(family="Segoe UI", size=26, weight="bold")
