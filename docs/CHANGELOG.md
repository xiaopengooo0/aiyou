# 爱游 — 开发变更记录

> 文档版本：v1.2
> 最后更新：2026-07-15
> 项目仓库：`E:\develop\workplace\project\travel`

---

## 目录

- [1. 项目概况](#1-项目概况)
- [2. 技术栈](#2-技术栈)
- [3. 项目结构](#3-项目结构)
- [4. 开发里程碑](#4-开发里程碑)
- [5. 变更日志](#5-变更日志)
- [6. 当前开发规划 & 待办](#6-当前开发规划--待办)
- [7. 环境配置](#7-环境配置)
- [8. 启动方式](#8-启动方式)

---

## 1. 项目概况

**爱游** 是一款面向自驾出行的 AI 助手应用，提供行程规划、路书生成、旅途问答等核心功能。系统采用前后端分离架构，包含 Python 服务端、Vue 3 Web 前端和 HarmonyOS 鸿蒙客户端三端。

**MVP 范围**：聚焦「AI 对话 + 行程规划 + 路书生成」，砍掉社交、预订、支付等模块。

---

## 2. 技术栈

### 服务端

| 组件 | 技术 | 版本 |
|------|------|------|
| Web 框架 | FastAPI | 0.115.6 |
| ASGI 服务器 | Uvicorn | 0.34.0 |
| ORM | SQLAlchemy (async) | 2.0.36 |
| 数据库 | PostgreSQL | 16+ |
| 缓存 | Redis | 7+ |
| 数据验证 | Pydantic / pydantic-settings | 2.10.4 / 2.7.1 |
| 数据库迁移 | Alembic | 1.14.0 |
| LLM SDK | Anthropic Python SDK | 0.42.0 |
| 认证 | python-jose (JWT) + passlib | 3.3.0 / 1.7.4 |
| HTTP 客户端 | httpx | 0.28.1 |
| 部署 | Docker + docker-compose | - |

### Web 前端

| 组件 | 技术 | 版本 |
|------|------|------|
| 框架 | Vue 3 | 3.5.13 |
| 构建 | Vite | 6.0.5 |
| 语言 | TypeScript | 5.7.2 |
| UI 库 | Naive UI | 2.40.3 |
| 状态管理 | Pinia | 2.3.0 |
| 路由 | Vue Router | 4.5.0 |
| HTTP | Axios | 1.7.9 |

### 鸿蒙客户端

| 组件 | 技术 |
|------|------|
| 语言 | ArkTS |
| UI | ArkUI |
| 目标 | HarmonyOS NEXT API 22 |

### 外部服务

| 服务 | 用途 |
|------|------|
| GLM-5.1 (智谱) | LLM，通过 Anthropic 兼容协议接入 |
| SearXNG | 元搜索引擎，提供多平台内容搜索能力 |
| 高德地图 API | 路线规划、POI 搜索、地理编码 |
| 和风天气 API | 天气查询 |

---

## 3. 项目结构

```
travel/
├── docs/                           # 文档
│   ├── PRD-v1.0.md                 # 产品需求文档
│   └── CHANGELOG.md                # 本文件
│   ├── deploy/                         # 部署配置
│   │   ├── init.sql                    # PostgreSQL 建表脚本
│   │   ├── nginx.conf                  # Nginx 反向代理配置
│   │   └── searxng/settings.yml        # SearXNG 搜索引擎配置
├── server/                         # Python 服务端
│   ├── app/
│   │   ├── main.py                 # FastAPI 入口 + __main__ 启动
│   │   ├── config.py               # pydantic-settings 配置（绝对路径 .env）
│   │   └── dependencies.py         # JWT 认证 + DB session 依赖注入
│   │   ├── models/
│   │   │   ├── db.py                   # 11 张 SQLAlchemy ORM 表
│   │   │   ├── schemas.py              # Pydantic 请求/响应 Schema
│   │   │   ├── enums.py               # 8 个枚举类型
│   │   │   └── extraction_schemas.py   # LLM 提取 Pydantic schema
│   ├── api/
│   │   ├── v1/                     # REST API 路由
│   │   │   ├── auth.py             # 认证（短信登录/刷新）
│   │   │   ├── user.py             # 用户（资料/车辆/偏好）
│   │   │   ├── trip.py             # 行程 CRUD
│   │   │   ├── roadbook.py         # 路书生成
│   │   │   ├── chat.py             # 会话管理（含 DELETE/PATCH）
│   │   │   └── collection.py       # 采集任务 + 搜索发现 API
│   │   └── ws/
│   │       └── chat_handler.py     # WebSocket AI 对话处理器
│   ├── agent/
│   │   ├── base.py                 # BaseAgent（Anthropic 工具调用循环）
│   │   ├── orchestrator.py         # 多 Agent 编排 + 意图分类
│   │   ├── planner.py              # 行程规划 Agent
│   │   ├── roadbook.py             # 路书生成 Agent
│   │   └── qa.py                   # 旅途问答 Agent
│   ├── tools/
│   │   ├── map_tool.py             # 高德地图路线/POI/地理编码
│   │   ├── weather_tool.py         # 和风天气查询
│   │   ├── poi_tool.py             # POI 推荐
│   │   └── trip_tool.py            # 行程工具
│   ├── context/
│   │   ├── manager.py              # 对话上下文管理
│   │   └── templates.py            # Prompt 模板
│   ├── services/
│   │   ├── auth_service.py         # 认证业务逻辑
│   │   ├── trip_service.py         # 行程业务逻辑
│   │   ├── user_service.py         # 用户业务逻辑
│   │   ├── searxng_client.py       # SearXNG 异步搜索客户端
│   │   ├── llm_extraction_service.py # LLM 结构化提取（tool_use 模式）
│   │   ├── search_discovery_service.py # 搜索发现编排服务
│   │   └── collection_task_service.py  # 采集任务 CRUD
│   ├── db/
│   │   ├── session.py              # 异步数据库引擎
│   │   └── migrations/env.py       # Alembic 迁移配置
│   ├── .env                        # 环境变量（含 API Keys）
│   ├── requirements.txt            # Python 依赖
│   ├── alembic.ini                 # Alembic 配置
│   └── Dockerfile                  # Docker 镜像
├── web/                            # Vue 3 Web 前端
│   ├── src/
│   │   ├── api/
│   │   │   ├── index.ts            # REST API 调用
│   │   │   ├── http.ts             # Axios 实例
│   │   │   └── ws.ts               # WebSocket 客户端
│   │   ├── components/
│   │   │   ├── ChatBubble.vue      # 消息气泡（Markdown + 工具状态）
│   │   │   └── TripCardView.vue    # 行程卡片渲染
│   │   ├── views/
│   │   │   ├── LoginView.vue       # 登录页
│   │   │   ├── ChatView.vue        # AI 对话主页
│   │   │   ├── TripDetailView.vue  # 行程详情
│   │   │   ├── RoadbookView.vue    # 路书查看
│   │   │   ├── ProfileView.vue     # 个人中心
│   │   │   ├── PoiSearchView.vue   # 景点搜索
│   │   │   ├── DiscoverRoutesView.vue # 热门路线
│   │   │   ├── ContentSourcesView.vue # 攻略来源
│   │   │   └── CrawlManagerView.vue   # 搜索发现（原数据采集）
│   │   ├── stores/
│   │   │   └── user.ts             # Pinia 用户状态
│   │   ├── types/
│   │   │   └── index.ts            # TypeScript 类型定义
│   │   ├── router/
│   │   │   └── index.ts            # Vue Router 路由配置
│   │   └── style/
│   │       └── variables.css       # CSS 变量（自驾旅行主题）
│   ├── vite.config.ts              # Vite 配置（含 WS 代理）
│   ├── tsconfig.json               # TypeScript 配置
│   └── package.json
├── harmony/                        # 鸿蒙客户端
│   └── entry/src/main/ets/
│       ├── pages/                  # 6 个页面
│       ├── services/               # HTTP/Api/DataStore
│       ├── models/                 # 数据模型
│       └── constants/              # 常量/工具
├── docker-compose.yml              # 全栈部署
├── pyproject.toml                  # Python 项目配置
└── .venv/                          # Python 虚拟环境
```

---

## 4. 开发里程碑

| 阶段 | 日期 | 状态 |
|------|------|------|
| M1: PRD + 架构设计 | 2026-05-14 | ✅ 完成 |
| M2: 数据库 + Server 全栈 | 2026-05-14 | ✅ 完成 |
| M3: Web 前端 + 鸿蒙骨架 | 2026-05-14 | ✅ 完成 |
| M4: Docker 部署 | 2026-05-14 | ✅ 完成 |
| M5: 聊天 Bug 修复 | 2026-05-14 | ✅ 完成 |
| M6: 构建验证 + 启动修复 | 2026-05-14 | ✅ 完成 |
| M7: 富文本渲染 + 调试模式 | 2026-05-14 | ✅ 完成 |
| M8: Agent 工具注册 + 基础调用链路 | 2026-05-14 | ✅ 完成 |
| M9: 端到端联调测试 | 2026-05-14 | ✅ 完成（基础链路） |
| M10: 外部 API 配置模板 | 2026-05-14 | ✅ 完成 |
| M11: 真流式输出链路 | 2026-05-17 | ✅ 完成 |
| M12: 工具调用可视化优化 | 2026-05-17 | ✅ 完成 |
| M13: 内容采集与证据层后端骨架 | 2026-05-20 | ✅ 完成 |
| M14: 采集任务 + 导入脚本 Phase 1 | 2026-05-21 | ✅ 完成 |
| M15: 搜索式采集策略与开发规划收敛 | 2026-05-21 | ✅ 完成 |
| M16: Web 品牌化改版 + evidence 前端最小接入 | 2026-05-22 | ✅ 完成 |
| M17: SearXNG 搜索发现系统（后端+前端+部署） | 2026-06-01 | ✅ 完成 |

---

## 5. 变更日志

### [v0.3.0] — 2026-07-15

> 完成“心之所向”品牌视觉 v1：以深海青、自然绿、陶土橙和暖纸色建立统一设计系统，将 Web 从传统科技后台升级为现代、温暖、松弛且可信赖的旅行产品体验。

#### 新增

- 新增品牌标识资产 `web/public/brand/aiyou-mark.png`，用于 favicon、导航、登录页、聊天头像、路书与地图空状态
- 新增品牌视觉规范 `docs/brand-spec.md`，记录品牌意象、色彩、字体、间距、圆角、阴影和动效原则
- 新增全局设计令牌与 `prefers-reduced-motion` 支持

#### 变更

- 完成 Chat、Trips、Trip Detail、Login、Profile、Roadbook、Discover Routes、POI Search、Content Sources、Crawl Manager 十个主要页面的视觉统一
- 完成 TripCard、ChatBubble、TripMap 核心组件的品牌化改造
- 将旧科技蓝、紫粉渐变和彩虹数据色板收敛为品牌色及低饱和派生色
- 移除 Emoji 图标替代方案，统一使用品牌资产与文字标签
- 将 `scrollIntoView` 替换为 iframe 预览环境安全的 `window.scrollTo`
- Naive UI 主题色、表单、按钮、卡片和交互状态同步品牌设计令牌

#### 验证

| 项目 | 结果 |
|------|------|
| `vue-tsc -b` | ✅ 通过 |
| Vite 生产构建 | ✅ 2898 个模块构建成功 |
| 390 / 768 / 1440 响应式检查 | ✅ 无横向溢出 |
| 登录页浏览器控制台 | ✅ 无 warning / error |
| 旧色值、指定 Emoji、`scrollIntoView` 审计 | ✅ 零残留 |

#### 当前结论

- Web 视觉 v1 已覆盖全部主要页面和核心组件
- 当前非阻塞遗留为主包约 1.449 MB 的拆包优化，以及正式 Logo 的人工矢量化

### [v0.2.5] — 2026-06-01

> 完成 SearXNG 搜索发现系统从设计到落地的全链路：后端 SearXNG 客户端 + LLM 结构化提取 + 搜索编排服务，前端搜索发现页面重写，Docker 部署配置（含中国网络适配），以及多轮联调 Bug 修复。

#### 新增

**设计文档**
- `.omo/plans/content-collection-redesign.md`
  - 完整设计文档，通过 Momus 评审
  - 三阶段方案：Phase 1 SearXNG + LLM（当前）→ Phase 2 MCP 深度爬取 → Phase 3 人工复核

**SearXNG 搜索客户端**
- `server/services/searxng_client.py`
  - `SearXNGAsyncClient` — 基于 httpx.AsyncClient 的异步客户端
  - 支持 platform site: 定向搜索、time_range、分页、自定义引擎选择
  - 内置 8 个平台过滤器映射（小红书/知乎/B站/马蜂窝/携程/微博/抖音/大众点评）
  - URL → 来源类型 + 平台自动推断
  - 默认引擎：`bing,baidu`（适配中国网络环境）

**LLM 结构化提取服务**
- `server/services/llm_extraction_service.py`
  - `LLMExtractionService` — Anthropic tool_use 强制 JSON 提取
  - `TravelFactExtraction` Pydantic schema — 旅行事实结构化提取（目的地/季节/费用/路线点/亮点/建议）
  - 批量提取 `abatch_extract()` 带并发控制
  - 兼容 GLM-5.1（通过 Anthropic 兼容协议）
- `server/models/extraction_schemas.py`
  - `TravelFactExtraction` + `RoutePointExtraction` Pydantic 提取模型

**搜索发现编排服务**
- `server/services/search_discovery_service.py`
  - `SearchDiscoveryService` — 编排 SearXNG 搜索 → LLM 提取 → 入库
  - 多平台并行搜索 + URL 去重
  - LLM 提取结果通过 DB 模型持久化到 `extra_metadata`
  - `FRONTEND_PLATFORM_MAP` — 前端平台简称到后端键名映射
  - `map_platforms()` — 平台键自动转换与去重
  - 以 CollectionTask 形式追踪任务状态
  - `searxng.close()` 在 finally 中确保资源释放

**搜索发现 API**
- `server/api/v1/collection.py`
  - 新增 `POST /api/v1/collection/discover` — 搜索发现 + LLM 提取 + 自动入库
  - 前端平台键自动映射（xhs→xiaohongshu 等）
  - SearXNG 不可达时返回 503（区别于通用 502）
  - `update_task` 失败时异常保护，不掩盖原始错误

**前端搜索发现页面**
- `web/src/views/CrawlManagerView.vue` — 完全重写（664→639 行）
  - 替换 MediaCrawler UI 为 SearXNG 搜索发现界面
  - 搜索配置卡片：关键词输入、7 平台多选芯片、时间范围筛选、高级选项（最大结果数 + LLM 提取开关）
  - 搜索结果卡片：带动画过渡，展示 sources_created / facts_extracted / errors
  - 任务历史列表：从 contentApi.listCollectionTasks() 获取，状态徽章，运行中任务自动 5s 刷新
  - 保留原有 CSS 设计系统（hero/header/card/empty-state/responsive）
- `web/src/types/index.ts`
  - 新增 `DiscoverRequest` / `DiscoverResponse` / `CollectionTask` 类型
- `web/src/api/index.ts`
  - 新增 `contentApi.discover()` — 搜索发现（120s 超时，URLSearchParams 正确序列化数组参数）
  - 新增 `contentApi.listCollectionTasks()` / `contentApi.getCollectionTask()`
- `web/src/router/index.ts`
  - 路由标题 "数据采集" → "搜索发现"

**SearXNG 部署配置**
- `docker-compose.yml`
  - 新增 SearXNG 服务：`searxng/searxng:latest`，端口 `8081:8080`
  - 启动时自动 patch `www.bing.com` → `cn.bing.com`（适配中国网络）
  - 自动清除 `.pyc` 缓存确保 patch 生效
- `deploy/searxng/settings.yml`
  - SearXNG 配置：JSON 格式、zh-CN 语言、禁用被墙引擎（google/duckduckgo/brave/startpage）
  - 启用中国可用引擎：bing + baidu + wikipedia
  - 请求超时 15s（适配国内网络延迟）

**枚举与配置扩展**
- `server/models/enums.py`
  - `CollectionTaskType` 新增 `SEARXNG_SEARCH`、`MCP_CRAWL`
  - 新增 `SEARCH_RESULT` 枚举值
- `server/app/config.py`
  - 新增 `SEARXNG_URL` 配置项（默认 `http://localhost:8081`）

**数据库迁移补充**
- `server/db/migrations/versions/20260521_0001_add_collection_tasks.py`
  - 补充 `searxng_search` 和 `mcp_crawl` 枚举值到 `collectiontasktype`
  - `ALTER TYPE ... ADD VALUE IF NOT EXISTS` 保证幂等

#### 变更

- `server/app/config.py` — 新增 `SEARXNG_URL` 环境变量
- `web/src/views/CrawlManagerView.vue` — 从 MediaCrawler 数据采集页完全重写为 SearXNG 搜索发现页
- `web/src/router/index.ts` — `/discover/crawl` 路由标题改为 "搜索发现"

#### 修复

**LLM 提取结果持久化 Bug（B1）**
- 问题：`collect_content_source()` 返回 Pydantic schema（`ContentSourceOut`），但代码直接修改其 `extra_metadata` 属性 — 修改未持久化到数据库
- 修复：改为通过 `get_content_source_by_url()` 重新获取 SQLAlchemy DB 模型，修改后 `db.commit()` 持久化

**提取结果对齐 Bug（B2）**
- 问题：`zip(sources, extractions)` 长度不匹配 — `items` 过滤了无摘要来源，但 `zip` 使用了完整 `sources` 列表
- 修复：使用索引映射 `(src_idx, item)` 确保 extraction 与 source 正确对应

**HTTP 客户端资源泄漏（B3）**
- 问题：`searxng.close()` 仅在成功路径调用，异常时 httpx 客户端未关闭
- 修复：将 `searxng.close()` 移入 `finally` 块

**前端平台键不匹配（B4）**
- 问题：前端发送 `xhs/bili/dy/wb/ks/tieba` 等简称，后端 `PLATFORM_SITE_FILTERS` 使用 `xiaohongshu/bilibili/douyin/weibo` 等全称
- 修复：新增 `FRONTEND_PLATFORM_MAP` 映射表 + `map_platforms()` 自动转换

**SearXNG 中国网络适配**
- 问题：SearXNG 默认引擎（google/duckduckgo/brave/startpage）在中国被墙，全部超时
- 修复：settings.yml 禁用被墙引擎，启用 bing + baidu；docker-compose 启动时 patch bing.py 使用 cn.bing.com

**Bing 引擎 .pyc 缓存问题**
- 问题：sed 修改了 bing.py 但 .pyc 缓存未更新，Python 优先加载旧缓存
- 修复：docker-compose command 中添加 `rm -f .../bing.cpython-*.pyc` 步骤

**PostgreSQL 枚举缺失**
- 问题：DB 中 `collectiontasktype` 枚举缺少 `searxng_search` 和 `mcp_crawl` 值，INSERT 报 `InvalidTextRepresentationError`
- 修复：`ALTER TYPE collectiontasktype ADD VALUE IF NOT EXISTS 'searxng_search'` + 同步更新 migration 脚本

**前端数组参数序列化**
- 问题：axios 默认将数组序列化为 `platforms[]=xhs`（带方括号），FastAPI `list[str]` 无法解析
- 修复：`contentApi.discover()` 改用 `URLSearchParams` 手动构建查询参数，每项 `append` 确保正确重复参数格式

#### 验证

| 项目 | 结果 |
|------|------|
| SearXNG 搜索返回 | ✅ 10 条中文结果（"川西自驾攻略"） |
| Python py_compile | ✅ 所有新增/修改文件通过 |
| 前端 vue-tsc + vite build | ✅ 0 错误 |
| DB 枚举值 | ✅ collectiontasktype 包含 5 个值 |
| Docker 重启后 patch 持久化 | ✅ cn.bing.com patch 自动生效 |

#### 当前结论

- 内容采集从"手动 MediaCrawler"模式升级为"SearXNG 搜索发现 + LLM 结构化提取"自动化模式
- 完整链路：前端搜索 → 后端 SearXNG 多平台搜索 → LLM 提取旅行事实 → ContentSource 入库 → 前端展示
- Phase 1（SearXNG + LLM）已完成；Phase 2（MCP 深度爬取）待实施
- Baidu 引擎可能触发 CAPTCHA（已暂停 3600 秒），Bing 工作稳定

> Web 前端完成两轮品牌化视觉改版，并将内容证据层能力最小接入到路线推荐页与行程详情页，形成“后端 evidence API → Web 展示层”的第一条产品消费链路。

#### 新增

**Web evidence 展示入口（最小可用）**
- `web/src/api/index.ts`
  - 新增 `evidenceApi`：
    - `GET /api/v1/evidence/routes/{route_id}/evidence`
    - `GET /api/v1/evidence/routes/{route_id}/quality`
    - `GET /api/v1/evidence/pois/{poi_id}/evidence`
- `web/src/types/index.ts`
  - 新增 evidence 相关前端类型定义，补齐路线证据、路线质量、POI evidence 基础数据结构
- `web/src/views/DiscoverRoutesView.vue`
  - 新增路线质量摘要展示
  - 新增路线 evidence 折叠区
  - 支持按路线懒加载 evidence 内容
- `web/src/views/TripDetailView.vue`
  - 新增 POI evidence 折叠区
  - 支持按 `poi.id` 懒加载推荐依据

**Web 品牌化视觉改版收尾**
- `web/src/styles/global.css`
  - 统一为“暖纸质感 + 深航海蓝 + 琥珀橙强调色”品牌主题
- `web/src/App.vue`
  - Naive UI theme overrides 同步品牌色与基础视觉 token
- `web/src/views/ChatView.vue`
  - 改为“出发指挥中心”表达
- `web/src/views/DiscoverRoutesView.vue`
  - 改为杂志化精选路线页表达
- `web/src/views/TripDetailView.vue`
  - 改为数字路书 / 档案页表达
- `web/src/views/PoiSearchView.vue`
  - 改为探索型 POI 发现页表达

#### 变更

- `docs/CHANGELOG.md`
  - 同步当前 evidence 前端接入状态与开发规划

#### 验证

- `cd web && npm run build` → 通过
  - 说明：仍存在既有 chunk size warning，但不影响本次交付

#### 当前结论

- 内容证据层已经从“仅后端骨架”推进到“Web 最小消费链路”
- 当前 Web 已能在：
  - 精选路线页展示 route quality / route evidence
  - 行程详情页展示 POI evidence
- `PoiSearchView` 仍未直接接 evidence
  - 原因：当前搜索结果来自高德原始 POI 数据，缺少后端 `POIRecommendation` UUID 映射
- 前端类型层仍有一部分 evidence 共享类型需要后续收敛，当前接入以“先跑通页面链路”为主

### [v0.2.3] — 2026-05-21

> 收敛当前内容采集开发规划：完成采集任务 Phase 1、导入脚本专项测试，并将“小红书等平台优先采用公开搜索式采集”的策略正式写入 PRD 与开发文档。

#### 新增

**采集任务与导入链路 Phase 1**
- `server/models/enums.py`
  - 新增：
    - `CollectionTaskType`
    - `CollectionTaskStatus`
- `server/models/db.py`
  - 新增：`CollectionTask`
- `server/models/schemas.py`
  - 新增：
    - `CollectionTaskCreate`
    - `CollectionTaskUpdate`
    - `CollectionTaskOut`
- `server/services/collection_task_service.py`
  - 新增：
    - `list_tasks`
    - `get_task`
    - `create_task`
    - `update_task`
- `server/api/v1/collection.py`
  - 新增：
    - `GET /api/v1/collection/tasks`
    - `POST /api/v1/collection/tasks`
    - `GET /api/v1/collection/tasks/{task_id}`
    - `PATCH /api/v1/collection/tasks/{task_id}`
- `server/scripts/import_content.py`
  - 新增本地 JSON 配置导入骨架
  - 导入时自动创建 / 更新 `CollectionTask`
  - 支持 article / video / source 三类分支写入

**采集写入服务补齐**
- `server/services/content_collection_service.py`
  - 已补齐来源、文章、视频、路线关联、POI 关联写入能力
  - 当前定位为“入库服务”，不直接执行外部平台抓取

**导入脚本专项测试**
- `server/tests/test_collection_task_api.py`
  - 新增 7 个 API 最小测试
- `server/tests/test_import_content_script.py`
  - 新增脚本级测试，覆盖：
    - 成功导入 article + video
    - 失败状态回写
    - 占位 UUID helper

**需求文档与采集策略更新**
- `docs/PRD-data-collection-learning.md`
  - 文档版本更新为 `v0.2`
  - 新增：
    - 公开搜索式采集策略
    - 小红书采集边界
    - `public_search` 模式
    - 搜索结果索引归档
    - 结构化事实提取
    - 小红书公开搜索式采集流程
- `docs/PRD-v1.0.md`
  - P5 模块补充“公开搜索 + 来源索引 + 结构化提取 + 人工复核”策略
  - Phase 5 新增“搜索式采集器”任务项

#### 变更

- `server/app/main.py`
  - 注册 `collection.router`（`/api/v1/collection`）
- `server/scripts/import_content.py`
  - 将 article / video 子记录占位 `content_source_id` 改为 UUID helper，避免直接传 `None`

#### 验证

- `python -m py_compile server/services/content_collection_service.py server/services/collection_task_service.py server/api/v1/collection.py server/scripts/import_content.py` → 通过
- `python -m unittest tests.test_collection_task_api -v` → `7 tests OK`
- `python -m unittest tests.test_collection_task_api tests.test_import_content_script -v` → `10 tests OK`

#### 当前结论

- 内容证据层后端骨架、采集任务 API、本地导入链路已具备最小可用闭环
- 当前采集能力仍以**本地手动研究工作流**为主，不接真实平台运行时
- 多渠道搜索方向已明确：
  - MediaCrawler 提供单平台采集能力
  - 本项目上层负责多平台编排、汇总、去重与结构化提取

### [v0.2.2] — 2026-05-20

> 内容采集与规划证据层后端第一阶段落地：完成内容来源 / 证据模型骨架、API、迁移脚本、最小测试，并新增本地安全数据库访问 skill，方便后续开发联调。

#### 新增

**内容来源与证据层后端骨架**
- `server/models/enums.py`
  - 新增：
    - `ContentSourceType`
    - `ContentSourceStatus`
    - `ContentFreshness`
    - `ContentRelation`
    - `VideoExtractionStatus`
  - 保留并接入：`EvidenceType`
- `server/models/db.py`
  - 新增模型：
    - `ContentSource`
    - `TravelArticle`
    - `TravelVideo`
    - `POIContentLink`
    - `RouteContentLink`
    - `RouteEvidenceScore`
  - 兼容现有证据模型：
    - `RouteEvidence`
    - `POIEvidence`
    - `RouteQuality`
  - 为现有模型补充关系：
    - `POIRecommendation.evidence_items`
    - `RecommendedRoute.evidence_items`
    - `RecommendedRoute.quality`
    - `RecommendedRoute.content_links`
    - `RecommendedRoute.evidence_scores`
- `server/models/schemas.py`
  - 新增 Schema：
    - `ContentSourceCreate/Update/Out`
    - `TravelArticleCreate/Update/Out`
    - `TravelVideoCreate/Update/Out`
    - `POIContentLinkCreate/Update/Out`
    - `RouteContentLinkCreate/Update/Out`
    - `RouteEvidenceScoreCreate/Update/Out`
  - 保留并接通：
    - `RouteEvidenceOut`
    - `POIEvidenceOut`
    - `RouteQualityOut`
- `server/models/__init__.py`
  - 新增统一导出，便于 Alembic 与业务层引用

**内容来源 / 证据 API**
- `server/services/content_service.py`
  - 新增内容来源、文章、视频、路线证据、POI 证据、路线质量等异步服务函数
- `server/api/v1/content.py`
  - 新增：
    - `GET /api/v1/content/sources`
    - `POST /api/v1/content/sources`
    - `PUT /api/v1/content/sources/{source_id}`
    - `GET /api/v1/content/articles`
    - `GET /api/v1/content/videos`
- `server/api/v1/evidence.py`
  - 新增：
    - `GET /api/v1/evidence/routes/{route_id}/evidence`
    - `GET /api/v1/evidence/routes/{route_id}/quality`
    - `GET /api/v1/evidence/pois/{poi_id}/evidence`

**数据库迁移与初始化**
- `server/db/migrations/versions/20260520_0001_add_content_evidence_tables.py`
  - 新增内容证据层迁移脚本，覆盖 enum、表和索引创建/回滚
- `server/db/migrations/env.py`
  - 补充新模型导入，确保 Alembic metadata 可见
- `deploy/init.sql`
  - 补充：
    - `evidencetype`
    - `contentsourcetype`
    - `contentsourcestatus`
    - `contentfreshness`
    - `contentrelation`
    - `videoextractionstatus`
  - 新增表：
    - `route_evidence`
    - `poi_evidence`
    - `route_quality`
    - `content_sources`
    - `travel_articles`
    - `travel_videos`
    - `poi_content_links`
    - `route_content_links`
    - `route_evidence_scores`

**内容证据层测试**
- `server/tests/test_content_evidence_api.py`
  - 新增 9 个最小测试，覆盖：
    - content sources 列表/创建/更新 404
    - articles/videos 列表筛选转发
    - route evidence 查询
    - route quality 查询
    - poi evidence 查询

**本地数据库安全访问 skill**
- `.opencode/skills/db-safe-access/SKILL.md`
  - 新增本地数据库访问约束说明，基于 `docker-compose.yml` 的 PostgreSQL 配置
  - 规定后续开发必须通过项目安全脚本访问数据库
- `.opencode/scripts/db_safe_sql.py`
  - 新增安全 SQL 执行脚本：
    - 允许：`SELECT` / `INSERT` / `UPDATE` / 非删除型 schema 变更
    - 拦截：`DELETE` / `TRUNCATE` / `DROP`
    - 默认连接 `aiyou-postgres` / `aiyou` / `postgres`

#### 变更

- `server/app/main.py`
  - 注册 `content.router`（`/api/v1/content`）
  - 注册 `evidence.router`（`/api/v1/evidence`）

#### 修复

- 修复内容证据层实现过程中与仓库内既有 evidence/quality 模型的重复定义冲突，最终改为兼容接入而非覆盖重建
- 修复 `test_content_evidence_api.py` 中 `get_articles` / `get_videos` 参数断言与必填字段问题，确保最小测试稳定通过
- 修复 `.opencode/scripts/db_safe_sql.py` 中 dollar-quoted SQL 解析长度处理问题，避免 SQL 校验误判

#### 验证

- `python -m py_compile server/models/enums.py server/models/db.py server/models/schemas.py server/models/__init__.py server/services/content_service.py server/api/v1/content.py server/api/v1/evidence.py server/app/main.py` → 通过
- `python -m py_compile server/db/migrations/env.py server/db/migrations/versions/20260520_0001_add_content_evidence_tables.py server/tests/test_content_evidence_api.py` → 通过
- `python -m unittest tests.test_content_evidence_api -v` → `9 tests OK`
- `.opencode/scripts/db_safe_sql.py` → `py_compile` 通过

#### 备注

- 当前阶段已完成内容证据层的**后端最小可用骨架**，尚未执行真实数据库迁移和 Web/H5 展示接入
- 真实业务联调下一步建议优先：
  - 执行 Alembic migration
  - 接 Web 端 evidence 展示
  - 后续再接 Agent `search_content_evidence`

### [v0.2.1] — 2026-05-18

> 地图路线与行程联动增强：完成 waypoint 消歧 P0 修复，并将 Trip Detail 地图从简单直线升级为按行程路段关联显示的高德自驾路线。

#### 新增

**后端 waypoint 消歧 P0**
- `server/services/trip_service.py`
  - `_geocode_fill()` 新增 `city` 上下文参数
  - 坐标补全改为 **POI 搜索优先，地理编码兜底**
  - `create_trip_from_plan()` / `_ensure_trip_coordinates()` 为 segment 坐标补全传入 `stay_city -> destination_name` 的城市提示
- `server/tests/test_waypoint_disambiguation.py`
  - 新增 12 个聚焦测试，覆盖：
    - POI 命中时跳过 geocode
    - POI miss / exception 时 geocode 兜底
    - `city=None` 保持旧行为
    - 已有坐标短路
    - 模糊地点跳过补全
- `server/tests/__init__.py` — 新增测试包初始化文件

**Trip Detail 路线渲染升级**
- `web/src/components/TripMap.vue`
  - 路线由“简单直线 Polyline”升级为 **高德 Driving 自驾路线**
  - 支持 route planning 失败时按段直线兜底，避免地图空白
  - 支持解析后端 `route_polyline`（AMap `lng,lat;lng,lat` 格式）

**地图与行程关联展示**
- `web/src/types/index.ts`
  - 新增 `SegmentRouteEntry` 类型，用于地图与时间轴的 segment 级联动
- `web/src/views/TripDetailView.vue`
  - 新增 `segmentRouteEntries` 计算数据
  - TripMap 接入 `segment-route-entries`
  - 时间轴 segment 点击可联动地图高亮
  - 地图 segment 点击可回滚并高亮对应时间轴条目
- `web/src/components/TripMap.vue`
  - 地图改为 **按行程路段逐段渲染**，每段独立关联 itinerary segment
  - 增加按天配色、图例、当前选中路段信息面板
  - 暴露 `highlightSegment(id)` / `clearHighlight()` 给父组件联动

#### 变更

- `web/src/components/TripMap.vue`
  - marker 颜色从统一起终点/途经点样式增强为尽量跟随 `day_index` 的日程颜色
  - 图例点击由“高亮单段”增强为“高亮整天全部路段”
  - 非当前天路线自动压暗，当前天路线整体描边高亮
- `web/src/views/TripDetailView.vue`
  - 行程时间轴中的 `.segment-item` 增加选中态样式与地图联动能力

#### 修复

- 修复 TripMap 分段路线渲染中的 chunk 边界问题，避免最后一段循环停滞
- 修复 `day_index` 被按 0-based 使用导致的图例/颜色映射错误
- 修复 `route_polyline` 仅按 JSON 解析导致后端折线无法复用的问题

#### 验证

- `python -m pytest server/tests/test_waypoint_disambiguation.py -q` → `12 passed`
- `python -m py_compile server/services/trip_service.py server/tests/test_waypoint_disambiguation.py` → 通过
- `npm run build` → 通过

#### 备注

- 当前 Trip Detail 地图已具备：
  - 高德自驾路线显示
  - 按 segment 关联路线
  - 时间轴 ↔ 地图双向高亮联动
  - 按天图例高亮整组路线
- 路线准确性仍依赖 waypoint 坐标质量；本次已完成 P0 消歧止血，后续仍可继续推进更完整的 POI/地址/行政区上下文落库。

### [v0.2.0] — 2026-05-17

> Phase 4 — 行程管理 + 地图体验增强：P1-P4 四个模块全部完成，产品从纯聊天 MVP 扩展为完整自驾规划产品。

#### 新增

**P1 行程详情展示与管理**
- `web/src/views/TripsView.vue` — 行程列表页，支持 `/trips` 路由
- `web/src/views/TripDetailView.vue` — 增强版行程详情页：
  - 展示行程摘要、每日行程时间轴、路段详情、POI 推荐
  - 编辑弹窗（标题/日期/预算/状态）对接 `tripApi.update`
  - 删除确认弹窗
  - "继续优化"按钮跳回聊天创建新会话关联 trip_id
  - "查看路书"跳转路书页
  - "我的行程"导航按钮
- `web/src/views/ProfileView.vue` — Profile 页统计联动真实数据（总行程数/总公里数/到访城市）

**P2 地图全览体验**
- `web/src/composables/useAMap.ts` — 高德地图 JS SDK 2.0 懒加载 composable
- `web/src/components/TripMap.vue` — 行程地图组件：
  - 起终点标注（绿色/红色 Marker）
  - 路段折线（Polyline）渲染
  - POI 推荐标注（黄色圆点 + 名称标签）
  - 自动 `setFitView` 聚焦所有覆盖物
  - 无坐标数据时显示占位提示
- TripDetail 页集成地图全览（"🗺️ 行程全览"卡片区域）

**P2 后端结构化数据**
- `server/tools/map_tool.py` 新增：
  - `search_route_raw()` — 返回路线结构化数据（polyline、距离、时长、过路费）
  - `search_poi_raw()` — 返回 POI 结构化列表（name、type、address、lat/lng、tel）
  - `geocode_raw()` — 返回地理编码结构化数据（formatted_address、lat/lng）
  - 原有 `search_route()`、`search_poi()`、`geocode()` 保持不变，向后兼容
- `server/services/trip_service.py`：
  - `create_trip_from_plan()` 持久化 `origin_lat/lng`、`destination_lat/lng` 到 Trip
  - 持久化 `origin_lat/lng`、`destination_lat/lng`、`route_polyline` 到 TripSegment

**P3 POI 搜索**
- `server/api/v1/poi.py` — POI 搜索 REST API（`GET /api/v1/pois/search`）
- `web/src/views/PoiSearchView.vue` — POI 搜索页（`/discover/poi`）
- `web/src/api/index.ts` — 新增 `poiApi.search()`

**P4 热门路线推荐**
- `server/models/db.py` — 新增 `RecommendedRoute` 数据模型
- `server/models/schemas.py` — 新增 `RecommendedRouteOut` Schema
- `server/api/v1/route.py` — 推荐路线 API（`GET /api/v1/routes`）+ 4 条精选种子数据
  - 川西小环线、海南环岛、皖南川藏线、青海湖环线
- `web/src/views/DiscoverRoutesView.vue` — 热门路线推荐页（`/discover/routes`）
- `web/src/api/index.ts` — 新增 `routeApi.list()`

**前端类型增强**
- `web/src/types/index.ts`：
  - `TripSegment` 新增 `origin_lat/lng`、`destination_lat/lng`、`route_polyline` 字段
  - `POI` 新增 `lat/lng` 字段

#### 变更

- `server/app/main.py` — 注册 `poi.router`（`/api/v1/pois`）和 `route.router`（`/api/v1/routes`）
- `web/src/router/index.ts` — 注册 `/discover/poi`、`/discover/routes`、`/trips` 路由

---

### [v0.1.3] — 2026-05-17

> 完成后端真实流式输出改造、工具调用日志增强，以及前端工具任务的实时展示/完成后折叠优化。

#### 新增

**后端流式输出能力**
- `server/agent/base.py` 新增 `AsyncAnthropic` 客户端
- 新增 `BaseAgent.run_stream()`：
  - 使用 `messages.stream(...)` 消费模型增量输出
  - 直接发出 `text_delta`
  - 保留 `tool_call` / `tool_result` 事件
  - 工具执行使用 `asyncio.to_thread(...)`，避免阻塞事件循环
- `server/agent/orchestrator.py` 新增 `chat_stream()`

**前端工具任务显示模型增强**
- `web/src/types/index.ts` 为 `ToolCallInfo` 新增字段：
  - `title`
  - `summary`
  - `collapsed`

#### 修复

**Bug #12：聊天文本并非真正流式输出**
- 问题：原实现会在 Agent 整轮结束后再回放 `text_delta/tool_call/tool_result`，属于“事后重放”，不是真正的实时输出
- 修复：
  - `chat_handler.py` 改为直接消费 `orchestrator.chat_stream()` 的流式事件
  - 文本生成时实时推送 `text_delta`
  - 工具调用与工具结果在执行时立即推送到前端
- 文件：`server/agent/base.py`、`server/agent/orchestrator.py`、`server/api/ws/chat_handler.py`

**Bug #13：工具查询失败时缺少足够日志，难以排查 API 问题**
- 问题：高德/和风天气工具调用虽然返回“未找到”或失败信息，但缺少请求参数、状态码、接口错误信息和结果摘要，排查困难
- 修复：增强工具日志，输出：
  - 请求参数
  - key 是否配置
  - HTTP 状态码
  - 第三方接口返回的 `status/info/infocode/code`
  - 解析后的结果数量
  - 最终结果摘要
- 文件：`server/tools/map_tool.py`、`server/tools/weather_tool.py`、`server/tools/registry.py`

**Bug #14：工具调用展示重复且缺少上下文，不利于阅读**
- 问题：前端工具调用区域只展示大量重复的“POI 搜索 完成”，正文上方信息冗余，且缺少具体任务文案
- 修复：
  - 执行中：显示完整当前工具任务，如“搜索青岛热门景点（青岛）”
  - 完成后：自动收纳到可折叠的“工具执行详情”面板中
  - 每项任务支持标题、摘要、结果预览、状态展示
- 文件：`web/src/components/ChatBubble.vue`、`web/src/views/ChatView.vue`

#### 变更

**工具任务展示策略调整**
- 正在执行的工具任务：单独展示在回复顶部，强调“当前正在做什么”
- 已完成工具任务：折叠进入回复正文中的 `<details>` 面板，默认不打扰正文阅读
- 历史消息恢复时：若助手消息存储为 JSON（`text + tools`），前端会自动恢复为正文 + 工具详情 + `trip_card`

**聊天交互体验提升**
- 文本现在走后端真实流式输出，不再依赖前端伪打字机
- 工具调用过程与正文内容分层展示，阅读更清晰

#### 验证

| 项目 | 结果 |
|------|------|
| `base.py` 语法检查 | ✅ 通过 |
| `orchestrator.py` 语法检查 | ✅ 通过 |
| `chat_handler.py` 语法检查 | ✅ 通过 |
| 前端 `npm run build` | ✅ 通过 |
| 流式链路 | ✅ 后端可直接发送真实 `text_delta` |
| 工具任务 UI | ✅ 执行中显示完整任务，完成后可折叠 |

### [v0.1.2] — 2026-05-14

> 补充数据库更名说明，解决项目名从 `tuzhi` 切换到 `aiyou` 后本地 PostgreSQL 仍保留旧库名导致的 `asyncpg.exceptions.InvalidCatalogNameError`。

#### 修复

**Bug #11：数据库名称不一致导致应用无法启动**
- 问题：代码与配置已切换到 `aiyou`，但本地 PostgreSQL 仍然只有旧库 `tuzhi`，导致启动时报错：
  - `asyncpg.exceptions.InvalidCatalogNameError: database "aiyou" does not exist`
- 说明：修改项目名后，不仅需要改代码中的 `DATABASE_URL`，也需要同步调整本地已创建的数据库名
- 处理方式：
  - 若旧库 `tuzhi` 仍存在：执行数据库重命名 `tuzhi -> aiyou`
  - 若旧库不存在：直接创建新库 `aiyou`
- 影响范围：本地 PostgreSQL 开发环境

#### 变更

**数据库名称使用规范**
- 统一数据库名称为：`aiyou`
- 当前项目中的相关引用已统一：
  - `server/app/config.py` → `DATABASE_URL=.../aiyou`
  - `docker-compose.yml` → `POSTGRES_DB: aiyou`
  - `deploy/init.sql` 注释与导入说明 → `aiyou`

#### 使用说明

**数据库更名 SQL（连接 `postgres` 库执行）**

```sql
SELECT pg_terminate_backend(pid)
FROM pg_stat_activity
WHERE datname IN ('tuzhi', 'aiyou')
  AND pid <> pg_backend_pid();

DO $$
DECLARE
    old_exists boolean;
    new_exists boolean;
BEGIN
    SELECT EXISTS (
        SELECT 1 FROM pg_database WHERE datname = 'tuzhi'
    ) INTO old_exists;

    SELECT EXISTS (
        SELECT 1 FROM pg_database WHERE datname = 'aiyou'
    ) INTO new_exists;

    IF new_exists THEN
        RAISE NOTICE 'database "aiyou" already exists, skip.';
    ELSIF old_exists THEN
        EXECUTE 'ALTER DATABASE tuzhi RENAME TO aiyou';
        RAISE NOTICE 'database renamed: tuzhi -> aiyou';
    ELSE
        EXECUTE 'CREATE DATABASE aiyou';
        RAISE NOTICE 'database "tuzhi" not found, created "aiyou"';
    END IF;
END
$$;
```

#### 验证

| 项目 | 结果 |
|------|------|
| 数据库名引用检查 | ✅ `config.py` / `docker-compose.yml` / `init.sql` 已统一为 `aiyou` |
| 处理方式 | ✅ 已提供可执行 SQL 重命名/创建脚本 |

### [v0.1.1] — 2026-05-14

> 完成 Agent 工具注册、基础调用链路接通、`create_trip` 行程持久化，以及外部 API 配置模板补充。

#### 新增

**Agent 工具注册中心**
- 新增 `server/tools/registry.py`
- 提供 async → sync 桥接 `_run_async()`，使 `BaseAgent.run()` 可调用 `httpx.AsyncClient` 风格工具函数
- 注册以下 `ToolDef`：
  - `get_route`
  - `search_poi`
  - `geocode`
  - `get_weather`
  - `create_trip`
- 按 Agent 类型分组工具集：
  - Planner：`get_route`、`search_poi`、`geocode`、`create_trip`
  - QA：`search_poi`、`get_weather`、`get_route`
  - Roadbook：`search_poi`、`get_weather`

**环境配置模板**
- 在 `server/.env` 中补充外部 API 配置项：
  - `AMAP_API_KEY`
  - `QWEATHER_API_KEY`
  - `SMS_ACCESS_KEY`
  - `SMS_SECRET_KEY`
  - `SMS_SIGN_NAME=爱游`
  - `SMS_TEMPLATE_CODE`

#### 修复

**Bug #8：Agent 工具未注册，规划能力停留在纯文本阶段**
- 问题：`Orchestrator` 未向各 Agent 注入工具，Planner/QA/Roadbook 的 `tool_defs` 实际为空
- 修复：`agent/orchestrator.py` 改为按 `AgentType` 自动分配工具集
- 文件：`server/agent/orchestrator.py`、`server/tools/registry.py`

**Bug #9：`create_trip` 调用后未落库**
- 问题：即使 LLM 成功调用 `create_trip`，也只会把结构化数据返回给前端，未写入 `trips/trip_days/trip_segments`
- 修复：`chat_handler.py` 检测到 `create_trip` 后：
  - 转换为 `trip_service.create_trip_from_plan()` 所需结构
  - 写入 `Trip` / `TripDay` / `TripSegment`
  - 将 `trip_id` 回写到当前 `ChatSession`
  - 追加 `_trip_id` 返回给前端卡片数据
- 文件：`server/api/ws/chat_handler.py`

**Bug #10：路书路由缺少 `TripDay` 导入**
- 问题：`server/api/v1/roadbook.py` 中 `selectinload(Trip.days).selectinload(TripDay.segments)` 使用了 `TripDay`，但未导入
- 修复：补充 `TripDay` 导入
- 文件：`server/api/v1/roadbook.py`

#### 变更

**聊天链路能力提升**
- `create_trip` 工具的输入结构正式对齐前端 `trip_card` 渲染格式
- WebSocket 消息流在保留 `tool_call/tool_result/trip_card/text_delta/done` 的同时，新增了 trip 落库后的 `_trip_id`
- 使后续前端跳转行程详情页成为可能

**项目名统一**
- 项目名称已统一由「途智」更正为「爱游」
- 英文标识同步从 `tuzhi` 调整为 `aiyou`
- 已覆盖服务端、前端、鸿蒙源文件、文档及数据库默认连接名

#### 验证

| 项目 | 结果 |
|------|------|
| Tool Registry 导入 | ✅ 成功 |
| Planner 工具集 | ✅ `get_route/search_poi/geocode/create_trip` |
| QA 工具集 | ✅ `search_poi/get_weather/get_route` |
| FastAPI 路由加载 | ✅ 30 条 |
| Python 语法检查 | ✅ `orchestrator.py` / `registry.py` / `chat_handler.py` / `roadbook.py` 全部通过 |
| Web `npm run build` | ✅ 通过 |
| WS 端到端测试 | ✅ 用户发送消息后可正常收到 `text_delta` 回复 |

### [v0.1.0] — 2026-05-14

> 初始系统骨架搭建，包含完整三端代码和核心功能。

#### 新增

**PRD & 数据库**
- `docs/PRD-v1.0.md` — 12 章产品需求文档（25KB）
- `deploy/init.sql` — PostgreSQL 11 张表 + 8 枚举 + 12 索引 + 2 触发器

**服务端 (server/)**
- FastAPI 应用入口 `app/main.py`、配置 `app/config.py`、依赖注入 `app/dependencies.py`
- 数据层：`models/db.py`（11 ORM 表）、`models/schemas.py`（完整 Pydantic Schema）、`models/enums.py`（8 枚举）
- 数据库：`db/session.py`（异步引擎）、`alembic.ini`、`db/migrations/env.py`
- Agent 层：`agent/base.py`（BaseAgent + normalize_messages + 工具调用循环）、`agent/orchestrator.py`（意图路由 + 多 Agent 编排）、`agent/planner.py`、`agent/roadbook.py`、`agent/qa.py`
- 上下文管理：`context/manager.py`、`context/templates.py`
- Tools：`tools/map_tool.py`、`tools/weather_tool.py`、`tools/poi_tool.py`、`tools/trip_tool.py`
- REST API：`api/v1/auth.py`、`api/v1/user.py`、`api/v1/trip.py`、`api/v1/roadbook.py`、`api/v1/chat.py`
- WebSocket：`api/ws/chat_handler.py`
- 服务层：`services/auth_service.py`、`services/trip_service.py`、`services/user_service.py`
- Docker：`server/Dockerfile`

**Web 前端 (web/)**
- Vue 3 + Vite 项目结构，含路由、API 客户端、WebSocket 封装、Pinia 状态管理
- 5 个页面（自驾旅行风格）：LoginView、ChatView、TripDetailView、RoadbookView、ProfileView
- 组件：ChatBubble（Markdown + 工具状态 + 行程卡片）、TripCardView（行程富文本卡片）
- TypeScript 完整类型定义（Trip、TripDay、ChatMessage、ToolCallInfo、TripCard 等）

**鸿蒙端 (harmony/)**
- 6 个页面（Index/Login/TripDetail/Roadbook/Profile/Settings）
- HttpClient + ApiClient + DataStore + Models + 常量/工具

**部署**
- `docker-compose.yml`（api + postgres + redis + nginx）
- `deploy/nginx.conf`（反向代理配置）

#### 修复

**Bug #1：首条消息丢失**
- 问题：用户第一次发消息时触发 WebSocket 连接，但消息在连接建立前发送导致丢失
- 修复：前端 `pendingQueue` 消息队列 + `onopen` 回调自动 flush
- 文件：`web/src/views/ChatView.vue`

**Bug #2：发送消息无响应**
- 问题：`chat_handler.py` 中 `anthropic.Anthropic` 是同步客户端，直接在 async handler 中调用阻塞了事件循环
- 修复：`asyncio.get_running_loop().run_in_executor(None, ...)` 包装同步调用
- 文件：`server/api/ws/chat_handler.py`

**Bug #3：会话无法管理**
- 问题：每次登录创建新会话但无法删除或修改
- 修复：新增 DELETE/PATCH 会话 REST API + 侧边栏删除按钮 + `onBeforeUnmount` 清理连接
- 文件：`server/api/v1/chat.py`、`web/src/views/ChatView.vue`、`web/src/api/index.ts`

**Bug #4：.env 加载失败**
- 问题：`config.py` 的 `env_file=".env"` 是相对路径，从项目根目录启动时找不到配置
- 修复：`env_file` 改为 `Path(__file__).resolve().parent.parent / ".env"` 绝对路径
- 文件：`server/app/config.py`

**Bug #5：TypeScript 编译错误（7 项）**
- `tsconfig.json`：移除无效选项 `useDefineForExpose`，移除缺少 `@types/node` 的 `"types": ["node"]`
- `ChatView.vue`：`title: null` → `title: undefined`（类型兼容）
- `ws.ts`：`createChatWs` 签名与 ChatView 调用不匹配，恢复单参数版本
- `ProfileView.vue`：`Record<string, unknown>` 无索引签名 → 定义 `UserProfile`/`Vehicle`/`UserPreferences` 接口
- `TripDay` 类型：补充缺失的 `total_duration_hours` 字段
- `vite.config.ts`：`resolve` 改用 `fileURLToPath(new URL(...))`
- 文件：`web/tsconfig.json`、`web/src/types/index.ts`、`web/src/views/ChatView.vue`、`web/src/views/ProfileView.vue`

**Bug #6：Agent 返回值解包错误（核心）**
- 问题：`orchestrator.chat()` 返回 `tuple[list[dict], AgentType]`，`chat_handler` 直接当 `list[dict]` 遍历，导致消息列表为空，前端只收到 `done` 事件无任何文本
- 修复：解包 tuple — `messages, _ = messages_result`
- 文件：`server/api/ws/chat_handler.py`

**Bug #7：Vite WebSocket 代理**
- 问题：Vite proxy 未启用 WebSocket 转发，WS 连接到 5173 端口被拒
- 修复：`vite.config.ts` 添加 `ws: true` + `configure` 错误静默处理
- 文件：`web/vite.config.ts`

#### 变更

**WS 事件协议升级**
- 新增 `tool_call` 事件（工具调用开始：名称 + 参数）
- 新增 `tool_result` 事件（工具调用结果）
- 新增 `trip_card` 事件（行程卡片数据，前端渲染为富组件）
- 事件流顺序：`tool_call` → `tool_result` → `trip_card`（如有） → `text_delta` → `done`
- 文件：`server/api/ws/chat_handler.py`、`web/src/api/ws.ts`

**ChatBubble 富文本渲染**
- 内置 Markdown 渲染（标题、粗体、斜体、代码块、有序/无序列表）
- 工具调用状态展示（旋转动画 → ✓/✗）
- 行程卡片嵌入渲染
- 文件：`web/src/components/ChatBubble.vue`、`web/src/components/TripCardView.vue`

**main.py 直接启动 + 日志**
- 添加 `__main__` 块：`python -m app.main` 即可启动
- 彩色日志格式：`HH:MM:SS │ LEVEL │ logger │ message`
- DEBUG 模式自动开启 uvicorn reload
- 第三方库日志降噪（httpx/sqlalchemy 降到 WARNING）
- 文件：`server/app/main.py`

#### 验证

| 项目 | 结果 |
|------|------|
| FastAPI 路由加载 | ✅ 30 条路由全部正确加载 |
| `/health` 端点 | ✅ HTTP 200 `{"status":"ok"}` |
| Python 语法检查 | ✅ 全部 `py_compile` 通过 |
| Web `npm run build` | ✅ 0 TS 错误，dist/ 生成 |
| WS 端到端测试 | ✅ 发送消息 → 收到 AI 完整回复 |
| REST API 测试 | ✅ SMS 发送、登录、创建会话均正常 |

---

## 6. 当前开发规划 & 待办

### 6.1 当前阶段判断

- **Phase 0 - Phase 4**：已完成基础闭环、地图体验增强、POI 搜索、精选路线推荐
- **Phase 5**：已完成 SearXNG 搜索发现系统（后端+前端+Docker 部署），从"手动 MediaCrawler"升级为"搜索发现 + LLM 结构化提取"自动化模式
- 当前最重要目标：把**搜索发现 → MCP 深度爬取 → 结构化整理 → 证据查询 → 前端展示**链路完整跑通

### 6.2 已完成（当前规划基线）

- [x] 内容来源 / 攻略文章 / 视频来源 / POI&路线证据模型
- [x] content / evidence API
- [x] collection task API
- [x] 本地 `import_content.py` 导入骨架
- [x] 导入脚本专项测试
- [x] 学习用途数据采集 PRD
- [x] 小红书优先 `public_search` 的策略定义
- [x] Web 品牌化视觉改版（Chat / Routes / Trip Detail / POI Search）
- [x] Discover Routes 接入 route quality / route evidence
- [x] Trip Detail 接入 POI evidence
- [x] SearXNG 搜索客户端 + LLM 结构化提取服务
- [x] 搜索发现编排服务（SearXNG → LLM → 入库）
- [x] 搜索发现 API（POST /collection/discover）
- [x] 前端搜索发现页面（CrawlManagerView 重写）
- [x] SearXNG Docker 部署（含中国网络适配：cn.bing.com patch）
- [x] 搜索发现全链路联调（前端→后端→SearXNG→LLM→DB）

### 6.3 近期开发优先级（建议按顺序推进）

#### P0：MCP 深度爬取（Phase 2）

1. **实现 MCP 爬取适配器**
   - 文件：`server/services/mcp_crawler_adapter.py`
   - 目标：对搜索发现的结果 URL 进行深度内容爬取
   - 通过 media-crawler-mcp-service 获取完整网页正文
   - 将爬取结果更新到 ContentSource.summary / TravelArticle.body_text

2. **搜索发现 API 增加 deep_crawl 选项**
   - 在 `POST /collection/discover` 增加 `deep_crawl: bool` 参数
   - 搜索发现完成后，对有价值的来源自动触发 MCP 深度爬取

#### P1：Agent 集成

3. **实现 `search_content_evidence` 工具**
   - 供 Planner / QA Agent 使用
   - 支持按 POI / route / city / season 查询已有证据

4. **`search_content_evidence` 接入 Agent 编排**
   - Planner 在规划行程时可调用搜索证据工具
   - QA 在回答旅途问题时可引用已采集内容

#### P2：产品消费链路补全

5. **补齐 Web 端 evidence 消费断点**
   - 为 `PoiSearchView` 增加"基于外部 POI / 名称 / 坐标映射 evidence"的桥接能力
   - 评估是否增加更完整的攻略 / 视频内容卡片

6. **人工审核流 UI**
   - 搜索发现结果的可信度审核界面
   - 标记低质量/错误提取的来源

### 6.4 中期规划（本轮之后）

- [ ] 多渠道去重规则优化（URL / 标题 / 主题归一）
- [ ] 内容质量分与路线证据评分联动
- [ ] SearXNG 搜索结果缓存策略
- [ ] Baidu 引擎 CAPTCHA 规避策略
- [ ] 更精细的 LLM 提取 prompt 调优

### 6.5 持续存在的已知问题

#### 研发环境

- [ ] `pytest` 在当前 `.venv` 中缺失，部分验证仍需依赖 `unittest`
- [ ] `basedpyright-langserver` 未安装
- [ ] `.vue` LSP 不可用（`vue-language-server` 未安装）

#### 外部能力与联调

- [ ] `AMAP_API_KEY` 未补齐真实值，真实地图工具联调仍受限
- [ ] `QWEATHER_API_KEY` 未补齐真实值，天气工具联调仍受限
- [ ] Docker Compose 全链路联调未完成

#### 采集链路

- [x] 真实数据库 migration 已执行（含 collectiontasktype 枚举补充）
- [x] SearXNG 搜索发现已接入（替代 MediaCrawler 方案）
- [ ] MCP 深度爬取适配器尚未实现（Phase 2）
- [ ] Baidu 引擎可能触发 CAPTCHA，需规避策略
- [ ] `contentApi.discover()` 超时处理：当前 axios 全局 30s 超时，discover 设置了 120s，但 vite proxy 可能截断
- [ ] 搜索发现结果中 `platforms` 传空时后端会搜索全部 8 个平台，耗时较长（约 20-30s），前端无进度反馈
- [ ] ContentSourcesView (`/discover/content`) 尚未与搜索发现结果联动——搜索完成后跳转到该页面时无自动筛选
- [ ] 搜索发现的 LLM 提取对无摘要（content 为空）的来源直接跳过，这类来源的结构化信息缺失
- [ ] `site:xiaohongshu.com` 等平台过滤在 Bing/Baidu 上效果不佳（结果偏少或为空），平台定向搜索能力有限
- [ ] 搜索发现页面无搜索历史记录——每次进入页面需重新输入关键词
- [ ] ContentSource 的 `extra_metadata` 中存储了 `llm_extraction` 数据，但前端 ContentSourcesView 未展示提取结果
- [ ] 未对搜索发现的结果做内容质量评分/可信度评估

---

## 7. 环境配置

### 服务端 .env（server/.env）

```env
# LLM（已配置）
ANTHROPIC_API_KEY=<请在本地配置>
ANTHROPIC_BASE_URL=https://open.bigmodel.cn/api/anthropic
MODEL_ID=glm-5.1

# 数据库（默认值，需本地有 PostgreSQL）
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/aiyou

# 注意：若本地仍是旧库名 tuzhi，请先执行数据库重命名/创建 SQL，
# 否则会报错：asyncpg.exceptions.InvalidCatalogNameError: database "aiyou" does not exist

# Redis（默认值）
REDIS_URL=redis://localhost:6379/0

# SearXNG（默认值，需本地 Docker 运行）
SEARXNG_URL=http://localhost:8081

# 外部 API（待配置）
AMAP_API_KEY=
QWEATHER_API_KEY=

# 短信服务（待配置）
SMS_ACCESS_KEY=
SMS_SECRET_KEY=
SMS_SIGN_NAME=爱游
SMS_TEMPLATE_CODE=
```

### Web 前端

- 开发服务器：`http://localhost:5173`（Vite 自动代理 `/api` 到 `localhost:8000`）
- WebSocket 代理已启用（`ws: true`）

---

## 8. 启动方式

### 服务端

```bash
# 方式一：直接运行（推荐开发调试）
cd server
python -m app.main

# 方式二：uvicorn 命令行
cd server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**若启动时报错 `database "aiyou" does not exist`：**
- 原因：本地 PostgreSQL 仍然是旧库名 `tuzhi`
- 处理：先连接 `postgres` 数据库执行上方“数据库更名 SQL”，再重新启动服务端

### Web 前端

```bash
cd web
npm install     # 首次安装依赖
npm run dev     # 开发服务器
npm run build   # 生产构建
```

### Docker

```bash
# 启动全部服务（PostgreSQL + Redis + SearXNG）
docker-compose up -d

# 单独重启 SearXNG（修改配置后）
docker-compose restart searxng
```

**SearXNG 注意事项：**
- 默认端口：`8081`（host）→ `8080`（container）
- 中国网络适配：启动时自动 patch Bing 引擎使用 `cn.bing.com`
- 已禁用被墙引擎（google/duckduckgo/brave/startpage）
- 已启用 bing + baidu + wikipedia

---

## 附录：关键设计决策

| 决策 | 原因 |
|------|------|
| Anthropic 兼容协议接入 GLM-5.1 | 复用 SDK 的工具调用能力，无需额外适配 |
| Agent 调用 `run_in_executor` | `anthropic.Anthropic` 是同步客户端，不能直接在 async 函数中调用 |
| WS 消息队列 `pendingQueue` | 解决连接建立前消息丢失问题 |
| `config.py` 绝对路径 `.env` | 避免从不同 CWD 启动时找不到配置 |
| Web 公路旅行视觉风格 | 深空蓝 + 日落橙 + 森林绿，契合自驾主题 |
| 内置 Markdown 渲染 | 避免引入 `marked` 等外部依赖，减少包体积 |
| 流式输出优先后端实现 | 文本增量由后端直接推送，前端只做消费与渲染，避免伪打字机方案 |
| SearXNG 替代 MediaCrawler | 元搜索引擎无需平台登录/Cookie，通过 site: 过滤实现平台定向搜索 |
| LLM tool_use 强制提取 | 兼容 GLM-5.1 的 Anthropic 兼容协议，不依赖 output_format |
| cn.bing.com patch | 中国网络环境下 www.bing.com 会 302 重定向到 cn.bing.com，需直接使用 |
| URLSearchParams 序列化数组 | FastAPI `list[str]` Query 需要 `platforms=xhs&platforms=zhihu` 重复参数格式 |

---

> **文档约定**：后续变更通过追加新的版本段落记录，保留完整历史。每个版本包含 `新增`、`修复`、`变更`、`验证` 四个子节。
