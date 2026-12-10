"""Application logging configuration with console and rotating file handlers."""

from __future__ import annotations

import logging
import re
from logging.handlers import RotatingFileHandler

from learnmate.config import AppConfig

LOGGER_NAME = "learnmate"
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_SENSITIVE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(
            r"(?i)\b(api[_-]?key|token|secret|password|passwd|auth)\b(\s*[:=]\s*)([^\s,;]+)"
        ),
        r"\1\2[REDACTED]",
    ),
    (
        re.compile(r"(?i)\b(Bearer\s+)([A-Za-z0-9._\-]+)"),
        r"\1[REDACTED]",
    ),
    (
        re.compile(r"\bsk-[A-Za-z0-9]{8,}\b"),
        "[REDACTED]",
    ),
)


def redact_sensitive_text(text: str) -> str:
    """Mask common credential patterns in log text."""
    sanitized = text
    for pattern, replacement in _SENSITIVE_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


class SensitiveDataFilter(logging.Filter):
    """Logging filter that prevents accidental credential leakage."""

    def filter(self, record: logging.LogRecord) -> bool:
        rendered = record.getMessage()
        sanitized = redact_sensitive_text(rendered)
        if sanitized != rendered:
            record.msg = sanitized
            record.args = ()
        return True


def shutdown_logging(logger_name: str = LOGGER_NAME) -> None:
    """Flush and close all handlers attached to the application logger."""
    logger = logging.getLogger(logger_name)
    for handler in list(logger.handlers):
        handler.flush()
        handler.close()
        logger.removeHandler(handler)


def configure_logging(
    config: AppConfig,
    *,
    force: bool = False,
) -> logging.Logger:
    """Configure console and rotating file logging for HK LearnMate."""
    logger = logging.getLogger(LOGGER_NAME)
    level = getattr(logging, config.log_level, logging.INFO)
    logger.setLevel(level)
    logger.propagate = False

    if logger.handlers and not force:
        return logger

    if force:
        shutdown_logging(LOGGER_NAME)

    config.log_dir.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter(fmt=LOG_FORMAT, datefmt=DATE_FORMAT)
    sensitive_filter = SensitiveDataFilter()

    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(sensitive_filter)

    file_handler = RotatingFileHandler(
        filename=config.log_file_path,
        maxBytes=config.log_max_bytes,
        backupCount=config.log_backup_count,
        encoding="utf-8",
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    file_handler.addFilter(sensitive_filter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger
