<script setup lang="ts">
interface Props {
  variant?: 'default' | 'soft' | 'outline'
  size?: 'sm' | 'md'
  clickable?: boolean
}

withDefaults(defineProps<Props>(), {
  variant: 'default',
  size: 'md',
  clickable: false,
})
</script>

<template>
  <span
    class="inline-flex items-center rounded-full transition-colors"
    :class="[
      size === 'sm' ? 'h-7 px-3 text-xs' : 'h-9 px-4 text-sm',
      variant === 'default' && 'bg-bg-elevated text-fg ring-1 ring-border',
      variant === 'soft' && 'bg-bg-subtle text-fg-muted',
      variant === 'outline' && 'ring-1 ring-border text-fg',
      clickable && 'cursor-pointer hover:bg-bg-subtle hover:ring-border/80',
    ]"
  >
    <slot />
  </span>
</template>
