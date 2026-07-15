"""爱游 — 采集入库脚本。

通过 MultiChannelSearchService 搜索采集内容，
映射为 MappedSearchResult 后持久化到数据库。

用法:
    cd server
    python -m scripts.collect_and_persist "大理 自驾攻略"
    python -m scripts.collect_and_persist "青岛 环海自驾" --platforms zhihu xiaohongshu
    python -m scripts.collect_and_persist "川西 小环线" --max-per-platform 5
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
import os

# 确保 server/ 在 sys.path 上
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.session import AsyncSessionLocal
from services.content_collection_service import (
    collect_article_source,
    collect_content_source,
    collect_video_source,
)
from services.multi_channel_search_service import MultiChannelSearchService
from services.search_result_mapper import MappedSearchResult

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def persist_mapped_result(
    platform: str,
    mapped: MappedSearchResult,
) -> dict:
    """将一条 MappedSearchResult 持久化到数据库。

    返回简要结果摘要。
    """
    async with AsyncSessionLocal() as db:
        try:
            # 有文章附属
            if mapped.article is not None:
                source_out, article_out = await collect_article_source(
                    mapped.source, mapped.article, db,
                )
                return {
                    "status": "ok",
                    "platform": platform,
                    "source_id": str(source_out.id),
                    "type": "article",
                    "title": source_out.title[:80],
                    "url": source_out.url[:120],
                }

            # 有视频附属
            if mapped.video is not None:
                source_out, video_out = await collect_video_source(
                    mapped.source, mapped.video, db,
                )
                return {
                    "status": "ok",
                    "platform": platform,
                    "source_id": str(source_out.id),
                    "type": "video",
                    "title": source_out.title[:80],
                    "url": source_out.url[:120],
                }

            # 纯来源（无附属）
            source_out = await collect_content_source(mapped.source, db)
            return {
                "status": "ok",
                "platform": platform,
                "source_id": str(source_out.id),
                "type": "source_only",
                "title": source_out.title[:80],
                "url": source_out.url[:120],
            }
        except Exception as e:
            logger.error("Failed to persist result from %s: %s", platform, e, exc_info=True)
            return {
                "status": "error",
                "platform": platform,
                "error": str(e)[:200],
                "url": mapped.source.url[:120],
            }


async def run_collection(
    topic: str,
    platforms: list[str] | None,
    max_per_platform: int,
) -> list[dict]:
    """执行采集入库并返回结果摘要列表。"""
    svc = MultiChannelSearchService()
    registered = svc.registered_platforms()
    logger.info("Registered platforms: %s", registered)

    # 搜索并映射
    mapped_results = svc.search_and_map(
        topic,
        platforms=platforms,
        max_per_platform=max_per_platform,
    )
    logger.info("Total mapped results: %d", len(mapped_results))

    if not mapped_results:
        logger.warning("No results returned from any platform")
        return []

    # 持久化
    summaries: list[dict] = []
    for platform, mapped in mapped_results:
        summary = await persist_mapped_result(platform, mapped)
        summaries.append(summary)
        status = summary.get("status", "unknown")
        title = summary.get("title", "?")[:60]
        logger.info("  [%s] %s: %s", platform, status, title)

    return summaries


def main() -> None:
    parser = argparse.ArgumentParser(
        description="采集内容并持久化到数据库",
    )
    parser.add_argument(
        "topic",
        help="搜索主题，如 '大理 自驾攻略'",
    )
    parser.add_argument(
        "--platforms",
        nargs="*",
        default=None,
        help="指定平台（如 xiaohongshu zhihu bilibili），默认全部",
    )
    parser.add_argument(
        "--max-per-platform",
        type=int,
        default=5,
        help="每平台最大结果数（默认 5）",
    )
    args = parser.parse_args()

    logger.info("=== 开始采集 ===")
    logger.info("Topic: %s", args.topic)
    logger.info("Platforms: %s", args.platforms or "ALL")
    logger.info("Max per platform: %d", args.max_per_platform)

    summaries = asyncio.run(
        run_collection(args.topic, args.platforms, args.max_per_platform)
    )

    # 输出汇总
    ok = sum(1 for s in summaries if s.get("status") == "ok")
    err = sum(1 for s in summaries if s.get("status") == "error")
    logger.info("=== 采集完成 ===")
    logger.info("成功: %d, 失败: %d, 总计: %d", ok, err, len(summaries))

    print(json.dumps(summaries, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
