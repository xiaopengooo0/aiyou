import http from './http'

export const authApi = {
  sendSms: (phone: string) => http.post('/auth/sms/send', { phone }),
  login: (phone: string, code: string) =>
    http.post('/auth/login', { phone, code }),
  refresh: (refreshToken: string) =>
    http.post('/auth/refresh', { refresh_token: refreshToken }),
}

export const userApi = {
  getMe: () => http.get('/users/me'),
  updateMe: (data: { nickname?: string; avatar_url?: string }) =>
    http.put('/users/me', data),
  getPreferences: () => http.get('/users/me/preferences'),
  updatePreferences: (data: Record<string, unknown>) =>
    http.put('/users/me/preferences', data),
  getVehicles: () => http.get('/users/vehicles'),
  createVehicle: (data: Record<string, unknown>) =>
    http.post('/users/vehicles', data),
  updateVehicle: (id: string, data: Record<string, unknown>) =>
    http.put(`/users/vehicles/${id}`, data),
  deleteVehicle: (id: string) => http.delete(`/users/vehicles/${id}`),
}

export const tripApi = {
  list: () => http.get('/trips'),
  create: (data: Record<string, unknown>) => http.post('/trips', data),
  get: (id: string) => http.get(`/trips/${id}`),
  update: (id: string, data: Record<string, unknown>) =>
    http.put(`/trips/${id}`, data),
  delete: (id: string) => http.delete(`/trips/${id}`),
}

export const roadbookApi = {
  generate: (tripId: string, style = 'practical') =>
    http.post(`/trips/${tripId}/roadbook`, { style }),
  get: (tripId: string) => http.get(`/trips/${tripId}/roadbook`),
}

export const chatApi = {
  listSessions: () => http.get('/chat/sessions'),
  createSession: (data: { trip_id?: string; agent_type?: string; title?: string }) =>
    http.post('/chat/sessions', data),
  deleteSession: (sessionId: string) =>
    http.delete(`/chat/sessions/${sessionId}`),
  updateSessionTitle: (sessionId: string, title: string) =>
    http.patch(`/chat/sessions/${sessionId}?title=${encodeURIComponent(title)}`),
  getMessages: (sessionId: string) =>
    http.get(`/chat/sessions/${sessionId}/messages`),
}

export const poiApi = {
  search: (params: { keywords: string; city?: string; location?: string; radius?: number; types?: string }) =>
    http.get('/pois/search', { params }),
}

export const evidenceApi = {
  /** 获取 POI 推荐的证据列表 */
  getByPoi: (poiId: string) =>
    http.get(`/evidence/pois/${poiId}/evidence`),
  /** 获取路线证据列表 */
  getRouteEvidence: (routeId: string) =>
    http.get(`/evidence/routes/${routeId}/evidence`),
  /** 获取路线质量评估 */
  getRouteQuality: (routeId: string) =>
    http.get(`/evidence/routes/${routeId}/quality`),
}

export const routeApi = {
  list: () => http.get('/routes'),
}

export const contentApi = {
  getSources: (params?: { source_type?: string }) => http.get('/content/sources', { params }),
  getArticles: (sourceId?: string) => http.get('/content/articles', { params: sourceId ? { content_source_id: sourceId } : {} }),
  getVideos: (sourceId?: string) => http.get('/content/videos', { params: sourceId ? { content_source_id: sourceId } : {} }),
  /** 搜索发现 — SearXNG 搜索 + LLM 提取 + 自动入库 */
  discover: (params: { query: string; platforms?: string[]; time_range?: string; max_results?: number; extract_facts?: boolean }) => {
    const qp = new URLSearchParams()
    qp.set('query', params.query)
    params.platforms?.forEach(p => qp.append('platforms', p))
    if (params.time_range) qp.set('time_range', params.time_range)
    if (params.max_results !== undefined) qp.set('max_results', String(params.max_results))
    if (params.extract_facts !== undefined) qp.set('extract_facts', String(params.extract_facts))
    return http.post(`/collection/discover?${qp.toString()}`, null, { timeout: 120000 })
  },
  /** 采集任务列表 */
  listCollectionTasks: (params?: { status?: string }) => http.get('/collection/tasks', { params }),
  /** 获取单个采集任务 */
  getCollectionTask: (taskId: string) => http.get(`/collection/tasks/${taskId}`),
}
