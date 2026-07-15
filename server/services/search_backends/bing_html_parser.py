"""Parser for Bing CN HTML search results.

Bing CN returns result blocks in ``<li class="b_algo">`` elements::

    <li class="b_algo">
        <h2><a href="https://actual-url">Title Text</a></h2>
        <div class="b_caption">
            <p>Snippet text here...</p>
        </div>
    </li>
"""

from __future__ import annotations

import re

_STRIP_TAGS = re.compile(r"<[^>]+>")

# Bing result blocks
_BING_RESULT_BLOCK = re.compile(
    r'<li[^>]+class="b_algo"[^>]*>(.*?)</li>',
    re.DOTALL | re.IGNORECASE,
)

# Link inside <h2> or directly in block — first meaningful <a> with href
_H2_LINK = re.compile(
    r'<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>',
    re.DOTALL | re.IGNORECASE,
)
_FALLBACK_LINK = re.compile(
    r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>',
    re.DOTALL | re.IGNORECASE,
)

# Snippet: <p> inside <div class="b_caption">, or first <p> in block
_CAPTION_SNIPPET = re.compile(
    r'<div[^>]+class="b_caption"[^>]*>.*?<p[^>]*>(.*?)</p>',
    re.DOTALL | re.IGNORECASE,
)
_FALLBACK_SNIPPET = re.compile(
    r'<p[^>]*>(.*?)</p>',
    re.DOTALL | re.IGNORECASE,
)


def _strip_html(text: str) -> str:
    """Remove HTML tags and collapse whitespace."""
    clean = _STRIP_TAGS.sub("", text)
    return " ".join(clean.split()).strip()


def parse_bing_html(
    html: str,
    max_results: int,
    url_pattern: re.Pattern[str] | None = None,
) -> list[tuple[str, str, str | None]]:
    """Parse Bing CN HTML into ``(url, title, snippet)`` tuples.

    Args:
        html: Raw HTML from Bing CN search results page.
        max_results: Maximum number of results to return.
        url_pattern: If provided, only results whose URL matches this
            pattern are kept.  If *None*, all results are returned.

    Returns:
        List of ``(url, title, snippet)`` tuples, deduplicated by URL.
    """
    results: list[tuple[str, str, str | None]] = []
    seen_urls: set[str] = set()

    for block_match in _BING_RESULT_BLOCK.finditer(html):
        if len(results) >= max_results:
            break

        block = block_match.group(1)

        # Extract URL + title
        link_match = _H2_LINK.search(block)
        if not link_match:
            link_match = _FALLBACK_LINK.search(block)
        if not link_match:
            continue

        url = link_match.group(1).strip()
        title = _strip_html(link_match.group(2))

        # Skip Bing internal / javascript URLs
        if not url.startswith("http"):
            continue

        # Apply URL pattern filter if provided
        if url_pattern is not None and not url_pattern.search(url):
            continue

        # Deduplicate by URL
        if url in seen_urls:
            continue
        seen_urls.add(url)

        # Extract snippet
        snippet_match = _CAPTION_SNIPPET.search(block)
        if not snippet_match:
            snippet_match = _FALLBACK_SNIPPET.search(block)
        snippet = _strip_html(snippet_match.group(1)) if snippet_match else None
        if snippet == "":
            snippet = None

        # Bing sometimes prepends the domain to the title, e.g.
        # "xiaohongshu.com › explore › abc123Title Text"
        # Strip everything before the first actual word boundary.
        if "›" in title:
            parts = title.split("›")
            title = parts[-1].strip()

        results.append((url, title, snippet))

    return results
