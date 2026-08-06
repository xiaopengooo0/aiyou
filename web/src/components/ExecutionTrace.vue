<template>
  <details class="execution-trace" :open="active || hasRunning">
    <summary class="trace-summary">
      <span class="trace-mark" :class="{ active: active || hasRunning }">
        <span class="trace-mark-core"></span>
      </span>
      <span class="trace-heading">
        <strong>{{ active || hasRunning ? '正在规划行程' : '思考与执行' }}</strong>
        <small>{{ traceSubtitle }}</small>
      </span>
      <span class="trace-summary-meta">
        <span v-if="completedCount" class="trace-count">{{ completedCount }}/{{ toolCalls.length }}</span>
        <span class="trace-chevron">⌄</span>
      </span>
    </summary>

    <div class="trace-body">
      <div class="trace-step is-done">
        <span class="step-node"><span></span></span>
        <div class="step-copy">
          <strong>理解出行需求</strong>
          <small>提取目的地、天数、出行偏好与路线约束</small>
        </div>
        <span class="step-status">完成</span>
      </div>

      <div
        v-for="tool in toolCalls"
        :key="toolKey(tool)"
        class="trace-step"
        :class="`is-${tool.status}`"
      >
        <span class="step-node"><span></span></span>
        <div class="step-copy">
          <strong>{{ tool.title || toolLabel(tool.name) }}</strong>
          <small v-if="tool.summary">{{ tool.summary }}</small>
          <details v-if="tool.result" class="tool-result">
            <summary>查看工具返回摘要</summary>
            <pre>{{ summarizeResult(tool.result) }}</pre>
          </details>
        </div>
        <span class="step-status">{{ statusLabel(tool.status) }}</span>
      </div>

      <div class="trace-step" :class="finalStepClass">
        <span class="step-node"><span></span></span>
        <div class="step-copy">
          <strong>整理行程总览</strong>
          <small>汇总路线、每日安排、住宿与沿途推荐</small>
        </div>
        <span class="step-status">{{ finalStepLabel }}</span>
      </div>
    </div>
  </details>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { ToolCallInfo } from '@/types'

const props = defineProps<{
  toolCalls: ToolCallInfo[]
  active?: boolean
  hasOutput?: boolean
}>()

const hasRunning = computed(() => props.toolCalls.some(tool => tool.status === 'running'))
const completedCount = computed(() => props.toolCalls.filter(tool => tool.status !== 'running').length)
const hasError = computed(() => props.toolCalls.some(tool => tool.status === 'error'))
const traceSubtitle = computed(() => {
  if (hasRunning.value) return '正在查询实时信息并校验路线'
  if (props.active) return props.toolCalls.length ? '工具已返回，正在组织最终方案' : '正在分析你的需求'
  if (hasError.value) return '部分信息未获取成功，已保留执行记录'
  return props.toolCalls.length ? `已完成 ${props.toolCalls.length} 项数据任务` : '规划过程已完成'
})
const finalStepClass = computed(() => {
  if (props.active || hasRunning.value) return 'is-running'
  return props.hasOutput ? 'is-done' : 'is-waiting'
})
const finalStepLabel = computed(() => {
  if (props.active || hasRunning.value) return '进行中'
  return props.hasOutput ? '完成' : '待处理'
})

function toolLabel(name: string): string {
  const labels: Record<string, string> = {
    create_trip: '生成结构化行程',
    get_route: '查询驾车路线',
    search_route: '查询驾车路线',
    search_poi: '搜索沿途地点',
    get_weather: '查询目的地天气',
    geocode: '解析地点坐标',
    reverse_geocode: '核对地点信息',
    search_content_evidence: '检索攻略证据',
  }
  return labels[name] || name
}

function toolKey(tool: ToolCallInfo): string {
  return tool.call_id || `${tool.name}-${tool.title || ''}-${tool.summary || ''}`
}

function statusLabel(status: ToolCallInfo['status']): string {
  return status === 'running' ? '执行中' : status === 'done' ? '完成' : '失败'
}

function summarizeResult(result: string): string {
  const compact = result.replace(/\s+/g, ' ').trim()
  return compact.length > 420 ? `${compact.slice(0, 420)}…` : compact
}
</script>

<style scoped>
.execution-trace {
  width: min(100%, 720px);
  overflow: hidden;
  border: 1px solid var(--color-border-subtle);
  border-radius: 15px;
  background: rgba(251, 250, 246, 0.78);
}
.trace-summary {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 54px;
  padding: 9px 13px;
  cursor: pointer;
  list-style: none;
  user-select: none;
}
.trace-summary::-webkit-details-marker { display: none; }
.trace-mark {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  border-radius: 10px;
  background: var(--color-secondary-ghost);
  border: 1px solid rgba(102, 139, 104, 0.15);
}
.trace-mark-core {
  width: 8px;
  height: 8px;
  border: 2px solid var(--color-secondary);
  border-radius: 50%;
}
.trace-mark.active .trace-mark-core {
  border-top-color: transparent;
  animation: trace-spin 0.8s linear infinite;
}
.trace-heading { display: flex; flex: 1; min-width: 0; flex-direction: column; gap: 1px; }
.trace-heading strong { color: var(--color-text); font-size: 12.5px; font-weight: 650; }
.trace-heading small { overflow: hidden; color: var(--color-text-muted); font-size: 11px; text-overflow: ellipsis; white-space: nowrap; }
.trace-summary-meta { display: flex; align-items: center; gap: 8px; color: var(--color-text-muted); }
.trace-count { padding: 2px 7px; border-radius: 999px; background: var(--color-surface-muted); font-size: 10px; }
.trace-chevron { font-size: 15px; transition: transform 0.2s ease; }
.execution-trace[open] .trace-chevron { transform: rotate(180deg); }
.trace-body {
  padding: 2px 13px 13px 27px;
  border-top: 1px solid var(--color-border-subtle);
}
.trace-step {
  position: relative;
  display: flex;
  gap: 10px;
  min-height: 48px;
  padding: 11px 0 3px 18px;
}
.trace-step:not(:last-child)::before {
  content: '';
  position: absolute;
  top: 25px;
  bottom: -14px;
  left: 4px;
  width: 1px;
  background: var(--color-border);
}
.step-node {
  position: absolute;
  top: 17px;
  left: 0;
  display: grid;
  place-items: center;
  width: 9px;
  height: 9px;
  border: 1px solid var(--color-border);
  border-radius: 50%;
  background: var(--color-surface);
}
.step-node span { width: 3px; height: 3px; border-radius: 50%; background: var(--color-text-muted); }
.is-done .step-node { border-color: rgba(102, 139, 104, 0.45); background: var(--color-secondary); }
.is-done .step-node span { background: #fff; }
.is-running .step-node { border-color: var(--color-accent); }
.is-running .step-node span { background: var(--color-accent); animation: trace-pulse 1.2s ease infinite; }
.is-error .step-node { border-color: #b95d4b; }
.is-error .step-node span { background: #b95d4b; }
.step-copy { display: flex; min-width: 0; flex: 1; flex-direction: column; gap: 2px; }
.step-copy strong { color: var(--color-text); font-size: 12px; font-weight: 600; }
.step-copy small { color: var(--color-text-muted); font-size: 11px; line-height: 1.45; }
.step-status { flex: 0 0 auto; padding-top: 1px; color: var(--color-text-muted); font-size: 10px; }
.is-running .step-status { color: var(--color-accent); }
.is-error .step-status { color: #b95d4b; }
.tool-result { margin-top: 5px; }
.tool-result summary { cursor: pointer; color: var(--color-primary); font-size: 10.5px; }
.tool-result pre {
  max-height: 120px;
  margin: 6px 0 0;
  padding: 8px 10px;
  overflow: auto;
  border-radius: 9px;
  background: var(--color-surface-muted);
  color: var(--color-text-secondary);
  font-family: inherit;
  font-size: 10.5px;
  line-height: 1.5;
  white-space: pre-wrap;
}
@keyframes trace-spin { to { transform: rotate(360deg); } }
@keyframes trace-pulse { 50% { transform: scale(1.8); opacity: 0.45; } }
</style>
