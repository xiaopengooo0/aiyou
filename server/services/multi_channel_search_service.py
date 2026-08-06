"""Multi-channel search orchestrator.

Fans out a single travel topic query across multiple platform collectors
and aggregates results per platform.

v1 design:
    - Registry maps platform names to collector instances
    - ``search()`` fans out to each registered platform and returns
      per-platform ``StructuredSearchResult`` lists
    - ``search_and_map()`` chains ``search`` → ``map_search_results``
      with source platform metadata attached
    - Only ``xiaohongshu`` and ``zhihu`` and ``bilibili`` are wired in

Extension points:
    - Register new collectors via ``register_collector()``
    - Each collector must expose ``search(query, *, max_results) -> list[StructuredSearchResult]``
    - Lazy imports keep the module importable even if optional backends are missing
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from services.search_result_mapper import (
    MappedSearchResult,
    StructuredSearchResult,
    map_search_results,
)

logger = logging.getLogger(__name__)

# ────────────────────────────────────────────
# Protocol
# ────────────────────────────────────────────


@runtime_checkable
class SearchCollector(Protocol):
    """Minimal interface every platform collector must implement."""

    def search(
        self, query: str, *, max_results: int = 10
    ) -> list[StructuredSearchResult]: ...


# ────────────────────────────────────────────
# Result containers
# ────────────────────────────────────────────


@dataclass
class PlatformSearchResult:
    """Results from a single platform."""

    platform: str
    results: list[StructuredSearchResult] = field(default_factory=list)
    backend: str = "unknown"
    degraded: bool = False
    warning: str | None = None
    error: str | None = None


@dataclass
class MultiChannelSearchResult:
    """Aggregated results across multiple platforms."""

    topic: str
    platforms: list[PlatformSearchResult] = field(default_factory=list)

    @property
    def total_count(self) -> int:
        return sum(len(p.results) for p in self.platforms)

    def results_for(self, platform: str) -> list[StructuredSearchResult]:
        """Return results for a specific platform, empty list if not found."""
        for p in self.platforms:
            if p.platform == platform:
                return p.results
        return []

    def all_results(self) -> list[tuple[str, StructuredSearchResult]]:
        """Flat list of (platform, result) pairs across all platforms."""
        return [
            (p.platform, r) for p in self.platforms for r in p.results
        ]


# ────────────────────────────────────────────
# Placeholder collector for future platforms
# ────────────────────────────────────────────


class _NotImplementedCollector:
    """Placeholder collector that raises ``NotImplementedError`` on search.

    Registered for platforms that are planned but not yet implemented.
    """

    def __init__(self, platform_name: str) -> None:
        self._platform = platform_name

    def search(
        self, query: str, *, max_results: int = 10
    ) -> list[StructuredSearchResult]:
        raise NotImplementedError(
            f"Collector for platform '{self._platform}' is not yet implemented"
        )


# ────────────────────────────────────────────
# Service
# ────────────────────────────────────────────

# Default maximum results per platform when caller does not specify.
_DEFAULT_MAX_PER_PLATFORM = 10


class MultiChannelSearchService:
    """Orchestrates search across multiple platform collectors.

    Usage::

        svc = MultiChannelSearchService()
        # search all registered platforms
        result = svc.search("青岛 旅游攻略")

        # search specific platforms only
        result = svc.search("青岛 旅游攻略", platforms=["xiaohongshu"])

        # search and map to MappedSearchResult
        mapped = svc.search_and_map("青岛 旅游攻略", platforms=["xiaohongshu"])

    The default instance wires up ``xiaohongshu``, ``zhihu``, and ``bilibili``.
    """

    def __init__(
        self,
        *,
        mediacrawler_url: str = "http://127.0.0.1:8080",
        mediacrawler_login_type: str = "cookie",
        mediacrawler_headless: bool = True,
    ) -> None:
        self._registry: dict[str, SearchCollector] = {}
        self._mediacrawler_url = mediacrawler_url
        self._mediacrawler_login_type = mediacrawler_login_type
        self._mediacrawler_headless = mediacrawler_headless
        self._setup_default_collectors()

    # ── Registry management ──────────────────

    def register_collector(
        self, platform: str, collector: SearchCollector
    ) -> None:
        """Register (or replace) a collector for *platform*.

        Args:
            platform: Platform identifier (e.g. ``"xiaohongshu"``).
            collector: Any object satisfying the ``SearchCollector`` protocol.
        """
        platform = platform.strip().lower()
        if not platform:
            raise ValueError("platform name must not be empty")
        self._registry[platform] = collector
        logger.debug("Registered collector for platform: %s", platform)

    def unregister_collector(self, platform: str) -> None:
        """Remove a collector registration. No-op if platform is not registered."""
        self._registry.pop(platform.strip().lower(), None)

    def registered_platforms(self) -> list[str]:
        """Return sorted list of currently registered platform names."""
        return sorted(self._registry.keys())

    def get_collector(self, platform: str) -> SearchCollector | None:
        """Return the collector for *platform*, or ``None`` if not registered."""
        return self._registry.get(platform.strip().lower())

    # ── Core search ──────────────────────────

    def search(
        self,
        topic: str,
        *,
        platforms: list[str] | None = None,
        max_per_platform: int = _DEFAULT_MAX_PER_PLATFORM,
    ) -> MultiChannelSearchResult:
        """Fan out *topic* across platforms and aggregate results.

        Args:
            topic: Free-text search query (e.g. ``"青岛 自驾攻略"``).
            platforms: List of platform names to search. ``None`` or empty
                means "all registered platforms".
            max_per_platform: Maximum results per platform.

        Returns:
            ``MultiChannelSearchResult`` with per-platform breakdown.
        """
        if not topic or not topic.strip():
            return MultiChannelSearchResult(topic=topic or "")

        resolved = self._resolve_platforms(platforms)
        aggregated = MultiChannelSearchResult(topic=topic.strip())

        for platform_name in resolved:
            result = self._search_single(
                platform_name, topic.strip(), max_per_platform
            )
            aggregated.platforms.append(result)

        logger.info(
            "Multi-channel search for %r across %d platforms: %d total results",
            topic,
            len(resolved),
            aggregated.total_count,
        )
        return aggregated

    async def asearch(
        self,
        topic: str,
        *,
        platforms: list[str] | None = None,
        max_per_platform: int = _DEFAULT_MAX_PER_PLATFORM,
    ) -> MultiChannelSearchResult:
        """Run platform collectors concurrently without blocking the event loop."""
        if not topic or not topic.strip():
            return MultiChannelSearchResult(topic=topic or "")

        resolved = self._resolve_platforms(platforms)
        platform_results = await asyncio.gather(
            *[
                asyncio.to_thread(
                    self._search_single,
                    platform,
                    topic.strip(),
                    max_per_platform,
                )
                for platform in resolved
            ]
        )
        return MultiChannelSearchResult(
            topic=topic.strip(),
            platforms=list(platform_results),
        )

    def search_and_map(
        self,
        topic: str,
        *,
        platforms: list[str] | None = None,
        max_per_platform: int = _DEFAULT_MAX_PER_PLATFORM,
    ) -> list[tuple[str, MappedSearchResult]]:
        """Search across platforms and map results to ``MappedSearchResult``.

        Returns:
            List of ``(platform_name, MappedSearchResult)`` tuples.
            Platform-level errors are logged and skipped.
        """
        aggregated = self.search(
            topic, platforms=platforms, max_per_platform=max_per_platform
        )
        mapped: list[tuple[str, MappedSearchResult]] = []
        for platform_result in aggregated.platforms:
            if platform_result.error is not None:
                logger.warning(
                    "Skipping mapping for platform %r due to error: %s",
                    platform_result.platform,
                    platform_result.error,
                )
                continue
            for structured in platform_result.results:
                mapped_items = map_search_results([structured])
                for mapped_item in mapped_items:
                    mapped.append((platform_result.platform, mapped_item))
        return mapped

    # ── Internals ────────────────────────────

    def _setup_default_collectors(self) -> None:
        """Wire up default collectors.

        Strategy: MediaCrawler first, with Bing/Sogou as fallback.
        If MediaCrawler is not running, falls back transparently.
        """
        # --- Build MediaCrawler backend (shared across platforms) ---
        mc_backend = None
        try:
            from services.search_backends.mediacrawler_backend import (
                MediaCrawlerBackend,
                MediaCrawlerCollector,
            )
            mc_backend = MediaCrawlerBackend(
                base_url=self._mediacrawler_url,
                login_type=self._mediacrawler_login_type,
                headless=self._mediacrawler_headless,
            )
        except Exception:
            logger.warning(
                "Failed to import MediaCrawlerBackend; "
                "will use search-engine backends only",
                exc_info=True,
            )

        # --- xiaohongshu ---
        try:
            from services.search_collectors.xiaohongshu_search_collector import (
                XiaohongshuSearchCollector,
            )

            xhs_fallback = XiaohongshuSearchCollector()
            if mc_backend is not None:
                from services.search_backends.mediacrawler_backend import (
                    MediaCrawlerCollector,
                )
                self.register_collector(
                    "xiaohongshu",
                    MediaCrawlerCollector("xiaohongshu", mc_backend, fallback=xhs_fallback),
                )
            else:
                self.register_collector("xiaohongshu", xhs_fallback)
        except Exception:
            logger.warning(
                "Failed to set up xiaohongshu collector; "
                "xiaohongshu platform will be unavailable",
                exc_info=True,
            )

        # --- zhihu ---
        try:
            from services.search_collectors.zhihu_search_collector import (
                ZhihuSearchCollector,
            )

            zhihu_fallback = ZhihuSearchCollector()
            if mc_backend is not None:
                from services.search_backends.mediacrawler_backend import (
                    MediaCrawlerCollector,
                )
                self.register_collector(
                    "zhihu",
                    MediaCrawlerCollector("zhihu", mc_backend, fallback=zhihu_fallback),
                )
            else:
                self.register_collector("zhihu", zhihu_fallback)
        except Exception:
            logger.warning(
                "Failed to set up zhihu collector; "
                "zhihu platform will be unavailable",
                exc_info=True,
            )

        # --- bilibili ---
        try:
            from services.search_collectors.bili_search_collector import (
                BiliSearchCollector,
            )

            bili_fallback = BiliSearchCollector()
            if mc_backend is not None:
                from services.search_backends.mediacrawler_backend import (
                    MediaCrawlerCollector,
                )
                self.register_collector(
                    "bilibili",
                    MediaCrawlerCollector("bilibili", mc_backend, fallback=bili_fallback),
                )
            else:
                self.register_collector("bilibili", bili_fallback)
        except Exception:
            logger.warning(
                "Failed to set up bilibili collector; "
                "bilibili platform will be unavailable",
                exc_info=True,
            )

    def _resolve_platforms(self, platforms: list[str] | None) -> list[str]:
        """Resolve requested platforms to registered names.

        If *platforms* is ``None`` or empty, returns all registered platforms.
        Unknown platform names are logged as warnings and skipped.
        """
        if not platforms:
            return self.registered_platforms()

        resolved: list[str] = []
        for name in platforms:
            key = name.strip().lower()
            if key not in self._registry:
                logger.warning(
                    "No collector registered for platform %r; skipping", name
                )
                continue
            resolved.append(key)
        return resolved

    def _search_single(
        self, platform: str, topic: str, max_results: int
    ) -> PlatformSearchResult:
        """Execute search on a single platform collector."""
        collector = self._registry[platform]
        try:
            results = collector.search(topic, max_results=max_results)
            return PlatformSearchResult(
                platform=platform,
                results=results,
                backend=self._collector_backend_name(collector),
                degraded=bool(getattr(collector, "last_degraded", False)),
                warning=getattr(collector, "last_warning", None),
            )
        except NotImplementedError:
            raise
        except Exception as exc:
            msg = f"{type(exc).__name__}: {exc}"
            logger.warning(msg, exc_info=True)
            return PlatformSearchResult(
                platform=platform,
                backend=self._collector_backend_name(collector),
                degraded=True,
                error=msg,
            )

    @staticmethod
    def _collector_backend_name(collector: SearchCollector) -> str:
        last_backend = getattr(collector, "last_backend", None)
        if last_backend:
            return str(last_backend)
        backend = getattr(collector, "_backend", None)
        name = type(backend).__name__ if backend is not None else type(collector).__name__
        aliases = {
            "HttpxBingCnBackend": "bing_cn",
            "SogouZhihuBackend": "sogou_zhihu",
            "HttpxDuckDuckGoBackend": "duckduckgo",
        }
        return aliases.get(name, name)
