// 爱游 — 采集任务行
// 对齐 web/src/views/CollectionAdminView.vue 的任务行
// 状态色条 + 名称 + 进度条 + 成功数 + 状态徽章

import { CollectionTask } from '../model/Models'
import { BrandColor, BrandFont, BrandSpace, BrandRadius } from '../common/theme'
import { formatDate } from '../common/utils'

@Component
export struct TaskRow {
  task: CollectionTask = new CollectionTask()
  onTap: (task: CollectionTask) => void = () => {}

  build() {
    Row({ space: BrandSpace.sm }) {
      // 状态色条
      Column()
        .width(4)
        .height(56)
        .backgroundColor(this.task.statusColor())
        .borderRadius(2)

      Column({ space: 6 }) {
        // 名称 + 状态徽章
        Row() {
          Text(this.task.name)
            .fontSize(BrandFont.body)
            .fontWeight(FontWeight.Medium)
            .fontColor(BrandColor.ink)
            .layoutWeight(1)
            .maxLines(1)
            .textOverflow({ overflow: TextOverflow.Ellipsis })
          Text(this.task.statusLabel())
            .fontSize(BrandFont.micro)
            .fontColor('#FFFFFF')
            .padding({ left: 6, right: 6, top: 2, bottom: 2 })
            .backgroundColor(this.task.statusColor())
            .borderRadius(BrandRadius.sm)
        }
        .width('100%')

        // 进度条（执行中或已完成时显示）
        if (this.task.status === 'running' || this.task.status === 'completed' || this.task.status === 'partial_success') {
          Row({ space: BrandSpace.sm }) {
            // 进度条
            Stack({ alignContent: Alignment.Start }) {
              // 轨道
              Column()
                .width('100%')
                .height(4)
                .backgroundColor(BrandColor.divider)
                .borderRadius(2)
              // 填充
              Column()
                .width(`${this.task.progress}%`)
                .height(4)
                .backgroundColor(this.task.statusColor())
                .borderRadius(2)
            }
            .layoutWeight(1)
            .height(4)

            Text(`${this.task.progress}%`)
              .fontSize(BrandFont.micro)
              .fontColor(BrandColor.inkSecondary)
          }
          .width('100%')
        }

        // 成功数 + 时间
        Row() {
          if (this.task.successCount > 0) {
            Text(`成功 ${this.task.successCount}`)
              .fontSize(BrandFont.micro)
              .fontColor(BrandColor.secondary)
          }
          if (this.task.failedCount > 0) {
            Text(`· 失败 ${this.task.failedCount}`)
              .fontSize(BrandFont.micro)
              .fontColor(BrandColor.danger)
          }
          Blank()
          Text(formatDate(this.task.createdAt))
            .fontSize(BrandFont.micro)
            .fontColor(BrandColor.inkDisabled)
        }
        .width('100%')
      }
      .layoutWeight(1)
      .alignItems(HorizontalAlign.Start)
    }
    .width('100%')
    .padding(BrandSpace.md)
    .backgroundColor(BrandColor.surface)
    .borderRadius(BrandRadius.md)
    .onClick(() => this.onTap(this.task))
  }
}
