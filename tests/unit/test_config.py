"""Unit tests for central configuration loading and validation."""

from __future__ import annotations

from pathlib import Path

import pytest

from learnmate.config import (
    DEFAULT_LOG_LEVEL,
    DEFAULT_OLLAMA_BASE_URL,
    load_config,
)
from learnmate.core.exceptions import ConfigurationError


def test_load_config_defaults(tmp_path: Path) -> None:
    """Defaults apply safely when optional settings are omitted."""
    config = load_config(base_dir=tmp_path, environ={})

    assert config.app_name == "HK LearnMate"
    assert config.app_version == "0.1.0"
    assert config.ollama_base_url == DEFAULT_OLLAMA_BASE_URL
    assert config.log_level == DEFAULT_LOG_LEVEL
    assert config.db_path == (tmp_path / "data/learnmate.db").resolve()
    assert config.log_dir == (tmp_path / "logs").resolve()
    assert config.log_file_path == (tmp_path / "logs" / "learnmate.log").resolve()


def test_load_config_from_environ(tmp_path: Path) -> None:
    """Explicit environment values override defaults and normalize cleanly."""
    custom_db = tmp_path / "custom" / "app.sqlite"
    config = load_config(
        base_dir=tmp_path,
        environ={
            "LEARNMATE_ENV": "production",
            "LEARNMATE_DB_PATH": str(custom_db),
            "LEARNMATE_LOG_DIR": "var/logs",
            "LEARNMATE_LOG_LEVEL": "warning",
            "LEARNMATE_OLLAMA_BASE_URL": "http://127.0.0.1:11434/",
        },
    )

    assert config.environment == "production"
    assert config.db_path == custom_db
    assert config.log_dir == (tmp_path / "var/logs").resolve()
    assert config.log_level == "WARNING"
    assert config.ollama_base_url == "http://127.0.0.1:11434"


def test_load_config_reads_dotenv_without_overriding_env(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Real OS environment variables take precedence over .env file values."""
    env_file = tmp_path / ".env"
    env_file.write_text(
        "LEARNMATE_LOG_LEVEL=DEBUG\nLEARNMATE_DB_PATH=dotenv.db\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("LEARNMATE_LOG_LEVEL", "ERROR")
    monkeypatch.delenv("LEARNMATE_DB_PATH", raising=False)

    config = load_config(base_dir=tmp_path, env_file=env_file)

    assert config.log_level == "ERROR"
    assert config.db_path == (tmp_path / "dotenv.db").resolve()
    monkeypatch.delenv("LEARNMATE_DB_PATH", raising=False)


def test_load_config_invalid_log_level_raises(tmp_path: Path) -> None:
    """Invalid log levels raise ConfigurationError."""
    with pytest.raises(ConfigurationError, match="LEARNMATE_LOG_LEVEL"):
        load_config(base_dir=tmp_path, environ={"LEARNMATE_LOG_LEVEL": "TRACE"})


def test_load_config_invalid_ollama_url_raises(tmp_path: Path) -> None:
    """Malformed Ollama URLs raise ConfigurationError."""
    with pytest.raises(ConfigurationError, match="LEARNMATE_OLLAMA_BASE_URL"):
        load_config(
            base_dir=tmp_path,
            environ={"LEARNMATE_OLLAMA_BASE_URL": "localhost:11434"},
        )
