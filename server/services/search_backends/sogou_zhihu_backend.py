"""Search backend using Sogou's Zhihu-specific vertical search.

Queries ``zhihu.sogou.com/zhihu`` which returns actual ``zhihu.com``
URLs with titles and snippets — no ``site:`` prefix needed.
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


class SogouZhihuBackend:
    """Search backend using Sogou's Zhihu-specific vertical search.

    Queries ``zhihu.sogou.com/zhihu`` which returns actual ``zhihu.com``
    URLs with titles and snippets.
    """

    _SEARCH_URL = "https://zhihu.sogou.com/zhihu"

    def __init__(self, timeout: int = _DEFAULT_TIMEOUT_SECONDS) -> None:
        self._timeout = timeout

    def __call__(self, query: str, *, max_results: int) -> str:
        """Perform the search and return raw HTML.

        The *query* should contain only topic keywords — no ``site:`` prefix.
        """
        try:
            with httpx.Client(timeout=self._timeout, follow_redirects=True) as client:
                response = client.get(
                    self._SEARCH_URL,
                    params={"query": query},
                    headers={
                        "User-Agent": _USER_AGENT,
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    },
                )
                response.raise_for_status()
                return response.text
        except httpx.HTTPError as exc:
            logger.warning("Sogou Zhihu search HTTP error: %s", exc)
            raise
