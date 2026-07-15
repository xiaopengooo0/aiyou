// 爱游 — HTTP 网络请求封装

import { http } from '@kit.NetworkKit'
import { BASE_URL, STORAGE_TOKEN } from '../common/constants'
import { preferences } from '@kit.ArkData'

export interface RequestBody {
  // 通用请求体接口，子接口继承此接口
}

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
      } else {
        throw new Error(`HTTP ${response.responseCode}`)
      }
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
