"""Central configuration management for HK LearnMate."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

from learnmate import __app_name__, __version__
from learnmate.core.exceptions import ConfigurationError

DEFAULT_ENVIRONMENT = "development"
DEFAULT_DB_PATH = "data/learnmate.db"
DEFAULT_LOG_DIR = "logs"
DEFAULT_LOG_LEVEL = "INFO"
DEFAULT_OLLAMA_BASE_URL = "http://localhost:11434"
DEFAULT_OLLAMA_MODEL = "qwen2.5:1.5b"
DEFAULT_OLLAMA_NUM_CTX = 2048
DEFAULT_OLLAMA_NUM_PREDICT = 512
DEFAULT_OLLAMA_TEMPERATURE = 0.3
DEFAULT_LOG_MAX_BYTES = 5 * 1024 * 1024
DEFAULT_LOG_BACKUP_COUNT = 5

VALID_LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"})


@dataclass(frozen=True, slots=True)
class AppConfig:
    """Immutable application configuration resolved from environment and defaults."""

    app_name: str
    app_version: str
    environment: str
    base_dir: Path
    db_path: Path | str
    log_dir: Path
    log_level: str
    ollama_base_url: str
    ollama_model: str = DEFAULT_OLLAMA_MODEL
    ollama_num_ctx: int = DEFAULT_OLLAMA_NUM_CTX
    ollama_num_predict: int = DEFAULT_OLLAMA_NUM_PREDICT
    ollama_temperature: float = DEFAULT_OLLAMA_TEMPERATURE
    log_max_bytes: int = DEFAULT_LOG_MAX_BYTES
    log_backup_count: int = DEFAULT_LOG_BACKUP_COUNT

    @property
    def log_file_path(self) -> Path:
        """Return the primary rotating log file path."""
        return self.log_dir / "learnmate.log"

    def to_safe_dict(self) -> dict[str, str | int | float]:
        """Return non-sensitive configuration metadata suitable for logging."""
        return {
            "app_name": self.app_name,
            "app_version": self.app_version,
            "environment": self.environment,
            "base_dir": str(self.base_dir),
            "db_path": str(self.db_path),
            "log_dir": str(self.log_dir),
            "log_level": self.log_level,
            "ollama_base_url": self.ollama_base_url,
            "ollama_model": self.ollama_model,
            "ollama_num_ctx": self.ollama_num_ctx,
            "ollama_num_predict": self.ollama_num_predict,
            "ollama_temperature": self.ollama_temperature,
        }


def _get_str(
    env: Mapping[str, str],
    key: str,
    default: str,
) -> str:
    raw = env.get(key)
    if raw is None:
        return default
    stripped = raw.strip()
    return stripped if stripped else default


def _resolve_path(raw_path: str, base_dir: Path) -> Path:
    candidate = Path(raw_path).expanduser()
    if candidate.is_absolute():
        return candidate
    return (base_dir / candidate).resolve()


def _validate_log_level(level: str) -> str:
    normalized = level.strip().upper()
    if normalized not in VALID_LOG_LEVELS:
        valid = ", ".join(sorted(VALID_LOG_LEVELS))
        raise ConfigurationError(
            f"Invalid LEARNMATE_LOG_LEVEL '{level}'. Expected one of: {valid}."
        )
    return normalized


def _validate_ollama_url(url: str) -> str:
    cleaned = url.strip().rstrip("/")
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ConfigurationError(
            f"Invalid LEARNMATE_OLLAMA_BASE_URL '{url}'. "
            "Must be a valid http:// or https:// URL."
        )
    return cleaned


def _parse_positive_int(env: Mapping[str, str], key: str, default: int) -> int:
    raw = env.get(key)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw.strip())
    except ValueError as exc:
        raise ConfigurationError(
            f"Invalid integer for {key}: '{raw}'."
        ) from exc
    if value <= 0:
        raise ConfigurationError(f"{key} must be a positive integer.")
    return value


def _parse_temperature(env: Mapping[str, str], key: str, default: float) -> float:
    raw = env.get(key)
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw.strip())
    except ValueError as exc:
        raise ConfigurationError(f"Invalid float for {key}: '{raw}'.") from exc
    if value < 0.0 or value > 2.0:
        raise ConfigurationError(f"{key} must be between 0.0 and 2.0.")
    return value


def load_config(
    *,
    base_dir: Path | None = None,
    env_file: Path | None = None,
    environ: Mapping[str, str] | None = None,
) -> AppConfig:
    """Load and validate HK LearnMate configuration.

    Environment variables take precedence over values in ``.env``. When optional
    settings are omitted, safe defaults are applied.
    """
    resolved_base_dir = (base_dir or Path.cwd()).resolve()

    if environ is None:
        dotenv_target = env_file or (resolved_base_dir / ".env")
        if dotenv_target.is_file():
            load_dotenv(dotenv_path=dotenv_target, override=False)
        env_source: Mapping[str, str] = os.environ
    else:
        env_source = environ

    environment = _get_str(env_source, "LEARNMATE_ENV", DEFAULT_ENVIRONMENT)
    raw_db_path = _get_str(env_source, "LEARNMATE_DB_PATH", DEFAULT_DB_PATH)
    raw_log_dir = _get_str(env_source, "LEARNMATE_LOG_DIR", DEFAULT_LOG_DIR)
    raw_log_level = _get_str(env_source, "LEARNMATE_LOG_LEVEL", DEFAULT_LOG_LEVEL)
    raw_ollama_url = _get_str(
        env_source,
        "LEARNMATE_OLLAMA_BASE_URL",
        DEFAULT_OLLAMA_BASE_URL,
    )

    db_path: Path | str = (
        ":memory:"
        if raw_db_path == ":memory:"
        else _resolve_path(raw_db_path, resolved_base_dir)
    )
    log_dir = _resolve_path(raw_log_dir, resolved_base_dir)
    log_level = _validate_log_level(raw_log_level)
    ollama_base_url = _validate_ollama_url(raw_ollama_url)
    ollama_model = _get_str(
        env_source,
        "LEARNMATE_OLLAMA_MODEL",
        DEFAULT_OLLAMA_MODEL,
    )
    ollama_num_ctx = _parse_positive_int(
        env_source,
        "LEARNMATE_OLLAMA_NUM_CTX",
        DEFAULT_OLLAMA_NUM_CTX,
    )
    ollama_num_predict = _parse_positive_int(
        env_source,
        "LEARNMATE_OLLAMA_NUM_PREDICT",
        DEFAULT_OLLAMA_NUM_PREDICT,
    )
    ollama_temperature = _parse_temperature(
        env_source,
        "LEARNMATE_OLLAMA_TEMPERATURE",
        DEFAULT_OLLAMA_TEMPERATURE,
    )
    log_max_bytes = _parse_positive_int(
        env_source,
        "LEARNMATE_LOG_MAX_BYTES",
        DEFAULT_LOG_MAX_BYTES,
    )
    log_backup_count = _parse_positive_int(
        env_source,
        "LEARNMATE_LOG_BACKUP_COUNT",
        DEFAULT_LOG_BACKUP_COUNT,
    )

    return AppConfig(
        app_name=__app_name__,
        app_version=__version__,
        environment=environment,
        base_dir=resolved_base_dir,
        db_path=db_path,
        log_dir=log_dir,
        log_level=log_level,
        ollama_base_url=ollama_base_url,
        ollama_model=ollama_model,
        ollama_num_ctx=ollama_num_ctx,
        ollama_num_predict=ollama_num_predict,
        ollama_temperature=ollama_temperature,
        log_max_bytes=log_max_bytes,
        log_backup_count=log_backup_count,
    )
