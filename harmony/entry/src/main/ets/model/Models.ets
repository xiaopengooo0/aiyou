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
  segments: TripSegmentInfo[] = []

  constructor(data?: Record<string, Object>) {
    if (data) {
      this.id = (data['id'] as string) || ''
      this.dayIndex = (data['day_index'] as number) || 1
      this.date = (data['date'] as string) || ''
      this.summary = (data['summary'] as string) || ''
      this.stayCity = (data['stay_city'] as string) || ''
    }
  }
}

export class TripSegmentInfo {
  id: string = ''
  segmentIndex: number = 1
  originName: string = ''
  destinationName: string = ''
  distanceKm: number = 0
  durationMinutes: number = 0
  notes: string = ''

  constructor(data?: Record<string, Object>) {
    if (data) {
      this.id = (data['id'] as string) || ''
      this.segmentIndex = (data['segment_index'] as number) || 1
      this.originName = (data['origin_name'] as string) || ''
      this.destinationName = (data['destination_name'] as string) || ''
      this.distanceKm = (data['distance_km'] as number) || 0
      this.durationMinutes = (data['duration_minutes'] as number) || 0
      this.notes = (data['notes'] as string) || ''
    }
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
