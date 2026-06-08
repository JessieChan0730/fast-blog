<script setup lang="ts">
import { computed } from 'vue'
import { useTranslation } from 'i18next-vue'

interface Props {
  modelValue: number
  total: number
  pageSize?: number
  siblings?: number
}

const props = withDefaults(defineProps<Props>(), { pageSize: 10, siblings: 1 })
const emit = defineEmits<{ 'update:modelValue': [value: number] }>()
const { t } = useTranslation()

const totalPages = computed(() => Math.max(1, Math.ceil(props.total / props.pageSize)))

const pages = computed(() => {
  const cur = props.modelValue
  const last = totalPages.value
  const sib = props.siblings
  const range = new Set<number | string>([1, last, cur])
  for (let i = cur - sib; i <= cur + sib; i++) if (i > 1 && i < last) range.add(i)
  const sorted = [...range].filter((v): v is number => typeof v === 'number').sort((a, b) => a - b)
  const out: (number | string)[] = []
  let prev = 0
  for (const n of sorted) {
    if (n - prev > 1) out.push('…')
    out.push(n)
    prev = n
  }
  return out
})

function go(p: number) {
  if (p >= 1 && p <= totalPages.value && p !== props.modelValue) emit('update:modelValue', p)
}
</script>

<template>
  <nav class="flex items-center gap-3 text-sm" :aria-label="t('common.pagination')">
    <button
      class="inline-flex h-9 w-9 items-center justify-center rounded-lg text-fg-muted ring-1 ring-border transition-colors hover:bg-bg-subtle hover:text-fg hover:ring-fg/30 disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:bg-transparent disabled:hover:text-fg-muted disabled:hover:ring-border"
      :disabled="modelValue === 1"
      :aria-label="t('common.previousPage')"
      @click="go(modelValue - 1)"
    >
      <svg
        width="16"
        height="16"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.8"
        stroke-linecap="round"
        stroke-linejoin="round"
      >
        <path d="M15 6l-6 6 6 6" />
      </svg>
    </button>
    <template v-for="(p, i) in pages" :key="i">
      <button
        v-if="typeof p === 'number'"
        class="inline-flex h-9 min-w-9 items-center justify-center rounded-lg px-2 transition-colors"
        :class="p === modelValue ? 'bg-fg text-bg font-medium' : 'text-fg hover:bg-bg-subtle'"
        @click="go(p)"
      >
        {{ p }}
      </button>
      <span v-else class="inline-flex h-9 min-w-9 items-center justify-center px-1 text-fg-subtle">
        {{ p }}
      </span>
    </template>
    <button
      class="inline-flex h-9 w-9 items-center justify-center rounded-lg text-fg-muted ring-1 ring-border transition-colors hover:bg-bg-subtle hover:text-fg hover:ring-fg/30 disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:bg-transparent disabled:hover:text-fg-muted disabled:hover:ring-border"
      :disabled="modelValue === totalPages"
      :aria-label="t('common.nextPage')"
      @click="go(modelValue + 1)"
    >
      <svg
        width="16"
        height="16"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.8"
        stroke-linecap="round"
        stroke-linejoin="round"
      >
        <path d="M9 6l6 6-6 6" />
      </svg>
    </button>
  </nav>
</template>
