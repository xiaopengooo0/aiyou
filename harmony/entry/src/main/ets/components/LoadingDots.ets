// 爱游 — 流式加载三点动画
// 用于 AI 正在思考时的占位指示

@Component
export struct LoadingDots {
  @State dot1Opacity: number = 0.3
  @State dot2Opacity: number = 0.3
  @State dot3Opacity: number = 0.3
  private timerId: number = -1

  aboutToAppear() {
    let step = 0
    this.timerId = setInterval(() => {
      step = (step + 1) % 3
      this.dot1Opacity = step === 0 ? 1 : 0.3
      this.dot2Opacity = step === 1 ? 1 : 0.3
      this.dot3Opacity = step === 2 ? 1 : 0.3
    }, 400)
  }

  aboutToDisappear() {
    if (this.timerId !== -1) {
      clearInterval(this.timerId)
    }
  }

  build() {
    Row({ space: 5 }) {
      Circle({ width: 6, height: 6 })
        .fill('#68736B')
        .opacity(this.dot1Opacity)
      Circle({ width: 6, height: 6 })
        .fill('#68736B')
        .opacity(this.dot2Opacity)
      Circle({ width: 6, height: 6 })
        .fill('#68736B')
        .opacity(this.dot3Opacity)
    }
    .height(20)
    .alignItems(VerticalAlign.Center)
  }
}
