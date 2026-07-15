<template>
  <div class="chat-bubble" :class="role">
    <div class="avatar">
      <span v-if="role === 'user'" class="avatar-user">你</span>
      <span v-else class="avatar-ai">
        <img src="/brand/aiyou-mark.png" alt="爱游" />
      </span>
    </div>
    <div class="bubble-body">
      <!-- 执行中的工具任务 -->
      <div v-if="runningToolCalls.length" class="tool-calls tool-calls-live">
        <div class="tool-panel-title">正在执行</div>
        <div v-for="tc in runningToolCalls" :key="toolKey(tc)" class="tool-call-item tool-call-live">
          <span class="tool-icon">
            <span class="tool-spinner"></span>
          </span>
          <div class="tool-main">
            <div class="tool-name">{{ tc.title || toolLabel(tc.name) }}</div>
            <div v-if="tc.summary" class="tool-summary">{{ tc.summary }}</div>
          </div>
          <span class="tool-status">执行中...</span>
        </div>
      </div>

      <!-- 已完成工具任务（折叠展示） -->
      <details v-if="completedToolCalls.length" class="tool-calls tool-calls-collapsed">
        <summary class="tool-collapse-summary">
          <span>工具执行详情</span>
          <span class="tool-collapse-count">{{ completedToolCalls.length }} 项</span>
        </summary>
        <div class="tool-collapse-body">
          <div v-for="tc in completedToolCalls" :key="toolKey(tc)" class="tool-call-item tool-call-done-row">
            <span class="tool-icon">
              <span v-if="tc.status === 'done'" class="tool-done">✓</span>
              <span v-else class="tool-err">✗</span>
            </span>
            <div class="tool-main">
              <div class="tool-name">{{ tc.title || toolLabel(tc.name) }}</div>
              <div v-if="tc.summary" class="tool-summary">{{ tc.summary }}</div>
              <div v-if="tc.result" class="tool-result-preview">{{ summarizeResult(tc.result) }}</div>
            </div>
            <span class="tool-status">{{ tc.status === 'done' ? '完成' : '失败' }}</span>
          </div>
        </div>
      </details>

      <!-- Markdown 文本 -->
      <div v-if="content" class="bubble-content">
        <div class="text markdown-body" v-html="renderedMarkdown"></div>
      </div>

      <!-- 行程卡片 -->
      <TripCardView v-if="tripCard" :card="tripCard" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { TripCard, ToolCallInfo } from '@/types'
import TripCardView from './TripCardView.vue'

const props = defineProps<{
  role: 'user' | 'assistant' | 'system'
  content: string
  tripCard?: TripCard
  toolCalls?: ToolCallInfo[]
}>()

const runningToolCalls = computed(() => (props.toolCalls || []).filter(tc => tc.status === 'running'))
const completedToolCalls = computed(() => (props.toolCalls || []).filter(tc => tc.status !== 'running'))

/** 工具名称映射 */
function toolLabel(name: string): string {
  const map: Record<string, string> = {
    create_trip: '生成行程',
    get_route: '路线查询',
    search_poi: 'POI 搜索',
    get_weather: '天气查询',
    geocode: '地理编码',
  }
  return map[name] || name
}

function toolKey(tc: ToolCallInfo): string {
  return `${tc.name}-${tc.title || ''}-${tc.summary || ''}`
}

function summarizeResult(result: string): string {
  return result.replace(/\s+/g, ' ').slice(0, 120)
}

/** 简易 Markdown 渲染（无外部依赖） */
const renderedMarkdown = computed(() => renderMarkdown(props.content))

function renderMarkdown(content: string): string {
  const normalized = content.replace(/\r\n?/g, '\n')
  const blocks = normalized.split(/\n{2,}/).map(block => block.trim()).filter(Boolean)
  const htmlBlocks = blocks.map(renderBlock)
  return htmlBlocks.join('')
}

function renderBlock(block: string): string {
  if (/^```/.test(block)) {
    const match = block.match(/^```(\w*)\n([\s\S]*?)```$/)
    if (match) {
      const [, lang, code] = match
      return `<pre class="md-code-block"><code class="lang-${lang}">${escapeHtml(code.trim())}</code></pre>`
    }
  }

  if (isTableBlock(block)) {
    return renderTables(block)
  }

  if (/^#{1,3}\s+/.test(block)) {
    return block
      .split('\n')
      .map(line => {
        if (/^###\s+/.test(line)) return `<h4 class="md-h h4">${renderInline(line.replace(/^###\s+/, ''))}</h4>`
        if (/^##\s+/.test(line)) return `<h3 class="md-h h3">${renderInline(line.replace(/^##\s+/, ''))}</h3>`
        if (/^#\s+/.test(line)) return `<h2 class="md-h h2">${renderInline(line.replace(/^#\s+/, ''))}</h2>`
        return `<p>${renderInline(line)}</p>`
      })
      .join('')
  }

  if (/^(?:>\s?.+(?:\n|$))+/.test(block)) {
    const quote = block
      .split('\n')
      .map(line => line.replace(/^>\s?/, ''))
      .join('<br>')
    return `<blockquote class="md-blockquote">${renderInline(quote)}</blockquote>`
  }

  if (/^---+$/.test(block.replace(/\s+/g, ''))) {
    return '<hr class="md-hr">'
  }

  if (isUnorderedListBlock(block)) {
    const items = block
      .split('\n')
      .map(line => line.replace(/^[\-*]\s+/, '').trim())
      .filter(Boolean)
      .map(item => `<li>${renderInline(item)}</li>`)
      .join('')
    return `<ul class="md-ul">${items}</ul>`
  }

  if (isOrderedListBlock(block)) {
    const items = block
      .split('\n')
      .map(line => line.replace(/^\d+\.\s+/, '').trim())
      .filter(Boolean)
      .map(item => `<li>${renderInline(item)}</li>`)
      .join('')
    return `<ol class="md-ol">${items}</ol>`
  }

  const lines = block.split('\n').map(line => renderInline(line))
  return `<p>${lines.join('<br>')}</p>`
}

function renderInline(text: string): string {
  let html = escapeHtml(text)
  html = html.replace(/`([^`]+)`/g, '<code class="md-inline-code">$1</code>')
  html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
  html = html.replace(/\*(.+?)\*/g, '<em>$1</em>')
  return html
}

function isTableBlock(block: string): boolean {
  const lines = block.split('\n').map(line => line.trim()).filter(Boolean)
  return lines.length >= 2 && lines.some(line => /^\|[\s\-:|]+\|$/.test(line))
}

function isUnorderedListBlock(block: string): boolean {
  return block.split('\n').every(line => /^[\-*]\s+/.test(line.trim()))
}

function isOrderedListBlock(block: string): boolean {
  return block.split('\n').every(line => /^\d+\.\s+/.test(line.trim()))
}

/** 渲染 Markdown 表格 */
function renderTables(tableBlock: string): string {
  const lines = tableBlock.trim().split('\n').filter((l: string) => l.trim())
  if (lines.length < 2) return `<p>${renderInline(tableBlock)}</p>`

  const headerCells = splitTableRow(lines[0])
  const bodyLines = lines.slice(2)

  const thead = `<thead><tr>${headerCells.map(cell => `<th>${renderInline(cell)}</th>`).join('')}</tr></thead>`
  const tbodyRows = bodyLines
    .map(line => splitTableRow(line))
    .filter(cells => cells.length > 0)
    .map(cells => `<tr>${cells.map(cell => `<td>${renderInline(cell)}</td>`).join('')}</tr>`)
    .join('')

  const tbody = tbodyRows ? `<tbody>${tbodyRows}</tbody>` : ''
  return `<table class="md-table">${thead}${tbody}</table>`
}

function splitTableRow(line: string): string[] {
  const trimmed = line.trim()
  return trimmed
    .split('|')
    .slice(1, -1)
    .map(cell => cell.trim())
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
}
</script>

<style scoped>
.chat-bubble {
  display: flex;
  gap: 10px;
  margin-bottom: 20px;
  max-width: 85%;
  animation: fadeIn 0.3s ease;
}
.chat-bubble.user {
  margin-left: auto;
  flex-direction: row-reverse;
}

/* ── 头像 ── */
.avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  flex-shrink: 0;
}
.chat-bubble.user .avatar {
  background: var(--color-primary);
  box-shadow: 0 2px 8px rgba(35, 76, 90, 0.18);
}
.chat-bubble.assistant .avatar {
  background: var(--color-surface);
  color: var(--color-primary);
  border: 1px solid var(--color-border-subtle);
}

/* ── 气泡容器 ── */
.bubble-body {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-width: 100%;
}

/* ── 工具调用 ── */
.tool-calls {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 8px 12px;
  border-radius: 10px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  font-size: 12px;
}
.tool-panel-title {
  font-size: 11px;
  font-weight: 700;
  color: #475569;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 2px;
}
.tool-call-item {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  color: #64748b;
}
.tool-main {
  display: flex;
  flex-direction: column;
  gap: 2px;
  flex: 1;
  min-width: 0;
}
.tool-icon {
  display: flex;
  align-items: center;
  width: 16px;
  height: 16px;
}
.tool-spinner {
  width: 12px;
  height: 12px;
  border: 2px solid #cbd5e1;
  border-top-color: var(--color-primary);
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}
.tool-done { color: #22c55e; font-weight: 700; }
.tool-err { color: #ef4444; font-weight: 700; }
.tool-name { font-weight: 500; color: #334155; }
.tool-status { margin-left: auto; }
.tool-summary {
  font-size: 12px;
  color: #64748b;
  line-height: 1.5;
}
.tool-result-preview {
  font-size: 11px;
  color: #94a3b8;
  line-height: 1.4;
}
.tool-calls-live {
  border-left: 3px solid #60a5fa;
}
.tool-calls-collapsed {
  overflow: hidden;
}
.tool-collapse-summary {
  display: flex;
  justify-content: space-between;
  align-items: center;
  cursor: pointer;
  list-style: none;
  font-size: 12px;
  color: #334155;
  font-weight: 600;
}
.tool-collapse-summary::-webkit-details-marker {
  display: none;
}
.tool-collapse-count {
  color: #64748b;
  font-weight: 500;
}
.tool-collapse-body {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 8px;
}

/* ── 文本气泡 ── */
.bubble-content {
  border-radius: 16px;
  padding: 12px 16px;
  line-height: 1.7;
  font-size: 14px;
  position: relative;
}
.chat-bubble.user .bubble-content {
  background: var(--color-primary);
  color: #fff;
  border-bottom-right-radius: 4px;
  box-shadow: var(--shadow-sm);
}
.chat-bubble.assistant .bubble-content {
  background: var(--color-surface);
  color: var(--color-text);
  border: 1px solid var(--color-border);
  border-bottom-left-radius: 4px;
  box-shadow: var(--shadow-sm);
}

/* ── Markdown 样式 ── */
.markdown-body :deep(.md-h) {
  font-weight: 700;
  margin: 12px 0 6px;
  color: var(--color-text);
}
.markdown-body :deep(.md-h:first-child) { margin-top: 0; }
.markdown-body :deep(.md-h.h2) { font-size: 16px; }
.markdown-body :deep(.md-h.h3) { font-size: 15px; }
.markdown-body :deep(.md-h.h4) { font-size: 14px; }
.markdown-body :deep(strong) { font-weight: 600; color: #1e293b; }
.markdown-body :deep(.md-ul) {
  padding-left: 18px;
  margin: 6px 0;
}
.markdown-body :deep(.md-ul li) {
  list-style: disc;
  margin-bottom: 3px;
}
.markdown-body :deep(.md-ol) {
  padding-left: 20px;
  margin: 6px 0;
}
.markdown-body :deep(.md-ol li) {
  list-style: decimal;
  margin-bottom: 3px;
}
.markdown-body :deep(.md-blockquote) {
  margin: 8px 0;
  padding: 8px 12px;
  border-left: 3px solid #93c5fd;
  background: #f8fbff;
  color: #475569;
  border-radius: 0 8px 8px 0;
}
.markdown-body :deep(.md-hr) {
  border: none;
  border-top: 1px solid #e2e8f0;
  margin: 12px 0;
}
.markdown-body :deep(.md-code-block) {
  background: #1e293b;
  color: #e2e8f0;
  padding: 12px 16px;
  border-radius: 8px;
  font-size: 13px;
  font-family: 'Consolas', 'Monaco', monospace;
  overflow-x: auto;
  margin: 8px 0;
  line-height: 1.5;
}
.markdown-body :deep(.md-inline-code) {
  background: #f1f5f9;
  color: #c7254e;
  padding: 1px 5px;
  border-radius: 3px;
  font-size: 13px;
  font-family: 'Consolas', 'Monaco', monospace;
}
.markdown-body :deep(.md-table) {
  width: 100%;
  border-collapse: collapse;
  margin: 10px 0;
  font-size: 13px;
  line-height: 1.5;
}
.markdown-body :deep(.md-table th) {
  background: #f1f5f9;
  font-weight: 600;
  text-align: left;
  padding: 8px 10px;
  border: 1px solid #e2e8f0;
  color: #334155;
}
.markdown-body :deep(.md-table td) {
  padding: 7px 10px;
  border: 1px solid #e2e8f0;
  color: #475569;
}
.markdown-body :deep(.md-table tbody tr:hover) {
  background: #f8fafc;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(6px); }
  to   { opacity: 1; transform: translateY(0); }
}
@keyframes spin {
  to { transform: rotate(360deg); }
}
/* ── Brand v1 ── */
.avatar {
  background: transparent;
  border: none;
  box-shadow: none;
}
.avatar-user {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  border-radius: 11px;
  background: var(--color-primary);
  color: #fff;
  font-size: 12px;
  font-weight: 700;
}
.avatar-ai img {
  width: 34px;
  height: 34px;
  object-fit: cover;
  border-radius: 11px;
}
.chat-bubble.assistant .bubble-content,
.chat-bubble.system .bubble-content {
  background: var(--color-surface);
  border-color: var(--color-border-subtle);
  box-shadow: none;
}
.chat-bubble.user .bubble-content {
  background: var(--color-primary);
  box-shadow: none;
}
.tool-calls { border-color: var(--color-border-subtle); border-radius: 14px; }
.tool-call-live { background: var(--color-primary-ghost); }
.tool-spinner { border-top-color: var(--color-primary); }
</style>
