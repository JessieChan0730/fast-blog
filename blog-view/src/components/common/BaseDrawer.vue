<script setup lang="ts">
import { onMounted, onUnmounted, watch } from 'vue'
import { useTranslation } from 'i18next-vue'

interface Props {
  modelValue: boolean
  title?: string
  closeOnBackdrop?: boolean
  panelClass?: string
}

const props = withDefaults(defineProps<Props>(), {
  closeOnBackdrop: true,
  panelClass: undefined,
  title: undefined,
})
const emit = defineEmits<{ 'update:modelValue': [value: boolean] }>()
const { t } = useTranslation()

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
    <Transition name="drawer">
      <div v-if="modelValue" class="fixed inset-0 z-50">
        <div
          class="absolute inset-0 bg-fg/30 backdrop-blur-sm"
          @click="closeOnBackdrop && close()"
        />
        <aside
          class="absolute right-0 top-0 flex h-full w-full max-w-sm flex-col bg-bg shadow-island ring-1 ring-border"
          :class="panelClass"
          role="dialog"
          aria-modal="true"
        >
          <div class="hairline-b flex items-center justify-between px-5 py-4">
            <slot name="header">
              <h3 class="text-sm font-semibold text-fg">
                {{ title }}
              </h3>
            </slot>
            <button
              type="button"
              class="-mr-1 inline-flex h-8 w-8 items-center justify-center rounded-full text-fg-muted transition-colors hover:bg-bg-subtle hover:text-fg"
              :aria-label="t('common.closeDrawer')"
              @click="close"
            >
              <svg
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                aria-hidden="true"
              >
                <path d="M6 6l12 12M6 18L18 6" stroke-linecap="round" />
              </svg>
            </button>
          </div>

          <div class="min-h-0 flex-1 overflow-y-auto p-5">
            <slot :close="close" />
          </div>
        </aside>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.drawer-enter-active,
.drawer-leave-active {
  transition: opacity 0.2s ease;
}

.drawer-enter-active aside,
.drawer-leave-active aside {
  transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1);
}

.drawer-enter-from,
.drawer-leave-to {
  opacity: 0;
}

.drawer-enter-from aside,
.drawer-leave-to aside {
  transform: translateX(100%);
}
</style>
