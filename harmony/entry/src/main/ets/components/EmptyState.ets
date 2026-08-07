// 爱游 — 空态占位
// 用于列表为空时的友好提示

import { BrandColor, BrandFont, BrandSpace } from '../common/theme'

@Component
export struct EmptyState {
  message: string = '暂无数据'
  hint: string = ''
  // 行动按钮文字（可选）
  actionText: string = ''
  onAction: () => void = () => {}

  build() {
    Column({ space: BrandSpace.md }) {
      // 简洁的几何占位（指南针意象：圆环 + 中心点）
      Stack() {
        Circle({ width: 72, height: 72 })
          .fill(BrandColor.bg)
          .stroke(BrandColor.divider)
          .strokeWidth(2)
        Circle({ width: 8, height: 8 })
          .fill(BrandColor.primary)
      }
      .width(72)
      .height(72)

      Text(this.message)
        .fontSize(BrandFont.body)
        .fontColor(BrandColor.inkSecondary)

      if (this.hint) {
        Text(this.hint)
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.inkDisabled)
          .textAlign(TextAlign.Center)
      }

      if (this.actionText) {
        Text(this.actionText)
          .fontSize(BrandFont.body)
          .fontColor(BrandColor.primary)
          .padding({ top: BrandSpace.sm, bottom: BrandSpace.sm, left: BrandSpace.lg, right: BrandSpace.lg })
          .border({ width: 1, color: BrandColor.primary })
          .borderRadius(999)
          .margin({ top: BrandSpace.sm })
          .onClick(() => this.onAction())
      }
    }
    .width('100%')
    .layoutWeight(1)
    .justifyContent(FlexAlign.Center)
    .alignItems(HorizontalAlign.Center)
    .padding({ left: BrandSpace.xl, right: BrandSpace.xl })
  }
}
