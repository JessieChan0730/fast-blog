<script setup lang="ts">
import { useTranslation } from 'i18next-vue'
import type { CategoryItem } from '@/types/category'

defineProps<{ categories: CategoryItem[]; modelValue: string | number | null }>()
defineEmits<{ 'update:modelValue': [v: string | number | null] }>()

const { t } = useTranslation()
</script>

<template>
  <div
    class="no-scrollbar flex min-w-0 flex-1 flex-nowrap items-center gap-2 overflow-x-auto py-px"
  >
    <button
      type="button"
      class="h-8 shrink-0 whitespace-nowrap rounded-full px-4 text-xs transition-colors"
      :class="
        modelValue === null
          ? 'bg-fg text-bg ring-1 ring-fg'
          : 'bg-bg text-fg-muted ring-1 ring-border hover:text-fg hover:ring-fg/30'
      "
      @click="$emit('update:modelValue', null)"
    >
      {{ t('photo.all') }}
    </button>
    <button
      v-for="c in categories"
      :key="c.id"
      type="button"
      class="h-8 shrink-0 whitespace-nowrap rounded-full px-4 text-xs transition-colors"
      :class="
        modelValue === c.id
          ? 'bg-fg text-bg ring-1 ring-fg'
          : 'bg-bg text-fg-muted ring-1 ring-border hover:text-fg hover:ring-fg/30'
      "
      @click="$emit('update:modelValue', c.id)"
    >
      <span>{{ c.name }}</span>
      <span v-if="typeof c.count === 'number'" class="ml-1 opacity-60">{{ c.count }}</span>
    </button>
  </div>
</template>
