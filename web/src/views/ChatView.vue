<template>
  <div class="chat-layout">
    <!-- ── 侧边栏 ── -->
    <aside class="sidebar">
      <div class="sidebar-brand">
        <img class="sidebar-logo" src="/brand/aiyou-mark.png" alt="爱游" />
        <div class="sidebar-brand-text">
          <span class="sidebar-title">爱游</span>
          <span class="sidebar-subtitle">自驾旅行助手</span>
        </div>
      </div>

      <button class="new-chat-btn" @click="handleNewSession">
        <svg viewBox="0 0 20 20" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">
          <line x1="10" y1="4" x2="10" y2="16"/>
          <line x1="4" y1="10" x2="16" y2="10"/>
        </svg>
        <span>新的旅程</span>
      </button>

      <div class="session-list">
        <div class="session-section-title">对话历史</div>
        <div
          v-for="s in sessions"
          :key="s.id"
          class="session-item"
          :class="{ active: currentSessionId === s.id }"
          @click="selectSession(s.id)"
        >
          <span class="session-icon">
            <svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">
              <path d="M1 12 L5 4 L8 9 L11 6 L15 12"/>
            </svg>
          </span>
          <span class="session-text">{{ s.title || '新的旅行计划' }}</span>
          <button
            class="session-delete"
            title="删除会话"
            @click.stop="handleDeleteSession(s.id)"
          >×</button>
        </div>
        <div v-if="sessions.length === 0" class="session-empty">
          还没有对话，开始规划旅程吧
        </div>
      </div>

      <div class="sidebar-bottom">
        <div class="sidebar-nav-item" @click="$router.push('/trips')">
          <svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">
            <rect x="2" y="3" width="12" height="10" rx="1"/>
            <path d="M2 7 L14 7"/>
            <path d="M6 3 L6 13"/>
          </svg>
          <span>我的行程</span>
        </div>
        <div class="sidebar-nav-item" @click="$router.push('/discover/routes')">
          <svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">
            <path d="M2 14 Q4 8 8 4 Q12 8 14 14"/>
            <circle cx="8" cy="7" r="1.5"/>
          </svg>
          <span>热门路线</span>
        </div>
        <div class="sidebar-nav-item" @click="$router.push('/discover/poi')">
          <svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="7" cy="7" r="5"/>
            <line x1="10.5" y1="10.5" x2="14" y2="14"/>
          </svg>
          <span>景点搜索</span>
        </div>
        <div class="sidebar-nav-item" @click="$router.push('/discover/crawl')">
          <svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">
            <path d="M3 3 L6 3 L6 6 L3 6 Z"/>
            <path d="M8 3 L13 3"/>
            <path d="M8 5.5 L13 5.5"/>
            <path d="M3 9 L6 9 L6 13 L3 13 Z"/>
            <path d="M8 9 L13 9"/>
            <path d="M8 11.5 L11 11.5"/>
          </svg>
          <span>数据采集</span>
        </div>
        <div class="sidebar-nav-item" @click="$router.push('/profile')">
          <svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="8" cy="5" r="3"/>
            <path d="M2 14 Q2 10 8 10 Q14 10 14 14"/>
          </svg>
          <span>个人中心</span>
        </div>
      </div>
    </aside>

    <!-- ── 主聊天区 ── -->
    <main class="chat-main">
      <!-- 顶栏 -->
      <header class="chat-header">
        <div class="header-left">
          <div class="header-logo-mark">
            <img src="/brand/aiyou-mark.png" alt="" />
          </div>
          <div class="header-title-group">
            <span class="header-title">行程规划工作台</span>
            <span class="header-subtitle">富文本方案 · 实时执行轨迹 · 结构化总览</span>
          </div>
        </div>
        <div class="header-right">
          <span class="header-status" :class="wsState">
            <span class="status-dot"></span>
            {{ wsStateLabel }}
          </span>
        </div>
      </header>

      <!-- 消息区域 -->
      <div class="messages" ref="messagesRef">
        <!-- 欢迎消息 -->
        <div v-if="messages.length === 0 && currentSessionId" class="welcome fade-in">
          <div class="welcome-topo">
            <!-- 装饰性路线 SVG -->
            <svg class="topo-lines" viewBox="0 0 600 200" fill="none" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid slice">
              <path d="M0 100 Q80 60, 150 90 T300 80 T450 100 T600 70" stroke="var(--journey-line-accent)" stroke-width="1.5" stroke-dasharray="6 4" fill="none" opacity="0.5"/>
              <path d="M0 140 Q100 110, 200 130 T400 120 T600 140" stroke="var(--journey-line-accent)" stroke-width="1" stroke-dasharray="4 6" fill="none" opacity="0.35"/>
              <path d="M0 60 Q120 40, 200 55 T350 45 T500 60 T600 40" stroke="rgba(232,116,42,0.12)" stroke-width="1" stroke-dasharray="3 5" fill="none" opacity="0.4"/>
              <circle cx="150" cy="90" r="3" fill="#234c5a" opacity="0.25"/>
              <circle cx="300" cy="80" r="3" fill="#668b68" opacity="0.2"/>
              <circle cx="450" cy="100" r="3" fill="#d97745" opacity="0.25"/>
            </svg>
          </div>
          <div class="welcome-content">
            <div class="welcome-badge">
              <svg viewBox="0 0 20 20" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round">
                <path d="M10 2 L12 7 L10 5.5 L8 7 Z"/>
                <circle cx="10" cy="12" r="7"/>
                <circle cx="10" cy="12" r="1.5" fill="currentColor" stroke="none"/>
              </svg>
              出发指挥中心
            </div>
            <h2>你好，旅行者</h2>
            <p class="welcome-desc">告诉我你的自驾计划，我来帮你规划完美行程。<br/>从路线导航到沿途风景，一站式搞定。</p>
            <div class="quick-prompts">
              <button class="prompt-chip" @click="usePrompt('我想从成都自驾去大理，5天时间，喜欢自然风光')">
                <span class="chip-route">成都 → 大理</span>
                <span class="chip-desc">5天 · 自然风光</span>
              </button>
              <button class="prompt-chip" @click="usePrompt('周末从北京出发，2天短途自驾，带小孩')">
                <span class="chip-route">北京周边</span>
                <span class="chip-desc">2天 · 亲子出行</span>
              </button>
              <button class="prompt-chip" @click="usePrompt('从上海到杭州再到千岛湖，3天行程，美食为主')">
                <span class="chip-route">上海 → 千岛湖</span>
                <span class="chip-desc">3天 · 美食之旅</span>
              </button>
              <button class="prompt-chip" @click="usePrompt('318川藏线自驾，15天行程，需要高海拔注意事项')">
                <span class="chip-route">318 川藏线</span>
                <span class="chip-desc">15天 · 极致穿越</span>
              </button>
            </div>
          </div>
        </div>

        <!-- 对话消息 -->
        <ChatBubble
          v-for="(msg, index) in messages"
          :key="msg.id"
          :role="msg.role"
          :content="msg.content"
          :trip-card="msg.trip_card"
          :tool-calls="msg.tool_calls"
          :streaming="streaming && index === messages.length - 1 && msg.role === 'assistant'"
        />

        <!-- 首个流事件到达前的规划状态 -->
        <div v-if="showStandalonePlanning" class="planning-placeholder">
          <img src="/brand/aiyou-mark.png" alt="" />
          <div class="planning-copy">
            <strong>正在理解你的出行需求</strong>
            <span>接下来会查询路线、地点与必要的实时信息</span>
          </div>
          <div class="streaming-dots"><span></span><span></span><span></span></div>
        </div>
      </div>

      <!-- 输入栏 -->
      <div class="input-bar">
        <div class="input-wrapper">
          <textarea
            v-model="inputText"
            class="chat-input"
            placeholder="描述你的自驾出行计划，例如「下周末从成都自驾去大理」..."
            rows="1"
            @keydown.enter.exact.prevent="sendMessage"
            @input="autoResize"
          ></textarea>
          <button
            class="send-btn"
            :class="{ active: canSend }"
            @click="sendMessage"
            :disabled="!canSend"
          >
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <line x1="22" y1="2" x2="11" y2="13"></line>
              <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
            </svg>
          </button>
        </div>
        <p class="input-hint">按 Enter 发送 · Shift+Enter 换行</p>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { chatApi } from '@/api'
import { createChatWs, type WsEvent } from '@/api/ws'
import type { ChatMessage, TripCard } from '@/types'
import ChatBubble from '@/components/ChatBubble.vue'

function buildToolDisplay(name: string, input?: Record<string, unknown>): { title: string; summary: string } {
  if (name === 'search_poi') {
    const keywords = String(input?.keywords || 'POI')
    const city = input?.city ? `（${String(input.city)}）` : ''
    return {
      title: `搜索${keywords}${city}`,
      summary: `正在检索 ${keywords}${city} 的相关地点与推荐结果。`,
    }
  }

  if (name === 'geocode') {
    const address = String(input?.address || '目标地址')
    return {
      title: `解析地址：${address}`,
      summary: `正在将"${address}"转换为可用于路线规划的坐标信息。`,
    }
  }

  if (name === 'get_route') {
    const origin = String(input?.origin || '起点')
    const destination = String(input?.destination || '终点')
    return {
      title: `规划路线：${origin} → ${destination}`,
      summary: `正在计算从 ${origin} 到 ${destination} 的驾车路线、距离与预计用时。`,
    }
  }

  if (name === 'get_weather') {
    const location = String(input?.location || '目的地')
    return {
      title: `查询天气：${location}`,
      summary: `正在获取 ${location} 的天气情况，用于优化出行安排。`,
    }
  }

  if (name === 'search_content_evidence') {
    const query = String(input?.query || '路线攻略')
    return {
      title: `检索攻略：${query}`,
      summary: '正在从已采集的文章、视频与公开来源中查找可参考的信息。',
    }
  }

  if (name === 'create_trip') {
    const tripName = String(input?.trip_name || '行程方案')
    return {
      title: `生成行程：${tripName}`,
      summary: `正在整理每日路线、住宿建议和景点安排，并生成最终行程。`,
    }
  }

  return {
    title: name,
    summary: '正在执行工具任务。',
  }
}

function parseStoredMessage(message: ChatMessage): ChatMessage {
  if (message.role !== 'assistant') return message

  try {
    const parsed = JSON.parse(message.content) as {
      text?: string
      tools?: Array<{ id?: string; name?: string; input?: Record<string, unknown> }>
    }

    if (parsed && (parsed.text !== undefined || Array.isArray(parsed.tools))) {
      const createTripTool = Array.isArray(parsed.tools)
        ? parsed.tools.find((tool) => tool.name === 'create_trip')
        : undefined

      return {
        ...message,
        content: parsed.text ?? '',
        trip_card: createTripTool?.input as TripCard | undefined,
        tool_calls: Array.isArray(parsed.tools)
          ? parsed.tools.map((tool) => {
              const name = tool.name || 'unknown'
              const display = buildToolDisplay(name, tool.input)
              return {
                call_id: tool.id,
                name,
                input: tool.input,
                status: 'done' as const,
                title: display.title,
                summary: display.summary,
                completed_at: message.created_at,
              }
            })
          : message.tool_calls,
      }
    }
  } catch {
    // ignore non-JSON content
  }

  return message
}

function getActiveAssistantMessage(): ChatMessage | undefined {
  const last = messages.value[messages.value.length - 1]
  return last && last.role === 'assistant' ? last : undefined
}

function isToolResultError(content?: string): boolean {
  if (!content) return false
  const normalized = content.trim().toLowerCase()
  return normalized.startsWith('error:')
    || normalized.startsWith('tool_error:')
    || /"status"\s*:\s*"error"/.test(normalized)
    || /"success"\s*:\s*false/.test(normalized)
}

// ── 状态 ──
const sessions = ref<{ id: string; title: string | null }[]>([])
const currentSessionId = ref('')
const messages = ref<ChatMessage[]>([])
const inputText = ref('')
const streaming = ref(false)
const messagesRef = ref<HTMLElement | null>(null)

// WebSocket 管理
let socket: WebSocket | null = null
let wsReady = false
const pendingQueue: string[] = []        // 等待 WS open 后发送的消息队列
let connecting = false                    // 防止重复 connect

// ── 计算属性 ──
const canSend = computed(() => inputText.value.trim().length > 0 && !streaming.value)
const showStandalonePlanning = computed(() => {
  if (!streaming.value) return false
  return messages.value[messages.value.length - 1]?.role !== 'assistant'
})

const wsState = computed(() => {
  if (streaming.value) return 'streaming'
  if (!currentSessionId.value) return 'idle'
  if (wsReady) return 'online'
  if (connecting) return 'connecting'
  return 'offline'
})

const wsStateLabel = computed(() => {
  const map: Record<string, string> = {
    streaming: '响应中...',
    online: '在线',
    connecting: '连接中...',
    offline: '等待连接',
    idle: '选择或新建对话',
  }
  return map[wsState.value] || ''
})

// ── 生命周期 ──
onMounted(async () => {
  try {
    const { data } = await chatApi.listSessions()
    // 兼容后端返回数组或分页对象
    sessions.value = Array.isArray(data) ? data : (data as any)?.items || []
  } catch (e) {
    console.error('Failed to load sessions:', e)
  }
})

onBeforeUnmount(() => {
  closeWs()
})

// ── 会话管理 ──
async function handleNewSession() {
  try {
    const { data } = await chatApi.createSession({
      agent_type: 'planner',
      title: undefined,
    })
    sessions.value.unshift(data)
    await selectSession(data.id)
  } catch (e) {
    console.error('Failed to create session:', e)
  }
}

async function selectSession(id: string) {
  if (currentSessionId.value === id && wsReady) return

  currentSessionId.value = id

  // 加载历史消息
  try {
    const { data } = await chatApi.getMessages(id)
    messages.value = Array.isArray(data) ? data.map((msg) => parseStoredMessage(msg)) : []
  } catch (e) {
    messages.value = []
    console.error('Failed to load messages:', e)
  }

  scrollToBottom()
  connectWs(id)
}

async function handleDeleteSession(id: string) {
  try {
    await chatApi.deleteSession(id)
    sessions.value = sessions.value.filter(s => s.id !== id)

    // 如果删除的是当前会话，清空消息区
    if (currentSessionId.value === id) {
      closeWs()
      currentSessionId.value = ''
      messages.value = []
    }
  } catch (e) {
    console.error('Failed to delete session:', e)
  }
}

// ── WebSocket ──
function connectWs(sessionId: string) {
  if (connecting) return

  // 关闭旧连接
  closeWs()

  connecting = true
  wsReady = false

  socket = createChatWs(sessionId)

  socket.onopen = () => {
    connecting = false
    wsReady = true
    console.log('[WS] connected, session:', sessionId)

    // 刷新队列中的消息
    while (pendingQueue.length > 0) {
      const msg = pendingQueue.shift()!
      doSend(msg)
    }
  }

  socket.onmessage = (event) => {
    try {
      const e: WsEvent = JSON.parse(event.data)

      if (e.type === 'run_started' || e.type === 'step_started' || e.type === 'step_completed') {
        // Harness 生命周期事件仅用于关联和回放，不创建可见消息。
      } else if (e.type === 'text_delta' && e.content) {
        // 追加文本到最后一条 assistant 消息
        const last = getActiveAssistantMessage()
        if (last && last.role === 'assistant') {
          last.content += e.content
        } else {
          messages.value.push({
            id: `stream-${Date.now()}`,
            role: 'assistant',
            content: e.content,
            created_at: new Date().toISOString(),
          })
        }
      } else if (e.type === 'tool_call') {
        // 工具调用开始 — 创建/更新 assistant 消息
        let last = getActiveAssistantMessage()
        if (!last || last.role !== 'assistant') {
          last = {
            id: `tool-${Date.now()}`,
            role: 'assistant',
            content: '',
            tool_calls: [],
            created_at: new Date().toISOString(),
          }
          messages.value.push(last)
        }
        if (!last.tool_calls) last.tool_calls = []
        const display = buildToolDisplay(e.name || 'unknown', e.input)
        last.tool_calls.push({
          call_id: e.call_id,
          name: e.name || 'unknown',
          input: e.input,
          status: 'running',
          title: display.title,
          summary: display.summary,
          started_at: new Date().toISOString(),
        })
      } else if (e.type === 'tool_result') {
        // 工具调用完成 — 更新状态
        const last = getActiveAssistantMessage()
        if (last?.tool_calls) {
          const tc = last.tool_calls.find(t => e.call_id && t.call_id === e.call_id)
            || last.tool_calls.find(t => t.status === 'running')
          if (tc) {
            tc.status = isToolResultError(e.content) ? 'error' : 'done'
            tc.result = e.content
            tc.completed_at = new Date().toISOString()
          }
        }
      } else if (e.type === 'trip_card') {
        // 行程卡片 — 追加到最后一条 assistant 消息
        const last = getActiveAssistantMessage()
        if (last && last.role === 'assistant') {
          last.trip_card = e.trip_data as TripCard
        } else {
          messages.value.push({
            id: `trip-${Date.now()}`,
            role: 'assistant',
            content: '',
            trip_card: e.trip_data as TripCard,
            created_at: new Date().toISOString(),
          })
        }
      } else if (e.type === 'done') {
        streaming.value = false
      } else if (e.type === 'error') {
        streaming.value = false
        const last = getActiveAssistantMessage()
        last?.tool_calls?.filter(tool => tool.status === 'running').forEach((tool) => {
          tool.status = 'error'
          tool.result = e.content
          tool.completed_at = new Date().toISOString()
        })
        console.error('[WS] server error:', e.content)
      }

      scrollToBottom()
    } catch (err) {
      console.error('[WS] parse error:', err)
    }
  }

  socket.onerror = (err) => {
    console.error('[WS] error:', err)
    connecting = false
    wsReady = false
    streaming.value = false
  }

  socket.onclose = () => {
    console.log('[WS] closed')
    connecting = false
    wsReady = false
    if (socket === null) return // 主动关闭的
  }
}

function closeWs() {
  if (socket) {
    const old = socket
    socket = null
    wsReady = false
    old.onopen = null
    old.onmessage = null
    old.onerror = null
    old.onclose = null
    if (old.readyState === WebSocket.OPEN || old.readyState === WebSocket.CONNECTING) {
      old.close()
    }
  }
}

function doSend(text: string) {
  if (!socket || socket.readyState !== WebSocket.OPEN) {
    console.warn('[WS] not open, queuing message')
    pendingQueue.push(text)
    return
  }
  socket.send(JSON.stringify({ type: 'message', content: text }))
  streaming.value = true
}

// ── 发送消息 ──
async function sendMessage() {
  const text = inputText.value.trim()
  if (!text || streaming.value) return

  // 清空输入框（立刻反馈）
  inputText.value = ''
  resetTextareaHeight()

  // 如果没有会话，先创建
  if (!currentSessionId.value) {
    // 先把用户消息显示在界面
    messages.value.push({
      id: `user-${Date.now()}`,
      role: 'user',
      content: text,
      created_at: new Date().toISOString(),
    })
    scrollToBottom()

    // 创建会话 → 连接 WS → 发送消息
    pendingQueue.push(text)
    await handleNewSession()  // handleNewSession 内部会调 selectSession → connectWs
    return
  }

  // 显示用户消息
  messages.value.push({
    id: `user-${Date.now()}`,
    role: 'user',
    content: text,
    created_at: new Date().toISOString(),
  })
  scrollToBottom()

  // 发送到 WS
  if (wsReady) {
    doSend(text)
  } else {
    // WS 还没连上，放入队列，等 onopen 自动发送
    pendingQueue.push(text)
    if (!connecting) {
      connectWs(currentSessionId.value)
    }
  }
}

function usePrompt(text: string) {
  inputText.value = text
  sendMessage()
}

// ── 工具函数 ──
function autoResize(e: Event) {
  const el = e.target as HTMLTextAreaElement
  el.style.height = 'auto'
  el.style.height = Math.min(el.scrollHeight, 120) + 'px'
}

function resetTextareaHeight() {
  const ta = document.querySelector('.chat-input') as HTMLTextAreaElement
  if (ta) ta.style.height = 'auto'
}

function scrollToBottom() {
  nextTick(() => {
    if (messagesRef.value) {
      messagesRef.value.scrollTop = messagesRef.value.scrollHeight
    }
  })
}
</script>

<style scoped>
.chat-layout {
  display: flex;
  height: 100vh;
  background: var(--color-bg);
}

/* ── 侧边栏：深海夜航 ── */
.sidebar {
  width: 272px;
  min-width: 272px;
  background: var(--sidebar-bg-grad);
  display: flex;
  flex-direction: column;
  color: var(--sidebar-text);
  box-shadow: var(--shadow-sidebar);
  position: relative;
  z-index: 10;
}

/* 微妙的顶部装饰线 */
.sidebar::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 2px;
  background: linear-gradient(90deg, var(--color-accent), var(--color-secondary), var(--color-primary));
  opacity: 0.6;
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 22px 18px 14px;
}
.sidebar-logo {
  width: 34px;
  height: 34px;
  flex-shrink: 0;
}
.sidebar-logo svg {
  width: 100%;
  height: 100%;
}
.sidebar-brand-text {
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.sidebar-title {
  font-size: 17px;
  font-weight: 700;
  color: #fff;
  letter-spacing: 3px;
  line-height: 1.2;
}
.sidebar-subtitle {
  font-size: 10px;
  color: var(--sidebar-text);
  letter-spacing: 1px;
  opacity: 0.7;
}

.new-chat-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 4px 14px 18px;
  padding: 10px 14px;
  background: rgba(58, 123, 213, 0.12);
  border: 1px solid rgba(58, 123, 213, 0.22);
  border-radius: var(--radius-sm);
  color: #6ba3e0;
  font-size: 13px;
  cursor: pointer;
  transition: var(--transition);
  font-family: inherit;
}
.new-chat-btn:hover {
  background: rgba(58, 123, 213, 0.2);
  border-color: rgba(58, 123, 213, 0.35);
  color: #8dbdef;
}

.session-list {
  flex: 1;
  overflow-y: auto;
  padding: 0 8px;
}
.session-section-title {
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 1.5px;
  color: #4a6280;
  padding: 8px 12px 6px;
  font-weight: 600;
}
.session-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 12px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  margin-bottom: 1px;
  transition: var(--transition-fast);
  font-size: var(--text-sm);
  position: relative;
  color: var(--sidebar-text);
}
.session-item:hover {
  background: var(--sidebar-hover);
}
.session-item.active {
  background: var(--sidebar-active);
  color: var(--sidebar-text-active);
}
.session-item.active::before {
  content: '';
  position: absolute;
  left: 0;
  top: 50%;
  transform: translateY(-50%);
  width: 3px;
  height: 16px;
  border-radius: 0 2px 2px 0;
  background: #3a7bd5;
}
.session-icon {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  color: #5a7ea3;
}
.session-item.active .session-icon {
  color: #8dbdef;
}
.session-text {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.session-delete {
  display: none;
  width: 20px;
  height: 20px;
  border-radius: var(--radius-xs);
  border: none;
  background: rgba(255, 255, 255, 0.06);
  color: #7b95b5;
  font-size: 13px;
  cursor: pointer;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: var(--transition-fast);
  font-family: inherit;
}
.session-item:hover .session-delete {
  display: flex;
}
.session-delete:hover {
  background: rgba(239, 68, 68, 0.25);
  color: #fca5a5;
}
.session-empty {
  padding: 24px 12px;
  font-size: var(--text-sm);
  color: #4a6280;
  text-align: center;
  line-height: 1.6;
}

.sidebar-bottom {
  border-top: 1px solid var(--sidebar-divider);
  padding: 6px 8px 10px;
}
.sidebar-nav-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 12px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  font-size: var(--text-sm);
  transition: var(--transition-fast);
  color: var(--sidebar-text);
}
.sidebar-nav-item:hover {
  background: var(--sidebar-hover);
  color: var(--sidebar-text-active);
}

/* ── 主聊天区 ── */
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  background: var(--color-bg);
}

.chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 28px;
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border-subtle);
  box-shadow: 0 1px 3px rgba(28, 42, 58, 0.03);
}
.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
}
.header-logo-mark {
  width: 34px;
  height: 34px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--color-primary-ghost);
  border-radius: var(--radius-sm);
}
.header-title-group {
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.header-title {
  font-size: var(--text-base);
  font-weight: 600;
  color: var(--color-text);
  line-height: 1.3;
}
.header-subtitle {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  letter-spacing: 0.5px;
}
.header-status {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: var(--text-sm);
  color: var(--color-text-muted);
  padding: 5px 12px;
  border-radius: 20px;
  background: var(--color-surface-warm);
  border: 1px solid var(--color-border-subtle);
}
.status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--color-text-muted);
}
.header-status.online {
  color: #0d8050;
  background: rgba(13, 128, 80, 0.06);
  border-color: rgba(13, 128, 80, 0.12);
}
.header-status.online .status-dot {
  background: #0d8050;
  box-shadow: 0 0 4px rgba(13, 128, 80, 0.4);
}
.header-status.streaming {
  color: var(--color-primary);
  background: var(--color-primary-ghost);
  border-color: rgba(21, 83, 168, 0.12);
}
.header-status.streaming .status-dot {
  background: var(--color-primary);
  animation: pulse 1.4s ease-in-out infinite;
}
.header-status.connecting {
  color: #b07008;
  background: rgba(176, 112, 8, 0.06);
  border-color: rgba(176, 112, 8, 0.12);
}
.header-status.connecting .status-dot {
  background: #b07008;
}

/* ── 消息区域 ── */
.messages {
  flex: 1;
  overflow-y: auto;
  padding: 28px 32px;
  background:
    radial-gradient(ellipse at 15% 85%, rgba(21, 83, 168, 0.025) 0%, transparent 55%),
    radial-gradient(ellipse at 85% 15%, rgba(232, 116, 42, 0.02) 0%, transparent 55%),
    var(--color-bg);
}

/* ── 欢迎区：出发指挥中心 ── */
.welcome {
  position: relative;
  max-width: 580px;
  margin: 0 auto;
  padding: 0;
  text-align: center;
}

.welcome-topo {
  position: relative;
  height: 120px;
  margin-bottom: -8px;
  overflow: hidden;
  border-radius: var(--radius-lg) var(--radius-lg) 0 0;
}
.topo-lines {
  width: 100%;
  height: 100%;
  opacity: 0;
  animation: fadeIn 1s ease 0.2s forwards;
}

.welcome-content {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-md);
  padding: 32px 36px 36px;
  border: 1px solid var(--color-border-subtle);
}

.welcome-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: var(--text-xs);
  font-weight: 600;
  color: var(--color-primary);
  letter-spacing: 0.5px;
  padding: 5px 12px;
  background: var(--color-primary-ghost);
  border-radius: 20px;
  margin-bottom: 20px;
}

.welcome h2 {
  font-size: var(--text-3xl);
  font-weight: 700;
  color: var(--color-text);
  margin: 0 0 10px;
  letter-spacing: 1px;
  line-height: var(--leading-tight);
}

.welcome-desc {
  font-size: var(--text-base);
  color: var(--color-text-secondary);
  margin: 0 0 28px;
  line-height: var(--leading-relaxed);
}

.quick-prompts {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.prompt-chip {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 3px;
  padding: 12px 14px;
  border-radius: var(--radius-md);
  border: 1px solid var(--color-border);
  background: var(--color-surface-warm);
  font-size: var(--text-body);
  color: var(--color-text);
  cursor: pointer;
  transition: var(--transition);
  text-align: left;
  font-family: inherit;
}
.prompt-chip:hover {
  border-color: var(--color-primary);
  background: var(--color-primary-ghost);
  box-shadow: var(--shadow-sm);
  transform: translateY(-1px);
}
.prompt-chip:active {
  transform: translateY(0);
}
.chip-route {
  font-weight: 600;
  font-size: var(--text-body);
  color: var(--color-text);
  line-height: 1.3;
}
.prompt-chip:hover .chip-route {
  color: var(--color-primary);
}
.chip-desc {
  font-size: var(--text-sm);
  color: var(--color-text-muted);
  line-height: 1.3;
}

/* ── 首个流事件前的规划状态 ── */
.planning-placeholder {
  display: flex;
  width: min(100%, 920px);
  align-items: center;
  gap: 11px;
  margin: 0 auto 24px;
  padding: 12px 14px;
  border: 1px solid var(--color-border-subtle);
  border-radius: 15px;
  background: rgba(251, 250, 246, 0.75);
}
.planning-placeholder img {
  width: 32px;
  height: 32px;
  border-radius: 10px;
}
.planning-copy {
  display: flex;
  min-width: 0;
  flex: 1;
  flex-direction: column;
  gap: 2px;
}
.planning-copy strong { color: var(--color-text); font-size: 12.5px; }
.planning-copy span { color: var(--color-text-muted); font-size: 11px; }
.planning-placeholder .streaming-dots {
  flex: 0 0 auto;
}
.streaming-dots {
  display: flex;
  gap: 4px;
}
.streaming-dots span {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--color-primary);
  animation: pulse 1.4s ease-in-out infinite;
}
.streaming-dots span:nth-child(2) { animation-delay: 0.2s; }
.streaming-dots span:nth-child(3) { animation-delay: 0.4s; }
/* ── 输入栏 ── */
.input-bar {
  padding: 14px 28px 18px;
  background: var(--color-surface);
  border-top: 1px solid var(--color-border-subtle);
}
.input-wrapper {
  display: flex;
  width: min(100%, 920px);
  margin: 0 auto;
  align-items: flex-end;
  gap: 8px;
  background: var(--color-surface-warm);
  border-radius: var(--radius-md);
  padding: 8px 8px 8px 18px;
  border: 1.5px solid var(--color-border);
  transition: border-color 0.2s, box-shadow 0.2s;
}
.input-wrapper:focus-within {
  border-color: var(--color-primary);
  box-shadow: 0 0 0 3px var(--color-primary-ghost);
}
.chat-input {
  flex: 1;
  border: none;
  outline: none;
  background: transparent;
  font-size: var(--text-body);
  line-height: var(--leading-normal);
  resize: none;
  max-height: 120px;
  font-family: inherit;
  color: var(--color-text);
}
.chat-input::placeholder {
  color: var(--color-text-muted);
}
.send-btn {
  width: 38px;
  height: 38px;
  border-radius: var(--radius-sm);
  border: none;
  background: var(--color-border);
  color: var(--color-text-muted);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: var(--transition);
}
.send-btn.active {
  background: var(--color-primary);
  color: #fff;
  box-shadow: 0 2px 8px rgba(21, 83, 168, 0.3);
}
.send-btn.active:hover {
  background: var(--color-primary-light);
  box-shadow: 0 4px 12px rgba(21, 83, 168, 0.35);
}
.input-hint {
  width: min(100%, 920px);
  margin: 6px auto 0;
  padding-left: 4px;
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  letter-spacing: 0.2px;
}

/* ── 响应式 ── */
@media (max-width: 768px) {
  .sidebar {
    width: 0;
    min-width: 0;
    overflow: hidden;
  }
  .quick-prompts {
    grid-template-columns: 1fr;
  }
  .messages {
    padding: 20px 16px;
  }
  .chat-header {
    padding: 12px 16px;
  }
  .input-bar {
    padding: 12px 16px 16px;
  }
}

/* ── Brand v0: quiet, open travel workspace ── */
.sidebar {
  width: 256px;
  min-width: 256px;
  background: var(--sidebar-bg-grad);
  box-shadow: var(--shadow-sidebar);
}
.sidebar::before {
  display: none;
}
.sidebar-brand {
  gap: 12px;
  padding: 24px 20px 18px;
}
.sidebar-logo {
  width: 40px;
  height: 40px;
  object-fit: cover;
  border-radius: 12px;
  box-shadow: 0 4px 14px rgba(14, 38, 44, 0.18);
}
.sidebar-title {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 19px;
  font-weight: 650;
  letter-spacing: 0.18em;
}
.sidebar-subtitle {
  font-size: 10px;
  color: #b9cbc8;
  letter-spacing: 0.12em;
  opacity: 0.78;
}
.new-chat-btn {
  min-height: 42px;
  margin: 2px 14px 20px;
  padding: 10px 14px;
  background: rgba(255, 255, 255, 0.09);
  border-color: rgba(255, 255, 255, 0.12);
  border-radius: 12px;
  color: #f6f4ed;
}
.new-chat-btn:hover {
  background: rgba(255, 255, 255, 0.15);
  border-color: rgba(255, 255, 255, 0.18);
  color: #fff;
  transform: translateY(-1px);
}
.session-section-title {
  color: #86a39f;
  letter-spacing: 0.12em;
}
.session-item {
  min-height: 40px;
  margin-bottom: 3px;
  padding: 9px 12px;
  border-radius: 11px;
}
.session-item.active::before {
  left: 6px;
  width: 2px;
  height: 14px;
  border-radius: 999px;
  background: #a7c5a9;
}
.chat-main {
  background:
    radial-gradient(circle at 92% 8%, rgba(102, 139, 104, 0.09), transparent 30%),
    var(--color-bg);
}
.chat-header {
  min-height: 72px;
  padding: 14px 32px;
  background: rgba(251, 250, 246, 0.88);
  border-bottom-color: rgba(221, 216, 205, 0.72);
  box-shadow: none;
  backdrop-filter: blur(16px);
}
.header-logo-mark {
  width: 38px;
  height: 38px;
  border-radius: 11px;
  overflow: hidden;
  background: var(--color-surface);
  border: 1px solid var(--color-border-subtle);
}
.header-logo-mark img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.header-title {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  color: var(--color-text);
  letter-spacing: 0.02em;
}
.messages {
  padding-top: 32px;
  padding-bottom: 32px;
}
.welcome-content {
  max-width: 720px;
}
.welcome-content h2 {
  font-size: clamp(30px, 4vw, 44px);
  font-weight: 600;
  color: var(--color-text);
  letter-spacing: -0.03em;
}
.welcome-badge {
  color: var(--color-secondary);
  background: var(--color-secondary-ghost);
  border-color: rgba(102, 139, 104, 0.18);
}
.prompt-chip {
  min-height: 76px;
  padding: 16px 18px;
  background: rgba(251, 250, 246, 0.86);
  border-color: var(--color-border-subtle);
  border-radius: 16px;
  box-shadow: none;
}
.prompt-chip:hover {
  border-color: rgba(102, 139, 104, 0.5);
  background: var(--color-surface);
  transform: translateY(-2px);
  box-shadow: var(--shadow-md);
}
.input-bar {
  background: linear-gradient(180deg, rgba(245, 241, 232, 0), var(--color-bg) 24%);
}
.input-wrapper {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: 18px;
  box-shadow: 0 12px 34px rgba(24, 34, 28, 0.07);
}
.input-wrapper:focus-within {
  border-color: rgba(35, 76, 90, 0.55);
  box-shadow: 0 14px 38px rgba(35, 76, 90, 0.10);
}
.send-btn.active {
  background: var(--color-primary);
  box-shadow: none;
}
.send-btn.active:hover {
  background: var(--color-primary-light);
  box-shadow: none;
  transform: translateY(-1px);
}
</style>
