// 爱游 — 对话气泡
// 对齐 web/src/components/ChatBubble.vue
// AI 气泡（左）：工具轨迹 + 正文 + 行程卡
// 用户气泡（右）：正文

import { RichChatMessage } from '../model/Models'
import { BrandColor, BrandFont, BrandSpace, BrandRadius } from '../common/theme'
import { ToolTrace } from './ToolTrace'
import { TripCardView } from './TripCard'
import { LoadingDots } from './LoadingDots'

@Component
export struct ChatBubble {
  message: RichChatMessage = new RichChatMessage({
    id: '', role: 'user', content: '', created_at: ''
  })
  // 行程卡确认回调（透传给 TripCard）
  onConfirmTrip: ((draftId: string) => void) | null = null

  build() {
    if (this.message.role === 'user') {
      // 用户气泡：右对齐，主色底白字
      Column() {
        Row() {
          Blank()
          Column() {
            Text('你')
              .fontSize(BrandFont.micro)
              .fontColor(BrandColor.inkSecondary)
              .margin({ bottom: 4 })
            Text(this.message.content)
              .fontSize(BrandFont.body)
              .fontColor('#FFFFFF')
              .padding({ left: BrandSpace.md, right: BrandSpace.md, top: BrandSpace.sm, bottom: BrandSpace.sm })
              .backgroundColor(BrandColor.primary)
              .borderRadius({ topLeft: BrandRadius.md, topRight: 5, bottomLeft: BrandRadius.md, bottomRight: BrandRadius.md })
          }
          .alignItems(HorizontalAlign.End)
          .constraintSize({ maxWidth: '78%' })
        }
        .width('100%')
      }
      .width('100%')
    } else {
      // AI 气泡：左对齐，表面底
      Column({ space: BrandSpace.sm }) {
        Text('爱游规划师')
          .fontSize(BrandFont.micro)
          .fontColor(BrandColor.inkSecondary)

        Column({ space: BrandSpace.sm }) {
          // 工具执行轨迹（如有）
          if (this.message.toolCalls.length > 0) {
            ToolTrace({ tools: this.message.toolCalls })
          }

          // 正文（流式时显示三点）
          if (this.message.content.length > 0) {
            Text(this.message.content)
              .fontSize(BrandFont.body)
              .fontColor(BrandColor.ink)
              .padding({ left: BrandSpace.md, right: BrandSpace.md, top: BrandSpace.sm, bottom: BrandSpace.sm })
              .backgroundColor(BrandColor.surface)
              .borderRadius({ topLeft: 5, topRight: BrandRadius.md, bottomLeft: BrandRadius.md, bottomRight: BrandRadius.md })
          } else if (this.message.streaming && this.message.toolCalls.length === 0) {
            // 纯等待态：三点
            Row() {
              LoadingDots()
            }
            .padding({ left: BrandSpace.md, right: BrandSpace.md, top: BrandSpace.sm, bottom: BrandSpace.sm })
            .backgroundColor(BrandColor.surface)
            .borderRadius({ topLeft: 5, topRight: BrandRadius.md, bottomLeft: BrandRadius.md, bottomRight: BrandRadius.md })
          }

          // 行程卡（如有）
          if (this.message.tripCard) {
            TripCardView({ card: this.message.tripCard, onConfirm: this.onConfirmTrip })
          }
        }
        .alignItems(HorizontalAlign.Start)
        .constraintSize({ maxWidth: '88%' })
      }
      .width('100%')
      .alignItems(HorizontalAlign.Start)
    }
  }
}
