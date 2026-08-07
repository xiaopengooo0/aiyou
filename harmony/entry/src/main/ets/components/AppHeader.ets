// 爱游 — 统一页头组件
// 左侧返回 / 中间标题 / 右侧动作文字按钮
// 对齐 web 各页 hero header 的视觉

import { BrandColor, BrandFont, BrandSpace } from '../common/theme'

@Component
export struct AppHeader {
  title: string = ''
  // 右侧动作按钮文字（可选）
  actionText: string = ''
  // 是否显示返回箭头（Tab 内根页可隐藏）
  showBack: boolean = true
  onBack: () => void = () => {}
  onAction: () => void = () => {}

  build() {
    Row() {
      // 返回
      if (this.showBack) {
        Text('<')
          .fontSize(22)
          .fontColor(BrandColor.primary)
          .width(32)
          .textAlign(TextAlign.Center)
          .onClick(() => this.onBack())
      } else {
        Text('').width(32)
      }

      // 标题
      Text(this.title)
        .fontSize(BrandFont.title)
        .fontWeight(FontWeight.Bold)
        .fontColor(BrandColor.ink)
        .layoutWeight(1)
        .textAlign(TextAlign.Center)
        .maxLines(1)
        .textOverflow({ overflow: TextOverflow.Ellipsis })

      // 右侧动作
      if (this.actionText) {
        Text(this.actionText)
          .fontSize(BrandFont.body)
          .fontColor(BrandColor.primary)
          .onClick(() => this.onAction())
      } else {
        Text('').width(32)
      }
    }
    .width('100%')
    .height(52)
    .padding({ left: BrandSpace.md, right: BrandSpace.md })
    .backgroundColor(BrandColor.bg)
  }
}
