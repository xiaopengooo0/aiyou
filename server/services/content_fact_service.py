"""内容快照、原子事实和证据关联服务。"""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import ContentFact, ContentSource, ContentVersion, FactEvidenceLink
from models.extraction_schemas import TravelFactExtraction


def _fact_items(extraction: TravelFactExtraction) -> list[tuple[str, Any]]:
    values: list[tuple[str, Any]] = []
    for field in (
        "destination", "origin", "season", "budget", "total_days",
        "total_distance_km", "drive_difficulty", "road_conditions",
    ):
        value = getattr(extraction, field)
        if value is not None:
            values.append((field, value))
    for predicate, items in (
        ("route_point", extraction.route_points),
        ("highlight", extraction.highlights),
        ("tip", extraction.tips),
        ("parking_tip", extraction.parking_tips),
    ):
        for item in items or []:
            values.append((predicate, item.model_dump(mode="json") if hasattr(item, "model_dump") else item))
    return values


async def persist_extraction_facts(
    source: ContentSource,
    raw_content: str,
    extraction: TravelFactExtraction,
    db: AsyncSession,
) -> int:
    content_hash = hashlib.sha256(raw_content.encode("utf-8")).hexdigest()
    version = (await db.execute(
        select(ContentVersion).where(
            ContentVersion.content_source_id == source.id,
            ContentVersion.content_hash == content_hash,
        )
    )).scalar_one_or_none()
    if version is None:
        max_version = await db.scalar(
            select(func.max(ContentVersion.version_no)).where(
                ContentVersion.content_source_id == source.id,
            )
        )
        version = ContentVersion(
            content_source_id=source.id,
            version_no=int(max_version or 0) + 1,
            content_hash=content_hash,
            raw_content=raw_content,
            cleaned_content=raw_content.strip(),
            capture_method="search_summary",
        )
        db.add(version)
        await db.flush()

    existing_count = await db.scalar(
        select(func.count(ContentFact.id)).where(ContentFact.content_version_id == version.id)
    )
    if existing_count:
        return 0

    observed_at = source.published_at or source.fetched_at or datetime.now(timezone.utc)
    subject_name = extraction.destination or source.title
    subject_type = "destination" if extraction.destination else "content"
    confidence = Decimal(str(max(0.0, min(1.0, extraction.confidence))))
    created = 0
    for predicate, value in _fact_items(extraction):
        fact = ContentFact(
            content_source_id=source.id,
            content_version_id=version.id,
            subject_type=subject_type,
            subject_name=subject_name,
            predicate=predicate,
            value={"value": value},
            confidence=confidence,
            observed_at=observed_at,
            extractor="llm_extraction_service",
            prompt_version="1",
        )
        db.add(fact)
        await db.flush()
        db.add(FactEvidenceLink(
            fact_id=fact.id,
            content_source_id=source.id,
            content_version_id=version.id,
            snippet=extraction.source_snippet or raw_content[:500],
        ))
        created += 1
    await db.commit()
    return created
