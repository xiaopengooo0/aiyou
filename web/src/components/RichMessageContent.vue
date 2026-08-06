<template>
  <div class="rich-content" :class="tone" v-html="renderedContent"></div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { renderRichContent } from '@/utils/renderRichContent'

const props = withDefaults(defineProps<{
  content: string
  tone?: 'default' | 'inverted'
}>(), {
  tone: 'default',
})

const renderedContent = computed(() => renderRichContent(props.content))
</script>

<style scoped>
.rich-content {
  min-width: 0;
  color: inherit;
  font-size: 14px;
  line-height: 1.78;
  overflow-wrap: anywhere;
}

.rich-content :deep(> :first-child) { margin-top: 0; }
.rich-content :deep(> :last-child) { margin-bottom: 0; }
.rich-content :deep(p) { margin: 0 0 0.75em; }
.rich-content :deep(h1),
.rich-content :deep(h2),
.rich-content :deep(h3),
.rich-content :deep(h4),
.rich-content :deep(h5),
.rich-content :deep(h6) {
  margin: 1.25em 0 0.55em;
  color: var(--color-text);
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-weight: 650;
  line-height: 1.35;
  letter-spacing: -0.015em;
}
.rich-content :deep(h1) { font-size: 1.55em; }
.rich-content :deep(h2) { font-size: 1.3em; }
.rich-content :deep(h3) { font-size: 1.14em; }
.rich-content :deep(h4),
.rich-content :deep(h5),
.rich-content :deep(h6) { font-size: 1em; }
.rich-content :deep(strong) { color: var(--color-text); font-weight: 650; }
.rich-content :deep(ul),
.rich-content :deep(ol) { margin: 0.6em 0 0.85em; padding-left: 1.5em; }
.rich-content :deep(li) { margin: 0.28em 0; padding-left: 0.12em; }
.rich-content :deep(li::marker) { color: var(--color-secondary); }
.rich-content :deep(blockquote) {
  margin: 0.9em 0;
  padding: 0.75em 1em;
  border-left: 3px solid var(--color-secondary);
  border-radius: 0 12px 12px 0;
  background: var(--color-secondary-ghost);
  color: var(--color-text-secondary);
}
.rich-content :deep(blockquote p:last-child) { margin-bottom: 0; }
.rich-content :deep(a) {
  color: var(--color-primary);
  text-decoration: underline;
  text-decoration-color: rgba(35, 76, 90, 0.28);
  text-underline-offset: 3px;
}
.rich-content :deep(a:hover) { text-decoration-color: currentColor; }
.rich-content :deep(hr) {
  margin: 1.1em 0;
  border: 0;
  border-top: 1px solid var(--color-border-subtle);
}
.rich-content :deep(code) {
  padding: 0.12em 0.38em;
  border-radius: 5px;
  background: rgba(35, 76, 90, 0.08);
  color: #9a4b32;
  font-family: 'Cascadia Code', Consolas, monospace;
  font-size: 0.9em;
}
.rich-content :deep(pre) {
  margin: 0.9em 0;
  padding: 15px 17px;
  overflow-x: auto;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 13px;
  background: #1f3438;
  color: #e8efec;
  line-height: 1.6;
}
.rich-content :deep(pre code) {
  padding: 0;
  background: transparent;
  color: inherit;
  font-size: 12.5px;
}
.rich-content :deep(table) {
  width: 100%;
  margin: 0.9em 0;
  border-spacing: 0;
  border-collapse: separate;
  overflow: hidden;
  border: 1px solid var(--color-border-subtle);
  border-radius: 12px;
  font-size: 12.5px;
}
.rich-content :deep(th),
.rich-content :deep(td) {
  padding: 9px 11px;
  border-right: 1px solid var(--color-border-subtle);
  border-bottom: 1px solid var(--color-border-subtle);
  text-align: left;
  vertical-align: top;
}
.rich-content :deep(th) { background: var(--color-surface-muted); color: var(--color-text); }
.rich-content :deep(tr:last-child td) { border-bottom: 0; }
.rich-content :deep(th:last-child),
.rich-content :deep(td:last-child) { border-right: 0; }
.rich-content :deep(img) {
  display: block;
  max-width: 100%;
  height: auto;
  margin: 0.9em 0;
  border-radius: 14px;
  border: 1px solid var(--color-border-subtle);
}
.rich-content :deep(details) {
  margin: 0.8em 0;
  padding: 10px 12px;
  border: 1px solid var(--color-border-subtle);
  border-radius: 12px;
  background: var(--color-surface-muted);
}
.rich-content :deep(summary) { cursor: pointer; color: var(--color-text); font-weight: 600; }

/* Safe raw HTML can use these layout primitives for embedded summaries. */
.rich-content :deep(.overview-grid),
.rich-content :deep(.card-grid) {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
  gap: 10px;
  margin: 0.8em 0;
}
.rich-content :deep(.overview-card),
.rich-content :deep(.info-card) {
  padding: 12px 14px;
  border: 1px solid var(--color-border-subtle);
  border-radius: 13px;
  background: var(--color-surface-muted);
}

.rich-content.inverted :deep(h1),
.rich-content.inverted :deep(h2),
.rich-content.inverted :deep(h3),
.rich-content.inverted :deep(h4),
.rich-content.inverted :deep(strong),
.rich-content.inverted :deep(a) { color: inherit; }
.rich-content.inverted :deep(code) { background: rgba(255, 255, 255, 0.13); color: inherit; }

@media (max-width: 640px) {
  .rich-content :deep(table) { display: block; overflow-x: auto; white-space: nowrap; }
}
</style>
