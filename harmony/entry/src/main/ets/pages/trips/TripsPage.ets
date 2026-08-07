// 爱游 — 我的行程列表
// 对齐 web/src/views/TripsView.vue
// 行程卡片网格 + 空态 + 新建 FAB（跳聊天页规划）

import { router } from '@kit.ArkUI'
import { ApiClient } from '../../service/ApiClient'
import { TripInfo } from '../../model/Models'
import { TripListItem } from '../../components/TripListItem'
import { EmptyState } from '../../components/EmptyState'
import { AppHeader } from '../../components/AppHeader'
import { BrandColor, BrandSpace } from '../../common/theme'
import { TAB_CHAT } from '../../common/constants'

@Component
export struct TripsPage {
  @State trips: TripInfo[] = []
  @State loading: boolean = true

  async aboutToAppear() {
    await this.loadTrips()
  }

  onPageShow() {
    // 从详情页返回时刷新
    this.loadTrips()
  }

  private async loadTrips(): Promise<void> {
    this.loading = true
    try {
      const result = await ApiClient.listTrips()
      const items = result['items'] as Record<string, Object>[]
      this.trips = items ? items.map((r) => new TripInfo(r)) : []
    } catch (e) {
      this.trips = []
    } finally {
      this.loading = false
    }
  }

  private openDetail(tripId: string): void {
    router.pushUrl({ url: 'pages/TripDetailPage', params: { tripId } })
  }

  private goChat(): void {
    // 切到首页 Tab 让用户开始规划（RootPage 监听全局事件）
    AppStorage.setOrCreate<number>('navigateTab', TAB_CHAT)
  }

  build() {
    Column() {
      // 页头
      AppHeader({
        title: '我的行程',
        showBack: false,
        actionText: '新建',
        onAction: () => { this.goChat() },
      })

      // 内容区
      if (this.loading) {
        Column() {
          Text('加载中...')
            .fontSize(14)
            .fontColor(BrandColor.inkSecondary)
        }
        .layoutWeight(1)
        .width('100%')
        .justifyContent(FlexAlign.Center)
      } else if (this.trips.length === 0) {
        EmptyState({
          message: '还没有行程',
          hint: '让 AI 帮你规划第一条自驾路线',
          actionText: '开始规划',
          onAction: () => { this.goChat() },
        })
      } else {
        Scroll() {
          // 移动端单列列表（屏幕宽度有限，不用网格）
          Column({ space: BrandSpace.md }) {
            ForEach(this.trips, (trip: TripInfo) => {
              TripListItem({
                trip: trip,
                onClick: (id: string) => { this.openDetail(id) },
              })
            }, (trip: TripInfo) => trip.id)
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
