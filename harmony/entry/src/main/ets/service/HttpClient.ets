// 爱游 — HTTP 网络请求封装

import { http } from '@kit.NetworkKit'
import { BASE_URL, STORAGE_TOKEN } from '../common/constants'
import { preferences } from '@kit.ArkData'
import { common } from '@kit.AbilityKit'

// 通用请求体接口，子接口继承此接口
export interface RequestBody {
}

// HTTP 错误类型，便于上层区分处理
export class HttpError extends Error {
  readonly statusCode: number
  constructor(statusCode: number, message: string) {
    super(message)
    this.statusCode = statusCode
    this.name = 'HttpError'
  }
}

// 401 未授权事件名（EventHub 总线）
export const EVENT_UNAUTHORIZED: string = 'app:unauthorized'

export class HttpClient {
  private static instance: HttpClient
  private baseUrl: string = BASE_URL

  static getInstance(): HttpClient {
    if (!HttpClient.instance) {
      HttpClient.instance = new HttpClient()
    }
    return HttpClient.instance
  }

  private async getToken(): Promise<string> {
    try {
      const context = getContext(this)
      const pref = await preferences.getPreferences(context, 'app_storage')
      return await pref.get(STORAGE_TOKEN, '') as string
    } catch (e) {
      return ''
    }
  }

  // 401 时清 token 并通过 EventHub 广播，由 UI 层（RootPage）响应跳登录
  private async handleUnauthorized(): Promise<void> {
    try {
      const context = getContext(this)
      const pref = await preferences.getPreferences(context, 'app_storage')
      await pref.delete(STORAGE_TOKEN)
      await pref.delete('refresh_token')
      await pref.flush()
      // 通过 ability context 的 EventHub 广播事件
      const abilityContext = context as common.UIAbilityContext
      abilityContext.eventHub.emit(EVENT_UNAUTHORIZED, true)
    } catch (e) {
      // 忽略清理失败
    }
  }

  async request(method: http.RequestMethod, path: string, data?: RequestBody): Promise<Record<string, Object>> {
    const token = await this.getToken()
    const httpRequest = http.createHttp()

    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
    }
    if (token) {
      headers['Authorization'] = `Bearer ${token}`
    }

    const url = `${this.baseUrl}${path}`
    const options: http.HttpRequestOptions = {
      method: method,
      header: headers,
      extraData: data ? JSON.stringify(data) : undefined,
      expectDataType: http.HttpDataType.OBJECT,
      connectTimeout: 15000,
      readTimeout: 30000,
    }

    try {
      const response = await httpRequest.request(url, options)
      if (response.responseCode === 200 || response.responseCode === 201) {
        return response.result as Record<string, Object>
      }
      // 401：token 失效，清凭据并广播，让上层跳登录
      if (response.responseCode === 401) {
        await this.handleUnauthorized()
        throw new HttpError(401, '登录已失效，请重新登录')
      }
      // 其它非 2xx
      let detail: string = `HTTP ${response.responseCode}`
      try {
        const body = response.result as Record<string, Object>
        if (body && body['detail']) {
          detail = body['detail'] as string
        } else if (body && body['message']) {
          detail = body['message'] as string
        }
      } catch (e) {
        // result 非 JSON，保留默认 detail
      }
      throw new HttpError(response.responseCode, detail)
    } finally {
      httpRequest.destroy()
    }
  }

  async get(path: string): Promise<Record<string, Object>> {
    return this.request(http.RequestMethod.GET, path)
  }

  async post(path: string, data: RequestBody): Promise<Record<string, Object>> {
    return this.request(http.RequestMethod.POST, path, data)
  }

  async put(path: string, data: RequestBody): Promise<Record<string, Object>> {
    return this.request(http.RequestMethod.PUT, path, data)
  }

  async delete(path: string): Promise<Record<string, Object>> {
    return this.request(http.RequestMethod.DELETE, path)
  }
}
