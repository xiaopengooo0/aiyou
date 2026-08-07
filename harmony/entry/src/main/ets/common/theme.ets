// 爱游 — 品牌设计系统常量
// 对齐 docs/brand-spec.md 与 web/src/App.vue 的主题覆盖
// 所有页面引用此处的常量，禁止散落硬编码色值

// 品牌色板
export class BrandColor {
  // 主色：深海青 —— 标题、主按钮、选中态、导航
  static readonly primary: string = '#234C5A'
  // 主色悬停/次要变体
  static readonly primarySoft: string = '#3A6473'
  // 辅色：自然绿 —— 成功、自然类标签
  static readonly secondary: string = '#668B68'
  // 强调：陶土橙 —— 仅用于少量强调（占比 ≤2%）
  static readonly accent: string = '#D97745'
  // 页面背景：暖纸白
  static readonly bg: string = '#F5F1E8'
  // 柔和表面：卡片、弹层底
  static readonly surface: string = '#FBFAF6'
  // 输入框底色
  static readonly inputBg: string = '#F8F6EF'
  // 主文本：墨色
  static readonly ink: string = '#18221C'
  // 次文本：灰绿
  static readonly inkSecondary: string = '#68736B'
  // 占位/禁用文本
  static readonly inkDisabled: string = '#A39B8C'
  // 分隔线
  static readonly divider: string = '#E5DFD3'
  // 危险/错误（偏暖的红，避免与主色冲突）
  static readonly danger: string = '#C0564A'
  // 白色（用户气泡底等）
  static readonly white: string = '#FFFFFF'
}

// 圆角（对齐 brand-spec：控件 10-12px / 卡片 18-24px）
export class BrandRadius {
  static readonly sm: number = 10   // 小控件、徽章
  static readonly md: number = 12   // 输入框、按钮
  static readonly lg: number = 20   // 卡片
  static readonly pill: number = 999 // 胶囊、状态丸
}

// 字号
export class BrandFont {
  static readonly hero: number = 24   // 页面大标题
  static readonly title: number = 20  // 区域标题
  static readonly body: number = 15   // 正文
  static readonly caption: number = 12 // 辅助说明
  static readonly micro: number = 11  // 极小标签
}

// 间距（8px 栅格）
export class BrandSpace {
  static readonly xs: number = 4
  static readonly sm: number = 8
  static readonly md: number = 12
  static readonly lg: number = 16
  static readonly xl: number = 24
  static readonly xxl: number = 32
}

// 每日色环：行程时间线 D1..Dn，与 web DAY_COLORS 一致
export const DAY_COLORS: string[] = ['#234c5a', '#668b68', '#d97745', '#647c77', '#8a6f62']

// POI 类型色（与 web TripDetailView 的 TYPE_COLORS 对齐）
export class PoiTypeColor {
  static readonly scenery: string = '#668B68'    // 风景 自然绿
  static readonly food: string = '#D97745'       // 餐饮 陶土橙
  static readonly fuel: string = '#647C77'       // 加油 灰青
  static readonly hotel: string = '#234C5A'      // 住宿 深海青
  static readonly parking: string = '#8A6F62'    // 停车 暖棕
  static readonly service: string = '#3A6473'    // 服务 青蓝
  static readonly other: string = '#A39B8C'      // 其他 灰

  static get(type: string): string {
    const t = (type || '').toLowerCase()
    if (t.includes('景') || t.includes('scenery') || t.includes('view')) return PoiTypeColor.scenery
    if (t.includes('餐') || t.includes('food') || t.includes('eat')) return PoiTypeColor.food
    if (t.includes('油') || t.includes('fuel') || t.includes('gas')) return PoiTypeColor.fuel
    if (t.includes('住') || t.includes('hotel') || t.includes('sleep')) return PoiTypeColor.hotel
    if (t.includes('停') || t.includes('park')) return PoiTypeColor.parking
    if (t.includes('服务') || t.includes('service')) return PoiTypeColor.service
    return PoiTypeColor.other
  }
}

// 行程状态色（draft/confirmed/ongoing/completed）
export class TripStatusColor {
  static readonly draft: string = '#A39B8C'      // 草稿 灰
  static readonly confirmed: string = '#234C5A'  // 已确认 深海青
  static readonly ongoing: string = '#668B68'    // 进行中 自然绿
  static readonly completed: string = '#D97745'  // 已完成 陶土橙

  static get(status: string): string {
    switch (status) {
      case 'draft': return TripStatusColor.draft
      case 'confirmed': return TripStatusColor.confirmed
      case 'ongoing': return TripStatusColor.ongoing
      case 'completed': return TripStatusColor.completed
      default: return TripStatusColor.draft
    }
  }
}

// 行程状态中文标签
export function tripStatusLabel(status: string): string {
  switch (status) {
    case 'draft': return '草稿'
    case 'confirmed': return '已确认'
    case 'ongoing': return '进行中'
    case 'completed': return '已完成'
    default: return status
  }
}
