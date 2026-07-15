"""爱游 — 本地内容导入脚本骨架。

用法:
    python -m scripts.import_content --config path/to/config.json

功能:
    - 读取 JSON 配置文件
    - 创建或更新 CollectionTask 记录
    - 调用 content_collection_service 导入内容来源/文章/视频/链接

当前阶段仅支持本地/手动研究工作流，不涉及外部抓取。
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

# 确保项目根目录在 sys.path 中
SERVER_DIR = Path(__file__).resolve().parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))


async def run_import(config_path: str) -> None:
    """读取配置文件并执行导入流程。"""
    raw = Path(config_path).read_text(encoding="utf-8")
    config = json.loads(raw)

    task_name = config.get("name", "未命名导入任务")
    sources = config.get("sources", [])

    print(f"[import_content] 任务名称: {task_name}")
    print(f"[import_content] 待导入条目数: {len(sources)}")

    # ── 导入数据库会话 & 服务 ──
    from db.session import AsyncSessionLocal
    from models.enums import CollectionTaskStatus, CollectionTaskType
    from services.collection_task_service import create_task, update_task
    from services.content_collection_service import (
        collect_article_source,
        collect_content_source,
        collect_video_source,
    )
    from models.schemas import ContentSourceCreate, TravelArticleCreate, TravelVideoCreate

    async with AsyncSessionLocal() as db:
        # 创建采集任务记录
        task_out = await create_task(
            name=task_name,
            task_type=CollectionTaskType.BATCH_IMPORT,
            config=config,
            db=db,
        )
        print(f"[import_content] 已创建任务: {task_out.id}")

        # 更新状态为运行中
        await update_task(
            task_id=task_out.id,
            update_data={"status": CollectionTaskStatus.RUNNING},
            db=db,
        )

        imported = 0
        errors = 0
        for idx, entry in enumerate(sources, 1):
            try:
                source_type = entry.get("source_type", "article")
                source_body = ContentSourceCreate(**{
                    k: v for k, v in entry.items()
                    if k in ("url", "title", "source_type", "status", "freshness",
                             "author", "published_at", "summary", "language", "extra_metadata")
                })

                if source_type == "article" and "article" in entry:
                    article_body = TravelArticleCreate(
                        content_source_id=source_out_id_placeholder(),
                        **{k: v for k, v in entry["article"].items()
                           if k in ("body_text", "word_count", "cover_image_url", "key_points")},
                    )
                    source_out, article_out = await collect_article_source(source_body, article_body, db)
                    print(f"  [{idx}] 文章导入成功: {source_out.title} (source={source_out.id})")
                elif source_type == "video" and "video" in entry:
                    video_body = TravelVideoCreate(
                        content_source_id=source_out_id_placeholder(),
                        **{k: v for k, v in entry["video"].items()
                           if k in ("platform", "video_id", "duration_seconds", "thumbnail_url")},
                    )
                    source_out, video_out = await collect_video_source(source_body, video_body, db)
                    print(f"  [{idx}] 视频导入成功: {source_out.title} (source={source_out.id})")
                else:
                    source_out = await collect_content_source(source_body, db)
                    print(f"  [{idx}] 来源导入成功: {source_out.title} (source={source_out.id})")

                imported += 1
            except Exception as exc:
                errors += 1
                print(f"  [{idx}] 导入失败: {exc}")

        # 更新任务结果
        final_status = CollectionTaskStatus.COMPLETED if errors == 0 else CollectionTaskStatus.FAILED
        await update_task(
            task_id=task_out.id,
            update_data={
                "status": final_status,
                "result_summary": f"成功 {imported} 条，失败 {errors} 条",
            },
            db=db,
        )
        print(f"[import_content] 任务完成: {final_status.value} | 成功 {imported} | 失败 {errors}")


def main() -> None:
    parser = argparse.ArgumentParser(description="本地内容导入脚本")
    parser.add_argument("--config", required=True, help="JSON 配置文件路径")
    args = parser.parse_args()

    asyncio.run(run_import(args.config))


def source_out_id_placeholder():
    """为子记录 schema 提供占位 UUID，后续会被 collect_*_source 覆盖。"""
    from uuid import uuid4

    return uuid4()


if __name__ == "__main__":
    main()
