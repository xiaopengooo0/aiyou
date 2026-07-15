# 「爱游」自驾出行 AI 助手 — 产品需求文档

| 属性 | 值 |
|------|-----|
| 版本 | 1.0 |
| 日期 | 2026-05-13 |
| 状态 | 草案 |

---

## 一、产品概述

### 1.1 产品定位

「爱游」是一款面向自驾出行场景的 AI 原生应用，通过自然语言对话驱动，为用户提供从行程规划、路书生成到旅途陪伴的全链路智能服务。

**一句话描述**：你的自驾出行 AI 副驾驶，从规划到抵达，全程智能陪伴。

### 1.2 目标用户

| 画像 | 特征 | 核心诉求 |
|------|------|---------|
| 自驾游爱好者 | 25-45 岁，热爱探索，有一定自驾经验 | 路线规划、沿途景点推荐、避坑指南 |
| 家庭周末出游 | 有孩家庭，追求舒适安全 | 亲子友好路线、实时天气、服务区规划 |
| 长途公路旅行 | 追求深度体验，行程 3-15 天 | 多日行程编排、住宿推荐、油耗/充电规划 |
| 商务自驾出行 | 注重效率，时间敏感 | 高效路线、沿途餐饮、时间优化 |

### 1.3 差异化竞争力

1. **AI 原生对话式交互** — 用户通过自然语言描述需求（如"下周末从成都自驾去大理，带5岁小孩，怕冷，喜欢自然风光"），AI 直接生成完整方案，非传统搜索框+列表模式。
2. **动态实时决策** — 途中天气变化、道路封闭等突发状况，AI 实时重新规划行程。
3. **多模态理解** — 拍照识别景点、语音交互解放双手（鸿蒙端重点，v2 实现）。
4. **全链路闭环** — 规划→路书→途中调整→回忆记录，体验不割裂。

---

## 二、系统架构

### 2.1 整体架构

```
┌─────────────────────────────────────────────────────┐
│                      客户端层                        │
│  ┌──────────────┐  ┌──────────────┐                 │
│  │   Web / H5   │  │   鸿蒙 App   │                 │
│  │  (Vue 3 +    │  │  (ArkTS +    │                 │
│  │   Vite)      │  │   ArkUI)     │                 │
│  └──────┬───────┘  └──────┬───────┘                 │
└─────────┼──────────────────┼─────────────────────────┘
          │   HTTPS / WSS    │
          ▼                  ▼
┌─────────────────────────────────────────────────────┐
│                  API Gateway                         │
│            (Nginx 反向代理 + 负载均衡)                 │
└─────────────────────┬───────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────┐
│                Python 服务端 (FastAPI)                │
│                                                      │
│  ┌──────────────────────────────────────────────┐   │
│  │              API 层                           │   │
│  │  REST API (CRUD) | WebSocket (AI对话) | SSE   │   │
│  └──────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────┐   │
│  │           AI Agent 层                         │   │
│  │  规划Agent | 路书Agent | 问答Agent | 编排器    │   │
│  └──────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────┐   │
│  │         Tool Registry (工具层)                │   │
│  │  地图搜索 | 天气查询 | POI搜索 | 行程操作     │   │
│  └──────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────┐   │
│  │        数据层 (PostgreSQL + Redis)            │   │
│  └──────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────┘
```

### 2.2 技术选型

| 层级 | 技术 | 说明 |
|------|------|------|
| Web / H5 | Vue 3 + Vite + Naive UI | 轻量、SSR 支持、移动端适配好 |
| 鸿蒙客户端 | ArkTS + ArkUI (声明式) | HarmonyOS NEXT API 22 |
| 服务端 | FastAPI (Python 3.11+) | 异步原生、WebSocket 支持、自动文档 |
| AI Agent | Anthropic 协议 + Agent Loop | 复用现有骨架，扩展工具注册 |
| LLM | GLM-5.1（智谱）为主，可切换 | 国内访问稳定，成本较低 |
| 数据库 | PostgreSQL 15+ | 结构化数据 + JSON 字段 |
| 缓存 | Redis 7+ | 对话上下文缓存、路线缓存 |
| 地图服务 | 高德地图 Web 服务 API | 自驾路线规划首选，免费额度充足 |
| 天气服务 | 和风天气 | 免费 tier 满足 MVP |
| 部署 | Docker + Nginx | 初期单机部署 |

---

## 三、功能需求

### 3.1 功能全景

```
爱游 ÀiYóu
├── 智能行程规划
│   ├── 对话式行程生成（自然语言→结构化行程）
│   ├── 多约束条件规划（时间/预算/偏好/天气/车辆类型）
│   ├── 多日行程编排（每日里程、住宿节点、景点分配）
│   └── 行程分享与协作
│
├── 实时路书导航
│   ├── 逐段路书（每段路程的风景预告、注意事项）
│   ├── 沿途 POI 智能推荐（加油站/充电桩/餐厅/厕所/景点）
│   ├── 路况异常实时重规划
│   └── 语音路书播报（鸿蒙端核心体验）
│
├── AI 旅途助手
│   ├── 途中自由问答
│   ├── 多模态识别（拍照识景点、识花、识美食）
│   ├── 紧急情况助手（车辆故障、附近医院/修理厂）
│   └── 旅途故事记录（自动生成旅行日记）
│
├── 社区与发现
│   ├── 精选路书推荐
│   ├── 用户路书分享
│   └── 实时路况众包
│
└── 用户中心
    ├── 车辆管理（油车/电车/混动，续航参数）
    ├── 驾驶偏好（每日最大里程、偏好高速/国道）
    ├── 历史行程
    └── 账号设置
```

### 3.2 MVP（v1.0）范围

**原则：砍掉社交、砍掉预订、砍掉支付，聚焦「规划 + 路书 + AI 对话」核心闭环。**

#### 3.2.1 智能行程规划 [MVP]

**FR-001 对话式行程生成**

- 用户通过自然语言描述出行意图
- 系统解析为结构化约束（出发地、目的地、时间、人数、偏好等）
- 调用地图 API 获取真实路线数据
- AI 生成结构化行程方案
- 支持多轮对话修改和调整行程
- 行程结果以卡片形式展示（每日行程、路段、POI）

**输入示例**：
> "下周末从成都自驾去大理，两个人，5天时间，喜欢自然风光，预算大概5000"

**输出**：结构化 5 日行程，包含每日路线、里程、推荐景点、住宿城市。

**FR-002 多约束条件规划**

支持以下约束维度的组合：
- 时间约束：出发日期、返回日期、每日驾车时长上限
- 预算约束：总预算范围
- 偏好约束：自然风光/人文历史/美食/休闲 等（多选）
- 车辆约束：油车/电车/混动，影响充电桩/加油站推荐
- 道路偏好：偏好高速（快捷）/ 偏好国道（风景）

**FR-003 多日行程编排**

- 自动将总行程拆分为每日行程
- 每日自动计算总里程和驾车时长
- 自动推荐住宿节点城市
- 保证每日里程不超过用户设定的上限（默认 400km）
- 支持手动调整每日行程分配

#### 3.2.2 实时路书 [MVP]

**FR-004 路书自动生成**

- 基于已生成的行程，自动生成文字路书
- 每个路段包含：路线描述、沿途风景预告、注意事项、推荐停靠点
- 路书风格可选（实用型/文艺型/趣味型）
- 路书数据可离线缓存（鸿蒙端）

**FR-005 沿途 POI 推荐**

- 根据当前行程路线，智能推荐沿途 POI
- POI 类型：加油站、充电桩、餐厅、服务区、景点、厕所
- 推荐逻辑基于路线顺路程度 + 用户偏好匹配
- POI 展示：名称、类型、距离路线偏离距离、评分、简介

**FR-006 天气预报集成**

- 行程每日目的地的天气预报
- 天气异常预警（暴雨、大雪、大风等影响自驾的天气）
- 天气变化时的行程调整建议

#### 3.2.3 AI 旅途助手 [MVP]

**FR-007 途中自由问答**

- 用户可在旅途中随时提问
- 上下文感知：AI 知道用户当前行程、位置、偏好
- 支持问题类型：
  - 景点相关："前面那个山是什么？"
  - 美食推荐："附近有什么好吃的？"
  - 路线调整："前面堵车了，有没有绕行方案？"
  - 通用知识："这里的海拔是多少？"
- 对话历史持久化，支持跨会话继续

**FR-008 景点/美食/住宿推荐对话**

- 在对话中推荐具体的景点、餐厅、住宿
- 推荐结果包含：名称、地址、评分、推荐理由、人均消费
- 支持进一步追问细节

#### 3.2.4 用户中心 [MVP]

**FR-009 用户认证**

- 手机号 + 短信验证码登录
- JWT Token 鉴权
- Token 自动刷新

**FR-010 车辆管理**

- 添加/编辑/删除车辆信息
- 车辆属性：类型（油车/电车/混动）、品牌、续航里程/油箱容量
- 行程规划时自动关联默认车辆

**FR-011 驾驶偏好**

- 每日最大驾车里程（默认 400km）
- 每日最大驾车时长（默认 6 小时）
- 道路偏好（偏好高速 / 偏好国道 / 无偏好）
- 兴趣标签（自然风光、人文历史、美食、摄影、亲子、户外 等）

### 3.3 当前设计扩展安排（v1.x 演进）

> 当前版本不再局限于“聊天生成一张行程卡片”，而是逐步扩展为“AI 对话入口 + 行程详情展示与管理 + 地图化全览 + POI 搜索 + 精选路线推荐”的完整自驾规划体验。

#### 3.3.1 设计目标

- 保留 AI 对话作为核心入口，但不将行程消费链路局限在聊天界面
- 强化行程详情页，使其承担“查看、理解、继续编辑、跳转路书”的核心职责
- 引入地图化行程全览，提升路线合理性、景点分布和每日动线的可理解性
- 将 POI 搜索从 Agent 内部工具能力逐步升级为可直接面向用户的独立功能模块
- 以“精选推荐”优先替代复杂算法推荐，先建立热门路线推荐模块的产品闭环

#### 3.3.2 模块扩展优先级

**P1：行程详情展示与管理模块**

- 在现有 `/trip/:id` 的基础上扩展为完整行程详情页
- 支持展示：
  - 行程摘要（起终点、时间、总里程、状态）
  - 每日安排（Day 视图）
  - 路段信息（起终点、里程、时长、备注）
  - 关联 POI 推荐
- 支持管理动作：
  - 编辑行程标题、日期、预算、状态
  - 删除行程
  - 从历史行程继续发起 AI 优化
  - 跳转至路书页查看对应路段内容
- 目标：将“生成结果”升级为“可持续管理的行程资产”

**P2：地图化行程全览模块**

- 地图能力优先落位于行程详情页，而非聊天气泡内嵌完整地图
- 地图全览页/区域需支持：
  - 起点/终点标注
  - 每日停留城市标注
  - 路段折线展示（route polyline）
  - 沿途景点/POI 标注
  - 自动适配视野范围（fit view）
  - 按天筛选与高亮路线
- 第一阶段目标是“帮助用户快速理解整体路线”，而非提供实时导航能力

**P3：POI 搜索与发现模块**

- 新增独立的 POI 搜索能力，而不仅在对话中被动调用
- 支持按城市/关键词/类型筛选景点、餐饮、加油站、充电桩、服务区等
- 页面形态建议采用“地图 + 列表”双栏或切换式布局
- 支持将搜索结果加入某个行程/某一天候选停靠点
- 输出数据应从 Agent 文本摘要升级为结构化字段：名称、类型、坐标、地址、评分、简介、是否顺路等

**P4：热门路线推荐模块**

- 第一阶段采用“精选路线推荐”而非复杂算法推荐
- 推荐内容可按以下维度组织：
  - 周末短途自驾
  - 亲子路线
  - 山海风光路线
  - 古镇/人文路线
  - 节假日专题路线
- 每条推荐路线应支持：
  - 路线摘要
  - 推荐理由
  - 适合时长/适合人群/适合季节
  - 一键导入聊天继续规划
  - 一键生成行程草稿
- 后续如需个性化热度推荐，再基于用户行为数据和排序策略演进

**P5：内容采集与规划证据层模块**

- 目标不是“直接抓取外部平台评分并展示”，而是建设面向自驾规划的 **多来源证据层**
- 高风险平台优先采用 **公开搜索 + 来源索引 + 结构化提取 + 人工复核** 的采集路径，而不是平台全文直抓
- 内容来源优先级：
  - 官方地图 / POI API（高德等）
  - 政府文旅公开信息 / 景区官网
  - 外部攻略文章（以来源链接 + 摘要 + 结构化事实为主）
  - 视频来源（以标题、封面、作者、来源链接、关联景点/路线为主）
- 第一阶段采集原则：
  - 优先保存来源元数据、结构化事实、AI 摘要、引用关系
  - 不以大规模抓取平台用户评分、评论全文、视频字幕为主链路
  - 外部内容必须保留来源、时间、平台和可追溯引用信息
- 攻略知识归档应支持：
  - 标题、来源站点、URL、发布时间、摘要
  - 关联城市 / 景点 / 路线 / 季节 / 适合人群
  - 自驾特有字段：停车提示、建议停留时长、道路难度、避坑提示
- 视频内容归档应支持：
  - 视频标题、来源平台、作者、封面、发布时间、原始链接
  - 关联 POI / 推荐路线 / 路线片段
  - 视频仅作为参考来源展示，优先做轻量关联，不将视频解析作为首阶段刚需
- 在路线规划、POI 推荐、热门路线推荐中，应支持展示“推荐依据”：
  - 官方信息
  - 攻略摘要
  - 视频来源
  - 系统内部用户行为信号
- 规划时应逐步引入以下评分维度：
  - official_score（官方可信度）
  - content_signal_score（内容证据强度）
  - self_drive_score（自驾友好度）
  - season_fit_score（季节适配度）
  - final_quality_score（综合推荐质量分）

#### 3.3.3 页面与入口安排

- 聊天页：继续作为行程生成与调整入口，承接自然语言交互
- 行程详情页：承接“结果消费”的主场景，优先接入地图全览和管理动作
- 路书页：承接分段阅读与行车建议查看
- 个人中心：扩展历史行程统计与快捷入口
- 热门路线页（新增候选）：承接精选路线推荐与专题内容
- POI 搜索页（新增候选）：承接景点/服务设施搜索与加入行程

#### 3.3.4 技术与实现原则

- 优先复用现有 Trip / TripDay / TripSegment / POIRecommendation 数据模型
- 前端地图能力接入后，先服务于 Trip Detail，再考虑聊天态缩略地图
- 后端地图/POI 工具能力需逐步从“返回文本”升级为“返回结构化数据”，便于页面直接消费
- 推荐模块优先采用静态/运营配置方案，避免在当前阶段过早引入复杂推荐系统
- Web 端优先完成完整闭环，鸿蒙端跟进核心查看能力，避免三端同步扩张带来的实现风险
- 外部内容能力优先建设“来源索引 + 结构化知识 + 规划证据”三层模型，而非直接建设大规模平台抓取系统
- 对外部平台内容的使用以“来源链接、摘要引用、结构化事实提炼”为主，不以搬运评分、评论全文为目标
- 所有外部内容必须具备来源归因、抓取时间、发布时间、适用地区/季节、内容新鲜度等元数据
- 对小红书等平台，第一阶段以搜索式采集器为主：输入主题词，输出候选来源、摘要、结构化点位、路线与避坑标签

---

## 四、数据模型

### 4.1 核心实体关系

```
User 1──N Trip 1──N TripDay 1──N TripSegment
                │                      │
                │                      └──N POIRecommendation
                │
                └──1 Roadbook 1──N RoadbookSegment

User 1──1 UserPreference
User 1──N Vehicle
User 1──N ChatSession 1──N ChatMessage
```

### 4.2 主要数据表

**users 用户表**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| phone | VARCHAR(20) | 手机号，唯一 |
| nickname | VARCHAR(50) | 昵称 |
| avatar_url | VARCHAR(500) | 头像 URL |
| created_at | TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | 更新时间 |

**vehicles 车辆表**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| user_id | UUID | 外键→users |
| type | ENUM | oil / electric / hybrid |
| brand | VARCHAR(50) | 品牌 |
| model | VARCHAR(50) | 型号 |
| range_km | INT | 续航里程（公里） |
| is_default | BOOLEAN | 是否默认车辆 |

**user_preferences 用户偏好表**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| user_id | UUID | 外键→users，唯一 |
| daily_max_distance | INT | 每日最大里程（公里） |
| daily_max_drive_hours | FLOAT | 每日最大驾车时长 |
| road_preference | ENUM | highway / national / any |
| interest_tags | JSONB | 兴趣标签数组 |

**trips 行程表**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| user_id | UUID | 外键→users |
| title | VARCHAR(100) | 行程标题 |
| origin_name | VARCHAR(100) | 出发地名称 |
| origin_lat | DECIMAL(10,7) | 出发地纬度 |
| origin_lng | DECIMAL(10,7) | 出发地经度 |
| destination_name | VARCHAR(100) | 目的地名称 |
| destination_lat | DECIMAL(10,7) | 目的地纬度 |
| destination_lng | DECIMAL(10,7) | 目的地经度 |
| start_date | DATE | 出发日期 |
| end_date | DATE | 返回日期 |
| total_distance_km | INT | 总里程（公里） |
| total_duration_hours | FLOAT | 总驾车时长 |
| budget | DECIMAL(10,2) | 预算（元） |
| status | ENUM | draft / confirmed / ongoing / completed |
| constraints | JSONB | 规划约束（偏好、车辆限制等） |
| raw_plan | JSONB | AI 生成的原始行程 JSON |
| created_at | TIMESTAMP | |
| updated_at | TIMESTAMP | |

**trip_days 每日行程表**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| trip_id | UUID | 外键→trips |
| day_index | INT | 第几天（从 1 开始） |
| date | DATE | 日期 |
| summary | TEXT | 当日概要描述 |
| total_distance_km | INT | 当日总里程 |
| total_duration_hours | FLOAT | 当日驾车时长 |
| stay_city | VARCHAR(50) | 住宿城市 |

**trip_segments 路段表**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| trip_day_id | UUID | 外键→trip_days |
| segment_index | INT | 当天第几段（从 1 开始） |
| origin_name | VARCHAR(100) | 起点 |
| origin_lat | DECIMAL(10,7) | |
| origin_lng | DECIMAL(10,7) | |
| destination_name | VARCHAR(100) | 终点 |
| destination_lat | DECIMAL(10,7) | |
| destination_lng | DECIMAL(10,7) | |
| distance_km | INT | 路段距离 |
| duration_minutes | INT | 预计用时 |
| route_polyline | TEXT | 路线坐标编码串 |
| notes | TEXT | 路段注意事项 |

**poi_recommendations POI 推荐表**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| trip_segment_id | UUID | 外键→trip_segments |
| name | VARCHAR(100) | POI 名称 |
| type | ENUM | gas_station / charging / restaurant / attraction / service_area / restroom |
| lat | DECIMAL(10,7) | |
| lng | DECIMAL(10,7) | |
| rating | DECIMAL(2,1) | 评分 |
| description | TEXT | 简介 |
| detour_distance_km | INT | 偏离路线距离 |

**roadbooks 路书表**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| trip_id | UUID | 外键→trips，唯一 |
| style | ENUM | practical / literary / fun |
| created_at | TIMESTAMP | |

**roadbook_segments 路书段落表**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| roadbook_id | UUID | 外键→roadbooks |
| trip_segment_id | UUID | 外键→trip_segments |
| title | VARCHAR(100) | 段落标题 |
| content | TEXT | 路书正文 |
| tips | TEXT | 注意事项 |

**chat_sessions 对话会话表**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| user_id | UUID | 外键→users |
| trip_id | UUID | 外键→trips（可空，非行程相关对话） |
| title | VARCHAR(100) | 会话标题 |
| agent_type | ENUM | planner / qa / roadbook |
| created_at | TIMESTAMP | |

**chat_messages 对话消息表**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| session_id | UUID | 外键→chat_sessions |
| role | ENUM | user / assistant / system |
| content | TEXT | 消息内容 |
| tool_calls | JSONB | Agent 工具调用记录 |
| created_at | TIMESTAMP | |

### 4.3 v1.x 扩展实体（内容采集与规划证据层）

> 以下为 v1.x 建议扩展模型，用于支撑攻略归档、视频关联、证据展示与路线质量增强。

**content_sources 内容来源表**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| source_type | ENUM | official / article / video / platform_link |
| platform | VARCHAR(50) | 来源平台，如 amap / gov / scenic_official / bilibili |
| title | VARCHAR(200) | 来源标题 |
| url | VARCHAR(1000) | 原始链接 |
| author_name | VARCHAR(100) | 作者 / 发布方 |
| published_at | TIMESTAMP | 发布时间 |
| fetched_at | TIMESTAMP | 采集时间 |
| authority_level | INT | 来源权威等级 |
| freshness_status | ENUM | fresh / aging / stale |
| status | ENUM | draft / reviewed / published / archived |

**travel_articles 攻略文章表**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| content_source_id | UUID | 外键→content_sources |
| summary | TEXT | AI 摘要 |
| city_tags | JSONB | 城市标签 |
| poi_tags | JSONB | 景点标签 |
| route_tags | JSONB | 路线标签 |
| season_tags | JSONB | 季节标签 |
| crowd_tags | JSONB | 适合人群标签 |
| structured_facts | JSONB | 结构化旅行事实 |

**travel_videos 视频来源表**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| content_source_id | UUID | 外键→content_sources |
| video_platform_id | VARCHAR(100) | 平台侧视频 ID / BV号 |
| cover_url | VARCHAR(1000) | 封面图 |
| duration_seconds | INT | 时长 |
| summary | TEXT | 简要摘要 |
| poi_tags | JSONB | 关联景点标签 |
| route_tags | JSONB | 关联路线标签 |
| extraction_status | ENUM | raw / parsed / reviewed |

**poi_content_links POI-内容关联表**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| poi_id | UUID / 外部标识 | 对应 POI |
| content_source_id | UUID | 外键→content_sources |
| relation_type | ENUM | official_reference / article_reference / video_reference |
| evidence_summary | TEXT | 证据摘要 |
| relevance_score | DECIMAL(4,2) | 相关度 |

**route_content_links 路线-内容关联表**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| recommended_route_id | UUID | 外键→recommended_routes |
| content_source_id | UUID | 外键→content_sources |
| relation_type | ENUM | route_reference / seasonal_reference / driving_tip |
| evidence_summary | TEXT | 证据摘要 |
| relevance_score | DECIMAL(4,2) | 相关度 |

**route_evidence_scores 路线证据评分表**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| recommended_route_id | UUID | 外键→recommended_routes |
| official_score | DECIMAL(4,2) | 官方可信度 |
| content_signal_score | DECIMAL(4,2) | 内容证据强度 |
| self_drive_score | DECIMAL(4,2) | 自驾友好度 |
| season_fit_score | DECIMAL(4,2) | 季节适配度 |
| final_quality_score | DECIMAL(4,2) | 综合质量分 |
| updated_at | TIMESTAMP | 最近更新时间 |

---

## 五、API 设计概览

### 5.1 REST API

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/auth/sms/send` | 发送短信验证码 |
| POST | `/api/v1/auth/login` | 手机号登录 |
| POST | `/api/v1/auth/refresh` | 刷新 Token |
| GET | `/api/v1/users/me` | 获取当前用户信息 |
| PUT | `/api/v1/users/me` | 更新用户信息 |
| GET | `/api/v1/users/me/preferences` | 获取驾驶偏好 |
| PUT | `/api/v1/users/me/preferences` | 更新驾驶偏好 |
| GET | `/api/v1/vehicles` | 获取车辆列表 |
| POST | `/api/v1/vehicles` | 添加车辆 |
| PUT | `/api/v1/vehicles/{id}` | 编辑车辆 |
| DELETE | `/api/v1/vehicles/{id}` | 删除车辆 |
| GET | `/api/v1/trips` | 获取行程列表 |
| POST | `/api/v1/trips` | 创建行程 |
| GET | `/api/v1/trips/{id}` | 获取行程详情（含每日+路段） |
| PUT | `/api/v1/trips/{id}` | 更新行程 |
| DELETE | `/api/v1/trips/{id}` | 删除行程 |
| POST | `/api/v1/trips/{id}/roadbook` | 生成路书 |
| GET | `/api/v1/trips/{id}/roadbook` | 获取路书 |
| GET | `/api/v1/chat/sessions` | 获取对话会话列表 |
| POST | `/api/v1/chat/sessions` | 创建对话会话 |
| GET | `/api/v1/chat/sessions/{id}/messages` | 获取历史消息 |

### 5.1.x v1.x 扩展 API（内容与证据层）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/content/sources` | 获取内容来源列表（支持平台/地区/类型筛选） |
| POST | `/api/v1/content/sources/import` | 导入内容来源元数据 / 触发采集任务 |
| GET | `/api/v1/content/articles` | 获取攻略文章摘要列表 |
| GET | `/api/v1/content/videos` | 获取视频来源列表 |
| GET | `/api/v1/pois/{id}/evidence` | 获取 POI 关联证据 |
| GET | `/api/v1/routes/{id}/evidence` | 获取路线关联证据 |
| GET | `/api/v1/routes/{id}/quality` | 获取路线质量评分详情 |

### 5.2 WebSocket

| 路径 | 说明 |
|------|------|
| `ws://.../api/v1/chat/sessions/{id}/stream` | AI 对话实时流 |

**消息格式**（客户端→服务端）：

```json
{
  "type": "message",
  "content": "我想从成都自驾去大理，5天时间"
}
```

**消息格式**（服务端→客户端，SSE 流）：

```json
{
  "type": "text_delta",
  "content": "好的，我来为你规划..."
}

{
  "type": "tool_call",
  "name": "search_route",
  "input": {"origin": "成都", "destination": "大理"}
}

{
  "type": "tool_result",
  "name": "search_route",
  "output_summary": "成都→大理，约800km，驾车约10小时"
}

{
  "type": "trip_generated",
  "trip_id": "uuid-xxx",
  "trip_data": { ... }
}

{
  "type": "done"
}
```

---

## 六、AI Agent 设计

### 6.1 Agent 编排架构

```
用户输入
    │
    ▼
┌─────────────┐
│  意图识别器   │ ← 规则匹配 + LLM 分类
└─────┬───────┘
      │
      ├─ "规划行程" / "帮我安排" → PlannerAgent
      ├─ "生成路书" / "写个路书" → RoadbookAgent
      └─ 其他自由问答           → QAAgent
```

### 6.2 Agent 定义

**PlannerAgent（行程规划）**

- 职责：解析用户出行意图，调用地图/POI 工具，生成结构化行程
- 可用工具：search_route、search_poi、get_weather、create_trip、search_content_evidence（v1.x）
- 输出：结构化 Trip 对象（JSON）
- System Prompt 核心：你必须通过工具获取真实的路线和 POI 数据，禁止编造不存在的地点或路线；如存在内容证据，应优先引用结构化证据而不是臆造推荐理由。

**RoadbookAgent（路书生成）**

- 职责：基于已有行程，生成风格化文字路书
- 可用工具：get_trip_detail、get_weather、search_poi
- 输出：RoadbookSegment 列表
- System Prompt 核心：基于真实行程数据撰写路书，每个路段需包含路线描述、风景预告和注意事项。

**QAAgent（旅途问答）**

- 职责：回答旅途中的一般性问题，提供推荐
- 可用工具：search_poi、get_weather、search_route、search_content_evidence（v1.x）
- 输出：自然语言回复，附带结构化推荐卡片
- System Prompt 核心：你是自驾旅行顾问，回答基于用户当前行程上下文。

### 6.3 Agent 工具清单

| 工具名 | 功能 | 对接 API |
|--------|------|---------|
| search_route | 路线规划（驾车） | 高德地图 |
| search_poi | POI 搜索（景点/餐厅/加油站等） | 高德地图 |
| geocode | 地址→经纬度转换 | 高德地图 |
| reverse_geocode | 经纬度→地址描述 | 高德地图 |
| get_weather | 天气查询（当前/预报） | 和风天气 |
| get_trip_detail | 获取行程详情 | 内部数据库 |
| create_trip | 创建行程 | 内部数据库 |
| update_trip | 更新行程 | 内部数据库 |
| search_content_evidence | 查询攻略/视频/官方来源证据 | 内部数据库 / 内容索引 |

---

## 七、客户端页面结构

### 7.1 Web / H5 页面

| 页面 | 路由 | 说明 |
|------|------|------|
| 首页（对话） | `/` | AI 对话入口，新会话/历史会话 |
| 行程详情 | `/trip/:id` | 行程详情展示与管理，逐步接入地图全览、每日路线、POI |
| 路书阅读 | `/trip/:id/roadbook` | 路书分段阅读 |
| 热门路线（新增候选） | `/discover/routes` | 精选自驾路线推荐、专题路线导入 |
| POI 搜索（新增候选） | `/discover/poi` | 景点/餐饮/服务区/加油站等搜索与加入行程 |
| 攻略/视频参考（候选） | `/discover/content` | 查看景点/路线相关攻略摘要、视频来源、官方参考 |
| 个人中心 | `/profile` | 车辆管理、偏好设置 |
| 登录 | `/login` | 手机号验证码登录 |

### 7.2 鸿蒙 App 页面

| 页面 | 说明 |
|------|------|
| Index | 首页/对话入口 |
| TripDetailPage | 行程详情（后续接入地图全览） |
| RoadbookPage | 路书阅读 |
| DiscoverPage（候选） | 精选路线/景点发现入口 |
| ContentReferencePage（候选） | 攻略/视频/官方参考内容聚合页 |
| ProfilePage | 个人中心 |
| SettingsPage | 设置 |
| LoginPage | 登录 |

---

## 八、非功能需求

### 8.1 性能

| 指标 | 目标 |
|------|------|
| AI 对话首 token 响应 | < 2 秒 |
| REST API 平均响应 | < 500ms |
| WebSocket 消息延迟 | < 200ms |
| 行程规划完整生成 | < 30 秒（含工具调用） |
| 页面首屏加载（Web） | < 3 秒 |

### 8.2 可用性

| 指标 | 目标 |
|------|------|
| 服务可用性 | 99.5%（MVP 阶段） |
| 数据备份 | 每日自动备份 |
| 错误率 | API < 1%，AI 对话 < 5% |

### 8.3 安全

| 需求 | 说明 |
|------|------|
| 传输加密 | 全站 HTTPS/WSS |
| 认证鉴权 | JWT + Refresh Token，Token 有效期 7 天 |
| 输入校验 | 所有 API 入参 Pydantic 校验 |
| SQL 注入防护 | ORM 参数化查询 |
| XSS 防护 | 前端输出转义 + CSP |
| 敏感数据 | 密码不可逆加密，手机号脱敏展示 |
| API 限流 | 每用户每分钟 60 次 |

### 8.4 兼容性

| 平台 | 要求 |
|------|------|
| Web | Chrome 90+、Safari 15+、Firefox 90+ |
| H5（移动端浏览器） | iOS Safari 15+、Android Chrome 90+ |
| 鸿蒙 | HarmonyOS NEXT API 22+ |

---

## 九、开发阶段规划

### Phase 0 — 基础设施（第 1-2 周）

| 任务 | 说明 |
|------|------|
| 服务端 FastAPI 脚架搭建 | 项目结构、配置管理 (pydantic-settings) |
| 数据库 Schema + 迁移 | PostgreSQL 表结构、Alembic 迁移脚本 |
| 用户认证（JWT） | 注册/登录/Token 刷新 API |
| 鸿蒙端网络层 | HTTP/WS 封装、页面导航框架 |
| Docker 部署 | Dockerfile + docker-compose + Nginx 配置 |

### Phase 1 — 核心 Agent + 对话（第 3-5 周）

| 任务 | 说明 |
|------|------|
| Agent 架构重构 | 多 Agent 编排器、工具注册表、上下文管理 |
| 地图工具开发 | 路线规划、POI 搜索、地理编码（高德 API） |
| PlannerAgent | 对话→结构化行程完整链路 |
| Web 对话 UI | 聊天界面 + WebSocket 连接 + 流式渲染 |
| 鸿蒙对话 UI | ArkUI 聊天组件 + WebSocket |
| 行程卡片渲染 | 结构化行程展示（Web + 鸿蒙） |

### Phase 2 — 路书 + POI（第 6-7 周）

| 任务 | 说明 |
|------|------|
| RoadbookAgent | 基于行程自动生成文字路书 |
| POI 推荐集成 | 加油站/餐厅/景点智能推荐 |
| 路书阅读页面 | Web + 鸿蒙路书分段展示 |
| 天气集成 | 和风天气 API、行程天气预报 |

### Phase 3 — 打磨 + 发布（第 8-9 周）

| 任务 | 说明 |
|------|------|
| 端到端测试 | 核心流程自动化测试 |
| 性能优化 | 缓存策略、流式输出优化 |
| UI/UX 打磨 | 交互细节、加载状态、异常处理 |
| MVP 内测发布 | 部署上线、邀请内测 |

### Phase 4 — 行程管理 + 地图体验增强（v1.x）

| 任务 | 说明 |
|------|------|
| 行程列表/管理页 | 从对话入口扩展到可浏览、可管理的历史行程体系 |
| 行程详情增强 | 编辑标题、日期、预算、状态，支持继续规划 |
| 地图全览接入 | 在 Trip Detail 中展示路线、停留点、POI 标注 |
| 地图数据补齐 | 补全坐标、route polyline、POI 结构化字段 |
| POI 独立搜索 | 提供面向用户的结构化搜索 API 与页面 |
| 精选路线推荐 | 提供静态/运营配置的热门自驾路线推荐模块 |

### Phase 5 — 内容采集与规划证据层（v1.x）

| 任务 | 说明 |
|------|------|
| 来源索引库 | 建立内容来源表，统一管理官方来源、攻略文章、视频来源 |
| 攻略知识归档 | 采集文章元数据，生成摘要，提炼结构化自驾知识 |
| 视频来源关联 | 建立视频来源与 POI / 推荐路线的关联关系 |
| 搜索式采集器 | 先支持小红书等平台的公开搜索发现、来源索引和结构化提取 |
| 证据查询接口 | 为 Trip Detail / POI 搜索 / 热门路线提供证据查询 API |
| 路线质量评分 | 基于官方信息、内容信号、自驾友好度构建综合评分 |
| 人工审核流 | 对外部内容建立 reviewed / published 状态控制，避免未经审核直接展示 |

---

## 十、成本估算（MVP 阶段）

| 项目 | 月成本 | 说明 |
|------|-------|------|
| 云服务器（2C4G） | ¥100 | 阿里云/腾讯云轻量 |
| LLM API（GLM-5.1） | ¥200-500 | 智谱按量付费 |
| 高德地图 API | ¥0 | 免费 tier（日 5000 次） |
| 和风天气 API | ¥0 | 免费 tier |
| PostgreSQL / Redis | ¥0 | 自建 |
| 域名 + SSL 证书 | ¥50 | |
| 短信服务 | ¥50-100 | 验证码短信 |
| **合计** | **¥400-750/月** | MVP 阶段 |

---

## 十一、风险与缓解

| 风险 | 影响 | 概率 | 缓解方案 |
|------|------|------|---------|
| LLM 幻觉（编造不存在的景点/路线） | 高 | 高 | 工具调用优先策略：行程数据必须通过地图 API 获取，LLM 只做编排和文案；fact-check 后处理 |
| 高德 API 免费额度不足 | 中 | 低 | Redis 缓存路线结果；MVP 日 5000 次足够；后期按量付费 |
| 多日行程编排逻辑复杂 | 中 | 中 | 先做单日行程验证（Phase 1 中期）→ 再做多日编排；结构化输出约束 LLM |
| AI 对话响应慢影响体验 | 中 | 中 | SSE 流式输出；Agent 分层（规划用强模型，问答用快模型） |
| 鸿蒙 NEXT API 变动 | 低 | 低 | API 22 已稳定；避开实验性 API |
| 外部平台内容采集合规风险 | 高 | 中 | 优先使用官方 API、官网/文旅公开信息、来源链接与摘要；不将高风险平台抓取作为生产主链路 |
| 外部内容时效性下降 | 中 | 中 | 为内容增加发布时间、抓取时间、freshness_status；过期内容降权或下线 |
| 外部内容失实或误导规划 | 中 | 中 | 结构化提炼后人工审核；规划结果优先使用官方信息与地图结果，外部内容仅作辅助证据 |

---

## 十二、v2 候选功能（不在此版范围）

- 多模态识别（拍照识景点、识花、识美食）
- 语音路书播报（鸿蒙端 TTS）
- 实时 GPS 导航（非路书文字模式）
- 行程分享与多人协作
- 用户路书社区（精选路书、分享、评论）
- 旅途故事自动记录（旅行日记生成）
- 紧急情况助手（车辆故障处理、附近医院/修理厂）
- 微信登录 / 第三方 OAuth
- 住宿/餐饮预订对接
- 电车充电桩实时状态查询
