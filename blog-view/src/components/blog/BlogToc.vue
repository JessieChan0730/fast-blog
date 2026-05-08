<script setup lang="ts">
import { useToc } from '@/composables/useToc'

withDefaults(
  defineProps<{
    title?: string
  }>(),
  { title: '文章目录' },
)

const { items, activeId, build, clear } = useToc()

defineExpose({ build, clear })
</script>

<template>
  <nav v-if="items.length" class="text-sm">
    <h3 class="mb-4 text-xs font-bold text-fg">
      {{ title }}
    </h3>
    <ul class="space-y-1.5">
      <li v-for="i in items" :key="i.id">
        <a
          :href="`#${i.id}`"
          class="block rounded-md py-1 pr-2 text-sm transition-colors"
          :class="[
            i.level === 3 ? 'pl-7' : 'pl-3',
            activeId === i.id
              ? 'font-semibold text-fg'
              : 'text-fg-muted hover:text-fg',
          ]"
        >
          {{ i.text }}
        </a>
      </li>
    </ul>
  </nav>
</template>
