"""Local Ollama REST API client and Windows RAM/service helpers."""

from __future__ import annotations

import ctypes
import json
import logging
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any
from urllib.parse import urlparse, urlunparse

from learnmate.core.exceptions import OllamaError
from learnmate.core.models import (
    OllamaModelInfo,
    OllamaStatus,
    TutorMetrics,
    TutorStreamChunk,
)

logger = logging.getLogger("learnmate.integrations.ollama")


class _MemoryStatusEx(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def get_system_ram_gb() -> tuple[float, float]:
    """Return ``(total_gb, available_gb)`` physical RAM, or ``(0.0, 0.0)`` if unavailable."""
    if sys.platform != "win32":
        return 0.0, 0.0
    try:
        stat = _MemoryStatusEx()
        stat.dwLength = ctypes.sizeof(_MemoryStatusEx)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
            return 0.0, 0.0
        gb = float(1024**3)
        return round(stat.ullTotalPhys / gb, 2), round(stat.ullAvailPhys / gb, 2)
    except Exception:
        return 0.0, 0.0


def find_ollama_executable() -> Path | None:
    """Locate the local ``ollama`` CLI binary if installed."""
    on_path = shutil.which("ollama")
    if on_path:
        return Path(on_path)
    if sys.platform == "win32":
        candidates = (
            Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe",
            Path(r"C:\Program Files\Ollama\ollama.exe"),
        )
        for candidate in candidates:
            if candidate.is_file():
                return candidate
    return None


def _normalize_connect_url(base_url: str) -> str:
    """Resolve ``localhost`` to ``127.0.0.1`` to avoid Windows IPv6 connect delays."""
    cleaned = base_url.strip().rstrip("/")
    parsed = urlparse(cleaned)
    if parsed.hostname == "localhost":
        netloc = parsed.netloc.replace("localhost", "127.0.0.1", 1)
        return urlunparse(parsed._replace(netloc=netloc))
    return cleaned


def _model_matches(installed_name: str, target_name: str) -> bool:
    if installed_name == target_name:
        return True
    if ":" not in target_name and installed_name == f"{target_name}:latest":
        return True
    return False


class OllamaClient:
    """Streaming HTTP client for a local Ollama instance."""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        *,
        connect_timeout: float = 4.0,
        stream_timeout: float = 180.0,
    ) -> None:
        self._display_url = base_url.strip().rstrip("/")
        self._connect_url = _normalize_connect_url(self._display_url)
        self._connect_timeout = connect_timeout
        self._stream_timeout = stream_timeout

    @property
    def base_url(self) -> str:
        """Return the configured Ollama endpoint URL."""
        return self._display_url

    def _get_json(self, path: str, *, timeout: float | None = None) -> dict[str, Any]:
        req = urllib.request.Request(f"{self._connect_url}{path}", method="GET")
        try:
            with urllib.request.urlopen(
                req, timeout=timeout or self._connect_timeout
            ) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise OllamaError(f"Ollama HTTP {exc.code}: {body or exc.reason}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise OllamaError(
                f"Cannot reach Ollama at {self._display_url}: {exc}"
            ) from exc
        except json.JSONDecodeError as exc:
            raise OllamaError(f"Invalid JSON from Ollama ({path}): {exc}") from exc

    def list_models(self) -> list[OllamaModelInfo]:
        """Return locally installed Ollama models from ``/api/tags``."""
        payload = self._get_json("/api/tags")
        models: list[OllamaModelInfo] = []
        for entry in payload.get("models", []):
            if not isinstance(entry, dict):
                continue
            name = str(entry.get("name", "")).strip()
            if not name:
                continue
            models.append(
                OllamaModelInfo(
                    name=name,
                    size_bytes=int(entry.get("size") or 0),
                    modified_at=str(entry.get("modified_at") or ""),
                )
            )
        return models

    def health_check(self, selected_model: str = "") -> OllamaStatus:
        """Inspect Ollama reachability, version, and model availability without raising."""
        try:
            version_data = self._get_json("/api/version")
            version = str(version_data.get("version", ""))
            models = tuple(self.list_models())
            installed = (
                any(_model_matches(m.name, selected_model) for m in models)
                if selected_model
                else bool(models)
            )
            return OllamaStatus(
                available=True,
                base_url=self._display_url,
                version=version,
                models=models,
                selected_model=selected_model,
                selected_model_installed=installed,
            )
        except OllamaError as exc:
            return OllamaStatus(
                available=False,
                base_url=self._display_url,
                selected_model=selected_model,
                selected_model_installed=False,
                error=str(exc),
            )

    def start_local_server(self, *, wait_seconds: float = 12.0) -> bool:
        """Start ``ollama serve`` in the background if installed locally."""
        if self.health_check().available:
            return True
        exe = find_ollama_executable()
        if exe is None:
            raise OllamaError(
                "Ollama is not installed on this system. Install Ollama first or check PATH."
            )

        env = os.environ.copy()
        env.setdefault("OLLAMA_MAX_LOADED_MODELS", "1")
        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            subprocess.Popen(
                [str(exe), "serve"],
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=creation_flags,
            )
        except OSError as exc:
            raise OllamaError(f"Failed to start local Ollama server: {exc}") from exc

        deadline = time.monotonic() + wait_seconds
        while time.monotonic() < deadline:
            if self.health_check().available:
                logger.info("Local Ollama server became ready at %s", self._display_url)
                return True
            time.sleep(0.5)
        return False

    def unload_model(self, model: str) -> None:
        """Request immediate model unload (`keep_alive=0`) to free system RAM."""
        if not model:
            return
        req = urllib.request.Request(
            f"{self._connect_url}/api/chat",
            data=json.dumps(
                {"model": model, "messages": [], "keep_alive": 0}
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self._connect_timeout):
                pass
        except Exception:
            pass

    def stream_chat(
        self,
        model: str,
        messages: Sequence[dict[str, str]],
        *,
        num_ctx: int = 2048,
        num_predict: int = 512,
        temperature: float = 0.3,
        keep_alive: str | int = "5m",
        cancel_event: threading.Event | None = None,
    ) -> Iterator[TutorStreamChunk]:
        """Stream chat tokens from Ollama ``/api/chat`` with optional cancellation."""
        body = {
            "model": model,
            "messages": list(messages),
            "stream": True,
            "keep_alive": keep_alive,
            "options": {
                "num_ctx": num_ctx,
                "num_predict": num_predict,
                "temperature": temperature,
            },
        }
        req = urllib.request.Request(
            f"{self._connect_url}/api/chat",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self._stream_timeout) as resp:
                for raw_line in resp:
                    if cancel_event is not None and cancel_event.is_set():
                        yield TutorStreamChunk(text="", done=True, cancelled=True)
                        return

                    line = raw_line.decode("utf-8", errors="replace").strip()
                    if not line:
                        continue
                    try:
                        event = json.loads(line)
                    except json.JSONDecodeError as exc:
                        raise OllamaError(f"Malformed Ollama stream payload: {exc}") from exc

                    if "error" in event and event["error"]:
                        raise OllamaError(f"Ollama error: {event['error']}")

                    msg = event.get("message") or {}
                    token = str(msg.get("content") or "")
                    is_done = bool(event.get("done"))

                    if is_done:
                        eval_count = int(event.get("eval_count") or 0)
                        eval_s = float(event.get("eval_duration") or 0) / 1e9
                        load_s = float(event.get("load_duration") or 0) / 1e9
                        tps = round(eval_count / eval_s, 2) if eval_s > 0 else 0.0
                        yield TutorStreamChunk(
                            text=token,
                            done=True,
                            cancelled=False,
                            metrics=TutorMetrics(
                                model_name=model,
                                output_tokens=eval_count,
                                load_seconds=round(load_s, 3),
                                eval_seconds=round(eval_s, 3),
                                tokens_per_second=tps,
                            ),
                        )
                        return

                    if token:
                        yield TutorStreamChunk(text=token, done=False)
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            raise OllamaError(
                f"Ollama HTTP {exc.code}: {err_body or exc.reason}"
            ) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise OllamaError(
                f"Ollama connection failed at {self._display_url}: {exc}"
            ) from exc

    def chat_once(
        self,
        model: str,
        messages: Sequence[dict[str, str]],
        *,
        num_ctx: int = 2048,
        num_predict: int = 512,
        temperature: float = 0.3,
    ) -> tuple[str, TutorMetrics | None]:
        """Collect a complete non-cancelled Ollama response into a single string."""
        parts: list[str] = []
        metrics: TutorMetrics | None = None
        for chunk in self.stream_chat(
            model,
            messages,
            num_ctx=num_ctx,
            num_predict=num_predict,
            temperature=temperature,
        ):
            if chunk.text:
                parts.append(chunk.text)
            if chunk.metrics is not None:
                metrics = chunk.metrics
        return "".join(parts), metrics
