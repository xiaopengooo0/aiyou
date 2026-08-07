// 爱游 — 聊天视图模型
// 管理会话、消息列表、WS 连接生命周期、流式事件累积
// ChatPage 持有此实例，通过 @State 响应式刷新

import { ApiClient, RequestBody } from '../service/ApiClient'
import { WsClient, WsEvent, WsStatus } from '../service/WsClient'
import {
  RichChatMessage,
  ToolCallInfo,
  TripCard,
  ChatRole,
} from '../model/Models'
import { applyDisplay } from '../common/toolDisplay'

// 创建会话请求体
interface CreateSessionRequest extends RequestBody {
  agent_type?: string
  title?: string
}

// 确认草稿回调类型
export type ConfirmTripCallback = (draftId: string) => Promise<void>

export class ChatViewModel {
  // 可观察消息列表（ChatPage 用 @State 镜像）
  messages: RichChatMessage[] = []
  sessionId: string = ''
  wsStatus: WsStatus = 'idle'

  private ws: WsClient = new WsClient()
  // 当前流式接收的 AI 消息索引
  private streamingIndex: number = -1

  // ── 初始化：加载或创建会话，连接 WS ──
  async init(onMessagesChanged: () => void, onStatusChanged: () => void): Promise<void> {
    this.onMessagesChanged = onMessagesChanged
    this.onStatusChanged = onStatusChanged

    try {
      const result = await ApiClient.listSessions()
      const items = result['items'] as Record<string, Object>[]
      if (items && items.length > 0) {
        this.sessionId = (items[0]['id'] as string) || ''
      } else {
        const req: CreateSessionRequest = { agent_type: 'planner' }
        const session = await ApiClient.createSession(req)
        this.sessionId = (session['id'] as string) || ''
      }
    } catch (e) {
      // 会话加载失败，不阻塞 UI
      return
    }

    await this.loadHistory()
    await this.connectWs()
  }

  // 加载历史消息
  private async loadHistory(): Promise<void> {
    if (!this.sessionId) return
    try {
      const result = await ApiClient.getMessages(this.sessionId)
      const items = result['items'] as Record<string, Object>[]
      if (!items) return

      this.messages = items.map((raw) => this.parseStoredMessage(raw))
      this.notifyMessagesChanged()
    } catch (e) {
      // 忽略
    }
  }

  // 解析持久化消息：assistant 消息的 content 可能是 {"text","tools"} JSON
  private parseStoredMessage(raw: Record<string, Object>): RichChatMessage {
    const id = (raw['id'] as string) || ''
    const role = (raw['role'] as ChatRole) || 'user'
    const createdAt = (raw['created_at'] as string) || ''
    let content = (raw['content'] as string) || ''

    const msg = new RichChatMessage({ id, role, content, created_at: createdAt })

    if (role === 'assistant' && content.startsWith('{')) {
      // 尝试解析 {text, tools} 结构
      try {
        const parsed = JSON.parse(content) as Record<string, Object>
        const text = parsed['text'] as string
        const tools = parsed['tools'] as Object[]
        if (text !== undefined) {
          msg.content = text
        }
        if (tools && tools.length > 0) {
          msg.toolCalls = (tools as Record<string, Object>[]).map((t) => {
            const tool = new ToolCallInfo(
              (t['name'] as string) || 'unknown',
              (t['id'] as string) || '',
              (t['input'] as Record<string, Object>) || {}
            )
            tool.status = 'done'
            applyDisplay(tool)
            return tool
          })
          // 检查是否有 create_trip → 提取 TripCard
          const createTrip = (tools as Record<string, Object>[]).find(
            (t) => t['name'] === 'create_trip'
          )
          if (createTrip) {
            const input = createTrip['input'] as Record<string, Object>
            msg.tripCard = TripCard.fromRecord(input)
          }
        }
      } catch (e) {
        // 非 JSON，保持纯文本
      }
    }

    return msg
  }

  // ── WS 连接 ──
  private async connectWs(): Promise<void> {
    if (!this.sessionId) return

    this.ws.setHandlers(
      (event: WsEvent) => { this.handleWsEvent(event) },
      (status: WsStatus) => {
        this.wsStatus = status
        this.notifyStatusChanged()
      }
    )
    await this.ws.connect(this.sessionId)
  }

  // ── 发送消息 ──
  async sendMessage(text: string): Promise<void> {
    const trimmed = text.trim()
    if (!trimmed || !this.sessionId) return

    // 追加用户消息到列表
    const userMsg = new RichChatMessage({
      id: `local-${Date.now()}`,
      role: 'user',
      content: trimmed,
      created_at: new Date().toISOString(),
    })
    this.messages = [...this.messages, userMsg]
    this.notifyMessagesChanged()

    // 追加占位 AI 消息（流式接收中）
    const aiMsg = new RichChatMessage({
      id: `ai-${Date.now()}`,
      role: 'assistant',
      content: '',
      created_at: new Date().toISOString(),
      streaming: true,
    })
    this.messages = [...this.messages, aiMsg]
    this.streamingIndex = this.messages.length - 1
    this.notifyMessagesChanged()

    // 通过 WS 发送
    await this.ws.send(trimmed)
  }

  // ── WS 事件处理：核心状态机 ──
  private handleWsEvent(event: WsEvent): void {
    if (this.streamingIndex < 0 || this.streamingIndex >= this.messages.length) return

    // 复制当前流式消息，修改后回写（触发 @State 刷新）
    const msg = this.messages[this.streamingIndex]

    switch (event.type) {
      case 'text_delta': {
        // 累积文本
        msg.content = msg.content + (event.content || '')
        this.refreshMessage()
        break
      }
      case 'tool_call': {
        // 新工具调用开始
        const tool = new ToolCallInfo(
          event.name || 'unknown',
          event.call_id || `tc-${Date.now()}`,
          event.input || {}
        )
        applyDisplay(tool)
        msg.toolCalls = [...msg.toolCalls, tool]
        this.refreshMessage()
        break
      }
      case 'tool_result': {
        // 工具调用完成
        const callId = event.call_id
        msg.toolCalls = msg.toolCalls.map((t) => {
          if (t.callId === callId) {
            t.status = event.ok === false ? 'error' : 'done'
            t.resultOk = event.ok !== false
            t.result = event.content || ''
            t.completedAt = Date.now()
          }
          return t
        })
        this.refreshMessage()
        break
      }
      case 'trip_card': {
        // 行程卡片
        msg.tripCard = TripCard.fromRecord(event.trip_data)
        this.refreshMessage()
        break
      }
      case 'done': {
        msg.streaming = false
        this.refreshMessage()
        this.streamingIndex = -1
        break
      }
      case 'error': {
        msg.streaming = false
        if (msg.content.length === 0) {
          msg.content = `出错了：${event.content || '服务异常，请重试'}`
        }
        this.refreshMessage()
        this.streamingIndex = -1
        break
      }
      default:
        // run_started / step_started / step_completed 静默
        break
    }
  }

  // 触发列表刷新的辅助：替换数组引用
  private refreshMessage(): void {
    if (this.streamingIndex >= 0 && this.streamingIndex < this.messages.length) {
      const updated = this.messages[this.streamingIndex]
      this.messages = [
        ...this.messages.slice(0, this.streamingIndex),
        updated,
        ...this.messages.slice(this.streamingIndex + 1),
      ]
      this.notifyMessagesChanged()
    }
  }

  // ── 确认行程草稿 ──
  async confirmTripDraft(draftId: string): Promise<void> {
    try {
      await ApiClient.confirmTripDraft(draftId)
      // 更新卡片状态
      this.messages = this.messages.map((m) => {
        if (m.tripCard && m.tripCard.draftId === draftId) {
          m.tripCard.draftStatus = 'confirmed'
        }
        return m
      })
      this.notifyMessagesChanged()
    } catch (e) {
      throw e
    }
  }

  // ── 生命周期清理 ──
  dispose(): void {
    this.ws.close()
  }

  // 回调（由 ChatPage 注入）
  private onMessagesChanged: () => void = () => {}
  private onStatusChanged: () => void = () => {}

  setOnMessagesChanged(cb: () => void): void { this.onMessagesChanged = cb }
  setOnStatusChanged(cb: () => void): void { this.onStatusChanged = cb }

  private notifyMessagesChanged(): void { this.onMessagesChanged() }
  private notifyStatusChanged(): void { this.onStatusChanged() }
}
