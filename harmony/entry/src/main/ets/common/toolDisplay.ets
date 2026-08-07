// 爱游 — 工具调用展示信息
// 对齐 web/src/views/ChatView.vue 的 buildToolDisplay
// 把后端工具名 + 输入参数转换为用户可读的中文标题与摘要

import { ToolCallInfo } from '../model/Models'

export interface ToolDisplay {
  title: string
  summary: string
}

// 安全读取 input 字段为字符串
function inputStr(input: Record<string, Object>, key: string, fallback: string): string {
  const v = input[key]
  if (v === null || v === undefined) return fallback
  return String(v)
}

export function buildToolDisplay(name: string, input?: Record<string, Object>): ToolDisplay {
  const inp = input || {}

  if (name === 'search_poi') {
    const keywords = inputStr(inp, 'keywords', 'POI')
    const city = inp['city'] ? `（${inputStr(inp, 'city', '')}）` : ''
    return {
      title: `搜索${keywords}${city}`,
      summary: `正在检索 ${keywords}${city} 的相关地点与推荐结果。`,
    }
  }

  if (name === 'geocode') {
    const address = inputStr(inp, 'address', '目标地址')
    return {
      title: `解析地址：${address}`,
      summary: `正在将"${address}"转换为可用于路线规划的坐标信息。`,
    }
  }

  if (name === 'get_route') {
    const origin = inputStr(inp, 'origin', '起点')
    const destination = inputStr(inp, 'destination', '终点')
    return {
      title: `规划路线：${origin} → ${destination}`,
      summary: `正在计算从 ${origin} 到 ${destination} 的驾车路线、距离与预计用时。`,
    }
  }

  if (name === 'get_weather') {
    const location = inputStr(inp, 'location', '目的地')
    return {
      title: `查询天气：${location}`,
      summary: `正在获取 ${location} 的天气情况，用于优化出行安排。`,
    }
  }

  if (name === 'search_content_evidence') {
    const query = inputStr(inp, 'query', '路线攻略')
    return {
      title: `检索攻略：${query}`,
      summary: '正在从已采集的文章、视频与公开来源中查找可参考的信息。',
    }
  }

  if (name === 'create_trip') {
    const tripName = inputStr(inp, 'trip_name', '行程方案')
    return {
      title: `生成行程：${tripName}`,
      summary: '正在整理每日路线、住宿建议和景点安排，并生成最终行程。',
    }
  }

  return {
    title: name,
    summary: '正在执行工具任务。',
  }
}

// 把展示信息回填到 ToolCallInfo（用于渲染）
export function applyDisplay(tool: ToolCallInfo): void {
  const d = buildToolDisplay(tool.name, tool.input)
  tool.title = d.title
  tool.summary = d.summary
}
