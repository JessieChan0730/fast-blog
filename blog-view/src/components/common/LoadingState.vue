<script setup lang="ts">
interface Props {
  text?: string
  size?: 'sm' | 'md' | 'lg'
}
withDefaults(defineProps<Props>(), { text: '加载中...', size: 'md' })
</script>

<template>
  <div class="flex flex-col items-center justify-center py-12 text-fg-muted">
    <span
      class="animate-spin rounded-full border-2 border-current border-t-transparent"
      :class="{
        'h-4 w-4': size === 'sm',
        'h-6 w-6': size === 'md',
        'h-9 w-9': size === 'lg',
      }"
      aria-hidden="true"
    />
    <p class="mt-3 text-xs">
      {{ text }}
    </p>
  </div>
</template>
