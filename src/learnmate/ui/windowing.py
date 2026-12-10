"""High-DPI aware window geometry helpers for HK LearnMate."""

from __future__ import annotations

import ctypes
import sys
from dataclasses import dataclass

import customtkinter as ctk

DEFAULT_WIDTH = 1280
DEFAULT_HEIGHT = 800
DEFAULT_MIN_WIDTH = 1024
DEFAULT_MIN_HEIGHT = 680
TITLE_BAR_ALLOWANCE = 40
SIDE_MARGIN = 24


@dataclass(frozen=True, slots=True)
class WindowGeometry:
    """Resolved initial and minimum window dimensions in logical pixels."""

    width: int
    height: int
    min_width: int
    min_height: int
    x: int
    y: int


def get_logical_work_area(window: ctk.CTk) -> tuple[int, int, int, int]:
    """Return usable desktop ``(x, y, width, height)`` in logical pixels excluding taskbar."""
    window.update_idletasks()
    screen_w = max(640, int(window.winfo_screenwidth()))
    screen_h = max(480, int(window.winfo_screenheight()))

    try:
        scaling = float(ctk.ScalingTracker.get_window_scaling(window))
        if scaling <= 0:
            scaling = 1.0
    except Exception:
        scaling = 1.0

    if sys.platform == "win32":
        try:
            import ctypes.wintypes

            rect = ctypes.wintypes.RECT()
            ok = ctypes.windll.user32.SystemParametersInfoW(
                48, 0, ctypes.byref(rect), 0
            )
            if ok:
                work_x = int(rect.left / scaling)
                work_y = int(rect.top / scaling)
                work_w = int((rect.right - rect.left) / scaling)
                work_h = int((rect.bottom - rect.top) / scaling)
                if work_w >= 640 and work_h >= 400:
                    return work_x, work_y, work_w, work_h
        except Exception:
            pass

    return 0, 0, screen_w, max(400, screen_h - 48)


def compute_window_geometry(
    work_x: int,
    work_y: int,
    work_w: int,
    work_h: int,
    *,
    preferred_width: int = DEFAULT_WIDTH,
    preferred_height: int = DEFAULT_HEIGHT,
    min_width: int = DEFAULT_MIN_WIDTH,
    min_height: int = DEFAULT_MIN_HEIGHT,
) -> WindowGeometry:
    """Calculate a centered window size that fits inside the usable work area."""
    max_client_w = max(640, work_w - SIDE_MARGIN)
    max_client_h = max(420, work_h - TITLE_BAR_ALLOWANCE)

    width = min(preferred_width, max_client_w)
    height = min(preferred_height, max_client_h)

    resolved_min_w = min(min_width, width)
    resolved_min_h = min(min_height, height)

    x = work_x + max(0, (work_w - width) // 2)
    y = work_y + max(0, (work_h - (height + TITLE_BAR_ALLOWANCE)) // 2)

    return WindowGeometry(
        width=width,
        height=height,
        min_width=resolved_min_w,
        min_height=resolved_min_h,
        x=x,
        y=y,
    )
