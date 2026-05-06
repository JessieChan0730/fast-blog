<script setup lang="ts">
import { useTranslation } from 'i18next-vue'

interface PhotoCategory {
  id: string
  labelKey: string
}

defineProps<{ categories: PhotoCategory[]; modelValue: string | null }>()
defineEmits<{ 'update:modelValue': [v: string | null] }>()

const { t } = useTranslation()
</script>

<template>
  <div class="flex flex-wrap items-center gap-2">
    <button
      type="button"
      class="h-8 rounded-full px-4 text-xs transition-colors"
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
      class="h-8 rounded-full px-4 text-xs transition-colors"
      :class="
        modelValue === c.id
          ? 'bg-fg text-bg ring-1 ring-fg'
          : 'bg-bg text-fg-muted ring-1 ring-border hover:text-fg hover:ring-fg/30'
      "
      @click="$emit('update:modelValue', c.id)"
    >
      {{ t(c.labelKey) }}
    </button>
  </div>
</template>
