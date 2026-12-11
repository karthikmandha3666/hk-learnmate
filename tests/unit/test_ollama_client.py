"""Unit tests for OllamaClient streaming, health checks, and Ollama config options."""

from __future__ import annotations

import io
import json
import threading
import urllib.error
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from learnmate.config import load_config
from learnmate.core.exceptions import ConfigurationError, OllamaError
from learnmate.integrations.ollama_client import OllamaClient, _normalize_connect_url


class _FakeResponse:
    def __init__(self, lines: list[bytes]) -> None:
        self._lines = lines

    def read(self) -> bytes:
        return b"".join(self._lines)

    def __iter__(self):
        return iter(self._lines)

    def __enter__(self):
        return self

    def __exit__(self, *args) -> None:
        return None


def test_normalize_connect_url_rewrites_localhost() -> None:
    assert _normalize_connect_url("http://localhost:11434/") == "http://127.0.0.1:11434"
    assert _normalize_connect_url("http://192.168.1.5:11434") == "http://192.168.1.5:11434"


def test_ollama_config_validation(tmp_path: Path) -> None:
    cfg = load_config(
        base_dir=tmp_path,
        environ={
            "LEARNMATE_OLLAMA_MODEL": "gemma3:1b",
            "LEARNMATE_OLLAMA_NUM_CTX": "4096",
            "LEARNMATE_OLLAMA_NUM_PREDICT": "256",
            "LEARNMATE_OLLAMA_TEMPERATURE": "0.5",
        },
    )
    assert cfg.ollama_model == "gemma3:1b"
    assert cfg.ollama_num_ctx == 4096
    assert cfg.ollama_num_predict == 256
    assert cfg.ollama_temperature == 0.5

    with pytest.raises(ConfigurationError, match="LEARNMATE_OLLAMA_TEMPERATURE"):
        load_config(
            base_dir=tmp_path,
            environ={"LEARNMATE_OLLAMA_TEMPERATURE": "3.5"},
        )


def test_ollama_health_check_online_and_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    client = OllamaClient("http://localhost:11434")

    def fake_urlopen(req, timeout=4.0):
        if req.full_url.endswith("/api/version"):
            return _FakeResponse([json.dumps({"version": "0.40.21"}).encode("utf-8")])
        if req.full_url.endswith("/api/tags"):
            payload = {"models": [{"name": "qwen2.5:1.5b", "size": 986000000}]}
            return _FakeResponse([json.dumps(payload).encode("utf-8")])
        raise AssertionError(f"Unexpected URL: {req.full_url}")

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    status = client.health_check(selected_model="qwen2.5:1.5b")
    assert status.available is True
    assert status.version == "0.40.21"
    assert status.selected_model_installed is True
    assert len(status.models) == 1

    monkeypatch.setattr(
        "urllib.request.urlopen",
        MagicMock(side_effect=urllib.error.URLError("connection refused")),
    )
    offline = client.health_check(selected_model="qwen2.5:1.5b")
    assert offline.available is False
    assert offline.selected_model_installed is False
    assert "Cannot reach Ollama" in offline.error


def test_ollama_stream_chat_metrics_and_cancellation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = OllamaClient("http://localhost:11434")
    ndjson = [
        json.dumps({"message": {"content": "Hello "}, "done": False}).encode("utf-8") + b"\n",
        json.dumps({"message": {"content": "world!"}, "done": False}).encode("utf-8") + b"\n",
        json.dumps(
            {
                "message": {"content": ""},
                "done": True,
                "eval_count": 20,
                "eval_duration": 2_000_000_000,
                "load_duration": 500_000_000,
            }
        ).encode("utf-8")
        + b"\n",
    ]
    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout=180.0: _FakeResponse(ndjson))

    chunks = list(client.stream_chat("qwen2.5:1.5b", [{"role": "user", "content": "Hi"}]))
    assert "".join(c.text for c in chunks) == "Hello world!"
    assert chunks[-1].done is True
    assert chunks[-1].metrics is not None
    assert chunks[-1].metrics.tokens_per_second == 10.0

    # Cancellation stops stream cleanly
    cancel = threading.Event()
    cancel.set()
    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout=180.0: _FakeResponse(ndjson))
    cancelled_chunks = list(
        client.stream_chat(
            "qwen2.5:1.5b",
            [{"role": "user", "content": "Hi"}],
            cancel_event=cancel,
        )
    )
    assert len(cancelled_chunks) == 1
    assert cancelled_chunks[0].cancelled is True


def test_ollama_stream_error_raises_ollama_error(monkeypatch: pytest.MonkeyPatch) -> None:
    client = OllamaClient("http://localhost:11434")
    err = urllib.error.HTTPError(
        url="http://127.0.0.1:11434/api/chat",
        code=404,
        msg="Not Found",
        hdrs=None,  # type: ignore[arg-type]
        fp=io.BytesIO(b'{"error":"model not found"}'),
    )
    monkeypatch.setattr("urllib.request.urlopen", MagicMock(side_effect=err))
    with pytest.raises(OllamaError, match="404"):
        list(client.stream_chat("missing:1b", [{"role": "user", "content": "Hi"}]))
