-- ============================================================
-- 爱游 (ÀiYóu) — PostgreSQL 初始化建表脚本
-- 版本: 1.0
-- 数据库: aiyou
-- 说明: 基于 models/db.py ORM 模型生成的原生 SQL
-- ============================================================

-- ── 创建枚举类型 ──

CREATE TYPE vehicletype    AS ENUM ('oil', 'electric', 'hybrid');
CREATE TYPE roadpreference AS ENUM ('highway', 'national', 'any');
CREATE TYPE tripstatus     AS ENUM ('draft', 'confirmed', 'ongoing', 'completed');
CREATE TYPE poitype        AS ENUM ('gas_station', 'charging', 'restaurant', 'attraction', 'service_area', 'restroom');
CREATE TYPE roadbookstyle  AS ENUM ('practical', 'literary', 'fun');
CREATE TYPE agenttype      AS ENUM ('planner', 'roadbook', 'qa');
CREATE TYPE chatrole       AS ENUM ('user', 'assistant', 'system');
CREATE TYPE evidencetype   AS ENUM ('review', 'guide', 'official');
CREATE TYPE contentsourcetype AS ENUM ('official', 'article', 'video', 'blog', 'social', 'mixed');
CREATE TYPE contentsourcestatus AS ENUM ('active', 'archived', 'broken');
CREATE TYPE contentfreshness AS ENUM ('fresh', 'stale', 'outdated');
CREATE TYPE contentrelation AS ENUM ('primary', 'supplementary', 'inspiration', 'warning');
CREATE TYPE videoextractionstatus AS ENUM ('pending', 'processing', 'completed', 'failed');
CREATE TYPE collectiontasktype     AS ENUM ('manual', 'url_fetch', 'batch_import');
CREATE TYPE collectiontaskstatus   AS ENUM ('pending', 'running', 'completed', 'failed', 'cancelled');


-- ============================================================
-- 1. 用户表
-- ============================================================

CREATE TABLE users (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    phone       VARCHAR(20) NOT NULL UNIQUE,
    nickname    VARCHAR(50),
    avatar_url  VARCHAR(500),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON TABLE  users      IS '用户表';
COMMENT ON COLUMN users.phone      IS '手机号，唯一';
COMMENT ON COLUMN users.nickname   IS '昵称';
COMMENT ON COLUMN users.avatar_url IS '头像 URL';


-- ============================================================
-- 2. 车辆表
-- ============================================================

CREATE TABLE vehicles (
    id          UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID          NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type        vehicletype   NOT NULL,
    brand       VARCHAR(50),
    model       VARCHAR(50),
    range_km    INTEGER,
    is_default  BOOLEAN       NOT NULL DEFAULT false
);

COMMENT ON TABLE  vehicles         IS '车辆表';
COMMENT ON COLUMN vehicles.type     IS '车辆类型: oil=油车, electric=电车, hybrid=混动';
COMMENT ON COLUMN vehicles.range_km IS '续航里程（公里）';

CREATE INDEX idx_vehicles_user_id ON vehicles(user_id);


-- ============================================================
-- 3. 用户偏好表
-- ============================================================

CREATE TABLE user_preferences (
    id                     UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                UUID            NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    daily_max_distance     INTEGER         NOT NULL DEFAULT 400,
    daily_max_drive_hours  NUMERIC(4, 1)   NOT NULL DEFAULT 6.0,
    road_preference        roadpreference  NOT NULL DEFAULT 'any',
    interest_tags          JSONB           DEFAULT '[]'::jsonb
);

COMMENT ON TABLE  user_preferences                    IS '用户偏好表';
COMMENT ON COLUMN user_preferences.daily_max_distance  IS '每日最大里程（公里），默认 400';
COMMENT ON COLUMN user_preferences.daily_max_drive_hours IS '每日最大驾车时长（小时），默认 6';
COMMENT ON COLUMN user_preferences.road_preference     IS '道路偏好: highway=高速, national=国道, any=无偏好';
COMMENT ON COLUMN user_preferences.interest_tags       IS '兴趣标签数组，如 ["自然风光","美食"]';


-- ============================================================
-- 4. 行程表
-- ============================================================

CREATE TABLE trips (
    id                   UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id              UUID          NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title                VARCHAR(100)  NOT NULL,
    origin_name          VARCHAR(100)  NOT NULL,
    origin_lat           NUMERIC(10, 7),
    origin_lng           NUMERIC(10, 7),
    destination_name     VARCHAR(100)  NOT NULL,
    destination_lat      NUMERIC(10, 7),
    destination_lng      NUMERIC(10, 7),
    start_date           DATE,
    end_date             DATE,
    total_distance_km    INTEGER,
    total_duration_hours NUMERIC(6, 1),
    budget               NUMERIC(10, 2),
    status               tripstatus    NOT NULL DEFAULT 'draft',
    constraints          JSONB,
    raw_plan             JSONB,
    created_at           TIMESTAMPTZ   NOT NULL DEFAULT now(),
    updated_at           TIMESTAMPTZ   NOT NULL DEFAULT now()
);

COMMENT ON TABLE  trips                IS '行程表';
COMMENT ON COLUMN trips.origin_name    IS '出发地名称';
COMMENT ON COLUMN trips.destination_name IS '目的地名称';
COMMENT ON COLUMN trips.total_distance_km IS '总里程（公里）';
COMMENT ON COLUMN trips.total_duration_hours IS '总驾车时长（小时）';
COMMENT ON COLUMN trips.budget          IS '预算（元）';
COMMENT ON COLUMN trips.status          IS '行程状态: draft/confirmed/ongoing/completed';
COMMENT ON COLUMN trips.constraints     IS '规划约束（偏好、车辆限制等 JSON）';
COMMENT ON COLUMN trips.raw_plan        IS 'AI 生成的原始行程 JSON';

CREATE INDEX idx_trips_user_id    ON trips(user_id);
CREATE INDEX idx_trips_status     ON trips(status);
CREATE INDEX idx_trips_start_date ON trips(start_date);


-- ============================================================
-- 5. 每日行程表
-- ============================================================

CREATE TABLE trip_days (
    id                    UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
    trip_id               UUID          NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
    day_index             INTEGER       NOT NULL,
    date                  DATE,
    summary               TEXT,
    total_distance_km     INTEGER,
    total_duration_hours  NUMERIC(6, 1),
    stay_city             VARCHAR(50)
);

COMMENT ON TABLE  trip_days                  IS '每日行程表';
COMMENT ON COLUMN trip_days.day_index         IS '第几天（从 1 开始）';
COMMENT ON COLUMN trip_days.stay_city         IS '住宿城市';

CREATE INDEX idx_trip_days_trip_id ON trip_days(trip_id);


-- ============================================================
-- 6. 路段表
-- ============================================================

CREATE TABLE trip_segments (
    id                 UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
    trip_day_id        UUID          NOT NULL REFERENCES trip_days(id) ON DELETE CASCADE,
    segment_index      INTEGER       NOT NULL,
    origin_name        VARCHAR(100)  NOT NULL,
    origin_lat         NUMERIC(10, 7),
    origin_lng         NUMERIC(10, 7),
    destination_name   VARCHAR(100)  NOT NULL,
    destination_lat    NUMERIC(10, 7),
    destination_lng    NUMERIC(10, 7),
    distance_km        INTEGER,
    duration_minutes   INTEGER,
    route_polyline     TEXT,
    notes              TEXT
);

COMMENT ON TABLE  trip_segments              IS '路段表';
COMMENT ON COLUMN trip_segments.segment_index IS '当天第几段（从 1 开始）';
COMMENT ON COLUMN trip_segments.distance_km   IS '路段距离（公里）';
COMMENT ON COLUMN trip_segments.duration_minutes IS '预计用时（分钟）';
COMMENT ON COLUMN trip_segments.route_polyline IS '路线坐标编码串';

CREATE INDEX idx_trip_segments_trip_day_id ON trip_segments(trip_day_id);


-- ============================================================
-- 7. POI 推荐表
-- ============================================================

CREATE TABLE poi_recommendations (
    id                  UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
    trip_segment_id     UUID          NOT NULL REFERENCES trip_segments(id) ON DELETE CASCADE,
    name                VARCHAR(100)  NOT NULL,
    type                poitype       NOT NULL,
    lat                 NUMERIC(10, 7),
    lng                 NUMERIC(10, 7),
    rating              NUMERIC(2, 1),
    description         TEXT,
    detour_distance_km  INTEGER
);

COMMENT ON TABLE  poi_recommendations              IS 'POI 推荐表';
COMMENT ON COLUMN poi_recommendations.type          IS 'POI 类型: gas_station/charging/restaurant/attraction/service_area/restroom';
COMMENT ON COLUMN poi_recommendations.detour_distance_km IS '偏离路线距离（公里）';

CREATE INDEX idx_poi_trip_segment_id ON poi_recommendations(trip_segment_id);
CREATE INDEX idx_poi_type            ON poi_recommendations(type);


-- ============================================================
-- 8. 路书表
-- ============================================================

CREATE TABLE roadbooks (
    id          UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    trip_id     UUID            NOT NULL UNIQUE REFERENCES trips(id) ON DELETE CASCADE,
    style       roadbookstyle   NOT NULL,
    created_at  TIMESTAMPTZ     NOT NULL DEFAULT now()
);

COMMENT ON TABLE  roadbooks        IS '路书表';
COMMENT ON COLUMN roadbooks.trip_id IS '关联行程（唯一）';
COMMENT ON COLUMN roadbooks.style   IS '路书风格: practical=实用型, literary=文艺型, fun=趣味型';


-- ============================================================
-- 9. 路书段落表
-- ============================================================

CREATE TABLE roadbook_segments (
    id                UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
    roadbook_id       UUID          NOT NULL REFERENCES roadbooks(id) ON DELETE CASCADE,
    trip_segment_id   UUID          NOT NULL REFERENCES trip_segments(id) ON DELETE CASCADE,
    title             VARCHAR(100)  NOT NULL,
    content           TEXT,
    tips              TEXT
);

COMMENT ON TABLE  roadbook_segments IS '路书段落表';
COMMENT ON COLUMN roadbook_segments.title   IS '段落标题';
COMMENT ON COLUMN roadbook_segments.content  IS '路书正文';
COMMENT ON COLUMN roadbook_segments.tips     IS '注意事项';

CREATE INDEX idx_roadbook_segments_roadbook_id ON roadbook_segments(roadbook_id);


-- ============================================================
-- 10. 对话会话表
-- ============================================================

CREATE TABLE chat_sessions (
    id          UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID          NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    trip_id     UUID          REFERENCES trips(id),
    title       VARCHAR(100),
    agent_type  agenttype     NOT NULL,
    created_at  TIMESTAMPTZ   NOT NULL DEFAULT now()
);

COMMENT ON TABLE  chat_sessions             IS '对话会话表';
COMMENT ON COLUMN chat_sessions.trip_id     IS '关联行程（可空，非行程相关对话）';
COMMENT ON COLUMN chat_sessions.agent_type  IS 'Agent 类型: planner/roadbook/qa';

CREATE INDEX idx_chat_sessions_user_id ON chat_sessions(user_id);
CREATE INDEX idx_chat_sessions_trip_id ON chat_sessions(trip_id);


-- ============================================================
-- 11. 对话消息表
-- ============================================================

CREATE TABLE chat_messages (
    id          UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id  UUID          NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role        chatrole      NOT NULL,
    content     TEXT          NOT NULL,
    tool_calls  JSONB,
    created_at  TIMESTAMPTZ   NOT NULL DEFAULT now()
);

COMMENT ON TABLE  chat_messages             IS '对话消息表';
COMMENT ON COLUMN chat_messages.role        IS '消息角色: user/assistant/system';
COMMENT ON COLUMN chat_messages.tool_calls  IS 'Agent 工具调用记录（JSON）';

CREATE INDEX idx_chat_messages_session_id  ON chat_messages(session_id);
CREATE INDEX idx_chat_messages_created_at   ON chat_messages(created_at);


-- ============================================================
-- updated_at 自动更新触发器
-- ============================================================

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trg_trips_updated_at
    BEFORE UPDATE ON trips
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();


-- ============================================================
-- 12. 推荐路线表（精选内容）
-- ============================================================

CREATE TABLE recommended_routes (
    id                 UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
    title              VARCHAR(100)  NOT NULL,
    subtitle           VARCHAR(200),
    origin_name        VARCHAR(100)  NOT NULL,
    destination_name   VARCHAR(100)  NOT NULL,
    origin_lat         NUMERIC(10, 7),
    origin_lng         NUMERIC(10, 7),
    destination_lat    NUMERIC(10, 7),
    destination_lng    NUMERIC(10, 7),
    total_distance_km  INTEGER,
    total_days         INTEGER,
    cover_image        VARCHAR(500),
    highlights         JSONB,
    tags               JSONB,
    description        TEXT,
    polyline           TEXT,
    sort_order         INTEGER       NOT NULL DEFAULT 0,
    is_active          BOOLEAN       NOT NULL DEFAULT true,
    created_at         TIMESTAMPTZ   NOT NULL DEFAULT now()
);

COMMENT ON TABLE  recommended_routes                    IS '推荐路线表（精选内容）';
COMMENT ON COLUMN recommended_routes.title              IS '路线标题';
COMMENT ON COLUMN recommended_routes.subtitle           IS '副标题';
COMMENT ON COLUMN recommended_routes.origin_name        IS '出发地名称';
COMMENT ON COLUMN recommended_routes.destination_name   IS '目的地名称';
COMMENT ON COLUMN recommended_routes.total_distance_km  IS '总里程（公里）';
COMMENT ON COLUMN recommended_routes.total_days         IS '建议天数';
COMMENT ON COLUMN recommended_routes.cover_image        IS '封面图 URL';
COMMENT ON COLUMN recommended_routes.highlights         IS '亮点数组，如 ["黄山","千岛湖"]';
COMMENT ON COLUMN recommended_routes.tags               IS '标签数组，如 ["山水","人文"]';
COMMENT ON COLUMN recommended_routes.description        IS '路线描述';
COMMENT ON COLUMN recommended_routes.polyline           IS '路线坐标编码串';
COMMENT ON COLUMN recommended_routes.sort_order         IS '排序权重，越小越靠前';
COMMENT ON COLUMN recommended_routes.is_active          IS '是否启用';

CREATE INDEX idx_recommended_routes_sort   ON recommended_routes(sort_order);
CREATE INDEX idx_recommended_routes_active ON recommended_routes(is_active);


-- ============================================================
-- 13. 路线/POI 证据表
-- ============================================================

CREATE TABLE route_evidence (
    id                   UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    recommended_route_id UUID            NOT NULL REFERENCES recommended_routes(id) ON DELETE CASCADE,
    title                VARCHAR(200)    NOT NULL,
    summary              TEXT,
    source_url           VARCHAR(500),
    source_name          VARCHAR(100),
    evidence_type        evidencetype    NOT NULL DEFAULT 'review',
    created_at           TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE INDEX idx_route_evidence_route_id ON route_evidence(recommended_route_id);

CREATE TABLE poi_evidence (
    id                    UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    poi_recommendation_id UUID            NOT NULL REFERENCES poi_recommendations(id) ON DELETE CASCADE,
    title                 VARCHAR(200)    NOT NULL,
    summary               TEXT,
    source_url            VARCHAR(500),
    source_name           VARCHAR(100),
    evidence_type         evidencetype    NOT NULL DEFAULT 'review',
    created_at            TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE INDEX idx_poi_evidence_poi_id ON poi_evidence(poi_recommendation_id);

CREATE TABLE route_quality (
    id                    UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
    recommended_route_id  UUID          NOT NULL UNIQUE REFERENCES recommended_routes(id) ON DELETE CASCADE,
    overall_score         NUMERIC(3, 1),
    scenery_score         NUMERIC(3, 1),
    road_condition_score  NUMERIC(3, 1),
    safety_score          NUMERIC(3, 1),
    review_count          INTEGER       NOT NULL DEFAULT 0,
    summary               TEXT,
    updated_at            TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE INDEX idx_route_quality_route_id ON route_quality(recommended_route_id);


-- ============================================================
-- 14. 内容来源与规划证据层
-- ============================================================

CREATE TABLE content_sources (
    id              UUID                  PRIMARY KEY DEFAULT gen_random_uuid(),
    url             VARCHAR(2000)         NOT NULL,
    title           VARCHAR(300)          NOT NULL,
    source_type     contentsourcetype     NOT NULL,
    status          contentsourcestatus   NOT NULL DEFAULT 'active',
    freshness       contentfreshness      NOT NULL DEFAULT 'fresh',
    author          VARCHAR(100),
    published_at    TIMESTAMPTZ,
    fetched_at      TIMESTAMPTZ,
    summary         TEXT,
    language        VARCHAR(10),
    extra_metadata  JSONB,
    created_at      TIMESTAMPTZ           NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ           NOT NULL DEFAULT now()
);

CREATE INDEX idx_content_sources_type_status ON content_sources(source_type, status);

CREATE TABLE travel_articles (
    id                 UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
    content_source_id  UUID          NOT NULL UNIQUE REFERENCES content_sources(id) ON DELETE CASCADE,
    body_text          TEXT,
    word_count         INTEGER,
    cover_image_url    VARCHAR(500),
    key_points         JSONB
);

CREATE TABLE travel_videos (
    id                 UUID                    PRIMARY KEY DEFAULT gen_random_uuid(),
    content_source_id  UUID                    NOT NULL UNIQUE REFERENCES content_sources(id) ON DELETE CASCADE,
    platform           VARCHAR(50),
    video_id           VARCHAR(200),
    duration_seconds   INTEGER,
    thumbnail_url      VARCHAR(500),
    extraction_status  videoextractionstatus   NOT NULL DEFAULT 'pending',
    transcript         TEXT,
    key_frames         JSONB
);

CREATE TABLE poi_content_links (
    id                UUID                PRIMARY KEY DEFAULT gen_random_uuid(),
    content_source_id UUID                NOT NULL REFERENCES content_sources(id) ON DELETE CASCADE,
    poi_name          VARCHAR(200)        NOT NULL,
    poi_lat           NUMERIC(10, 7),
    poi_lng           NUMERIC(10, 7),
    relation          contentrelation     NOT NULL DEFAULT 'primary',
    relevance_score   NUMERIC(3, 2),
    context_snippet   TEXT,
    created_at        TIMESTAMPTZ         NOT NULL DEFAULT now()
);

CREATE INDEX idx_poi_content_links_poi_name ON poi_content_links(poi_name);
CREATE INDEX idx_poi_content_links_source_id ON poi_content_links(content_source_id);

CREATE TABLE route_content_links (
    id                   UUID                PRIMARY KEY DEFAULT gen_random_uuid(),
    content_source_id    UUID                NOT NULL REFERENCES content_sources(id) ON DELETE CASCADE,
    recommended_route_id UUID                NOT NULL REFERENCES recommended_routes(id) ON DELETE CASCADE,
    relation             contentrelation     NOT NULL DEFAULT 'primary',
    relevance_score      NUMERIC(3, 2),
    context_snippet      TEXT,
    created_at           TIMESTAMPTZ         NOT NULL DEFAULT now()
);

CREATE INDEX idx_route_content_links_route_id ON route_content_links(recommended_route_id);
CREATE INDEX idx_route_content_links_source_id ON route_content_links(content_source_id);

CREATE TABLE route_evidence_scores (
    id                   UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
    recommended_route_id UUID          NOT NULL REFERENCES recommended_routes(id) ON DELETE CASCADE,
    source_diversity     NUMERIC(3, 2),
    content_freshness    NUMERIC(3, 2),
    coverage_score       NUMERIC(3, 2),
    overall_score        NUMERIC(3, 2),
    scoring_metadata     JSONB,
    scored_at            TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE INDEX idx_route_evidence_scores_route_id ON route_evidence_scores(recommended_route_id);


-- ============================================================
-- 15. 采集任务表
-- ============================================================

CREATE TABLE collection_tasks (
    id               UUID                  PRIMARY KEY DEFAULT gen_random_uuid(),
    name             VARCHAR(200)          NOT NULL,
    task_type        collectiontasktype    NOT NULL DEFAULT 'manual',
    status           collectiontaskstatus  NOT NULL DEFAULT 'pending',
    target_platform  VARCHAR(50),
    config           JSONB,
    result_summary   TEXT,
    error_message    TEXT,
    started_at       TIMESTAMPTZ,
    completed_at     TIMESTAMPTZ,
    created_at       TIMESTAMPTZ           NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ           NOT NULL DEFAULT now()
);

COMMENT ON TABLE  collection_tasks                IS '采集任务表，用于本地/手动研究工作流';
COMMENT ON COLUMN collection_tasks.name            IS '任务名称';
COMMENT ON COLUMN collection_tasks.task_type       IS '任务类型: manual=手动, url_fetch=URL抓取, batch_import=批量导入';
COMMENT ON COLUMN collection_tasks.status          IS '任务状态: pending/running/completed/failed/cancelled';
COMMENT ON COLUMN collection_tasks.target_platform IS '目标平台，如 xiaohongshu, bilibili';
COMMENT ON COLUMN collection_tasks.config          IS '任务配置 JSON';
COMMENT ON COLUMN collection_tasks.result_summary  IS '执行结果摘要';
COMMENT ON COLUMN collection_tasks.error_message   IS '错误信息';

CREATE INDEX idx_collection_tasks_status     ON collection_tasks(status);
CREATE INDEX idx_collection_tasks_type       ON collection_tasks(task_type);
CREATE INDEX idx_collection_tasks_created_at ON collection_tasks(created_at);


-- ============================================================
-- 初始化完成
-- ============================================================
-- 共 20 张表, 16 个枚举类型, 25 个索引, 2 个触发器
-- 使用方式:
--   psql -U postgres -d aiyou -f init.sql
-- 或:
--   docker exec -i aiyou-postgres psql -U postgres -d aiyou < deploy/init.sql
