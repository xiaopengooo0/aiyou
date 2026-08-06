<template>
  <article class="chat-bubble" :class="role">
    <div class="avatar" aria-hidden="true">
      <span v-if="role === 'user'" class="avatar-user">你</span>
      <span v-else class="avatar-ai">
        <img src="/brand/aiyou-mark.png" alt="" />
      </span>
    </div>

    <div class="message-column">
      <div class="message-author">{{ authorLabel }}</div>

      <ExecutionTrace
        v-if="role === 'assistant' && (toolCalls?.length || streaming)"
        :tool-calls="toolCalls || []"
        :active="streaming"
        :has-output="Boolean(content || tripCard)"
      />

      <div v-if="content" class="bubble-content">
        <RichMessageContent :content="content" :tone="role === 'user' ? 'inverted' : 'default'" />
      </div>

      <TripCardView v-if="tripCard" :card="tripCard" />
    </div>
  </article>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { TripCard, ToolCallInfo } from '@/types'
import ExecutionTrace from './ExecutionTrace.vue'
import RichMessageContent from './RichMessageContent.vue'
import TripCardView from './TripCardView.vue'

const props = defineProps<{
  role: 'user' | 'assistant' | 'system'
  content: string
  tripCard?: TripCard
  toolCalls?: ToolCallInfo[]
  streaming?: boolean
}>()

const authorLabel = computed(() => {
  if (props.role === 'user') return '你'
  if (props.role === 'system') return '系统消息'
  return '爱游规划师'
})
</script>

<style scoped>
.chat-bubble {
  display: flex;
  gap: 12px;
  width: min(100%, 920px);
  margin: 0 auto 26px;
  animation: message-in 0.28s ease;
}
.chat-bubble.user {
  flex-direction: row-reverse;
}
.avatar {
  display: flex;
  width: 36px;
  height: 36px;
  flex: 0 0 36px;
  align-items: center;
  justify-content: center;
}
.avatar-user {
  display: grid;
  width: 32px;
  height: 32px;
  place-items: center;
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
  border: 1px solid var(--color-border-subtle);
  border-radius: 11px;
}
.message-column {
  display: flex;
  width: min(100%, 760px);
  min-width: 0;
  flex-direction: column;
  align-items: flex-start;
  gap: 9px;
}
.user .message-column { align-items: flex-end; }
.message-author {
  padding: 0 4px;
  color: var(--color-text-muted);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.04em;
}
.bubble-content {
  width: fit-content;
  min-width: 52px;
  max-width: 100%;
  padding: 13px 16px;
  border: 1px solid var(--color-border-subtle);
  border-radius: 5px 17px 17px 17px;
  background: var(--color-surface);
  color: var(--color-text);
  box-shadow: 0 8px 24px rgba(24, 34, 28, 0.035);
}
.user .bubble-content {
  border-color: transparent;
  border-radius: 17px 5px 17px 17px;
  background: var(--color-primary);
  color: #fff;
  box-shadow: none;
}
.system .bubble-content {
  background: var(--color-surface-muted);
  color: var(--color-text-secondary);
}

@keyframes message-in {
  from { opacity: 0; transform: translateY(5px); }
  to { opacity: 1; transform: translateY(0); }
}

@media (max-width: 640px) {
  .chat-bubble { gap: 8px; margin-bottom: 20px; }
  .avatar { width: 30px; height: 30px; flex-basis: 30px; }
  .avatar-ai img, .avatar-user { width: 29px; height: 29px; border-radius: 9px; }
  .message-column { width: calc(100% - 38px); }
  .bubble-content { padding: 11px 13px; }
}
</style>
