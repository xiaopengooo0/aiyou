"""爱游 — SearXNG 异步客户端。

基于 httpx.AsyncClient 直接调用 SearXNG JSON API，
专为 FastAPI 异步架构设计。

为什么不使用 searxng_search 库:
  1. 该库仅支持同步 httpx.Client，会阻塞事件循环
  2. 不支持 time_range / engines 等关键参数
  3. 返回结果丢失 score / publishedDate / engines 等元数据
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import quote, urlencode

import httpx

logger = logging.getLogger(__name__)

# 平台 → site: 过滤器映射
PLATFORM_SITE_FILTERS: dict[str, str] = {
    "xiaohongshu": "site:xiaohongshu.com",
    "zhihu": "site:zhihu.com",
    "bilibili": "site:bilibili.com",
    "mafengwo": "site:mafengwo.cn",
    "ctrip": "site:ctrip.com OR site:youbbs.ctrip.com",
    "weibo": "site:weibo.com",
    "douyin": "site:douyin.com",
    "dianping": "site:dianping.com",
}

# 搜索结果 URL → 内容类型推断
PLATFORM_SOURCE_TYPE: dict[str, str] = {
    "xiaohongshu.com": "social",
    "zhihu.com": "article",
    "bilibili.com": "video",
    "mafengwo.cn": "article",
    "ctrip.com": "article",
    "weibo.com": "social",
    "douyin.com": "video",
    "dianping.com": "article",
}


@dataclass
class SearXNGResult:
    """单条搜索结果。"""
    title: str
    url: str
    content: str
    engine: str = ""
    engines: list[str] = field(default_factory=list)
    score: float = 0.0
    category: str = ""
    published_date: str | None = None
    thumbnail: str = ""


@dataclass
class SearXNGResponse:
    """SearXNG 搜索响应。"""
    query: str
    results: list[SearXNGResult]
    suggestions: list[str] = field(default_factory=list)
    answers: list[str] = field(default_factory=list)
    number_of_results: int = 0
    # SearXNG serializes these as [engine, reason] pairs. Some versions may
    # still return a plain engine string, so callers must accept both shapes.
    unresponsive_engines: list[Any] = field(default_factory=list)


def infer_source_type(url: str) -> str:
    """从 URL 推断内容来源类型。"""
    for domain, stype in PLATFORM_SOURCE_TYPE.items():
        if domain in url:
            return stype
    return "article"


def infer_platform(url: str) -> str | None:
    """从 URL 推断来源平台。"""
    for platform_key, site_filter in PLATFORM_SITE_FILTERS.items():
        # 提取 site: 后面的域名
        domain = site_filter.replace("site:", "").split(" OR ")[0].strip()
        if domain in url:
            return platform_key
    return None


class SearXNGAsyncClient:
    """SearXNG 异步客户端。

    使用方法::

        async with SearXNGAsyncClient() as client:
            resp = await client.search("川西自驾攻略")
            resp = await client.search_platform("xiaohongshu", "大理旅行")
    """

    def __init__(
        self,
        base_url: str = "http://localhost:8081",
        timeout: float = 15.0,
        default_language: str = "zh-CN",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.default_language = default_language
        self._client: httpx.AsyncClient | None = None
        self._timeout = timeout

    def _ensure_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self._timeout,
                follow_redirects=True,
                trust_env=False,
            )
        return self._client

    async def search(
        self,
        query: str,
        *,
        engines: str | None = "bing,sogou,360search",
        language: str | None = None,
        pageno: int = 1,
        time_range: str | None = None,
        categories: str | None = None,
        safesearch: int = 0,
    ) -> SearXNGResponse:
        """执行搜索。

        Args:
            query: 搜索查询，支持 site: 语法。
            engines: 指定搜索引擎，逗号分隔。
            language: 语言代码，默认 zh-CN。
            pageno: 页码，从 1 开始。
            time_range: 时间过滤 day/week/month/year。
            categories: 搜索类别 general/images/videos/news 等。
            safesearch: 0=关闭, 1=适度, 2=严格。

        Returns:
            SearXNGResponse 结构化响应。
        """
        params: dict[str, Any] = {
            "q": query,
            "format": "json",
            "language": language or self.default_language,
            "pageno": pageno,
            "safesearch": safesearch,
        }
        if engines:
            params["engines"] = engines
        if time_range:
            params["time_range"] = time_range
        if categories:
            params["categories"] = categories

        client = self._ensure_client()
        # SearXNG engine names may contain spaces (for example
        # ``bing videos``). httpx's default form-style ``+`` encoding makes
        # those names fail to match; percent-encode spaces explicitly.
        query_string = urlencode(params, doseq=True, quote_via=quote)
        resp = await client.get(f"/search?{query_string}")
        resp.raise_for_status()
        data = resp.json()

        results = [
            SearXNGResult(
                title=item.get("title", ""),
                url=item.get("url", ""),
                content=item.get("content", ""),
                engine=item.get("engine", ""),
                engines=item.get("engines", []),
                score=item.get("score", 0.0),
                category=item.get("category", ""),
                published_date=item.get("publishedDate"),
                thumbnail=item.get("thumbnail", ""),
            )
            for item in data.get("results", [])
        ]

        return SearXNGResponse(
            query=data.get("query", query),
            results=results,
            suggestions=data.get("suggestions", []),
            answers=data.get("answers", []),
            number_of_results=data.get("number_of_results", 0),
            unresponsive_engines=data.get("unresponsive_engines", []),
        )

    async def search_platform(
        self,
        platform: str,
        topic: str,
        time_range: str | None = None,
    ) -> SearXNGResponse:
        """按平台定向搜索。

        Args:
            platform: 平台名称，如 xiaohongshu / zhihu / bilibili。
            topic: 搜索主题。
            time_range: 时间过滤。

        Returns:
            SearXNGResponse。
        """
        site_filter = PLATFORM_SITE_FILTERS.get(platform, "")

        if platform == "bilibili":
            # General web engines currently return no results for Bing's
            # ``site:bilibili.com`` query, while video engines return rich B站
            # results. Search by travel intent first, then enforce the domain
            # boundary locally.
            response = await self.search(
                query=f"{topic} 旅游",
                engines="bing videos",
                categories="videos",
                time_range=time_range,
            )
            response.results = [
                item for item in response.results if "bilibili.com" in item.url
            ]
            response.number_of_results = len(response.results)
            if response.results:
                # Failures from unrelated default video engines must not mark
                # a successful B站 fallback as degraded.
                response.unresponsive_engines = []
            return response

        query = f"{site_filter} {topic}" if site_filter else topic
        return await self.search(query=query, time_range=time_range)

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    async def __aenter__(self) -> SearXNGAsyncClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()
