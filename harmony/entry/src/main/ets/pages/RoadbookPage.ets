// 爱游 — 路书阅读页
// 对齐 web/src/views/RoadbookView.vue
// 风格徽章 + 段落卡（标题/正文/旅行提示）

import { router } from '@kit.ArkUI'
import { ApiClient } from '../service/ApiClient'
import { RoadbookSegmentInfo } from '../model/Models'
import { AppHeader } from '../components/AppHeader'
import { BrandColor, BrandFont, BrandSpace, BrandRadius } from '../common/theme'

// 路书风格中文映射
function styleLabel(style: string): string {
  switch (style) {
    case 'practical': return '实用型'
    case 'literary': return '文艺型'
    case 'fun': return '趣味型'
    default: return style || '路书'
  }
}

@Entry
@Component
struct RoadbookPage {
  @State segments: RoadbookSegmentInfo[] = []
  @State style: string = ''
  @State loading: boolean = true
  private tripId: string = ''

  aboutToAppear() {
    const params = router.getParams() as Record<string, string>
    this.tripId = params?.['tripId'] || ''
    if (this.tripId) {
      this.loadRoadbook()
    }
  }

  private async loadRoadbook(): Promise<void> {
    this.loading = true
    try {
      const result = await ApiClient.getRoadbook(this.tripId)
      this.style = (result['style'] as string) || ''
      const segs = result['segments'] as Record<string, Object>[]
      this.segments = segs ? segs.map((s) => new RoadbookSegmentInfo(s)) : []
    } catch (e) {
      this.segments = []
    } finally {
      this.loading = false
    }
  }

  build() {
    Column() {
      AppHeader({
        title: '旅途路书',
        actionText: this.style ? styleLabel(this.style) : '',
        onBack: () => router.back(),
      })

      if (this.loading) {
        Column() {
          Text('加载中...')
            .fontSize(14)
            .fontColor(BrandColor.inkSecondary)
        }
        .layoutWeight(1)
        .width('100%')
        .justifyContent(FlexAlign.Center)
      } else if (this.segments.length === 0) {
        Column({ space: BrandSpace.md }) {
          Text('暂无路书内容')
            .fontSize(BrandFont.body)
            .fontColor(BrandColor.inkSecondary)
          Text('可在行程详情页生成路书')
            .fontSize(BrandFont.caption)
            .fontColor(BrandColor.inkDisabled)
        }
        .layoutWeight(1)
        .width('100%')
        .justifyContent(FlexAlign.Center)
      } else {
        Scroll() {
          Column({ space: BrandSpace.lg }) {
            ForEach(this.segments, (seg: RoadbookSegmentInfo, index: number) => {
              this.segmentCard(seg, index)
            }, (seg: RoadbookSegmentInfo) => seg.id)
          }
          .width('100%')
          .padding({ left: BrandSpace.lg, right: BrandSpace.lg, top: BrandSpace.lg, bottom: BrandSpace.xxl })
        }
        .layoutWeight(1)
        .scrollBar(BarState.Off)
      }
    }
    .width('100%')
    .height('100%')
    .backgroundColor(BrandColor.bg)
  }

  @Builder
  segmentCard(seg: RoadbookSegmentInfo, index: number) {
    Column({ space: BrandSpace.sm }) {
      // 第N段 眉标
      Text(`第 ${index + 1} 段`)
        .fontSize(BrandFont.micro)
        .fontColor(BrandColor.accent)
        .letterSpacing(1)

      // 衬线标题
      Text(seg.title)
        .fontSize(BrandFont.hero)
        .fontWeight(FontWeight.Bold)
        .fontColor(BrandColor.primary)
        .width('100%')

      // 正文
      if (seg.content) {
        Text(seg.content)
          .fontSize(BrandFont.body)
          .fontColor(BrandColor.ink)
          .lineHeight(24)
          .width('100%')
      }

      // 旅行提示框
      if (seg.tips) {
        Row({ space: BrandSpace.sm }) {
          Column() {
            Text('提示')
              .fontSize(BrandFont.micro)
              .fontColor('#FFFFFF')
              .width(24)
              .height(24)
              .textAlign(TextAlign.Center)
              .borderRadius(999)
              .backgroundColor(BrandColor.accent)
          }
          .width(24)
          .height(24)
          .alignItems(HorizontalAlign.Center)
          .justifyContent(FlexAlign.Center)

          Text(seg.tips)
            .fontSize(BrandFont.caption)
            .fontColor('#8a6d3b')
            .layoutWeight(1)
            .lineHeight(20)
        }
        .width('100%')
        .padding(BrandSpace.md)
        .backgroundColor('#FFF8E7')
        .borderRadius(BrandRadius.md)
        .border({ left: { width: 3, color: BrandColor.accent } })
      }
    }
    .width('100%')
    .padding(BrandSpace.lg)
    .backgroundColor(BrandColor.surface)
    .borderRadius(BrandRadius.lg)
  }
}
