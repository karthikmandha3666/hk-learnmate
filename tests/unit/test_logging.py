"""Unit tests for application logging configuration and secret redaction."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from learnmate.config import AppConfig
from learnmate.logging_setup import configure_logging, redact_sensitive_text


def test_configure_logging_creates_console_and_rotating_file(
    test_config: AppConfig,
) -> None:
    """Logging creates logs/learnmate.log with both console and rotating file handlers."""
    logger = configure_logging(test_config, force=True)
    logger.info("Foundation logging initialized")

    for handler in logger.handlers:
        handler.flush()

    assert test_config.log_file_path.is_file()
    handler_types = {type(handler) for handler in logger.handlers}
    assert logging.StreamHandler in handler_types
    assert RotatingFileHandler in handler_types

    log_contents = test_config.log_file_path.read_text(encoding="utf-8")
    assert "Foundation logging initialized" in log_contents


def test_logging_redacts_sensitive_values(test_config: AppConfig) -> None:
    """Tokens, API keys, and passwords are redacted before writing logs."""
    logger = configure_logging(test_config, force=True)
    logger.warning(
        "Auth failed with api_key=supersecret123 Bearer my_jwt_token password=pass!"
    )

    for handler in logger.handlers:
        handler.flush()

    log_contents = Path(test_config.log_file_path).read_text(encoding="utf-8")
    assert "supersecret123" not in log_contents
    assert "my_jwt_token" not in log_contents
    assert "pass!" not in log_contents
    assert "[REDACTED]" in log_contents


def test_redact_sensitive_text_handles_sk_keys() -> None:
    """Common OpenAI-style sk- tokens are masked."""
    assert "[REDACTED]" in redact_sensitive_text("key sk-AbCdEfGh12345678")
    assert "sk-AbCdEfGh12345678" not in redact_sensitive_text("key sk-AbCdEfGh12345678")
