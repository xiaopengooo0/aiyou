"""Parser for Sogou Zhihu HTML search results.

Sogou's Zhihu vertical search (``zhihu.sogou.com/zhihu``) returns
links to ``zhihu.com`` and ``zhuanlan.zhihu.com`` pages with titles
and optional snippets.
"""

from __future__ import annotations

import re

_STRIP_TAGS = re.compile(r"<[^>]+>")

# Match Zhihu links in href attributes
_ZHIHU_LINK = re.compile(
    r'<a[^>]+href="(https?://(?:www\.|zhuanlan\.)?zhihu\.com/[^"]+)"[^>]*>(.*?)</a>',
    re.DOTALL | re.IGNORECASE,
)

# Snippet: <p> tags that contain substantial text
_SNIPPET_BLOCK = re.compile(
    r'<p[^>]*>(.*?)</p>',
    re.DOTALL | re.IGNORECASE,
)

# Patterns for cleaning titles
_ZHIHU_SUFFIX = re.compile(r"\s*[-–—]\s*知乎\s*$")
_ZHIHU_PREFIX = re.compile(r"^知乎\s*[-–—]\s*")


def _strip_html(text: str) -> str:
    """Remove HTML tags and collapse whitespace."""
    clean = _STRIP_TAGS.sub("", text)
    return " ".join(clean.split()).strip()


def _clean_title(title: str) -> str:
    """Remove Sogou-added Zhihu branding from titles."""
    title = _ZHIHU_SUFFIX.sub("", title)
    title = _ZHIHU_PREFIX.sub("", title)
    return title.strip()


def parse_sogou_zhihu_html(
    html: str,
    max_results: int,
) -> list[tuple[str, str, str | None]]:
    """Parse Sogou Zhihu HTML into ``(url, title, snippet)`` tuples.

    Args:
        html: Raw HTML from Sogou Zhihu search results page.
        max_results: Maximum number of results to return.

    Returns:
        List of ``(url, title, snippet)`` tuples, deduplicated by URL.
    """
    results: list[tuple[str, str, str | None]] = []
    seen_urls: set[str] = set()

    for link_match in _ZHIHU_LINK.finditer(html):
        if len(results) >= max_results:
            break

        url = link_match.group(1).strip()
        title = _clean_title(_strip_html(link_match.group(2)))

        if not title:
            continue

        # Deduplicate by URL
        if url in seen_urls:
            continue
        seen_urls.add(url)

        results.append((url, title, None))

    return results
