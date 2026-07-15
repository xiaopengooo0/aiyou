// 爱游 — 首页（AI 对话入口）

import { ChatMessageInfo, ChatMessageInit } from '../model/Models'
import { ApiClient, RequestBody } from '../service/ApiClient'

// 请求参数接口定义
interface CreateSessionRequest extends RequestBody {
  agent_type: string
}

@Entry
@Component
struct Index {
  @State messages: ChatMessageInfo[] = []
  @State inputText: string = ''
  @State sessionId: string = ''
  @State isStreaming: boolean = false
  private scroller: Scroller = new Scroller()

  async aboutToAppear() {
    await this.loadOrCreateSession()
  }

  async loadOrCreateSession() {
    try {
      const result = await ApiClient.listSessions()
      const items = result['items'] as Record<string, Object>[]
      if (items && items.length > 0) {
        this.sessionId = (items[0]['id'] as string) || ''
        await this.loadMessages()
      } else {
        const request: CreateSessionRequest = { agent_type: 'planner' }
        const session = await ApiClient.createSession(request)
        this.sessionId = (session['id'] as string) || ''
      }
    } catch (e) {
      console.error('Failed to load session:', e)
    }
  }

  async loadMessages() {
    if (!this.sessionId) return
    try {
      const result = await ApiClient.getMessages(this.sessionId)
      const items = result['items'] as Record<string, Object>[]
      this.messages = items ? items.map((item) => ChatMessageInfo.fromRecord(item)) : []
    } catch (e) {
      console.error('Failed to load messages:', e)
    }
  }

  build() {
    Column() {
      // 顶部标题
      Row() {
        Text('爱游')
          .fontSize(20)
          .fontWeight(FontWeight.Bold)
        Blank()
        Text('自驾 AI 助手')
          .fontSize(14)
          .fontColor('#999')
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })

      Divider()

      // 消息列表
      List({ space: 12, scroller: this.scroller }) {
        ForEach(this.messages, (msg: ChatMessageInfo) => {
          ListItem() {
            Row() {
              if (msg.role === 'user') {
                Blank()
              }
              Column() {
                Text(msg.role === 'user' ? '我' : 'AI')
                  .fontSize(12)
                  .fontColor('#999')
                  .margin({ bottom: 4 })
                Text(msg.content)
                  .fontSize(15)
                  .padding(10)
                  .borderRadius(12)
                  .backgroundColor(msg.role === 'user' ? '#1890ff' : '#f5f5f5')
                  .fontColor(msg.role === 'user' ? '#fff' : '#333')
              }
              .alignItems(msg.role === 'user' ? HorizontalAlign.End : HorizontalAlign.Start)
              .constraintSize({ maxWidth: '75%' })

              if (msg.role !== 'user') {
                Blank()
              }
            }
            .width('100%')
          }
        })
      }
      .layoutWeight(1)
      .padding({ left: 16, right: 16, top: 8 })
      .width('100%')

      // 输入栏
      Row() {
        TextInput({ placeholder: '描述你的自驾出行计划...' })
          .layoutWeight(1)
          .onChange((value: string) => {
            this.inputText = value
          })
          .onSubmit(() => {
            this.sendMessage()
          })

        Button('发送')
          .type(ButtonType.Capsule)
          .margin({ left: 8 })
          .enabled(this.inputText.trim().length > 0 && !this.isStreaming)
          .onClick(() => {
            this.sendMessage()
          })
      }
      .padding({ left: 16, right: 16, top: 8, bottom: 8 })
      .width('100%')
    }
    .height('100%')
    .width('100%')
    .backgroundColor('#fafafa')
  }

  sendMessage() {
    const text = this.inputText.trim()
    if (!text || this.isStreaming) return

    const messageInit: ChatMessageInit = {
      id: `local-${Date.now()}`,
      role: 'user',
      content: text,
      created_at: new Date().toISOString(),
    }
    this.messages.push(new ChatMessageInfo(messageInit))

    this.inputText = ''
    this.isStreaming = true

    // TODO: WebSocket 对话（Phase 1 实现）
    // MVP 阶段使用 REST API 回退
    this.isStreaming = false
  }
}

