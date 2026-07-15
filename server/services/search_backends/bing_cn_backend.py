"""Search backend using Bing China (cn.bing.com) HTML search.

Bing CN is accessible from mainland China and returns parseable HTML
result pages.  Its ``site:`` operator is unreliable, so callers should
filter results by URL pattern after parsing.
"""

from __future__ import annotations

import logging

import httpx

logger = logging.getLogger(__name__)

_DEFAULT_TIMEOUT_SECONDS = 15

_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/125.0.0.0 Safari/537.36"
)


class HttpxBingCnBackend:
    """Search backend using Bing China (cn.bing.com) HTML search.

    Bing CN's ``site:`` operator is unreliable, so this backend:

    1. Issues the search query as-is (including ``site:`` prefix if present).
    2. Returns raw HTML for the caller's parse function to filter by URL pattern.
    """

    _SEARCH_URL = "https://cn.bing.com/search"

    def __init__(self, timeout: int = _DEFAULT_TIMEOUT_SECONDS) -> None:
        self._timeout = timeout

    def __call__(self, query: str, *, max_results: int) -> str:
        """Perform the search and return raw HTML."""
        try:
            with httpx.Client(timeout=self._timeout, follow_redirects=True) as client:
                response = client.get(
                    self._SEARCH_URL,
                    params={"q": query},
                    headers={
                        "User-Agent": _USER_AGENT,
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                    },
                )
                response.raise_for_status()
                return response.text
        except httpx.HTTPError as exc:
            logger.warning("Bing CN search HTTP error: %s", exc)
            raise
