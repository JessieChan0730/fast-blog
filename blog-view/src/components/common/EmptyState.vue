<script setup lang="ts">
import { useTranslation } from 'i18next-vue'

interface Props {
  title?: string
  description?: string
}
defineProps<Props>()

const { t } = useTranslation()
</script>

<template>
  <div class="flex flex-col items-center justify-center py-20 text-center">
    <div
      class="mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-bg-subtle text-fg-subtle"
    >
      <svg
        width="22"
        height="22"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.6"
      >
        <circle cx="12" cy="12" r="9" />
        <path d="M9 9h.01M15 9h.01M9 15c1-1 2-1.5 3-1.5s2 .5 3 1.5" stroke-linecap="round" />
      </svg>
    </div>
    <h3 class="text-sm font-medium text-fg">
      {{ title ?? t('common.emptyContent') }}
    </h3>
    <p v-if="description" class="mt-1 text-xs text-fg-muted">
      {{ description }}
    </p>
    <div class="mt-4">
      <slot />
    </div>
  </div>
</template>
