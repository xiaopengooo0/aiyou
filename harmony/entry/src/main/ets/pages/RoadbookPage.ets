// 爱游 — 路书阅读页

import { router } from '@kit.ArkUI'
import { ApiClient } from '../service/ApiClient'

interface RoadbookSegmentData {
  id: string
  title: string
  content: string
  tips: string
}

@Entry
@Component
struct RoadbookPage {
  @State segments: RoadbookSegmentData[] = []
  @State style: string = ''
  private tripId: string = ''

  aboutToAppear() {
    const params = router.getParams() as Record<string, string>
    this.tripId = params?.['tripId'] || ''
    if (this.tripId) {
      this.loadRoadbook()
    }
  }

  async loadRoadbook() {
    try {
      const result = await ApiClient.getRoadbook(this.tripId)
      this.style = (result['style'] as string) || ''
      const segs = result['segments'] as Record<string, Object>[]
      this.segments = segs ? segs.map((s) => ({
        id: (s['id'] as string) || '',
        title: (s['title'] as string) || '',
        content: (s['content'] as string) || '',
        tips: (s['tips'] as string) || '',
      } as RoadbookSegmentData)) : []
    } catch (e) {
      console.error('Failed to load roadbook:', e)
    }
  }

  build() {
    Column() {
      // 顶部导航
      Row() {
        Text('< 返回')
          .fontSize(16)
          .fontColor('#1890ff')
          .onClick(() => router.back())
        Text('路书')
          .fontSize(18)
          .fontWeight(FontWeight.Bold)
          .layoutWeight(1)
          .textAlign(TextAlign.Center)
        Text('')
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 12, bottom: 12 })

      Divider()

      Scroll() {
        Column() {
          ForEach(this.segments, (seg: RoadbookSegmentData) => {
            Column() {
              Text(seg.title)
                .fontSize(16)
                .fontWeight(FontWeight.Bold)
                .margin({ bottom: 8 })

              if (seg.content) {
                Text(seg.content)
                  .fontSize(14)
                  .lineHeight(22)
                  .fontColor('#333')
              }

              if (seg.tips) {
                Row() {
                  Text('💡 Tips')
                    .fontSize(12)
                    .fontWeight(FontWeight.Bold)
                    .margin({ right: 8 })
                  Text(seg.tips)
                    .fontSize(13)
                    .fontColor('#8a6d3b')
                    .layoutWeight(1)
                }
                .width('100%')
                .padding(10)
                .backgroundColor('#fffbe6')
                .borderRadius(6)
                .margin({ top: 8 })
              }
            }
            .width('100%')
            .padding(16)
            .backgroundColor('#fff')
            .borderRadius(8)
            .margin({ bottom: 12 })
          })
        }
        .padding(16)
      }
      .layoutWeight(1)
    }
    .height('100%')
    .width('100%')
    .backgroundColor('#f5f5f5')
  }
}
