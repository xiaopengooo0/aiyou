// 爱游 — 路线示意图占位组件
// 为高德 HarmonyOS SDK 集成预留（见 docs/harmony-map-sdk-integration.md）
// 当前展示：起→终 + 节点数 + 距离，配以装饰性路线图样
// SDK 接入后，将本组件替换为 AMap MapView 组件

import { BrandColor, BrandFont, BrandSpace, BrandRadius } from '../common/theme'

@Component
export struct RoutePreview {
  origin: string = ''
  destination: string = ''
  segmentCount: number = 0
  totalDistance: number = 0
  dayCount: number = 0

  build() {
    Column({ space: BrandSpace.md }) {
      // 标题栏
      Row() {
        Text('行程全览')
          .fontSize(BrandFont.title)
          .fontWeight(FontWeight.Bold)
          .fontColor(BrandColor.ink)
        Blank()
        Text('示意图')
          .fontSize(BrandFont.micro)
          .fontColor(BrandColor.inkSecondary)
          .padding({ left: 6, right: 6, top: 2, bottom: 2 })
          .backgroundColor(BrandColor.inputBg)
          .borderRadius(BrandRadius.sm)
      }
      .width('100%')

      // 示意图区域（深色底 + 装饰路线）
      Column({ space: BrandSpace.md }) {
        // 起→终示意
        Row({ space: BrandSpace.sm }) {
          // 起点圆
          Column() {
            Circle({ width: 12, height: 12 })
              .fill(BrandColor.primary)
            Text('起点')
              .fontSize(BrandFont.micro)
              .fontColor('#E5DFD3')
              .margin({ top: 4 })
          }
          .alignItems(HorizontalAlign.Center)

          // 虚线路径 + 中间节点
          Column({ space: 2 }) {
            Row() {
              ForEach([0, 1, 2, 3, 4], (idx: number) => {
                Column()
                  .width(20)
                  .height(2)
                  .backgroundColor(idx % 2 === 0 ? BrandColor.accent : 'transparent')
              }, (idx: number) => `${idx}`)
            }
            .width('100%')
            if (this.segmentCount > 0) {
              Text(`${this.segmentCount} 个路段`)
                .fontSize(BrandFont.micro)
                .fontColor('#E5DFD3')
            }
          }
          .layoutWeight(1)
          .alignItems(HorizontalAlign.Center)

          // 终点圆
          Column() {
            Circle({ width: 12, height: 12 })
              .fill(BrandColor.secondary)
            Text('终点')
              .fontSize(BrandFont.micro)
              .fontColor('#E5DFD3')
              .margin({ top: 4 })
          }
          .alignItems(HorizontalAlign.Center)
        }
        .width('100%')
        .padding({ left: BrandSpace.lg, right: BrandSpace.lg })

        // 起终名称
        Row() {
          Text(this.origin)
            .fontSize(BrandFont.caption)
            .fontColor('#FFFFFF')
            .layoutWeight(1)
            .maxLines(1)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
          Text('→')
            .fontSize(BrandFont.caption)
            .fontColor(BrandColor.accent)
          Text(this.destination)
            .fontSize(BrandFont.caption)
            .fontColor('#FFFFFF')
            .layoutWeight(1)
            .maxLines(1)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
            .textAlign(TextAlign.End)
        }
        .width('100%')
        .padding({ left: BrandSpace.lg, right: BrandSpace.lg })
      }
      .width('100%')
      .padding({ top: BrandSpace.xl, bottom: BrandSpace.xl })
      .backgroundColor(BrandColor.primary)
      .borderRadius(BrandRadius.lg)

      // 指标条
      Row() {
        this.metric(`${this.dayCount}`, '天')
        this.metric(this.totalDistance > 0 ? `${this.totalDistance}` : '-', '公里')
        this.metric(`${this.segmentCount}`, '路段')
      }
      .width('100%')
      .padding({ top: BrandSpace.sm, bottom: BrandSpace.sm })
      .justifyContent(FlexAlign.SpaceAround)
    }
    .width('100%')
  }

  @Builder
  metric(value: string, label: string) {
    Column({ space: 2 }) {
      Text(value)
        .fontSize(BrandFont.title)
        .fontWeight(FontWeight.Bold)
        .fontColor(BrandColor.primary)
      Text(label)
        .fontSize(BrandFont.micro)
        .fontColor(BrandColor.inkSecondary)
    }
    .alignItems(HorizontalAlign.Center)
  }
}
