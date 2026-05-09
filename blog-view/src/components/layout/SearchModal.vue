<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { onKeyStroke } from '@vueuse/core'

import BaseDialog from '@/components/common/BaseDialog.vue'
import { useAppStore } from '@/stores/app.store'

const app = useAppStore()
const open = computed({
  get: () => app.searchOpen,
  set: (v) => (v ? app.openSearch() : app.closeSearch()),
})

const keyword = ref('')
const inputRef = ref<HTMLInputElement | null>(null)

watch(open, async (v) => {
  if (v) {
    await nextTick()
    inputRef.value?.focus()
  } else {
    keyword.value = ''
  }
})

// ⌘K / Ctrl+K opens
onKeyStroke('k', (e) => {
  if (e.metaKey || e.ctrlKey) {
    e.preventDefault()
    app.openSearch()
  }
})
</script>

<template>
  <BaseDialog v-model="open" title="搜索博客" size="md" panel-class="!rounded-lg">
    <div
      class="flex items-center rounded-md bg-bg-subtle pl-3 focus-within:ring-2 focus-within:ring-fg/20"
    >
      <svg
        class="shrink-0 text-fg-subtle"
        width="16"
        height="16"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
      >
        <circle cx="11" cy="11" r="7" />
        <path d="M20 20l-3-3" stroke-linecap="round" />
      </svg>
      <input
        ref="inputRef"
        v-model="keyword"
        type="text"
        placeholder="输入关键词..."
        class="flex-1 bg-transparent py-3 pl-[5px] pr-4 text-sm text-fg placeholder:text-fg-subtle focus:outline-none"
      />
    </div>
    <p v-if="!keyword" class="mt-3 px-1 text-xs text-fg-subtle">
      提示：连接后端后，这里将显示实时搜索结果。
    </p>
    <p v-else class="mt-3 px-1 text-xs text-fg-subtle">即将连接搜索接口...</p>
  </BaseDialog>
</template>
