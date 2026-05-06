<script setup lang="ts">
import { computed } from 'vue'

interface Props {
  variant?: 'primary' | 'secondary' | 'ghost' | 'pill'
  size?: 'sm' | 'md' | 'lg'
  type?: 'button' | 'submit' | 'reset'
  disabled?: boolean
  block?: boolean
  loading?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  variant: 'primary',
  size: 'md',
  type: 'button',
  disabled: false,
  block: false,
  loading: false,
})

const classes = computed(() => {
  const base =
    'inline-flex items-center justify-center gap-1.5 rounded-full font-medium transition-all duration-200 disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fg/30'

  const sizes = {
    sm: 'h-8 px-3 text-xs',
    md: 'h-10 px-5 text-sm',
    lg: 'h-12 px-6 text-base',
  }[props.size]

  const variants = {
    primary: 'bg-fg text-bg hover:bg-fg/85 active:bg-fg/95 shadow-soft',
    secondary:
      'bg-bg-elevated text-fg ring-1 ring-border hover:bg-bg-subtle hover:ring-border/80',
    ghost: 'text-fg hover:bg-bg-subtle',
    pill:
      'bg-bg-subtle text-fg ring-1 ring-border/60 hover:ring-border hover:bg-bg-elevated',
  }[props.variant]

  return [base, sizes, variants, props.block ? 'w-full' : ''].join(' ')
})
</script>

<template>
  <button :type="type" :disabled="disabled || loading" :class="classes">
    <span
      v-if="loading"
      class="h-3.5 w-3.5 animate-spin rounded-full border-2 border-current border-t-transparent"
      aria-hidden="true"
    />
    <slot />
  </button>
</template>
