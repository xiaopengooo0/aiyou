// 爱游 — 聊天首页（AI 对话入口）
// 对齐 web/src/views/ChatView.vue
// 功能：会话管理、WS 流式输出、工具调用轨迹、行程卡、快捷提问

import { ChatViewModel } from '../../viewmodel/ChatViewModel'
import { RichChatMessage } from '../../model/Models'
import { ChatBubble } from '../../components/ChatBubble'
import { BrandColor, BrandFont, BrandSpace, BrandRadius } from '../../common/theme'

// 快捷提问
const QUICK_PROMPTS: string[] = [
  '成都到大理 5 天自驾',
  '北京周边周末两日游',
  '上海到千岛湖怎么走',
  '318 川藏线行程规划',
]

@Component
export struct ChatPage {
  private vm: ChatViewModel = new ChatViewModel()
  @State messages: RichChatMessage[] = []
  @State wsStatusLabel: string = '连接中'
  @State wsStatusColor: string = BrandColor.inkSecondary
  @State inputText: string = ''
  @State ready: boolean = false
  private scroller: Scroller = new Scroller()

  async aboutToAppear() {
    // 注入刷新回调：ViewModel 状态变更时同步到 @State
    this.vm.setOnMessagesChanged(() => {
      this.messages = [...this.vm.messages]
      this.scrollToBottom()
    })
    this.vm.setOnStatusChanged(() => {
      this.updateStatusPill(this.vm.wsStatus)
    })

    await this.vm.init(
      () => {
        this.messages = [...this.vm.messages]
        this.scrollToBottom()
      },
      () => {
        this.updateStatusPill(this.vm.wsStatus)
      }
    )
    this.messages = [...this.vm.messages]
    this.ready = true
    this.updateStatusPill(this.vm.wsStatus)

    // 消费跨页带入的初始消息（如从"热门路线"页"开始规划"跳来）
    const initialMsg = AppStorage.get<string>('chatInitialMessage') || ''
    if (initialMsg) {
      AppStorage.setOrCreate<string>('chatInitialMessage', '')
      // 等 WS online 后发送
      setTimeout(() => { this.vm.sendMessage(initialMsg) }, 500)
    }
  }

  aboutToDisappear() {
    this.vm.dispose()
  }

  private updateStatusPill(status: string): void {
    switch (status) {
      case 'online':
        this.wsStatusLabel = '在线'
        this.wsStatusColor = BrandColor.secondary
        break
      case 'streaming':
        this.wsStatusLabel = '生成中'
        this.wsStatusColor = BrandColor.accent
        break
      case 'connecting':
        this.wsStatusLabel = '连接中'
        this.wsStatusColor = BrandColor.inkSecondary
        break
      case 'closed':
        this.wsStatusLabel = '已断开'
        this.wsStatusColor = BrandColor.inkSecondary
        break
      case 'error':
        this.wsStatusLabel = '连接失败'
        this.wsStatusColor = BrandColor.danger
        break
      default:
        this.wsStatusLabel = '待机'
        this.wsStatusColor = BrandColor.inkSecondary
    }
  }

  private scrollToBottom(): void {
    // 延迟滚动，等待列表渲染完成
    setTimeout(() => {
      this.scroller.scrollEdge(Edge.Bottom)
    }, 50)
  }

  private async onSend(): Promise<void> {
    const text = this.inputText.trim()
    if (!text) return
    this.inputText = ''
    await this.vm.sendMessage(text)
  }

  private async onQuickPrompt(prompt: string): Promise<void> {
    await this.vm.sendMessage(prompt)
  }

  private async onConfirmTrip(draftId: string): Promise<void> {
    try {
      await this.vm.confirmTripDraft(draftId)
    } catch (e) {
      // 失败静默；卡片状态未变
    }
  }

  build() {
    Column() {
      // 顶部标题栏
      Row() {
        Column({ space: 2 }) {
          Text('爱游')
            .fontSize(BrandFont.title)
            .fontWeight(FontWeight.Bold)
            .fontColor(BrandColor.ink)
          Text('自驾旅行助手')
            .fontSize(BrandFont.micro)
            .fontColor(BrandColor.inkSecondary)
        }
        .alignItems(HorizontalAlign.Start)

        Blank()

        // WS 状态丸
        Row({ space: BrandSpace.xs }) {
          Circle({ width: 6, height: 6 })
            .fill(this.wsStatusColor)
          Text(this.wsStatusLabel)
            .fontSize(BrandFont.micro)
            .fontColor(this.wsStatusColor)
        }
        .padding({ left: BrandSpace.md, right: BrandSpace.md, top: 4, bottom: 4 })
        .backgroundColor(BrandColor.surface)
        .borderRadius(BrandRadius.pill)
      }
      .width('100%')
      .padding({ left: BrandSpace.lg, right: BrandSpace.lg, top: BrandSpace.lg, bottom: BrandSpace.md })

      Divider().color(BrandColor.divider)

      // 消息列表 / 欢迎态
      if (this.messages.length === 0) {
        this.welcomeState()
      } else {
        List({ space: BrandSpace.lg, scroller: this.scroller }) {
          ForEach(this.messages, (msg: RichChatMessage) => {
            ListItem() {
              ChatBubble({
                message: msg,
                onConfirmTrip: (draftId: string) => { this.onConfirmTrip(draftId) },
              })
            }
          }, (msg: RichChatMessage) => msg.id)
        }
        .layoutWeight(1)
        .padding({ left: BrandSpace.lg, right: BrandSpace.lg, top: BrandSpace.md })
        .alignListItem(ListItemAlign.Start)
      }

      // 输入栏
      Row({ space: BrandSpace.sm }) {
        TextArea({
          placeholder: '描述你的自驾出行计划...',
          text: this.inputText,
        })
          .layoutWeight(1)
          .maxLines(4)
          .fontSize(BrandFont.body)
          .backgroundColor(BrandColor.surface)
          .borderRadius(BrandRadius.md)
          .padding({ left: BrandSpace.md, right: BrandSpace.md, top: BrandSpace.sm, bottom: BrandSpace.sm })
          .onChange((value: string) => {
            this.inputText = value
          })

        Button('发送')
          .type(ButtonType.Capsule)
          .height(40)
          .backgroundColor(BrandColor.primary)
          .fontColor('#FFFFFF')
          .fontSize(BrandFont.body)
          .enabled(this.inputText.trim().length > 0 && this.wsStatusColor !== BrandColor.danger)
          .onClick(() => { this.onSend() })
      }
      .width('100%')
      .padding({ left: BrandSpace.lg, right: BrandSpace.lg, top: BrandSpace.sm, bottom: BrandSpace.lg })
      .backgroundColor(BrandColor.bg)
    }
    .width('100%')
    .height('100%')
    .backgroundColor(BrandColor.bg)
  }

  @Builder
  welcomeState() {
    Column({ space: BrandSpace.lg }) {
      Blank().layoutWeight(1)

      // 欢迎文案
      Column({ space: BrandSpace.sm }) {
        Text('你好，旅行者')
          .fontSize(28)
          .fontWeight(FontWeight.Bold)
          .fontColor(BrandColor.primary)
        Text('告诉我你的目的地，我来规划全程')
          .fontSize(BrandFont.body)
          .fontColor(BrandColor.inkSecondary)
      }
      .alignItems(HorizontalAlign.Center)

      // 快捷提问
      Column({ space: BrandSpace.sm }) {
        ForEach(QUICK_PROMPTS, (prompt: string) => {
          Text(prompt)
            .fontSize(BrandFont.body)
            .fontColor(BrandColor.primary)
            .padding({ left: BrandSpace.lg, right: BrandSpace.lg, top: BrandSpace.sm, bottom: BrandSpace.sm })
            .backgroundColor(BrandColor.surface)
            .borderRadius(BrandRadius.pill)
            .border({ width: 1, color: BrandColor.divider })
            .onClick(() => { this.onQuickPrompt(prompt) })
        }, (prompt: string) => prompt)
      }
      .alignItems(HorizontalAlign.Center)

      Blank().layoutWeight(1)
    }
    .layoutWeight(1)
    .width('100%')
    .padding({ left: BrandSpace.xl, right: BrandSpace.xl })
  }
}
