// 爱游 — WebSocket 流式客户端
// 对齐后端 server/api/ws/chat_handler.py 的事件契约：
//   客户端发送：{"content": "用户消息文本"}
//   服务端事件：run_started / step_started / step_completed /
//              text_delta / tool_call / tool_result / trip_card / done / error
// 每个事件公共字段：version / run_id / seq / timestamp / type

import { webSocket } from '@kit.NetworkKit'
import { WS_BASE_URL, STORAGE_TOKEN } from '../common/constants'
import { preferences } from '@kit.ArkData'

// WS 事件类型联合
export type WsEventType =
  | 'run_started'
  | 'step_started'
  | 'step_completed'
  | 'text_delta'
  | 'tool_call'
  | 'tool_result'
  | 'trip_card'
  | 'done'
  | 'error'

// 解析后的事件对象（字段可选，按 type 取用）
export interface WsEvent {
  type: WsEventType
  version?: string
  run_id?: string
  seq?: number
  timestamp?: string
  // text_delta
  content?: string
  step?: number
  // tool_call / tool_result
  name?: string
  input?: Record<string, Object>
  call_id?: string
  tool_version?: string
  risk_level?: string
  // tool_result
  ok?: boolean
  code?: string
  retryable?: boolean
  duration_ms?: number
  // trip_card
  trip_data?: Record<string, Object>
  // done
  status?: string
  steps?: number
}

// 连接状态
export type WsStatus = 'idle' | 'connecting' | 'online' | 'streaming' | 'closed' | 'error'

// 事件回调签名
export type WsEventHandler = (event: WsEvent) => void
export type WsStatusHandler = (status: WsStatus) => void

export class WsClient {
  private ws: webSocket.WebSocket | null = null
  private sessionId: string = ''
  private token: string = ''
  private onEvent: WsEventHandler | null = null
  private onStatus: WsStatusHandler | null = null
  private manuallyClosed: boolean = false

  // 设置回调（在 connect 前调用）
  setHandlers(onEvent: WsEventHandler, onStatus: WsStatusHandler): void {
    this.onEvent = onEvent
    this.onStatus = onStatus
  }

  // 建立连接。URL: {ws|wss}://{host}/api/v1/chat/sessions/{sessionId}/stream
  // JWT 通过子协议 aiyou.jwt.{token} 传递（浏览器/ArkUI WS 无法设置 Authorization header）
  async connect(sessionId: string): Promise<void> {
    this.sessionId = sessionId
    this.manuallyClosed = false

    // 读取 token
    try {
      const context = getContext(this)
      const pref = await preferences.getPreferences(context, 'app_storage')
      this.token = (await pref.get(STORAGE_TOKEN, '')) as string
    } catch (e) {
      this.token = ''
    }

    this.emitStatus('connecting')

    // 从 WS_BASE_URL 推导连接 URL
    // WS_BASE_URL 形如 ws://localhost:8000/api/v1
    const url = `${WS_BASE_URL}/chat/sessions/${sessionId}/stream`

    this.ws = webSocket.createWebSocket()

    // 注册回调
    this.ws.on('open', () => {
      this.emitStatus('online')
    })

    this.ws.on('message', (err: Error, data: string | ArrayBuffer) => {
      if (err) {
        return
      }
      const text = typeof data === 'string' ? data : ''
      this.handleMessage(text)
    })

    this.ws.on('close', () => {
      if (!this.manuallyClosed) {
        this.emitStatus('closed')
      }
    })

    this.ws.on('error', () => {
      this.emitStatus('error')
    })

    // 连接：第二个参数为子协议列表
    // 与 web 一致：aiyou.v1 基础协议 + aiyou.jwt.{token} 凭据
    const subProtocols: string[] = this.token
      ? ['aiyou.v1', `aiyou.jwt.${this.token}`]
      : ['aiyou.v1']

    try {
      await this.ws.connect(url, { header: {}, subProtocol: subProtocols })
    } catch (e) {
      this.emitStatus('error')
    }
  }

  // 发送用户消息
  async send(content: string): Promise<boolean> {
    if (!this.ws) {
      return false
    }
    try {
      const payload = JSON.stringify({ content })
      await this.ws.send(payload)
      return true
    } catch (e) {
      return false
    }
  }

  // 主动关闭
  close(): void {
    this.manuallyClosed = true
    if (this.ws) {
      try {
        this.ws.close()
      } catch (e) {
        // 忽略
      }
      this.ws = null
    }
    this.emitStatus('idle')
  }

  // 解析服务端消息并分发
  private handleMessage(raw: string): void {
    if (!raw) return
    let parsed: Record<string, Object>
    try {
      parsed = JSON.parse(raw) as Record<string, Object>
    } catch (e) {
      return
    }
    const eventType = (parsed['type'] as string) as WsEventType
    if (!eventType) return

    const event: WsEvent = {
      type: eventType,
      version: parsed['version'] as string,
      run_id: parsed['run_id'] as string,
      seq: parsed['seq'] as number,
      timestamp: parsed['timestamp'] as string,
      content: parsed['content'] as string,
      step: parsed['step'] as number,
      name: parsed['name'] as string,
      input: parsed['input'] as Record<string, Object>,
      call_id: parsed['call_id'] as string,
      tool_version: parsed['tool_version'] as string,
      risk_level: parsed['risk_level'] as string,
      ok: parsed['ok'] as boolean,
      code: parsed['code'] as string,
      retryable: parsed['retryable'] as boolean,
      duration_ms: parsed['duration_ms'] as number,
      trip_data: parsed['trip_data'] as Record<string, Object>,
      status: parsed['status'] as string,
      steps: parsed['steps'] as number,
    }

    // 流式状态：收到首个数据事件即进入 streaming，done/error 后回到 online
    if (eventType === 'run_started' || eventType === 'text_delta' || eventType === 'tool_call') {
      this.emitStatus('streaming')
    } else if (eventType === 'done' || eventType === 'error') {
      this.emitStatus('online')
    }

    if (this.onEvent) {
      this.onEvent(event)
    }
  }

  private emitStatus(status: WsStatus): void {
    if (this.onStatus) {
      this.onStatus(status)
    }
  }
}
