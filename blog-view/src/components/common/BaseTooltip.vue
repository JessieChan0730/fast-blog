<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    text: string
    placement?: 'top' | 'bottom'
  }>(),
  {
    placement: 'top',
  },
)

const tooltipClass = computed(() =>
  [
    'pointer-events-none absolute left-1/2 z-10 -translate-x-1/2 whitespace-nowrap rounded bg-fg px-2 py-1 text-xs font-medium text-bg opacity-0 shadow-soft transition-opacity group-hover:opacity-100 group-focus-within:opacity-100',
    props.placement === 'top' ? 'bottom-full mb-2' : 'top-full mt-2',
  ].join(' '),
)

const arrowClass = computed(() =>
  [
    'absolute left-1/2 h-0 w-0 -translate-x-1/2 border-x-[5px] border-x-transparent',
    props.placement === 'top'
      ? 'top-full border-t-[5px] border-t-fg'
      : 'bottom-full border-b-[5px] border-b-fg',
  ].join(' '),
)
</script>

<template>
  <span class="group relative inline-flex">
    <slot />
    <span :class="tooltipClass" role="tooltip">
      {{ text }}
      <span :class="arrowClass" aria-hidden="true" />
    </span>
  </span>
</template>
