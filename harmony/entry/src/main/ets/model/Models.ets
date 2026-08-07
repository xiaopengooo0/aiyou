// 爱游 — 数据模型

// 行程状态
export type TripStatus = 'draft' | 'confirmed' | 'ongoing' | 'completed'

// 车辆类型
export type VehicleType = 'oil' | 'electric' | 'hybrid'

// 对话角色
export type ChatRole = 'user' | 'assistant' | 'system'

export class UserInfo {
  id: string = ''
  phone: string = ''
  nickname: string = ''
  avatarUrl: string = ''

  constructor(data?: Record<string, Object>) {
    if (data) {
      this.id = (data['id'] as string) || ''
      this.phone = (data['phone'] as string) || ''
      this.nickname = (data['nickname'] as string) || ''
      this.avatarUrl = (data['avatar_url'] as string) || ''
    }
  }
}

export class TripInfo {
  id: string = ''
  title: string = ''
  originName: string = ''
  destinationName: string = ''
  startDate: string = ''
  endDate: string = ''
  totalDistanceKm: number = 0
  status: TripStatus = 'draft'
  createdAt: string = ''

  constructor(data?: Record<string, Object>) {
    if (data) {
      this.id = (data['id'] as string) || ''
      this.title = (data['title'] as string) || ''
      this.originName = (data['origin_name'] as string) || ''
      this.destinationName = (data['destination_name'] as string) || ''
      this.startDate = (data['start_date'] as string) || ''
      this.endDate = (data['end_date'] as string) || ''
      this.totalDistanceKm = (data['total_distance_km'] as number) || 0
      this.status = (data['status'] as TripStatus) || 'draft'
      this.createdAt = (data['created_at'] as string) || ''
    }
  }
}

export class TripDayInfo {
  id: string = ''
  dayIndex: number = 1
  date: string = ''
  summary: string = ''
  stayCity: string = ''
  totalDistanceKm: number = 0
  totalDurationHours: number = 0
  segments: TripSegmentInfo[] = []

  constructor(data?: Record<string, Object>) {
    if (data) {
      this.id = (data['id'] as string) || ''
      this.dayIndex = (data['day_index'] as number) || 1
      this.date = (data['date'] as string) || ''
      this.summary = (data['summary'] as string) || ''
      this.stayCity = (data['stay_city'] as string) || ''
      this.totalDistanceKm = (data['total_distance_km'] as number) || 0
      this.totalDurationHours = (data['total_duration_hours'] as number) || 0
    }
  }
}

export class TripSegmentInfo {
  id: string = ''
  segmentIndex: number = 1
  originName: string = ''
  originLat: number = 0
  originLng: number = 0
  destinationName: string = ''
  destinationLat: number = 0
  destinationLng: number = 0
  distanceKm: number = 0
  durationMinutes: number = 0
  notes: string = ''
  poiRecommendations: PoiInfo[] = []

  constructor(data?: Record<string, Object>) {
    if (data) {
      this.id = (data['id'] as string) || ''
      this.segmentIndex = (data['segment_index'] as number) || 1
      this.originName = (data['origin_name'] as string) || ''
      this.originLat = (data['origin_lat'] as number) || 0
      this.originLng = (data['origin_lng'] as number) || 0
      this.destinationName = (data['destination_name'] as string) || ''
      this.destinationLat = (data['destination_lat'] as number) || 0
      this.destinationLng = (data['destination_lng'] as number) || 0
      this.distanceKm = (data['distance_km'] as number) || 0
      this.durationMinutes = (data['duration_minutes'] as number) || 0
      this.notes = (data['notes'] as string) || ''
      const pois = data['poi_recommendations'] as Object[]
      if (pois) {
        this.poiRecommendations = pois.map((p) => new PoiInfo(p as Record<string, Object>))
      }
    }
  }
}

// POI 推荐信息（对应后端 POIOut）
export class PoiInfo {
  id: string = ''
  name: string = ''
  type: string = ''
  lat: number = 0
  lng: number = 0
  rating: number = 0
  description: string = ''
  detourDistanceKm: number = 0

  constructor(data?: Record<string, Object>) {
    if (data) {
      this.id = (data['id'] as string) || ''
      this.name = (data['name'] as string) || ''
      this.type = (data['type'] as string) || ''
      this.lat = (data['lat'] as number) || 0
      this.lng = (data['lng'] as number) || 0
      this.rating = (data['rating'] as number) || 0
      this.description = (data['description'] as string) || ''
      this.detourDistanceKm = (data['detour_distance_km'] as number) || 0
    }
  }
}

// 路书段落
export class RoadbookSegmentInfo {
  id: string = ''
  title: string = ''
  content: string = ''
  tips: string = ''

  constructor(data?: Record<string, Object>) {
    if (data) {
      this.id = (data['id'] as string) || ''
      this.title = (data['title'] as string) || ''
      this.content = (data['content'] as string) || ''
      this.tips = (data['tips'] as string) || ''
    }
  }
}

// ── POI 搜索结果（对应后端 POISearchResult，不同于行程内的 POIOut）──
export class PoiSearchResult {
  name: string = ''
  type: string = ''
  address: string = ''
  location: string = ''
  lat: string = ''
  lng: string = ''
  tel: string = ''

  constructor(data?: Record<string, Object>) {
    if (data) {
      this.name = (data['name'] as string) || ''
      this.type = (data['type'] as string) || ''
      this.address = (data['address'] as string) || ''
      this.location = (data['location'] as string) || ''
      this.lat = (data['lat'] as string) || ''
      this.lng = (data['lng'] as string) || ''
      this.tel = (data['tel'] as string) || ''
    }
  }
}

// ── 推荐路线（对应后端 RecommendedRouteOut）──
export class RecommendedRoute {
  id: string = ''
  title: string = ''
  subtitle: string = ''
  originName: string = ''
  destinationName: string = ''
  totalDistanceKm: number = 0
  totalDays: number = 0
  coverImage: string = ''
  highlights: string[] = []
  tags: string[] = []
  description: string = ''

  constructor(data?: Record<string, Object>) {
    if (data) {
      this.id = (data['id'] as string) || ''
      this.title = (data['title'] as string) || ''
      this.subtitle = (data['subtitle'] as string) || ''
      this.originName = (data['origin_name'] as string) || ''
      this.destinationName = (data['destination_name'] as string) || ''
      this.totalDistanceKm = (data['total_distance_km'] as number) || 0
      this.totalDays = (data['total_days'] as number) || 0
      this.coverImage = (data['cover_image'] as string) || ''
      this.highlights = (data['highlights'] as string[]) || []
      this.tags = (data['tags'] as string[]) || []
      this.description = (data['description'] as string) || ''
    }
  }
}

// ── 路线质量评分（对应后端 RouteQualityOut）──
export class RouteQuality {
  id: string = ''
  overallScore: number = 0
  sceneryScore: number = 0
  roadConditionScore: number = 0
  safetyScore: number = 0
  reviewCount: number = 0
  summary: string = ''

  constructor(data?: Record<string, Object>) {
    if (data) {
      this.id = (data['id'] as string) || ''
      this.overallScore = (data['overall_score'] as number) || 0
      this.sceneryScore = (data['scenery_score'] as number) || 0
      this.roadConditionScore = (data['road_condition_score'] as number) || 0
      this.safetyScore = (data['safety_score'] as number) || 0
      this.reviewCount = (data['review_count'] as number) || 0
      this.summary = (data['summary'] as string) || ''
    }
  }

  // 质量分级（对齐 web 的 tier）
  tier(): string {
    if (this.overallScore >= 8.5) return 'excellent'
    if (this.overallScore >= 7) return 'good'
    return 'fair'
  }
}

// ── 攻略来源（对应后端 ContentSourceOut）──
export class ContentSource {
  id: string = ''
  url: string = ''
  title: string = ''
  sourceType: string = 'article'  // official/article/video/blog/social/mixed
  status: string = 'active'       // active/archived/broken
  freshness: string = 'fresh'     // fresh/stale/outdated
  author: string = ''
  publishedAt: string = ''
  summary: string = ''

  constructor(data?: Record<string, Object>) {
    if (data) {
      this.id = (data['id'] as string) || ''
      this.url = (data['url'] as string) || ''
      this.title = (data['title'] as string) || ''
      this.sourceType = (data['source_type'] as string) || 'article'
      this.status = (data['status'] as string) || 'active'
      this.freshness = (data['freshness'] as string) || 'fresh'
      this.author = (data['author'] as string) || ''
      this.publishedAt = (data['published_at'] as string) || ''
      this.summary = (data['summary'] as string) || ''
    }
  }
}

// ── 攻略文章（对应后端 TravelArticleOut）──
export class ContentArticle {
  id: string = ''
  contentSourceId: string = ''
  wordCount: number = 0
  coverImageUrl: string = ''
  keyPoints: string[] = []

  constructor(data?: Record<string, Object>) {
    if (data) {
      this.id = (data['id'] as string) || ''
      this.contentSourceId = (data['content_source_id'] as string) || ''
      this.wordCount = (data['word_count'] as number) || 0
      this.coverImageUrl = (data['cover_image_url'] as string) || ''
      this.keyPoints = (data['key_points'] as string[]) || []
    }
  }
}

// ── 攻略视频（对应后端 TravelVideoOut）──
export class ContentVideo {
  id: string = ''
  contentSourceId: string = ''
  platform: string = ''
  videoId: string = ''
  durationSeconds: number = 0
  thumbnailUrl: string = ''

  constructor(data?: Record<string, Object>) {
    if (data) {
      this.id = (data['id'] as string) || ''
      this.contentSourceId = (data['content_source_id'] as string) || ''
      this.platform = (data['platform'] as string) || ''
      this.videoId = (data['video_id'] as string) || ''
      this.durationSeconds = (data['duration_seconds'] as number) || 0
      this.thumbnailUrl = (data['thumbnail_url'] as string) || ''
    }
  }
}

// ── 车辆信息（对应后端 VehicleOut）──
export class VehicleInfo {
  id: string = ''
  type: VehicleType = 'oil'
  brand: string = ''
  model: string = ''
  rangeKm: number = 0
  isDefault: boolean = false

  constructor(data?: Record<string, Object>) {
    if (data) {
      this.id = (data['id'] as string) || ''
      this.type = (data['type'] as VehicleType) || 'oil'
      this.brand = (data['brand'] as string) || ''
      this.model = (data['model'] as string) || ''
      this.rangeKm = (data['range_km'] as number) || 0
      this.isDefault = (data['is_default'] as boolean) || false
    }
  }

  // 展示名：品牌 型号
  displayName(): string {
    const parts: string[] = []
    if (this.brand) parts.push(this.brand)
    parts.push(this.model || '未命名车辆')
    return parts.join(' ')
  }

  // 类型中文
  typeLabel(): string {
    switch (this.type) {
      case 'oil': return '燃油车'
      case 'electric': return '电动车'
      case 'hybrid': return '混动车'
      default: return this.type
    }
  }
}

// ── 用户驾驶偏好（对应后端 PreferenceOut）──
export class UserPreferenceInfo {
  dailyMaxDistance: number = 400
  dailyMaxDriveHours: number = 6
  roadPreference: string = 'any'  // any / highway / scenic / avoid_highway

  constructor(data?: Record<string, Object>) {
    if (data) {
      this.dailyMaxDistance = (data['daily_max_distance'] as number) || 400
      this.dailyMaxDriveHours = (data['daily_max_drive_hours'] as number) || 6
      this.roadPreference = (data['road_preference'] as string) || 'any'
    }
  }
}

// 路线偏好中文
export function roadPreferenceLabel(pref: string): string {
  switch (pref) {
    case 'any': return '不限'
    case 'highway': return '优先高速'
    case 'scenic': return '风景路线'
    case 'avoid_highway': return '避开高速'
    default: return pref
  }
}

// ── 采集任务（对应后端 CollectionTaskOut）──
export class CollectionTask {
  id: string = ''
  name: string = ''
  taskType: string = 'searxng_search'
  status: string = 'pending'  // pending/running/completed/partial_success/failed/cancelled
  stage: string = 'planning'
  progress: number = 0
  targetPlatform: string = ''
  totalCount: number = 0
  successCount: number = 0
  failedCount: number = 0
  skippedCount: number = 0
  degradedCount: number = 0
  resultSummary: string = ''
  errorMessage: string = ''
  createdAt: string = ''
  completedAt: string = ''

  constructor(data?: Record<string, Object>) {
    if (data) {
      this.id = (data['id'] as string) || ''
      this.name = (data['name'] as string) || ''
      this.taskType = (data['task_type'] as string) || 'searxng_search'
      this.status = (data['status'] as string) || 'pending'
      this.stage = (data['stage'] as string) || 'planning'
      this.progress = (data['progress'] as number) || 0
      this.targetPlatform = (data['target_platform'] as string) || ''
      this.totalCount = (data['total_count'] as number) || 0
      this.successCount = (data['success_count'] as number) || 0
      this.failedCount = (data['failed_count'] as number) || 0
      this.skippedCount = (data['skipped_count'] as number) || 0
      this.degradedCount = (data['degraded_count'] as number) || 0
      this.resultSummary = (data['result_summary'] as string) || ''
      this.errorMessage = (data['error_message'] as string) || ''
      this.createdAt = (data['created_at'] as string) || ''
      this.completedAt = (data['completed_at'] as string) || ''
    }
  }

  // 状态中文
  statusLabel(): string {
    switch (this.status) {
      case 'pending': return '待执行'
      case 'running': return '执行中'
      case 'completed': return '已完成'
      case 'partial_success': return '部分成功'
      case 'failed': return '失败'
      case 'cancelled': return '已取消'
      default: return this.status
    }
  }

  // 状态配色
  statusColor(): string {
    switch (this.status) {
      case 'running': return '#3A6473'  // primarySoft（青蓝，进行中）
      case 'completed': return '#668B68'  // secondary（绿，成功）
      case 'partial_success': return '#D97745'  // accent（橙，部分）
      case 'failed': return '#C0564A'  // danger（红，失败）
      case 'cancelled': return '#A39B8C'  // 灰
      default: return '#A39B8C'  // pending 灰
    }
  }

  // 是否终态（不可再操作）
  isTerminal(): boolean {
    return this.status === 'completed' || this.status === 'failed' || this.status === 'cancelled'
  }
}

export class ChatMessageInfo {
  id: string = ''
  role: ChatRole = 'user'
  content: string = ''
  createdAt: string = ''

  constructor(data?: ChatMessageInit) {
    if (data) {
      this.id = data.id
      this.role = data.role
      this.content = data.content
      this.createdAt = data.created_at
    }
  }

  static fromRecord(data: Record<string, Object>): ChatMessageInfo {
    const msg = new ChatMessageInfo()
    msg.id = (data['id'] as string) || ''
    msg.role = (data['role'] as ChatRole) || 'user'
    msg.content = (data['content'] as string) || ''
    msg.createdAt = (data['created_at'] as string) || ''
    return msg
  }
}

export interface ChatMessageInit {
  id: string
  role: ChatRole
  content: string
  created_at: string
}

// ── 工具调用信息（对应 web ToolCallInfo）──
export type ToolStatus = 'running' | 'done' | 'error'

export class ToolCallInfo {
  callId: string = ''
  name: string = ''
  input: Record<string, Object> = {}
  status: ToolStatus = 'running'
  result: string = ''
  resultOk: boolean = false
  // 渲染层填充的中文标题/摘要
  title: string = ''
  summary: string = ''
  startedAt: number = 0
  completedAt: number = 0

  constructor(name: string, callId: string, input: Record<string, Object>) {
    this.name = name
    this.callId = callId
    this.input = input
    this.startedAt = Date.now()
  }
}

// ── 行程卡片数据（对应 web TripCard / 后端 create_trip 工具入参）──
export class TripCardDriveSegment {
  origin: string = ''
  destination: string = ''
  distance: number = 0
  duration: number = 0
  scenicSpots: string[] = []
}

export class TripCardDay {
  day: number = 1
  title: string = ''
  description: string = ''
  accommodationLocation: string = ''
  accommodationDesc: string = ''
  driveSegments: TripCardDriveSegment[] = []
}

export class TripCard {
  tripId: string = ''
  draftId: string = ''
  draftStatus: string = 'pending'
  tripName: string = ''
  origin: string = ''
  destination: string = ''
  totalDays: number = 0
  vehicleType: string = ''
  itinerary: TripCardDay[] = []

  static fromRecord(data: Record<string, Object> | undefined): TripCard | null {
    if (!data) return null
    const card = new TripCard()
    card.tripId = (data['trip_id'] as string) || (data['_trip_id'] as string) || ''
    card.draftId = (data['_draft_id'] as string) || ''
    card.draftStatus = (data['_draft_status'] as string) || 'pending'
    card.tripName = (data['trip_name'] as string) || '行程方案'
    card.origin = (data['origin'] as string) || ''
    card.destination = (data['destination'] as string) || ''
    card.totalDays = (data['total_days'] as number) || 0
    card.vehicleType = (data['vehicle_type'] as string) || ''

    const itinerary = data['itinerary'] as Object[]
    if (itinerary) {
      card.itinerary = itinerary.map((raw) => {
        const d = raw as Record<string, Object>
        const day = new TripCardDay()
        day.day = (d['day'] as number) || 1
        day.title = (d['title'] as string) || ''
        day.description = (d['description'] as string) || ''
        const acc = d['accommodation'] as Record<string, Object>
        if (acc) {
          day.accommodationLocation = (acc['location'] as string) || ''
          day.accommodationDesc = (acc['description'] as string) || ''
        }
        const segs = d['drive_segments'] as Object[]
        if (segs) {
          day.driveSegments = segs.map((s) => {
            const seg = s as Record<string, Object>
            const ds = new TripCardDriveSegment()
            ds.origin = (seg['origin'] as string) || ''
            ds.destination = (seg['destination'] as string) || ''
            ds.distance = (seg['distance'] as number) || 0
            ds.duration = (seg['duration'] as number) || 0
            ds.scenicSpots = (seg['scenic_spots'] as string[]) || []
            return ds
          })
        }
        return day
      })
    }
    return card
  }
}

// ── 富聊天消息：支持文本 + 工具调用 + 行程卡片 ──
export class RichChatMessage {
  id: string = ''
  role: ChatRole = 'user'
  content: string = ''
  createdAt: string = ''
  toolCalls: ToolCallInfo[] = []
  tripCard: TripCard | null = null
  // 流式标记：true 表示该 AI 消息正在接收中
  streaming: boolean = false

  constructor(init: RichChatMessageInit) {
    this.id = init.id
    this.role = init.role
    this.content = init.content
    this.createdAt = init.created_at
    if (init.toolCalls) this.toolCalls = init.toolCalls
    if (init.tripCard) this.tripCard = init.tripCard
    if (init.streaming) this.streaming = init.streaming
  }
}

export interface RichChatMessageInit {
  id: string
  role: ChatRole
  content: string
  created_at: string
  toolCalls?: ToolCallInfo[]
  tripCard?: TripCard | null
  streaming?: boolean
}
