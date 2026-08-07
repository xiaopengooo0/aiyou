// 爱游 — 全局常量

// 服务端地址（开发环境指向本地后端，与 web vite 代理的 http://localhost:8000 对齐）
// 生产环境发布时切换为真实域名
export const BASE_URL: string = 'http://localhost:8000/api/v1'
export const WS_BASE_URL: string = 'ws://localhost:8000/api/v1'

// 路由名称 —— @Entry 页面
export const ROUTE_ROOT: string = 'RootPage'
export const ROUTE_LOGIN: string = 'LoginPage'

// Tab 索引（与 RootPage 的 Tabs 顺序对应）
export const TAB_CHAT: number = 0
export const TAB_TRIPS: number = 1
export const TAB_DISCOVER: number = 2
export const TAB_PROFILE: number = 3

// 存储 Key
export const STORAGE_TOKEN: string = 'access_token'
export const STORAGE_REFRESH_TOKEN: string = 'refresh_token'
export const STORAGE_USER_ID: string = 'user_id'
