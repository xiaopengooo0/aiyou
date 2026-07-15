"""Zhihu public search collector.

Uses a pluggable *search backend* to perform public web searches
restricted to ``site:zhihu.com``, then parses the results
into ``StructuredSearchResult`` objects.

v1 strategy:
    - Query a public search engine with ``site:zhihu.com`` prefix
    - Extract title / URL / snippet from the search results page
    - Return ``StructuredSearchResult`` list ready for ``map_search_results``

Design goals:
    - Pluggable ``SearchBackend`` protocol for different providers
    - Standalone usage OR as building block in a multi-channel orchestrator
    - No browser automation / Playwright dependency
"""

from __future__ import annotations

import logging
import re
from typing import Protocol, runtime_checkable

import httpx

from services.search_result_mapper import (
    MappedSearchResult,
    StructuredSearchResult,
    map_search_results,
)

logger = logging.getLogger(__name__)

# ────────────────────────────────────────────
# Constants
# ────────────────────────────────────────────

_ZHIHU_SITE_PREFIX = "site:zhihu.com"
_DEFAULT_MAX_RESULTS = 10
_DEFAULT_TIMEOUT_SECONDS = 15
_DEFAULT_LANGUAGE = "zh"

# Regex pattern for extracting Zhihu URLs from search results.
# Matches: zhihu.com/question/..., zhihu.com/answer/...,
#           zhihu.com/pin/..., zhihu.com/column/...
_ZHIHU_URL_PATTERN = re.compile(
    r"https?://(?:www\.)?zhihu\.com/"
    r"(?:question/\d+(?:/answer/\d+)?|answer/\d+|pin/\d+|column/[a-zA-Z0-9_-]+)",
    re.IGNORECASE,
)


# ────────────────────────────────────────────
# Exceptions
# ────────────────────────────────────────────


class ZhihuSearchError(Exception):
    """Raised when the search backend call fails."""


# ────────────────────────────────────────────
# Search backend protocol
# ────────────────────────────────────────────


@runtime_checkable
class SearchBackend(Protocol):
    """Callable protocol for pluggable search providers.

    A backend receives the constructed search query and returns
    the raw text/HTML response body for parsing.
    """

    def __call__(self, query: str, *, max_results: int) -> str: ...


# ────────────────────────────────────────────
# Default backend (httpx-based)
# ────────────────────────────────────────────


class HttpxDuckDuckGoBackend:
    """Default search backend using DuckDuckGo HTML search via ``httpx``.

    DuckDuckGo HTML endpoint is used because it is publicly accessible
    without API keys and returns parseable HTML.

    This backend is intentionally simple — it issues a single HTTP GET
    and returns the response text.  For production use consider swapping
    to a dedicated search API backend (SerpAPI, Bing, etc.).
    """

    _HTML_URL = "https://html.duckduckgo.com/html/"
    _USER_AGENT = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    )

    def __init__(self, timeout: int = _DEFAULT_TIMEOUT_SECONDS) -> None:
        self._timeout = timeout

    def __call__(self, query: str, *, max_results: int) -> str:
        """Perform the search and return raw HTML."""
        try:
            with httpx.Client(timeout=self._timeout, follow_redirects=True) as client:
                response = client.post(
                    self._HTML_URL,
                    data={"q": query, "kl": "cn-zh"},
                    headers={
                        "User-Agent": self._USER_AGENT,
                        "Accept": "text/html",
                    },
                )
                response.raise_for_status()
                return response.text
        except httpx.HTTPError as exc:
            raise ZhihuSearchError(
                f"Search backend HTTP error: {exc}"
            ) from exc


# ────────────────────────────────────────────
# Result parsing
# ────────────────────────────────────────────

# DuckDuckGo HTML result blocks are delimited by ``<div class="result">``.
# Inside each block we look for:
#   - ``<a rel="nofollow" class="result__a" href="...">title</a>``
#   - ``<a class="result__snippet" ...>snippet text</a>``
#   - ``<span class="result__url">domain</span>``

_DD_RESULT_BLOCK = re.compile(
    r'<div[^>]+class="result[^"]*"[^>]*>(.*?)</div>\s*(?=<div[^>]+class="result|$)',
    re.DOTALL | re.IGNORECASE,
)
_DD_TITLE_LINK = re.compile(
    r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>',
    re.DOTALL | re.IGNORECASE,
)
_DD_SNIPPET = re.compile(
    r'<a[^>]+class="result__snippet"[^>]*>(.*?)</a>',
    re.DOTALL | re.IGNORECASE,
)
_STRIP_TAGS = re.compile(r"<[^>]+>")


def _strip_html(text: str) -> str:
    """Remove HTML tags and collapse whitespace."""
    clean = _STRIP_TAGS.sub("", text)
    return " ".join(clean.split()).strip()


def _parse_ddg_html(html: str, max_results: int) -> list[StructuredSearchResult]:
    """Parse DuckDuckGo HTML response into structured results.

    Only results whose URL matches a Zhihu URL pattern are kept.
    """
    results: list[StructuredSearchResult] = []
    for block_match in _DD_RESULT_BLOCK.finditer(html):
        if len(results) >= max_results:
            break

        block = block_match.group(1)

        title_match = _DD_TITLE_LINK.search(block)
        if not title_match:
            continue

        raw_url = title_match.group(1)
        title_text = _strip_html(title_match.group(2))

        snippet_match = _DD_SNIPPET.search(block)
        snippet_text = _strip_html(snippet_match.group(1)) if snippet_match else ""

        # DuckDuckGo wraps URLs through a redirect — try to extract the
        # actual destination URL from the ``uddg`` query parameter.
        actual_url = _extract_actual_url(raw_url)

        if not actual_url or not _ZHIHU_URL_PATTERN.match(actual_url):
            continue

        results.append(
            StructuredSearchResult(
                url=actual_url,
                title=title_text[:300],
                source_type_hint="zhihu",
                summary=snippet_text[:500] if snippet_text else None,
                language=_DEFAULT_LANGUAGE,
            )
        )

    return results


def _extract_actual_url(raw_url: str) -> str:
    """Extract the destination URL from a DuckDuckGo redirect link.

    DuckDuckGo HTML results wrap URLs like::
        //duckduckgo.com/l/?uddg=<encoded-url>&...

    If the ``uddg`` parameter is present, decode and return it.
    Otherwise return ``raw_url`` as-is.
    """
    from urllib.parse import parse_qs, urlparse

    parsed = urlparse(raw_url)
    if parsed.query:
        qs = parse_qs(parsed.query)
        uddg_values = qs.get("uddg")
        if uddg_values:
            return uddg_values[0]
    return raw_url


def _parse_bing_html(html: str, max_results: int) -> list[StructuredSearchResult]:
    """Parse Bing CN HTML response into structured results.

    Only results whose URL matches a Zhihu URL pattern are kept.
    Snippet is attached as article body_text.
    """
    from services.search_backends.bing_html_parser import parse_bing_html
    from services.search_result_mapper import ArticleData

    raw = parse_bing_html(html, max_results, url_pattern=_ZHIHU_URL_PATTERN)
    results: list[StructuredSearchResult] = []
    for url, title, snippet in raw:
        article_data = None
        if snippet:
            article_data = ArticleData(
                body_text=snippet[:2000],
                word_count=len(snippet),
            )
        results.append(
            StructuredSearchResult(
                url=url,
                title=title[:300],
                source_type_hint="zhihu",
                summary=snippet[:500] if snippet else None,
                language=_DEFAULT_LANGUAGE,
                article=article_data,
            )
        )
    return results


def _parse_sogou_html(html: str, max_results: int) -> list[StructuredSearchResult]:
    """Parse Sogou Zhihu HTML response into structured results."""
    from services.search_backends.sogou_html_parser import parse_sogou_zhihu_html
    from services.search_result_mapper import ArticleData

    raw = parse_sogou_zhihu_html(html, max_results)
    results: list[StructuredSearchResult] = []
    for url, title, snippet in raw:
        article_data = None
        if snippet:
            article_data = ArticleData(
                body_text=snippet[:2000],
                word_count=len(snippet),
            )
        results.append(
            StructuredSearchResult(
                url=url,
                title=title[:300],
                source_type_hint="zhihu",
                summary=snippet[:500] if snippet else None,
                language=_DEFAULT_LANGUAGE,
                article=article_data,
            )
        )
    return results


# ────────────────────────────────────────────
# Collector
# ────────────────────────────────────────────


class ZhihuSearchCollector:
    """Collects Zhihu content via public web search.

    Usage::

        collector = ZhihuSearchCollector()
        results = collector.search("青岛 旅游攻略", max_results=5)

        # With convenience chain:
        mapped = collector.search_and_map("青岛 旅游攻略")
    """

    def __init__(
        self,
        backend: SearchBackend | None = None,
    ) -> None:
        if backend is None:
            from services.search_backends.sogou_zhihu_backend import SogouZhihuBackend
            backend = SogouZhihuBackend()
        self._backend: SearchBackend = backend

    def search(
        self,
        query: str,
        *,
        max_results: int = _DEFAULT_MAX_RESULTS,
    ) -> list[StructuredSearchResult]:
        """Search Zhihu content for *query*.

        Args:
            query: Free-text search query (e.g. ``"青岛 自驾攻略"``).
            max_results: Maximum number of results to return.

        Returns:
            List of ``StructuredSearchResult`` with ``source_type_hint="zhihu"``.
            Returns an empty list on no results or parseable content.
        """
        if not query or not query.strip():
            return []

        # Sogou Zhihu backend searches zhihu.com natively — no site: prefix.
        # DDG / Bing backends use the site: prefix for filtering.
        backend_name = type(self._backend).__name__
        if "Sogou" in backend_name:
            full_query = query.strip()
        else:
            full_query = f"{_ZHIHU_SITE_PREFIX} {query.strip()}"
        logger.info("Zhihu search: %r (max_results=%d)", full_query, max_results)

        try:
            raw_html = self._backend(full_query, max_results=max_results)
        except ZhihuSearchError:
            logger.warning("Search backend failed for query: %r", query, exc_info=True)
            return []
        except Exception:
            logger.warning("Unexpected search error for query: %r", query, exc_info=True)
            return []

        if not raw_html:
            return []

        # Choose parser based on backend type
        backend_name = type(self._backend).__name__
        if "Sogou" in backend_name:
            results = _parse_sogou_html(raw_html, max_results)
        elif "Bing" in backend_name:
            results = _parse_bing_html(raw_html, max_results)
        else:
            results = _parse_ddg_html(raw_html, max_results)
        logger.info("Zhihu search returned %d results for %r", len(results), query)
        return results

    def search_and_map(
        self,
        query: str,
        *,
        max_results: int = _DEFAULT_MAX_RESULTS,
    ) -> list[MappedSearchResult]:
        """Search and immediately map results via ``map_search_results``.

        Convenience method that chains ``search`` → ``map_search_results``
        in a single call.
        """
        raw = self.search(query, max_results=max_results)
        return map_search_results(raw)
