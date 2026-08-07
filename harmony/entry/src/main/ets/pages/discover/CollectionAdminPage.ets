// 爱游 — 数据采集管理页
// 对齐 web/src/views/CollectionAdminView.vue 的任务中心
// 创建任务 + 任务列表 + 详情半模态（取消/重试）+ 5 秒自动刷新

import { ApiClient } from '../../service/ApiClient'
import { CollectionTask } from '../../model/Models'
import { TaskRow } from '../../components/TaskRow'
import { EmptyState } from '../../components/EmptyState'
import { BrandColor, BrandFont, BrandSpace, BrandRadius } from '../../common/theme'

// 平台选项
interface PlatformOption {
  key: string
  label: string
}
const PLATFORMS: PlatformOption[] = [
  { key: 'xhs', label: '小红书' },
  { key: 'zhihu', label: '知乎' },
  { key: 'bili', label: 'B站' },
  { key: 'dy', label: '抖音' },
  { key: 'wb', label: '微博' },
  { key: 'open_web', label: '网页' },
]

// 时间范围
const TIME_RANGES: string[] = ['week', 'month', 'year']

@Component
export struct CollectionAdminPage {
  @State tasks: CollectionTask[] = []
  @State loading: boolean = true
  @State creating: boolean = false

  // 创建表单
  @State query: string = ''
  @State selectedPlatforms: string[] = []
  @State timeRange: string = 'month'

  // 详情半模态
  @State showDetail: boolean = false
  @State selectedTask: CollectionTask = new CollectionTask()

  private refreshTimer: number = -1

  async aboutToAppear() {
    await this.loadTasks()
    // 5 秒自动刷新（有执行中任务时持续刷新）
    this.refreshTimer = setInterval(() => {
      if (this.hasRunningTask()) {
        this.loadTasks()
      }
    }, 5000)
  }

  aboutToDisappear() {
    if (this.refreshTimer !== -1) {
      clearInterval(this.refreshTimer)
    }
  }

  private hasRunningTask(): boolean {
    return this.tasks.some((t) => t.status === 'running' || t.status === 'pending')
  }

  private async loadTasks(): Promise<void> {
    try {
      const result = await ApiClient.listCollectionTasks()
      // 后端返回裸数组
      const arr = this.toArray(result)
      this.tasks = arr.map((r) => new CollectionTask(r))
    } catch (e) {
      this.tasks = []
    } finally {
      this.loading = false
    }
  }

  private toArray(result: Record<string, Object>): Record<string, Object>[] {
    const items = result['items'] as Object[]
    if (items) return items as Record<string, Object>[]
    return Object.values(result) as Record<string, Object>[]
  }

  // ── 创建任务 ──
  private togglePlatform(key: string): void {
    if (this.selectedPlatforms.includes(key)) {
      this.selectedPlatforms = this.selectedPlatforms.filter((p) => p !== key)
    } else {
      this.selectedPlatforms = [...this.selectedPlatforms, key]
    }
  }

  private async createTask(): Promise<void> {
    const q = this.query.trim()
    if (!q) return
    this.creating = true
    try {
      await ApiClient.discover(q, this.selectedPlatforms, this.timeRange)
      this.query = ''
      await this.loadTasks()
    } catch (e) {
      // 失败静默
    } finally {
      this.creating = false
    }
  }

  // ── 任务操作 ──
  private openDetail(task: CollectionTask): void {
    this.selectedTask = task
    this.showDetail = true
  }

  private async cancelTask(): Promise<void> {
    try {
      await ApiClient.cancelCollectionTask(this.selectedTask.id)
      this.showDetail = false
      await this.loadTasks()
    } catch (e) {
      // 忽略
    }
  }

  private async retryTask(): Promise<void> {
    try {
      await ApiClient.retryCollectionTask(this.selectedTask.id)
      this.showDetail = false
      await this.loadTasks()
    } catch (e) {
      // 忽略
    }
  }

  build() {
    Column() {
      // 创建任务卡片
      this.createCard()

      // 任务列表
      if (this.loading && this.tasks.length === 0) {
        Column() {
          Text('加载中...')
            .fontSize(14)
            .fontColor(BrandColor.inkSecondary)
        }
        .layoutWeight(1)
        .width('100%')
        .justifyContent(FlexAlign.Center)
      } else if (this.tasks.length === 0) {
        EmptyState({ message: '暂无采集任务', hint: '在上方输入关键词创建任务' })
      } else {
        Scroll() {
          Column({ space: BrandSpace.sm }) {
            ForEach(this.tasks, (task: CollectionTask) => {
              TaskRow({
                task: task,
                onTap: (t: CollectionTask) => { this.openDetail(t) },
              })
            }, (task: CollectionTask) => task.id)
          }
          .width('100%')
          .padding({ left: BrandSpace.lg, right: BrandSpace.lg, bottom: BrandSpace.xxl })
        }
        .layoutWeight(1)
        .scrollBar(BarState.Off)
      }
    }
    .width('100%')
    .height('100%')
    .backgroundColor(BrandColor.bg)
    .bindSheet($$this.showDetail, this.detailSheet())
  }

  @Builder
  createCard() {
    Column({ space: BrandSpace.sm }) {
      // 关键词输入
      TextInput({ placeholder: '搜索关键词，如：川西自驾攻略', text: this.query })
        .fontSize(BrandFont.body)
        .backgroundColor(BrandColor.surface)
        .borderRadius(BrandRadius.md)
        .onChange((v: string) => { this.query = v })

      // 平台选择
      Text('采集平台')
        .fontSize(BrandFont.caption)
        .fontColor(BrandColor.inkSecondary)
        .width('100%')
      Flex({ wrap: FlexWrap.Wrap }) {
        ForEach(PLATFORMS, (p: PlatformOption) => {
          Text(p.label)
            .fontSize(BrandFont.caption)
            .fontColor(this.selectedPlatforms.includes(p.key) ? '#FFFFFF' : BrandColor.inkSecondary)
            .padding({ left: BrandSpace.md, right: BrandSpace.md, top: 4, bottom: 4 })
            .backgroundColor(this.selectedPlatforms.includes(p.key) ? BrandColor.primary : BrandColor.surface)
            .borderRadius(BrandRadius.pill)
            .border({ width: 1, color: this.selectedPlatforms.includes(p.key) ? BrandColor.primary : BrandColor.divider })
            .margin({ right: 6, bottom: 6 })
            .onClick(() => { this.togglePlatform(p.key) })
        }, (p: PlatformOption) => p.key)
      }
      .width('100%')

      // 时间范围
      Row({ space: BrandSpace.sm }) {
        ForEach(TIME_RANGES, (r: string) => {
          Text(this.rangeLabel(r))
            .fontSize(BrandFont.caption)
            .fontColor(this.timeRange === r ? '#FFFFFF' : BrandColor.inkSecondary)
            .padding({ left: BrandSpace.md, right: BrandSpace.md, top: 4, bottom: 4 })
            .backgroundColor(this.timeRange === r ? BrandColor.primary : BrandColor.surface)
            .borderRadius(BrandRadius.pill)
            .border({ width: 1, color: this.timeRange === r ? BrandColor.primary : BrandColor.divider })
            .onClick(() => { this.timeRange = r })
        }, (r: string) => r)
      }
      .width('100%')

      // 创建按钮
      Button(this.creating ? '创建中...' : '开始采集')
        .type(ButtonType.Capsule)
        .width('100%')
        .height(44)
        .backgroundColor(BrandColor.primary)
        .fontColor('#FFFFFF')
        .enabled(this.query.trim().length > 0 && !this.creating)
        .onClick(() => { this.createTask() })
    }
    .width('100%')
    .padding(BrandSpace.lg)
    .backgroundColor(BrandColor.surface)
    .borderRadius(BrandRadius.lg)
    .margin({ left: BrandSpace.lg, right: BrandSpace.lg, top: BrandSpace.md, bottom: BrandSpace.md })
  }

  @Builder
  detailSheet() {
    Scroll() {
      Column({ space: BrandSpace.md }) {
        // 名称 + 状态
        Text(this.selectedTask.name)
          .fontSize(BrandFont.title)
          .fontWeight(FontWeight.Bold)
          .fontColor(BrandColor.ink)
          .width('100%')

        Row() {
          Text(this.selectedTask.statusLabel())
            .fontSize(BrandFont.caption)
            .fontColor('#FFFFFF')
            .padding({ left: 8, right: 8, top: 3, bottom: 3 })
            .backgroundColor(this.selectedTask.statusColor())
            .borderRadius(BrandRadius.sm)
          Blank()
          Text(`${this.selectedTask.progress}%`)
            .fontSize(BrandFont.body)
            .fontWeight(FontWeight.Bold)
            .fontColor(this.selectedTask.statusColor())
        }
        .width('100%')

        // 4 统计
        Row() {
          this.statBlock('总数', this.selectedTask.totalCount)
          this.statBlock('成功', this.selectedTask.successCount)
          this.statBlock('失败', this.selectedTask.failedCount)
          this.statBlock('跳过', this.selectedTask.skippedCount)
        }
        .width('100%')
        .justifyContent(FlexAlign.SpaceAround)

        // 结果摘要
        if (this.selectedTask.resultSummary) {
          Column({ space: 4 }) {
            Text('结果摘要')
              .fontSize(BrandFont.caption)
              .fontColor(BrandColor.inkSecondary)
            Text(this.selectedTask.resultSummary)
              .fontSize(BrandFont.body)
              .fontColor(BrandColor.ink)
              .lineHeight(22)
          }
          .width('100%')
          .alignItems(HorizontalAlign.Start)
          .padding(BrandSpace.md)
          .backgroundColor(BrandColor.surface)
          .borderRadius(BrandRadius.md)
        }

        // 错误信息
        if (this.selectedTask.errorMessage) {
          Column({ space: 4 }) {
            Text('错误信息')
              .fontSize(BrandFont.caption)
              .fontColor(BrandColor.danger)
            Text(this.selectedTask.errorMessage)
              .fontSize(BrandFont.caption)
              .fontColor(BrandColor.ink)
              .lineHeight(20)
          }
          .width('100%')
          .alignItems(HorizontalAlign.Start)
          .padding(BrandSpace.md)
          .backgroundColor('#FDF0EE')
          .borderRadius(BrandRadius.md)
        }

        // 操作按钮
        Row({ space: BrandSpace.md }) {
          if (this.selectedTask.status === 'running' || this.selectedTask.status === 'pending') {
            Button('取消任务')
              .type(ButtonType.Capsule)
              .layoutWeight(1)
              .backgroundColor(BrandColor.inputBg)
              .fontColor(BrandColor.danger)
              .onClick(() => { this.cancelTask() })
          }
          if (this.selectedTask.status === 'failed' || this.selectedTask.status === 'partial_success') {
            Button('重试失败项')
              .type(ButtonType.Capsule)
              .layoutWeight(1)
              .backgroundColor(BrandColor.primary)
              .fontColor('#FFFFFF')
              .onClick(() => { this.retryTask() })
          }
          Button('关闭')
            .type(ButtonType.Capsule)
            .layoutWeight(1)
            .backgroundColor(BrandColor.inputBg)
            .fontColor(BrandColor.inkSecondary)
            .onClick(() => { this.showDetail = false })
        }
        .width('100%')
        .margin({ top: BrandSpace.md })
      }
      .width('100%')
      .padding(BrandSpace.xl)
      .backgroundColor(BrandColor.bg)
    }
  }

  @Builder
  statBlock(label: string, value: number) {
    Column({ space: 2 }) {
      Text(`${value}`)
        .fontSize(BrandFont.title)
        .fontWeight(FontWeight.Bold)
        .fontColor(BrandColor.primary)
      Text(label)
        .fontSize(BrandFont.micro)
        .fontColor(BrandColor.inkSecondary)
    }
    .alignItems(HorizontalAlign.Center)
  }

  private rangeLabel(r: string): string {
    switch (r) {
      case 'week': return '一周内'
      case 'month': return '一月内'
      case 'year': return '一年内'
      default: return r
    }
  }
}
