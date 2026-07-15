/** WebSocket 客户端，用于 AI 对话实时流。 */

export interface WsMessage {
  type: 'message'
  content: string
}

export interface WsEvent {
  type: 'text_delta' | 'tool_call' | 'tool_result' | 'trip_card' | 'done' | 'error'
  content?: string
  name?: string
  input?: Record<string, unknown>
  call_id?: string
  trip_data?: TripItinerary
}

/** 行程卡片数据结构（对应后端 create_trip 工具参数） */
export interface TripItinerary {
  trip_name?: string
  origin?: string
  destination?: string
  total_days?: number
  vehicle_type?: string
  daily_route_limit?: number
  itinerary?: TripItineraryDay[]
}

export interface TripItineraryDay {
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
}

/**
 * 构建 WebSocket URL。
 *
 * 开发环境：走 Vite proxy（ws://localhost:5173/api/...）
 * 生产环境：走 Nginx 反向代理（wss://your-domain/api/...）
 *
 * 如果 Vite proxy 不生效或后端直连，可设置 VITE_WS_URL 环境变量覆盖。
 */
export function buildWsUrl(sessionId: string): string {
  // 1. 环境变量覆盖（最高优先）
  const override = import.meta.env.VITE_WS_URL
  if (override) {
    return `${override}/api/v1/chat/sessions/${sessionId}/stream`
  }

  // 2. 自动推断
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  return `${protocol}//${window.location.host}/api/v1/chat/sessions/${sessionId}/stream`
}

/**
 * 创建原始 WebSocket 连接（不绑定回调）。
 * 调用者自行绑定 ws.onopen / onmessage / onerror / onclose。
 */
export function createChatWs(sessionId: string): WebSocket {
  const url = buildWsUrl(sessionId)
  console.log('[WS] connecting to:', url)
  return new WebSocket(url)
}
