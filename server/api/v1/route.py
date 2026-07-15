"""爱游 — 推荐路线 API 路由。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select

from app.dependencies import get_current_user, get_db
from models.db import RecommendedRoute, User
from models.schemas import RecommendedRouteOut
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter()


@router.get("", response_model=list[RecommendedRouteOut])
async def list_recommended_routes(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[RecommendedRouteOut]:
    """获取推荐路线列表。"""
    result = await db.execute(
        select(RecommendedRoute)
        .where(RecommendedRoute.is_active == True)
        .order_by(RecommendedRoute.sort_order, RecommendedRoute.created_at.desc())
    )
    routes = result.scalars().all()

    # 如果没有数据，返回种子数据
    if not routes:
        routes = await _seed_routes(db)

    return [RecommendedRouteOut.model_validate(r) for r in routes]


async def _seed_routes(db: AsyncSession) -> list[RecommendedRoute]:
    """插入精选推荐路线种子数据。"""
    seed_data = [
        RecommendedRoute(
            title="川西小环线",
            subtitle="雪山、草原、藏寨的视觉盛宴",
            origin_name="成都",
            destination_name="成都",
            origin_lat=30.5728,
            origin_lng=104.0668,
            destination_lat=30.5728,
            destination_lng=104.0668,
            total_distance_km=1100,
            total_days=5,
            highlights=["四姑娘山", "丹巴藏寨", "塔公草原", "新都桥"],
            tags=["川西", "雪山", "自驾环线"],
            description="从成都出发，经都江堰、四姑娘山、丹巴、八美、塔公、新都桥、康定返回成都，全程约1100公里，5天行程。沿途雪山、草原、藏寨交相辉映，是川西最经典的自驾环线。",
            sort_order=1,
        ),
        RecommendedRoute(
            title="海南环岛",
            subtitle="椰风海韵的环岛之旅",
            origin_name="海口",
            destination_name="海口",
            origin_lat=20.0174,
            origin_lng=110.3494,
            destination_lat=20.0174,
            destination_lng=110.3494,
            total_distance_km=850,
            total_days=6,
            highlights=["三亚湾", "天涯海角", "蜈支洲岛", "博鳌"],
            tags=["海南", "海滨", "环岛"],
            description="从海口出发，东线南下经文昌、博鳌、万宁、陵水到三亚，再经西线返回海口。全程约850公里，6天行程。热带海滨风光、椰林公路，适合冬季出行。",
            sort_order=2,
        ),
        RecommendedRoute(
            title="皖南川藏线",
            subtitle="华东最美自驾天路",
            origin_name="宁国",
            destination_name="泾县",
            origin_lat=30.6338,
            origin_lng=118.9564,
            destination_lat=30.6887,
            destination_lng=118.4134,
            total_distance_km=120,
            total_days=2,
            highlights=["青龙湾", "桃岭公路", "水墨汀溪", "月亮湾"],
            tags=["皖南", "山水", "短途"],
            description="从宁国到泾县的皖南川藏线，全长约120公里，是华东地区最热门的自驾路线之一。沿途穿越青龙湾、桃岭七十二拐、水墨汀溪，山路蜿蜒景色壮美。",
            sort_order=3,
        ),
        RecommendedRoute(
            title="青海湖环线",
            subtitle="天空之镜与油菜花海",
            origin_name="西宁",
            destination_name="西宁",
            origin_lat=36.6171,
            origin_lng=101.7782,
            destination_lat=36.6171,
            destination_lng=101.7782,
            total_distance_km=360,
            total_days=3,
            highlights=["塔尔寺", "青海湖", "茶卡盐湖", "日月山"],
            tags=["青海", "湖泊", "短途环线"],
            description="从西宁出发，经塔尔寺、日月山到达青海湖，再前往茶卡盐湖后返回西宁。全程约360公里，3天行程。7-8月油菜花盛开时最美，天空之镜令人震撼。",
            sort_order=4,
        ),
    ]
    for route in seed_data:
        db.add(route)
    await db.commit()
    return seed_data
