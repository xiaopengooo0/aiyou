from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from services.searxng_client import SearXNGAsyncClient, SearXNGResponse, SearXNGResult


@pytest.mark.asyncio
async def test_bilibili_search_uses_video_results_and_filters_domain() -> None:
    client = SearXNGAsyncClient()
    client.search = AsyncMock(  # type: ignore[method-assign]
        return_value=SearXNGResponse(
            query="青岛 旅游 攻略",
            results=[
                SearXNGResult(title="B站攻略", url="https://www.bilibili.com/video/BV123", content=""),
                SearXNGResult(title="其他视频", url="https://example.com/video/1", content=""),
            ],
            unresponsive_engines=[["vimeo", "access denied"]],
        )
    )

    response = await client.search_platform("bilibili", "青岛")

    assert [item.url for item in response.results] == ["https://www.bilibili.com/video/BV123"]
    assert response.unresponsive_engines == []
    client.search.assert_awaited_once_with(
        query="青岛 旅游",
        engines="bing videos",
        categories="videos",
        time_range=None,
    )
