<script setup lang="ts">
import { onMounted, onUnmounted, watch } from 'vue'

interface Props {
  modelValue: boolean
  title?: string
  closeOnBackdrop?: boolean
  size?: 'sm' | 'md' | 'lg'
  panelClass?: string
}

const props = withDefaults(defineProps<Props>(), {
  closeOnBackdrop: true,
  size: 'md',
})
const emit = defineEmits<{ 'update:modelValue': [value: boolean] }>()

function close() {
  emit('update:modelValue', false)
}

function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape' && props.modelValue) close()
}

onMounted(() => document.addEventListener('keydown', onKey))
onUnmounted(() => document.removeEventListener('keydown', onKey))

watch(
  () => props.modelValue,
  (v) => {
    document.body.style.overflow = v ? 'hidden' : ''
  },
)
</script>

<template>
  <Teleport to="body">
    <Transition name="modal">
      <div
        v-if="modelValue"
        class="fixed inset-0 z-50 flex items-start justify-center px-4 pt-24"
      >
        <div
          class="absolute inset-0 bg-fg/30 backdrop-blur-sm"
          @click="closeOnBackdrop && close()"
        />
        <div
          class="relative w-full card-surface overflow-hidden"
          :class="[
            {
              'max-w-md': size === 'sm',
              'max-w-xl': size === 'md',
              'max-w-3xl': size === 'lg',
            },
            panelClass,
          ]"
        >
          <div v-if="title || $slots.header" class="hairline-b flex items-center justify-between px-5 py-3">
            <slot name="header">
              <h3 class="text-sm font-medium text-fg">{{ title }}</h3>
            </slot>
            <button
              class="-mr-1 rounded-full p-1.5 text-fg-muted hover:bg-bg-subtle hover:text-fg"
              @click="close"
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M6 6l12 12M6 18L18 6" stroke-linecap="round" />
              </svg>
            </button>
          </div>
          <div class="p-5"><slot /></div>
          <div v-if="$slots.footer" class="hairline-b border-t-0 px-5 py-3">
            <slot name="footer" />
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}
.modal-enter-active > .relative,
.modal-leave-active > .relative {
  transition: transform 0.2s ease;
}
.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}
.modal-enter-from > .relative,
.modal-leave-to > .relative {
  transform: translateY(-8px);
}
</style>
