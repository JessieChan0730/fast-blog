<script setup lang="ts">
interface Props {
  show?: boolean
  label: string
  positionClass?: string
  buttonClass?: string
}

withDefaults(defineProps<Props>(), {
  show: true,
  positionClass: 'bottom-6 right-6',
  buttonClass: '',
})

defineEmits<{ click: [event: MouseEvent] }>()
</script>

<template>
  <Teleport to="body">
    <Transition name="float-button">
      <button
        v-if="show"
        type="button"
        class="fixed z-40 inline-flex h-10 w-10 items-center justify-center rounded-full bg-bg-elevated text-fg-muted shadow-soft ring-1 ring-border transition-colors hover:bg-bg-subtle hover:text-fg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fg/30"
        :class="[positionClass, buttonClass]"
        :aria-label="label"
        @click="$emit('click', $event)"
      >
        <slot />
      </button>
    </Transition>
  </Teleport>
</template>

<style scoped>
.float-button-enter-active,
.float-button-leave-active {
  transition:
    opacity 0.18s ease,
    transform 0.18s ease;
}

.float-button-enter-from,
.float-button-leave-to {
  opacity: 0;
  transform: translateY(8px);
}
</style>
