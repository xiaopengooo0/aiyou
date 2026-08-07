// 爱游 — 推荐路线卡
// 对齐 web/src/views/DiscoverRoutesView.vue 的 RouteCard
// 标题 + 起→终 + 质量 + 亮点 + 标签 + 开始规划

import { RecommendedRoute, RouteQuality } from '../model/Models'
import { BrandColor, BrandFont, BrandSpace, BrandRadius } from '../common/theme'
import { formatDistance } from '../common/utils'

// 质量分级中文
function tierLabel(tier: string): string {
  switch (tier) {
    case 'excellent': return '优秀'
    case 'good': return '良好'
    case 'fair': return '一般'
    default: return ''
  }
}

// 质量分级配色
function tierColor(tier: string): string {
  switch (tier) {
    case 'excellent': return BrandColor.secondary
    case 'good': return BrandColor.primary
    case 'fair': return BrandColor.inkSecondary
    default: return BrandColor.inkSecondary
  }
}

@Component
export struct RouteCard {
  route: RecommendedRoute = new RecommendedRoute()
  quality: RouteQuality | null = null
  onPlan: (route: RecommendedRoute) => void = () => {}

  build() {
    Column({ space: BrandSpace.sm }) {
      // 头部：质量徽章（如有）
      if (this.quality && this.quality.overallScore > 0) {
        Row() {
          Row({ space: 4 }) {
            Text(tierLabel(this.quality!.tier()))
              .fontSize(BrandFont.micro)
              .fontColor('#FFFFFF')
            Text(`${this.quality!.overallScore.toFixed(1)}`)
              .fontSize(BrandFont.micro)
              .fontWeight(FontWeight.Bold)
              .fontColor('#FFFFFF')
          }
          .padding({ left: 6, right: 6, top: 2, bottom: 2 })
          .backgroundColor(tierColor(this.quality!.tier()))
          .borderRadius(BrandRadius.sm)
          Blank()
          if (this.quality!.reviewCount > 0) {
            Text(`${this.quality!.reviewCount} 条评价`)
              .fontSize(BrandFont.micro)
              .fontColor(BrandColor.inkSecondary)
          }
        }
        .width('100%')
      }

      // 标题 + 副标题
      Text(this.route.title)
        .fontSize(BrandFont.title)
        .fontWeight(FontWeight.Bold)
        .fontColor(BrandColor.ink)
        .width('100%')
      if (this.route.subtitle) {
        Text(this.route.subtitle)
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.inkSecondary)
          .width('100%')
      }

      // 起→终
      Row({ space: BrandSpace.xs }) {
        Text(this.route.originName)
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.primary)
        Text('→')
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.accent)
        Text(this.route.destinationName)
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.secondary)
        Blank()
        if (this.route.totalDistanceKm > 0) {
          Text(formatDistance(this.route.totalDistanceKm))
            .fontSize(BrandFont.caption)
            .fontColor(BrandColor.inkSecondary)
        }
        if (this.route.totalDays > 0) {
          Text(`· ${this.route.totalDays} 天`)
            .fontSize(BrandFont.caption)
            .fontColor(BrandColor.inkSecondary)
        }
      }
      .width('100%')

      // 描述
      if (this.route.description) {
        Text(this.route.description)
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.inkSecondary)
          .lineHeight(20)
          .maxLines(3)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
          .width('100%')
      }

      // 亮点
      if (this.route.highlights.length > 0) {
        Column({ space: 2 }) {
          ForEach(this.route.highlights.slice(0, 3), (h: string) => {
            Row({ space: BrandSpace.xs }) {
              Text('·')
                .fontSize(BrandFont.caption)
                .fontColor(BrandColor.accent)
              Text(h)
                .fontSize(BrandFont.micro)
                .fontColor(BrandColor.ink)
                .layoutWeight(1)
                .maxLines(1)
                .textOverflow({ overflow: TextOverflow.Ellipsis })
            }
            .width('100%')
          }, (h: string, idx: number) => `${idx}`)
        }
        .width('100%')
      }

      // 底部：标签 + 开始规划
      Row() {
        // 标签
        Row({ space: 4 }) {
          ForEach(this.route.tags.slice(0, 3), (tag: string) => {
            Text(tag)
              .fontSize(10)
              .fontColor(BrandColor.inkSecondary)
              .padding({ left: 4, right: 4, top: 1, bottom: 1 })
              .backgroundColor(BrandColor.inputBg)
              .borderRadius(3)
          }, (tag: string) => tag)
        }
        .layoutWeight(1)

        Text('开始规划 →')
          .fontSize(BrandFont.caption)
          .fontColor(BrandColor.primary)
          .onClick(() => this.onPlan(this.route))
      }
      .width('100%')
      .margin({ top: BrandSpace.xs })
    }
    .width('100%')
    .padding(BrandSpace.lg)
    .backgroundColor(BrandColor.surface)
    .borderRadius(BrandRadius.lg)
  }
}
