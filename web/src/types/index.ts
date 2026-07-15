export interface Trip {
  id: string
  title: string
  origin_name: string
  destination_name: string
  start_date: string | null
  end_date: string | null
  total_distance_km: number | null
  status: 'draft' | 'confirmed' | 'ongoing' | 'completed'
  created_at: string
}

export interface TripDetail extends Trip {
  origin_lat: number | null
  origin_lng: number | null
  destination_lat: number | null
  destination_lng: number | null
  constraints: Record<string, unknown> | null
  days: TripDay[]
}

export interface TripDay {
  id: string
  day_index: number
  date: string | null
  summary: string | null
  total_distance_km: number | null
  total_duration_hours: number | null
  stay_city: string | null
  segments: TripSegment[]
}

export interface TripSegment {
  id: string
  segment_index: number
  origin_name: string
  origin_lat: number | null
  origin_lng: number | null
  destination_name: string
  destination_lat: number | null
  destination_lng: number | null
  distance_km: number | null
  duration_minutes: number | null
  route_polyline: string | null
  notes: string | null
  poi_recommendations: POI[]
}

export interface POI {
  id: string
  name: string
  type: string
  lat: number | null
  lng: number | null
  rating: number | null
  description: string | null
}

export interface Roadbook {
  id: string
  trip_id: string
  style: 'practical' | 'literary' | 'fun'
  segments: RoadbookSegment[]
}

export interface RoadbookSegment {
  id: string
  title: string
  content: string | null
  tips: string | null
}

/** Per-segment route metadata for map ↔ timeline sync */
export interface SegmentRouteEntry {
  id: string
  day_index: number
  segment_index: number
  stay_city: string | null
  summary: string | null
  segment: TripSegment
}

/** 行程卡片（来自 WS trip_card 事件） */
export interface TripCard {
  trip_name?: string
  origin?: string
  destination?: string
  total_days?: number
  vehicle_type?: string
  daily_route_limit?: number
  itinerary?: {
    day: number
    title?: string
    description?: string
    accommodation?: {
      location?: string
      description?: string
    }
    drive_segments?: {
      origin: string
      destination: string
      distance?: number
      duration?: number
      scenic_spots?: string[]
    }[]
  }[]
}

/** 工具调用状态 */
export interface ToolCallInfo {
  name: string
  input?: Record<string, unknown>
  status: 'running' | 'done' | 'error'
  result?: string
  /** UI 展示标题，例如“搜索青岛热门景点” */
  title?: string
  /** 当前工具任务摘要 */
  summary?: string
  /** 是否折叠（仅前端态） */
  collapsed?: boolean
}

export interface EvidenceItem {
  id: string
  poi_recommendation_id: string
  title: string
  summary: string | null
  source_url: string | null
  source_name: string | null
  evidence_type: string
  created_at: string | null
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  /** 行程卡片数据（可选，有则渲染卡片） */
  trip_card?: TripCard
  /** 工具调用过程 */
  tool_calls?: ToolCallInfo[]
  created_at: string
}

/** 证据类型 */
export type EvidenceType = 'photo' | 'video' | 'review' | 'blog' | 'article' | 'map' | 'other'

/** 路线证据 */
export interface RouteEvidence {
  id: string
  route_id: string
  type: EvidenceType
  source_name: string
  source_url?: string
  title?: string
  description?: string
  thumbnail_url?: string
  metadata?: Record<string, unknown>
  created_at: string
}

/** 路线质量评估 */
export interface RouteQuality {
  id: string
  route_id: string
  scenic_rating: number | null
  traffic_rating: number | null
  safety_rating: number | null
  popularity_score: number | null
  best_seasons: string[] | null
  difficulty_level: string | null
  total_distance_km: number | null
  estimated_duration_hours: number | null
  notes?: string
  created_at: string
  updated_at: string
}

/** POI证据 */
export interface POIEvidence {
  id: string
  poi_id: string
  type: EvidenceType
  source_name: string
  source_url?: string
  title?: string
  description?: string
  thumbnail_url?: string
  metadata?: Record<string, unknown>
  created_at: string
}

/** 内容来源 */
export interface ContentSource {
  id: string
  url: string
  title: string
  source_type: 'official' | 'article' | 'video' | 'blog' | 'social' | 'mixed'
  status: 'active' | 'archived' | 'broken'
  freshness: 'fresh' | 'stale' | 'outdated'
  author: string | null
  published_at: string | null
  fetched_at: string | null
  summary: string | null
  language: string | null
  extra_metadata: Record<string, unknown> | null
  created_at: string
}

/** 内容文章 */
export interface ContentArticle {
  id: string
  content_source_id: string
  body_text: string | null
  word_count: number | null
  cover_image_url: string | null
  key_points: string[] | null
}

/** 内容视频 */
export interface ContentVideo {
  id: string
  content_source_id: string
  platform: string | null
  video_id: string | null
  duration_seconds: number | null
  thumbnail_url: string | null
  extraction_status: string
}

/** 搜索发现请求参数 */
export interface DiscoverRequest {
  query: string
  platforms?: string[]
  time_range?: 'day' | 'week' | 'month' | 'year'
  max_results?: number
  extract_facts?: boolean
}

/** 搜索发现响应 */
export interface DiscoverResponse {
  task_id: string
  sources_created: number
  facts_extracted: number
  errors: number
}

/** 采集任务 */
export interface CollectionTask {
  id: string
  name: string
  task_type: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  config: Record<string, unknown>
  target_platform: string | null
  error_message: string | null
  result_summary: string | null
  created_at: string
  updated_at: string
}
