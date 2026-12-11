"""Unit tests for YouTube URL parsing, tutorial discovery, and transcript extraction."""

from __future__ import annotations

import json

import pytest

from learnmate.core.exceptions import LearnMateError
from learnmate.core.models import TranscriptStatus
from learnmate.integrations.youtube_client import (
    YouTubeClient,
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


def test_search_tutorials_parses_initial_data(monkeypatch: pytest.MonkeyPatch) -> None:
    client = YouTubeClient()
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


def test_fetch_transcript_parses_captions_and_handles_missing(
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

    monkeypatch.setattr(client, "_http_get_text", lambda url: "<html>no player</html>")
    status_missing, text_missing = client.fetch_transcript("abc12345678")
    assert status_missing == TranscriptStatus.UNAVAILABLE
    assert text_missing == ""
