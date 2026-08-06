"""MediaCrawler HTTP API backend.

Calls a running MediaCrawler FastAPI server (default ``http://127.0.0.1:8080``)
to perform platform-native keyword searches and retrieve structured JSON results.

Flow:
    1. ``POST /api/crawler/start`` — start a crawl task
    2. ``GET  /api/crawler/status`` — poll until ``status == "idle"``
    3. ``GET  /api/data/files`` — locate result JSONL files
    4. ``GET  /api/data/files/{path}`` — read structured results

Usage::

    backend = MediaCrawlerBackend(base_url="http://127.0.0.1:8080")
    results = backend.search("xhs", "大理 自驾攻略", cookies="...")
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Any, Callable

import httpx

from services.search_result_mapper import (
    ArticleData,
    StructuredSearchResult,
    VideoData,
)

logger = logging.getLogger(__name__)

# ────────────────────────────────────────────
# Defaults
# ────────────────────────────────────────────

_DEFAULT_BASE_URL = "http://127.0.0.1:8080"
_DEFAULT_TIMEOUT = 30          # per-HTTP-request timeout (seconds)
_DEFAULT_POLL_INTERVAL = 5     # status poll interval (seconds)
_DEFAULT_MAX_WAIT = 600        # max total wait for a crawl task (seconds)
_DEFAULT_LANGUAGE = "zh"

# MediaCrawler platform enum values
_PLATFORM_MAP: dict[str, str] = {
    "xiaohongshu": "xhs",
    "xhs": "xhs",
    "zhihu": "zhihu",
    "bilibili": "bili",
    "bili": "bili",
    "douyin": "dy",
    "weibo": "wb",
}


# ────────────────────────────────────────────
# Exceptions
# ────────────────────────────────────────────


class MediaCrawlerError(Exception):
    """Base exception for MediaCrawler backend errors."""


class MediaCrawlerUnavailableError(MediaCrawlerError):
    """MediaCrawler API server is not reachable."""


class MediaCrawlerTimeoutError(MediaCrawlerError):
    """Crawl task did not complete within the allowed time."""


class MediaCrawlerTaskError(MediaCrawlerError):
    """Crawl task failed on the MediaCrawler side."""


# ────────────────────────────────────────────
# Platform-specific result mappers
# ────────────────────────────────────────────


def _map_xhs_result(item: dict[str, Any]) -> StructuredSearchResult:
    """Map a single XHS note JSON to StructuredSearchResult."""
    note_id = item.get("note_id", "")
    xsec_token = item.get("xsec_token", "")
    note_url = item.get("note_url") or (
        f"https://www.xiaohongshu.com/explore/{note_id}"
        + (f"?xsec_token={xsec_token}" if xsec_token else "")
    )

    title = item.get("title", "") or item.get("desc", "")[:100]
    desc = item.get("desc", "")
    note_type = item.get("type", "normal")
    nickname = item.get("nickname", "")
    published_ts = item.get("time")

    # Build article data with full desc as body_text
    article: ArticleData | None = None
    if desc:
        article = ArticleData(
            body_text=desc[:5000],
            word_count=len(desc),
        )

    # If the note is a video type, attach video data
    video: VideoData | None = None
    video_url = item.get("video_url")
    if note_type == "video" and video_url:
        video = VideoData(
            platform="xhs",
            video_id=note_id,
        )

    # Build extra_metadata with engagement stats
    extra_metadata: dict[str, Any] = {}
    for key in ("liked_count", "collected_count", "comment_count", "share_count", "ip_location"):
        val = item.get(key)
        if val is not None:
            extra_metadata[key] = val

    tags = item.get("tag_list", "")
    if tags:
        extra_metadata["tags"] = [t.strip() for t in tags.split(",") if t.strip()]

    images = item.get("image_list", "")
    if images:
        extra_metadata["image_urls"] = [u.strip() for u in images.split(",") if u.strip()]

    return StructuredSearchResult(
        url=note_url,
        title=title[:300],
        source_type_hint="xhs",
        author=nickname[:100] if nickname else None,
        published_at=_ts_to_datetime(published_ts),
        summary=desc[:500] if desc else None,
        language=_DEFAULT_LANGUAGE,
        extra_metadata=extra_metadata if extra_metadata else None,
        article=article,
        video=video,
    )


def _map_zhihu_result(item: dict[str, Any]) -> StructuredSearchResult:
    """Map a single Zhihu answer/article JSON to StructuredSearchResult."""
    url = item.get("url", "") or item.get("note_url", "")
    title = item.get("title", "") or ""
    content = item.get("content", "") or item.get("desc", "") or item.get("body", "")
    author_info = item.get("author", {})
    if isinstance(author_info, dict):
        nickname = author_info.get("nickname", "") or author_info.get("name", "")
    else:
        nickname = str(author_info)

    article: ArticleData | None = None
    if content:
        article = ArticleData(
            body_text=content[:10000],
            word_count=len(content),
        )

    extra_metadata: dict[str, Any] = {}
    for key in ("voteup_count", "comment_count", "view_count", "ip_location"):
        val = item.get(key)
        if val is not None:
            extra_metadata[key] = val

    return StructuredSearchResult(
        url=url,
        title=title[:300],
        source_type_hint="zhihu",
        author=nickname[:100] if nickname else None,
        published_at=_ts_to_datetime(item.get("time") or item.get("created_time")),
        summary=content[:500] if content else None,
        language=_DEFAULT_LANGUAGE,
        extra_metadata=extra_metadata if extra_metadata else None,
        article=article,
    )


def _map_bili_result(item: dict[str, Any]) -> StructuredSearchResult:
    """Map a single Bilibili video JSON to StructuredSearchResult."""
    video_id = item.get("video_id", "") or item.get("bvid", "") or item.get("aid", "")
    url = item.get("video_url", "") or f"https://www.bilibili.com/video/{video_id}"
    title = item.get("title", "") or ""
    desc = item.get("desc", "") or item.get("description", "")
    nickname = item.get("nickname", "") or ""

    # Bilibili results are typically videos
    video = VideoData(
        platform="bilibili",
        video_id=video_id,
        duration_seconds=item.get("duration"),
        thumbnail_url=item.get("pic") or item.get("thumbnail"),
    )

    article: ArticleData | None = None
    if desc:
        article = ArticleData(
            body_text=desc[:5000],
            word_count=len(desc),
        )

    extra_metadata: dict[str, Any] = {}
    for key in ("view_count", "like_count", "coin_count", "favorite_count",
                 "share_count", "danmaku_count", "reply_count", "tag"):
        val = item.get(key)
        if val is not None:
            extra_metadata[key] = val

    return StructuredSearchResult(
        url=url,
        title=title[:300],
        source_type_hint="bilibili",
        author=nickname[:100] if nickname else None,
        published_at=_ts_to_datetime(item.get("time") or item.get("created")),
        summary=desc[:500] if desc else None,
        language=_DEFAULT_LANGUAGE,
        extra_metadata=extra_metadata if extra_metadata else None,
        article=article,
        video=video,
    )


# Platform → mapper function
_RESULT_MAPPERS: dict[str, Callable[[dict[str, Any]], StructuredSearchResult]] = {
    "xhs": _map_xhs_result,
    "zhihu": _map_zhihu_result,
    "bili": _map_bili_result,
}


def _ts_to_datetime(ts: Any):
    """Convert MediaCrawler timestamp to datetime if possible."""
    if ts is None:
        return None
    import datetime
    try:
        if isinstance(ts, (int, float)):
            # Could be seconds or milliseconds
            if ts > 1e12:  # milliseconds
                ts = ts / 1000
            return datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc)
        if isinstance(ts, str) and ts.strip():
            return datetime.datetime.fromisoformat(ts)
    except (ValueError, OSError, OverflowError):
        pass
    return None


# ────────────────────────────────────────────
# Backend
# ────────────────────────────────────────────


class MediaCrawlerBackend:
    """HTTP client for MediaCrawler's FastAPI server.

    Implements the ``SearchCollector`` protocol used by
    ``MultiChannelSearchService``.

    Parameters:
        base_url: MediaCrawler API base URL.
        cookies: Platform cookie string (passed to crawl task).
        login_type: ``"cookie"`` | ``"qrcode"`` | ``"phone"``.
        timeout: Per-HTTP-request timeout in seconds.
        poll_interval: Seconds between status polls while waiting.
        max_wait: Maximum seconds to wait for a crawl task to finish.
    """

    def __init__(
        self,
        *,
        base_url: str = _DEFAULT_BASE_URL,
        cookies: str = "",
        login_type: str = "cookie",
        headless: bool = True,
        timeout: int = _DEFAULT_TIMEOUT,
        poll_interval: int = _DEFAULT_POLL_INTERVAL,
        max_wait: int = _DEFAULT_MAX_WAIT,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._cookies = cookies
        self._login_type = login_type
        self._headless = headless
        self._timeout = timeout
        self._poll_interval = poll_interval
        self._max_wait = max_wait
        # MediaCrawler exposes a single global crawler process.  All platform
        # collectors share this backend instance, so the complete
        # start -> wait -> read transaction must be serialized.
        self._crawl_lock = threading.Lock()

    # ── Public API ───────────────────────────

    def search(
        self,
        query: str,
        *,
        max_results: int = 10,
    ) -> list[StructuredSearchResult]:
        """Search using MediaCrawler.

        This method picks the platform based on the object configuration
        and delegates to ``search_platform``.
        """
        raise NotImplementedError(
            "Use MediaCrawlerBackend.search_platform() instead, "
            "or use the per-platform MediaCrawlerCollector wrapper."
        )

    def search_platform(
        self,
        platform: str,
        query: str,
        *,
        max_results: int = 10,
        cookies: str | None = None,
    ) -> list[StructuredSearchResult]:
        """Search a specific platform via MediaCrawler.

        Args:
            platform: Target platform (``"xhs"``, ``"zhihu"``, ``"bili"``).
            query: Search keywords.
            max_results: Maximum results to return.
            cookies: Override cookie string for this call.

        Returns:
            List of ``StructuredSearchResult``.
        """
        mc_platform = _PLATFORM_MAP.get(platform.strip().lower())
        if not mc_platform:
            logger.warning("Unknown platform %r, passing as-is", platform)
            mc_platform = platform.strip().lower()

        effective_cookies = cookies or self._cookies

        with self._crawl_lock:
            logger.info(
                "MediaCrawler search: platform=%s query=%r max=%d",
                mc_platform, query, max_results,
            )

            # MediaCrawler has one process-wide task slot. Keeping these
            # operations under the same lock prevents one platform from
            # waiting for another platform's crawl and then reading the wrong
            # result file.
            self._health_check()
            crawl_started_at = time.time()
            self._start_crawl(
                platform=mc_platform,
                keywords=query,
                cookies=effective_cookies,
            )
            self._wait_for_completion()
            raw_items = self._fetch_results(
                mc_platform,
                query=query,
                modified_after=crawl_started_at,
                limit=max_results,
            )

        # 5. Map to StructuredSearchResult
        mapper = _RESULT_MAPPERS.get(mc_platform)
        if mapper is None:
            logger.warning(
                "No result mapper for platform %r, returning empty", mc_platform,
            )
            return []

        results = []
        for item in raw_items[:max_results]:
            try:
                results.append(mapper(item))
            except Exception:
                logger.warning(
                    "Failed to map %s result: %s", mc_platform, item.get("id", "?"),
                    exc_info=True,
                )
        logger.info(
            "MediaCrawler returned %d results for %s / %r",
            len(results), mc_platform, query,
        )
        return results

    def is_available(self) -> bool:
        """Check if MediaCrawler API server is reachable."""
        try:
            with httpx.Client(timeout=5) as client:
                resp = client.get(f"{self._base_url}/api/health")
                return resp.status_code == 200
        except Exception:
            return False

    # ── Internal ─────────────────────────────

    def _health_check(self) -> None:
        """Raise if server is not reachable."""
        try:
            with httpx.Client(timeout=5) as client:
                resp = client.get(f"{self._base_url}/api/health")
                resp.raise_for_status()
        except Exception as exc:
            raise MediaCrawlerUnavailableError(
                f"MediaCrawler API at {self._base_url} is not reachable: {exc}"
            ) from exc

    def _start_crawl(
        self,
        *,
        platform: str,
        keywords: str,
        cookies: str,
    ) -> None:
        """Start a crawl task via ``POST /api/crawler/start``."""
        payload = {
            "platform": platform,
            "login_type": self._login_type,
            "crawler_type": "search",
            "keywords": keywords,
            # The current MediaCrawler data API lists and previews JSON files
            # reliably; JSONL output is not consistently included by /api/data/files.
            "save_option": "json",
            "cookies": cookies,
            "enable_comments": False,
            "enable_sub_comments": False,
            "headless": self._headless,
        }

        with httpx.Client(timeout=self._timeout) as client:
            resp = client.post(f"{self._base_url}/api/crawler/start", json=payload)

        if resp.status_code == 400 and "already running" in resp.text.lower():
            # An independently-started task may still occupy the global slot.
            # Wait for it, then start this request for real; never treat that
            # other task as if it produced our platform results.
            logger.warning("MediaCrawler already has a running task; waiting and retrying")
            self._wait_for_completion()
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.post(f"{self._base_url}/api/crawler/start", json=payload)

        if resp.status_code >= 400:
            raise MediaCrawlerTaskError(
                f"Failed to start crawl: {resp.status_code} {resp.text[:300]}"
            )

        logger.info("MediaCrawler crawl started: platform=%s keywords=%r", platform, keywords)

    def _wait_for_completion(self) -> None:
        """Poll ``GET /api/crawler/status`` until the task finishes."""
        elapsed = 0
        with httpx.Client(timeout=self._timeout) as client:
            while elapsed < self._max_wait:
                resp = client.get(f"{self._base_url}/api/crawler/status")
                resp.raise_for_status()
                data = resp.json()
                status = data.get("status", "unknown")

                if status == "idle":
                    return

                if status == "error":
                    error_msg = data.get("error_message", "unknown error")
                    raise MediaCrawlerTaskError(
                        f"Crawl task failed: {error_msg}"
                    )

                time.sleep(self._poll_interval)
                elapsed += self._poll_interval

        raise MediaCrawlerTimeoutError(
            f"Crawl task did not complete within {self._max_wait}s"
        )

    def _fetch_results(
        self,
        platform: str,
        *,
        query: str,
        modified_after: float,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Fetch fresh JSON result files for *platform* from MediaCrawler."""
        with httpx.Client(timeout=self._timeout) as client:
            # The crawler is explicitly configured to write JSON. Querying
            # JSON first avoids accidentally preferring an older JSONL file.
            files_resp = client.get(
                f"{self._base_url}/api/data/files",
                params={"platform": platform, "file_type": "json"},
            )
            files_resp.raise_for_status()
            files_data = files_resp.json().get("files", [])

            if not files_data:
                # Compatibility with older MediaCrawler installations.
                files_resp = client.get(
                    f"{self._base_url}/api/data/files",
                    params={"platform": platform, "file_type": "jsonl"},
                )
                files_resp.raise_for_status()
                files_data = files_resp.json().get("files", [])

            if not files_data:
                logger.warning("No result files found for platform %s", platform)
                return []

            # Sort by modification time (newest first)
            files_data.sort(key=lambda f: f.get("modified_at", 0), reverse=True)

            # Read the most recent content file
            all_items: list[dict[str, Any]] = []
            for file_info in files_data:
                file_path = file_info.get("path", "")
                file_name = file_info.get("name", "")
                modified_at = float(file_info.get("modified_at") or 0)

                # Prefer content files over comment files
                if "comment" in file_name.lower():
                    continue
                if modified_at + 1 < modified_after:
                    continue

                preview_limit = max(limit, int(file_info.get("record_count") or 0))

                preview_resp = client.get(
                    f"{self._base_url}/api/data/files/{file_path}",
                    params={"preview": True, "limit": preview_limit},
                )
                if preview_resp.status_code != 200:
                    continue

                data = preview_resp.json().get("data", [])
                if isinstance(data, list):
                    expected_query = query.strip()
                    all_items.extend(
                        item
                        for item in data
                        if not str(item.get("source_keyword") or "").strip()
                        or str(item.get("source_keyword") or "").strip() == expected_query
                    )

                if len(all_items) >= limit:
                    break

        return all_items[:limit]


# ────────────────────────────────────────────
# Per-platform collector wrapper
# ────────────────────────────────────────────


class MediaCrawlerCollector:
    """Per-platform collector that wraps ``MediaCrawlerBackend``.

    Implements the ``SearchCollector`` protocol expected by
    ``MultiChannelSearchService``.

    Usage::

        backend = MediaCrawlerBackend(base_url="http://localhost:8080", cookies="...")

        # Register with MultiChannelSearchService
        svc = MultiChannelSearchService()
        svc.register_collector("xiaohongshu", MediaCrawlerCollector("xiaohongshu", backend))
        svc.register_collector("zhihu", MediaCrawlerCollector("zhihu", backend))
        svc.register_collector("bilibili", MediaCrawlerCollector("bilibili", backend))
    """

    def __init__(
        self,
        platform: str,
        backend: MediaCrawlerBackend | None = None,
        *,
        fallback: Any = None,
    ) -> None:
        self._platform = platform
        self._backend = backend or MediaCrawlerBackend()
        # Optional fallback collector (e.g. Bing CN) when MediaCrawler is unavailable
        self._fallback = fallback
        self.last_backend = "mediacrawler"
        self.last_degraded = False
        self.last_warning: str | None = None

    def _fallback_backend_name(self) -> str:
        if self._fallback is None:
            return "unavailable"
        backend = getattr(self._fallback, "_backend", None)
        name = type(backend).__name__ if backend is not None else type(self._fallback).__name__
        aliases = {
            "HttpxBingCnBackend": "bing_cn",
            "SogouZhihuBackend": "sogou_zhihu",
            "HttpxDuckDuckGoBackend": "duckduckgo",
        }
        return aliases.get(name, name)

    def search(
        self,
        query: str,
        *,
        max_results: int = 10,
    ) -> list[StructuredSearchResult]:
        """Search via MediaCrawler, with optional fallback.

        If MediaCrawler is not available and a fallback collector was
        provided, delegates to the fallback instead.

        If MediaCrawler returns 0 results (e.g. no login cookies configured),
        falls back to the search-engine backend for actual results.
        """
        self.last_backend = "mediacrawler"
        self.last_degraded = False
        self.last_warning = None

        if self._backend.is_available():
            try:
                results = self._backend.search_platform(
                    self._platform,
                    query,
                    max_results=max_results,
                )
                if results:
                    return results
                # MC returned empty — likely no login cookies, try fallback
                if self._fallback is not None:
                    self.last_backend = self._fallback_backend_name()
                    self.last_degraded = True
                    self.last_warning = "MediaCrawler 返回空结果，已切换公开搜索回退"
                    logger.info(
                        "MediaCrawler returned 0 results for %s, using fallback",
                        self._platform,
                    )
                    return self._fallback.search(query, max_results=max_results)
                return []
            except MediaCrawlerError as exc:
                self.last_degraded = True
                self.last_warning = f"MediaCrawler 执行失败：{str(exc)[:240]}；已尝试公开搜索回退"
                logger.warning(
                    "MediaCrawler failed for %s, trying fallback",
                    self._platform,
                    exc_info=True,
                )
                if self._fallback is not None:
                    self.last_backend = self._fallback_backend_name()
                    return self._fallback.search(query, max_results=max_results)
                return []
        else:
            # MediaCrawler not running — use fallback if available
            self.last_degraded = True
            self.last_warning = "MediaCrawler 未启动，已切换公开搜索回退"
            if self._fallback is not None:
                self.last_backend = self._fallback_backend_name()
                logger.info(
                    "MediaCrawler unavailable for %s, using fallback",
                    self._platform,
                )
                return self._fallback.search(query, max_results=max_results)
            logger.warning(
                "MediaCrawler unavailable and no fallback for %s", self._platform,
            )
            return []

    def search_and_map(
        self,
        query: str,
        *,
        max_results: int = 10,
    ):
        """Search and immediately map results via ``map_search_results``."""
        from services.search_result_mapper import map_search_results
        raw = self.search(query, max_results=max_results)
        return map_search_results(raw)
