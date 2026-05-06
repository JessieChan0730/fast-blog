<script setup lang="ts">
import { computed } from 'vue'
import { renderMarkdown } from '@/utils/markdown'

const props = defineProps<{ source: string }>()
const html = computed(() => renderMarkdown(props.source ?? ''))
</script>

<template>
  <div
    class="markdown-body prose prose-zinc max-w-none dark:prose-invert"
    v-html="html"
  />
</template>
