"""Unit tests for YouTube URL parsing, tutorial discovery, security, and transcripts."""

from __future__ import annotations

import io
import json
import urllib.error
from unittest.mock import MagicMock

import pytest

from learnmate.core.exceptions import LearnMateError
from learnmate.core.models import TranscriptStatus
from learnmate.integrations.youtube_client import (
    YouTubeClient,
    _is_trusted_caption_url,
    canonical_youtube_url,
    extract_youtube_id,
)


def test_extract_youtube_id_variants() -> None:
    vid = "dQw4w9WgXcQ"
    assert extract_youtube_id(f"https://www.youtube.com/watch?v={vid}&t=10s") == vid
    assert extract_youtube_id(f"https://youtu.be/{vid}") == vid
    assert extract_youtube_id(f"https://www.youtube.com/shorts/{vid}") == vid
    assert extract_youtube_id(vid) == vid
    assert canonical_youtube_url(vid) == f"https://www.youtube.com/watch?v={vid}"

    with pytest.raises(LearnMateError, match="valid YouTube video ID"):
        extract_youtube_id("https://example.com/not-youtube")


def test_trusted_caption_url_blocks_ssrf() -> None:
    assert _is_trusted_caption_url("https://www.youtube.com/api/timedtext?v=1") is True
    assert _is_trusted_caption_url("https://r1---sn.googlevideo.com/timedtext") is True
    assert _is_trusted_caption_url("http://127.0.0.1:11434/api/tags") is False
    assert _is_trusted_caption_url("file:///C:/Windows/win.ini") is False
    assert _is_trusted_caption_url("https://evil-youtube.com/payload") is False


def test_search_tutorials_parses_initial_data_and_handles_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = YouTubeClient()
    assert client.search_tutorials("   ") == []

    fake_data = {
        "contents": [
            {
                "videoRenderer": {
                    "videoId": "abc12345678",
                    "title": {"runs": [{"text": "Python Type Hints Tutorial"}]},
                    "ownerText": {"runs": [{"text": "Tech Channel"}]},
                    "lengthText": {"simpleText": "12:34"},
                }
            }
        ]
    }
    html_doc = f"<script>var ytInitialData = {json.dumps(fake_data)};</script>"
    monkeypatch.setattr(client, "_http_get_text", lambda url: html_doc)

    results = client.search_tutorials("python type hints", max_results=5)
    assert len(results) == 1
    assert results[0].youtube_id == "abc12345678"
    assert results[0].title == "Python Type Hints Tutorial"
    assert results[0].channel == "Tech Channel"
    assert results[0].duration_text == "12:34"


def test_fetch_metadata_and_throttling_error(monkeypatch: pytest.MonkeyPatch) -> None:
    client = YouTubeClient()
    monkeypatch.setattr(
        client,
        "_http_get_text",
        lambda _url: json.dumps({"title": "RAG Explained", "author_name": "AI Lab"}),
    )
    assert client.fetch_metadata("abc12345678") == ("RAG Explained", "AI Lab")

    monkeypatch.setattr(
        client,
        "_http_get_text",
        MagicMock(side_effect=LearnMateError("offline")),
    )
    assert client.fetch_metadata("abc12345678") == ("YouTube Video (abc12345678)", "")

    err_429 = urllib.error.HTTPError(
        url="https://www.youtube.com/results",
        code=429,
        msg="Too Many Requests",
        hdrs=None,  # type: ignore[arg-type]
        fp=io.BytesIO(b""),
    )
    monkeypatch.setattr("urllib.request.urlopen", MagicMock(side_effect=err_429))
    client_429 = YouTubeClient()
    with pytest.raises(LearnMateError, match="rate-limited"):
        client_429.search_tutorials("langchain")


def test_fetch_transcript_parses_captions_blocks_untrusted_and_handles_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = YouTubeClient()
    player_data = {
        "captions": {
            "playerCaptionsTracklistRenderer": {
                "captionTracks": [
                    {
                        "languageCode": "en",
                        "baseUrl": "https://www.youtube.com/api/timedtext?v=abc12345678",
                    }
                ]
            }
        }
    }
    watch_html = f"<script>var ytInitialPlayerResponse = {json.dumps(player_data)};</script>"
    caption_xml = "<transcript><text start='0'>Hello &amp; welcome</text><text start='2'>to Python</text></transcript>"

    def fake_get(url: str) -> str:
        if "timedtext" in url:
            return caption_xml
        return watch_html

    monkeypatch.setattr(client, "_http_get_text", fake_get)
    status, text = client.fetch_transcript("abc12345678")
    assert status == TranscriptStatus.AVAILABLE
    assert text == "Hello & welcome to Python"

    # Untrusted SSRF caption URL is rejected cleanly
    evil_player = {
        "captions": {
            "playerCaptionsTracklistRenderer": {
                "captionTracks": [
                    {"languageCode": "en", "baseUrl": "http://127.0.0.1:8080/internal"}
                ]
            }
        }
    }
    monkeypatch.setattr(
        client,
        "_http_get_text",
        lambda _url: f"<script>var ytInitialPlayerResponse = {json.dumps(evil_player)};</script>",
    )
    status_evil, text_evil = client.fetch_transcript("abc12345678")
    assert status_evil == TranscriptStatus.UNAVAILABLE
    assert text_evil == ""

    # Missing player
    monkeypatch.setattr(client, "_http_get_text", lambda url: "<html>no player</html>")
    status_missing, text_missing = client.fetch_transcript("abc12345678")
    assert status_missing == TranscriptStatus.UNAVAILABLE
    assert text_missing == ""

    # Network error
    monkeypatch.setattr(
        client,
        "_http_get_text",
        MagicMock(side_effect=LearnMateError("timeout")),
    )
    status_err, text_err = client.fetch_transcript("abc12345678")
    assert status_err == TranscriptStatus.ERROR
    assert text_err == ""
