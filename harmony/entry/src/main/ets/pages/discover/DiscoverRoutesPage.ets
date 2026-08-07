// 爱游 — 热门路线页
// 对齐 web/src/views/DiscoverRoutesView.vue
// 路线卡列表（含质量评分）+ 点击"开始规划"切到聊天页

import { router } from '@kit.ArkUI'
import { ApiClient } from '../../service/ApiClient'
import { RecommendedRoute, RouteQuality } from '../../model/Models'
import { RouteCard } from '../../components/RouteCard'
import { EmptyState } from '../../components/EmptyState'
import { BrandColor, BrandSpace } from '../../common/theme'
import { TAB_CHAT } from '../../common/constants'

@Component
export struct DiscoverRoutesPage {
  @State routes: RecommendedRoute[] = []
  @State qualities: Map<string, RouteQuality> = new Map()
  @State loading: boolean = true

  async aboutToAppear() {
    await this.loadRoutes()
  }

  private async loadRoutes(): Promise<void> {
    this.loading = true
    try {
      const result = await ApiClient.listRoutes()
      // 后端返回裸数组 list[RecommendedRouteOut]；
      // HttpClient 返回 Record<string, Object>，用 Object.values 取出数组
      const arr = this.toArray(result)
      this.routes = arr.map((r) => new RecommendedRoute(r))
      // 并行拉取每条路线的质量评分
      this.loadQualities()
    } catch (e) {
      this.routes = []
    } finally {
      this.loading = false
    }
  }

  private toArray(result: Record<string, Object>): Record<string, Object>[] {
    // 兼容裸数组与 {items:[...]} 两种返回
    const items = result['items'] as Object[]
    if (items) {
      return items as Record<string, Object>[]
    }
    // 裸数组：Object.values 取出
    return Object.values(result) as Record<string, Object>[]
  }

  private async loadQualities(): Promise<void> {
    const newMap = new Map<string, RouteQuality>()
    const tasks: Promise<void>[] = this.routes.map(async (route) => {
      try {
        const q = await ApiClient.getRouteQuality(route.id)
        newMap.set(route.id, new RouteQuality(q))
      } catch (e) {
        // 单条失败不影响整体
      }
    })
    await Promise.all(tasks)
    this.qualities = newMap
  }

  private startPlan(route: RecommendedRoute): void {
    // 把路线作为初始消息带入聊天
    AppStorage.setOrCreate<string>('chatInitialMessage',
      `帮我规划 ${route.originName} 到 ${route.destinationName} 的自驾路线：${route.title}`)
    AppStorage.setOrCreate<number>('navigateTab', TAB_CHAT)
  }

  build() {
    Column() {
      if (this.loading) {
        Column() {
          Text('加载中...')
            .fontSize(14)
            .fontColor(BrandColor.inkSecondary)
        }
        .layoutWeight(1)
        .width('100%')
        .justifyContent(FlexAlign.Center)
      } else if (this.routes.length === 0) {
        EmptyState({ message: '暂无推荐路线', hint: '敬请期待' })
      } else {
        Scroll() {
          Column({ space: BrandSpace.md }) {
            ForEach(this.routes, (route: RecommendedRoute) => {
              RouteCard({
                route: route,
                quality: this.qualities.get(route.id) || null,
                onPlan: (r: RecommendedRoute) => { this.startPlan(r) },
              })
            }, (route: RecommendedRoute) => route.id)
          }
          .width('100%')
          .padding({ left: BrandSpace.lg, right: BrandSpace.lg, top: BrandSpace.md, bottom: BrandSpace.xl })
        }
        .layoutWeight(1)
        .scrollBar(BarState.Off)
      }
    }
    .width('100%')
    .height('100%')
    .backgroundColor(BrandColor.bg)
  }
}
