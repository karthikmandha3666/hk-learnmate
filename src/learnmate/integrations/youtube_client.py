"""Pure-Python YouTube metadata, search discovery, and transcript retrieval."""

from __future__ import annotations

import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any

from learnmate.core.exceptions import LearnMateError
from learnmate.core.models import TranscriptStatus, YouTubeSearchResult

_YT_ID_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?:v=|/v/|/embed/|/shorts/|youtu\.be/)([A-Za-z0-9_-]{11})"),
    re.compile(r"^([A-Za-z0-9_-]{11})$"),
)

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def extract_youtube_id(url_or_id: str) -> str:
    """Extract an 11-character YouTube video ID from a URL or ID string."""
    cleaned = url_or_id.strip()
    for pattern in _YT_ID_PATTERNS:
        match = pattern.search(cleaned)
        if match:
            return match.group(1)
    raise LearnMateError(f"Could not extract a valid YouTube video ID from '{url_or_id}'.")


def canonical_youtube_url(youtube_id: str) -> str:
    """Return canonical YouTube watch URL for an ID."""
    return f"https://www.youtube.com/watch?v={youtube_id}"


def _extract_json_blob(page_html: str, marker: str) -> dict[str, Any] | None:
    idx = page_html.find(marker)
    if idx == -1:
        return None
    start = page_html.find("{", idx)
    if start == -1:
        return None
    depth = 0
    in_str = False
    escaped = False
    for pos in range(start, len(page_html)):
        ch = page_html[pos]
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_str:
            escaped = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if not in_str:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(page_html[start : pos + 1])
                    except json.JSONDecodeError:
                        return None
    return None


def _is_trusted_caption_url(url: str) -> bool:
    """Ensure caption URLs use http(s) and belong to YouTube/GoogleVideo hosts."""
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in {"https", "http"} or not parsed.hostname:
        return False
    host = parsed.hostname.lower()
    allowed = ("youtube.com", "googlevideo.com")
    return any(host == d or host.endswith(f".{d}") for d in allowed)


class YouTubeClient:
    """Lightweight YouTube discovery, oEmbed metadata, and caption fetcher."""

    def __init__(self, timeout: float = 8.0) -> None:
        self._timeout = timeout

    def _http_get_text(self, url: str) -> str:
        req = urllib.request.Request(url, headers=_HEADERS, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                raise LearnMateError(
                    "YouTube rate-limited this request (HTTP 429). Use 'Search in Browser' instead."
                ) from exc
            raise LearnMateError(f"YouTube HTTP {exc.code}: {exc.reason}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise LearnMateError(f"YouTube request failed: {exc}") from exc

    def fetch_metadata(self, youtube_id: str) -> tuple[str, str]:
        """Return ``(title, channel)`` via YouTube's public oEmbed endpoint."""
        watch_url = canonical_youtube_url(youtube_id)
        oembed_url = (
            "https://www.youtube.com/oembed?"
            + urllib.parse.urlencode({"url": watch_url, "format": "json"})
        )
        try:
            raw = self._http_get_text(oembed_url)
            data = json.loads(raw)
            return (
                str(data.get("title") or f"YouTube Video ({youtube_id})"),
                str(data.get("author_name") or ""),
            )
        except Exception:
            return f"YouTube Video ({youtube_id})", ""

    def search_tutorials(
        self, query: str, *, max_results: int = 8
    ) -> list[YouTubeSearchResult]:
        """Search YouTube watch results without requiring an API key."""
        cleaned = query.strip()
        if not cleaned:
            return []
        url = (
            "https://www.youtube.com/results?"
            + urllib.parse.urlencode({"search_query": cleaned})
        )
        page_html = self._http_get_text(url)
        data = _extract_json_blob(page_html, "var ytInitialData = ")
        if data is None:
            return []

        results: list[YouTubeSearchResult] = []
        seen: set[str] = set()

        def walk(node: Any) -> None:
            if len(results) >= max_results:
                return
            if isinstance(node, dict):
                vr = node.get("videoRenderer")
                if isinstance(vr, dict):
                    vid = str(vr.get("videoId") or "")
                    if vid and vid not in seen:
                        seen.add(vid)
                        runs = (vr.get("title") or {}).get("runs") or []
                        title = "".join(str(r.get("text", "")) for r in runs).strip()
                        owner_runs = (
                            (vr.get("ownerText") or {}).get("runs")
                            or (vr.get("longBylineText") or {}).get("runs")
                            or []
                        )
                        channel = "".join(str(r.get("text", "")) for r in owner_runs).strip()
                        dur = str(
                            (vr.get("lengthText") or {}).get("simpleText") or ""
                        ).strip()
                        if title:
                            results.append(
                                YouTubeSearchResult(
                                    youtube_id=vid,
                                    url=canonical_youtube_url(vid),
                                    title=title,
                                    channel=channel,
                                    duration_text=dur,
                                )
                            )
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for item in node:
                    walk(item)

        walk(data)
        return results

    def fetch_transcript(self, youtube_id: str) -> tuple[TranscriptStatus, str]:
        """Retrieve English caption transcript text from a YouTube watch page."""
        try:
            page_html = self._http_get_text(canonical_youtube_url(youtube_id))
        except LearnMateError:
            return TranscriptStatus.ERROR, ""

        player = _extract_json_blob(page_html, "var ytInitialPlayerResponse = ")
        if player is None:
            return TranscriptStatus.UNAVAILABLE, ""

        tracks = (
            (player.get("captions") or {})
            .get("playerCaptionsTracklistRenderer", {})
            .get("captionTracks", [])
        )
        if not isinstance(tracks, list) or not tracks:
            return TranscriptStatus.UNAVAILABLE, ""

        chosen = None
        for track in tracks:
            if str(track.get("languageCode", "")).startswith("en"):
                chosen = track
                break
        if chosen is None:
            chosen = tracks[0]

        base_url = str(chosen.get("baseUrl") or "").strip()
        if not base_url or not _is_trusted_caption_url(base_url):
            return TranscriptStatus.UNAVAILABLE, ""

        try:
            xml_text = self._http_get_text(base_url)
            root = ET.fromstring(xml_text)
            lines = [
                html.unescape("".join(elem.itertext()).strip())
                for elem in root.findall(".//text")
            ]
            cleaned = " ".join(line for line in lines if line)
            if not cleaned:
                return TranscriptStatus.UNAVAILABLE, ""
            return TranscriptStatus.AVAILABLE, cleaned
        except Exception:
            return TranscriptStatus.ERROR, ""
