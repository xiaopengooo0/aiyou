// 爱游 — 工具执行轨迹
// 对齐 web/src/components/ExecutionTrace.vue
// 展示 AI 调用工具的步骤：标题 + 状态图标 + 摘要，可折叠

import { ToolCallInfo } from '../model/Models'
import { BrandColor, BrandFont, BrandSpace, BrandRadius } from '../common/theme'
import { LoadingDots } from './LoadingDots'

@Component
export struct ToolTrace {
  tools: ToolCallInfo[] = []
  @State collapsed: boolean = false

  build() {
    Column({ space: BrandSpace.xs }) {
      // 标题行：执行步骤数 + 折叠按钮
      Row() {
        Text(`执行步骤 · ${this.tools.length}`)
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.inkSecondary)
        Blank()
        Text(this.collapsed ? '展开' : '收起')
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.primary)
          .onClick(() => {
            this.collapsed = !this.collapsed
          })
      }
      .width('100%')

      if (!this.collapsed) {
        ForEach(this.tools, (tool: ToolCallInfo) => {
          this.toolRow(tool)
        }, (tool: ToolCallInfo) => tool.callId)
      }
    }
    .width('100%')
  }

  @Builder
  toolRow(tool: ToolCallInfo) {
    Row({ space: BrandSpace.sm }) {
      // 状态图标
      this.statusIcon(tool)

      Column({ space: 2 }) {
        Text(tool.title)
          .fontSize(BrandFont.caption)
          .fontWeight(FontWeight.Medium)
          .fontColor(BrandColor.ink)
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
        Text(tool.summary)
          .fontSize(BrandFont.micro)
          .fontColor(BrandColor.inkSecondary)
          .maxLines(1)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
      }
      .alignItems(HorizontalAlign.Start)
      .layoutWeight(1)
    }
    .width('100%')
    .padding({ top: BrandSpace.xs, bottom: BrandSpace.xs })
  }

  @Builder
  statusIcon(tool: ToolCallInfo) {
    if (tool.status === 'running') {
      Column() {
        LoadingDots()
      }
      .width(20)
      .height(20)
      .alignItems(HorizontalAlign.Center)
      .justifyContent(FlexAlign.Center)
    } else if (tool.status === 'done') {
      Text('✓')
        .fontSize(14)
        .fontColor(BrandColor.secondary)
        .width(20)
        .textAlign(TextAlign.Center)
    } else {
      Text('✕')
        .fontSize(14)
        .fontColor(BrandColor.danger)
        .width(20)
        .textAlign(TextAlign.Center)
    }
  }
}
