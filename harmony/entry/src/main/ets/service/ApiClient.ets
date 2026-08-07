// 爱游 — API 调用封装

import { HttpClient, RequestBody } from './HttpClient'

// 重新导出 RequestBody 供其他模块使用
export { RequestBody }

const http = HttpClient.getInstance()

// 请求参数接口定义 - 继承 RequestBody 以支持传递给 HttpClient
interface SendSmsRequest extends RequestBody {
  phone: string
}

interface LoginRequest extends RequestBody {
  phone: string
  code: string
}

interface RefreshTokenRequest extends RequestBody {
  refresh_token: string
}

interface GenerateRoadbookRequest extends RequestBody {
  style: string
}

export class ApiClient {
  // ── 认证 ──
  static async sendSms(phone: string): Promise<Record<string, Object>> {
    const request: SendSmsRequest = { phone }
    return http.post('/auth/sms/send', request)
  }

  static async login(phone: string, code: string): Promise<Record<string, Object>> {
    const request: LoginRequest = { phone, code }
    return http.post('/auth/login', request)
  }

  static async refreshToken(refreshToken: string): Promise<Record<string, Object>> {
    const request: RefreshTokenRequest = { refresh_token: refreshToken }
    return http.post('/auth/refresh', request)
  }

  // ── 用户 ──
  static async getMe(): Promise<Record<string, Object>> {
    return http.get('/users/me')
  }

  static async updateMe(data: RequestBody): Promise<Record<string, Object>> {
    return http.put('/users/me', data)
  }

  static async getPreferences(): Promise<Record<string, Object>> {
    return http.get('/users/me/preferences')
  }

  static async updatePreferences(data: RequestBody): Promise<Record<string, Object>> {
    return http.put('/users/me/preferences', data)
  }

  static async getVehicles(): Promise<Record<string, Object>> {
    return http.get('/users/vehicles')
  }

  static async createVehicle(data: RequestBody): Promise<Record<string, Object>> {
    return http.post('/users/vehicles', data)
  }

  static async updateVehicle(id: string, data: RequestBody): Promise<Record<string, Object>> {
    return http.put(`/users/vehicles/${id}`, data)
  }

  static async deleteVehicle(id: string): Promise<Record<string, Object>> {
    return http.delete(`/users/vehicles/${id}`)
  }

  // ── 行程 ──
  static async listTrips(): Promise<Record<string, Object>> {
    return http.get('/trips')
  }

  static async getTrip(id: string): Promise<Record<string, Object>> {
    return http.get(`/trips/${id}`)
  }

  static async createTrip(data: RequestBody): Promise<Record<string, Object>> {
    return http.post('/trips', data)
  }

  static async updateTrip(id: string, data: RequestBody): Promise<Record<string, Object>> {
    return http.put(`/trips/${id}`, data)
  }

  static async deleteTrip(id: string): Promise<Record<string, Object>> {
    return http.delete(`/trips/${id}`)
  }

  // ── POI 搜索 ──
  // 后端返回 POISearchResponse: { keyword, city, total, pois[] }
  static async searchPois(keywords: string, city?: string): Promise<Record<string, Object>> {
    let path = `/pois/search?keywords=${encodeURIComponent(keywords)}`
    if (city) {
      path += `&city=${encodeURIComponent(city)}`
    }
    return http.get(path)
  }

  // ── 推荐路线（后端返回裸数组 list[RecommendedRouteOut]）──
  static async listRoutes(): Promise<Record<string, Object>> {
    return http.get('/routes')
  }

  // ── 路线质量评分 ──
  static async getRouteQuality(routeId: string): Promise<Record<string, Object>> {
    return http.get(`/routes/${routeId}/quality`)
  }

  // ── 攻略来源（后端返回裸数组 list[ContentSourceOut]）──
  static async getSources(sourceType?: string): Promise<Record<string, Object>> {
    const path = sourceType ? `/content/sources?source_type=${encodeURIComponent(sourceType)}` : '/content/sources'
    return http.get(path)
  }

  // 攻略文章（按来源 ID 过滤）
  static async getArticles(sourceId?: string): Promise<Record<string, Object>> {
    const path = sourceId ? `/content/articles?content_source_id=${encodeURIComponent(sourceId)}` : '/content/articles'
    return http.get(path)
  }

  // 攻略视频（按来源 ID 过滤）
  static async getVideos(sourceId?: string): Promise<Record<string, Object>> {
    const path = sourceId ? `/content/videos?content_source_id=${encodeURIComponent(sourceId)}` : '/content/videos'
    return http.get(path)
  }

  // ── 采集任务管理 ──
  // 列表（后端返回裸数组 list[CollectionTaskOut]）
  static async listCollectionTasks(): Promise<Record<string, Object>> {
    return http.get('/collection/tasks')
  }

  // 创建搜索发现任务（query 参数接口）
  static async discover(query: string, platforms?: string[], timeRange?: string): Promise<Record<string, Object>> {
    let path = `/collection/discover?query=${encodeURIComponent(query)}`
    if (platforms && platforms.length > 0) {
      path += `&platforms=${platforms.map((p) => encodeURIComponent(p)).join('&platforms=')}`
    }
    if (timeRange) {
      path += `&time_range=${encodeURIComponent(timeRange)}`
    }
    return http.post(path, {} as RequestBody)
  }

  // 取消任务
  static async cancelCollectionTask(taskId: string): Promise<Record<string, Object>> {
    return http.post(`/collection/tasks/${taskId}/cancel`, {} as RequestBody)
  }

  // 重试任务
  static async retryCollectionTask(taskId: string, mode: string = 'failed'): Promise<Record<string, Object>> {
    return http.post(`/collection/tasks/${taskId}/retry?mode=${encodeURIComponent(mode)}`, {} as RequestBody)
  }

  // ── 路书 ──
  static async generateRoadbook(tripId: string, style: string = 'practical'): Promise<Record<string, Object>> {
    const request: GenerateRoadbookRequest = { style }
    return http.post(`/trips/${tripId}/roadbook`, request)
  }

  static async getRoadbook(tripId: string): Promise<Record<string, Object>> {
    return http.get(`/trips/${tripId}/roadbook`)
  }

  // ── 对话 ──
  static async listSessions(): Promise<Record<string, Object>> {
    return http.get('/chat/sessions')
  }

  static async createSession(data: RequestBody): Promise<Record<string, Object>> {
    return http.post('/chat/sessions', data)
  }

  static async getMessages(sessionId: string): Promise<Record<string, Object>> {
    return http.get(`/chat/sessions/${sessionId}/messages`)
  }

  // 确认行程草稿，创建正式行程
  static async confirmTripDraft(draftId: string): Promise<Record<string, Object>> {
    return http.post(`/chat/drafts/${draftId}/confirm`, {} as RequestBody)
  }
}
