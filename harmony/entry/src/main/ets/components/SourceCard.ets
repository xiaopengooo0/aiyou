// 爱游 — 攻略来源卡
// 对齐 web/src/views/ContentSourcesView.vue 的 SourceCard
// 类型 + 新鲜度 + 状态 + 标题 + 作者 + 摘要

import { ContentSource } from '../model/Models'
import { BrandColor, BrandFont, BrandSpace, BrandRadius } from '../common/theme'
import { formatDate } from '../common/utils'

// 来源类型中文 + 配色
function sourceTypeLabel(type: string): string {
  switch (type) {
    case 'official': return '官方'
    case 'article': return '文章'
    case 'video': return '视频'
    case 'blog': return '博客'
    case 'social': return '社交'
    case 'mixed': return '综合'
    default: return type
  }
}

function sourceTypeColor(type: string): string {
  switch (type) {
    case 'official': return BrandColor.primary
    case 'article': return BrandColor.secondary
    case 'video': return BrandColor.accent
    case 'blog': return '#647C77'
    case 'social': return '#8A6F62'
    default: return BrandColor.inkSecondary
  }
}

// 新鲜度配色
function freshnessColor(freshness: string): string {
  switch (freshness) {
    case 'fresh': return BrandColor.secondary
    case 'stale': return BrandColor.accent
    case 'outdated': return BrandColor.inkSecondary
    default: return BrandColor.inkSecondary
  }
}

function freshnessLabel(freshness: string): string {
  switch (freshness) {
    case 'fresh': return '最新'
    case 'stale': return '较旧'
    case 'outdated': return '过时'
    default: return ''
  }
}

// 状态中文
function statusLabel(status: string): string {
  switch (status) {
    case 'active': return '有效'
    case 'archived': return '已归档'
    case 'broken': return '失效'
    default: return status
  }
}

@Component
export struct SourceCard {
  source: ContentSource = new ContentSource()

  build() {
    Row({ space: BrandSpace.sm }) {
      // 类型色条
      Column()
        .width(4)
        .height(56)
        .backgroundColor(sourceTypeColor(this.source.sourceType))
        .borderRadius(2)

      Column({ space: 4 }) {
        // 头部：类型 + 新鲜度 + 状态
        Row({ space: 6 }) {
          Text(sourceTypeLabel(this.source.sourceType))
            .fontSize(BrandFont.micro)
            .fontColor(sourceTypeColor(this.source.sourceType))
            .padding({ left: 4, right: 4, top: 1, bottom: 1 })
            .border({ width: 0.5, color: sourceTypeColor(this.source.sourceType) })
            .borderRadius(3)

          Row({ space: 3 }) {
            Circle({ width: 5, height: 5 })
              .fill(freshnessColor(this.source.freshness))
            Text(freshnessLabel(this.source.freshness))
              .fontSize(BrandFont.micro)
              .fontColor(freshnessColor(this.source.freshness))
          }

          Blank()
          Text(statusLabel(this.source.status))
            .fontSize(BrandFont.micro)
            .fontColor(BrandColor.inkSecondary)
        }
        .width('100%')

        // 标题
        Text(this.source.title)
          .fontSize(BrandFont.body)
          .fontWeight(FontWeight.Medium)
          .fontColor(BrandColor.ink)
          .maxLines(2)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
          .width('100%')

        // 作者 + 日期
        Row({ space: BrandSpace.md }) {
          if (this.source.author) {
            Text(this.source.author)
              .fontSize(BrandFont.micro)
              .fontColor(BrandColor.inkSecondary)
          }
          if (this.source.publishedAt) {
            Text(formatDate(this.source.publishedAt))
              .fontSize(BrandFont.micro)
              .fontColor(BrandColor.inkSecondary)
          }
        }
        .width('100%')

        // 摘要
        if (this.source.summary) {
          Text(this.source.summary)
            .fontSize(BrandFont.caption)
            .fontColor(BrandColor.inkSecondary)
            .lineHeight(18)
            .maxLines(2)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
            .width('100%')
        }
      }
      .layoutWeight(1)
      .alignItems(HorizontalAlign.Start)
    }
    .width('100%')
    .padding(BrandSpace.md)
    .backgroundColor(BrandColor.surface)
    .borderRadius(BrandRadius.md)
  }
}
