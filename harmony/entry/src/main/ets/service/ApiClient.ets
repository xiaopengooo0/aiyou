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

  static async deleteTrip(id: string): Promise<Record<string, Object>> {
    return http.delete(`/trips/${id}`)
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
}
