<script setup lang="ts">
import { computed, onMounted, onUnmounted, watch } from 'vue'

type MobileVariant = 'fullscreen' | 'bottom-sheet' | 'center'

interface Props {
  modelValue: boolean
  title?: string
  closeOnBackdrop?: boolean
  size?: 'sm' | 'md' | 'lg'
  panelClass?: string
  mobileVariant?: MobileVariant
}

const props = withDefaults(defineProps<Props>(), {
  closeOnBackdrop: true,
  size: 'md',
  mobileVariant: 'center',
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

const desktopWrapper = 'md:items-start md:justify-center md:px-4 md:pt-24 md:pb-0'

const wrapperClass = computed(() => {
  switch (props.mobileVariant) {
    case 'fullscreen':
      return `items-stretch justify-center p-0 ${desktopWrapper}`
    case 'bottom-sheet':
      return `items-end justify-center p-0 ${desktopWrapper}`
    default:
      return 'items-start justify-center px-4 pt-24'
  }
})

const desktopPanel =
  'md:rounded-2xl md:bg-bg-elevated md:ring-1 md:ring-border/70 md:shadow-soft md:h-auto md:w-full'

const desktopSize = computed(() => {
  switch (props.size) {
    case 'sm':
      return 'md:max-w-md'
    case 'lg':
      return 'md:max-w-3xl'
    default:
      return 'md:max-w-xl'
  }
})

const panelLayoutClass = computed(() => {
  switch (props.mobileVariant) {
    case 'fullscreen':
      return `w-full max-w-none h-full bg-bg-elevated rounded-none ring-0 shadow-none md:max-w-none md:h-auto md:rounded-2xl md:ring-1 md:ring-border/70 md:shadow-soft ${desktopSize.value}`
    case 'bottom-sheet':
      return `w-full max-w-none rounded-t-2xl rounded-b-none bg-bg-elevated ring-1 ring-border/70 shadow-island pb-[env(safe-area-inset-bottom)] md:max-w-none md:rounded-2xl md:pb-0 md:shadow-soft ${desktopPanel} ${desktopSize.value}`
    default:
      return computedCenterPanel.value
  }
})

const computedCenterPanel = computed(() => {
  const size = props.size === 'sm' ? 'max-w-md' : props.size === 'lg' ? 'max-w-3xl' : 'max-w-xl'
  return `w-full ${size} card-surface`
})

const transitionName = computed(() => {
  switch (props.mobileVariant) {
    case 'fullscreen':
      return 'modal-fullscreen'
    case 'bottom-sheet':
      return 'modal-sheet'
    default:
      return 'modal'
  }
})
</script>

<template>
  <Teleport to="body">
    <Transition :name="transitionName">
      <div v-if="modelValue" class="fixed inset-0 z-50 flex" :class="wrapperClass">
        <div
          class="absolute inset-0 bg-fg/30 backdrop-blur-sm"
          @click="closeOnBackdrop && close()"
        />
        <div
          class="modal-panel relative overflow-hidden flex flex-col max-h-full"
          :class="[panelLayoutClass, panelClass]"
        >
          <div
            v-if="mobileVariant === 'bottom-sheet'"
            aria-hidden="true"
            class="mx-auto mt-2 h-1 w-10 shrink-0 rounded-full bg-fg-subtle/30 md:hidden"
          />
          <div
            v-if="title || $slots.header"
            class="hairline-b flex items-center justify-between px-5 py-3 shrink-0"
          >
            <slot name="header">
              <h3 class="text-sm font-medium text-fg">
                {{ title }}
              </h3>
            </slot>
            <button
              class="-mr-1 rounded-full p-1.5 text-fg-muted hover:bg-bg-subtle hover:text-fg"
              @click="close"
            >
              <svg
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
              >
                <path d="M6 6l12 12M6 18L18 6" stroke-linecap="round" />
              </svg>
            </button>
          </div>
          <div class="p-5 flex-1 min-h-0 overflow-y-auto">
            <slot />
          </div>
          <div v-if="$slots.footer" class="hairline-b border-t-0 px-5 py-3 shrink-0">
            <slot name="footer" />
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
/* center variant (default) */
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}
.modal-enter-active .modal-panel,
.modal-leave-active .modal-panel {
  transition: transform 0.2s ease;
}
.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}
.modal-enter-from .modal-panel,
.modal-leave-to .modal-panel {
  transform: translateY(-8px);
}

/* fullscreen variant — mobile fades only; desktop falls back to center motion */
.modal-fullscreen-enter-active,
.modal-fullscreen-leave-active {
  transition: opacity 0.2s ease;
}
.modal-fullscreen-enter-from,
.modal-fullscreen-leave-to {
  opacity: 0;
}
@media (min-width: 768px) {
  .modal-fullscreen-enter-active .modal-panel,
  .modal-fullscreen-leave-active .modal-panel {
    transition: transform 0.2s ease;
  }
  .modal-fullscreen-enter-from .modal-panel,
  .modal-fullscreen-leave-to .modal-panel {
    transform: translateY(-8px);
  }
}

/* bottom-sheet variant — slides from bottom on mobile, falls back on desktop */
.modal-sheet-enter-active,
.modal-sheet-leave-active {
  transition: opacity 0.25s ease;
}
.modal-sheet-enter-active .modal-panel,
.modal-sheet-leave-active .modal-panel {
  transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1);
}
.modal-sheet-enter-from,
.modal-sheet-leave-to {
  opacity: 0;
}
.modal-sheet-enter-from .modal-panel,
.modal-sheet-leave-to .modal-panel {
  transform: translateY(100%);
}
@media (min-width: 768px) {
  .modal-sheet-enter-active .modal-panel,
  .modal-sheet-leave-active .modal-panel {
    transition: transform 0.2s ease;
  }
  .modal-sheet-enter-from .modal-panel,
  .modal-sheet-leave-to .modal-panel {
    transform: translateY(-8px);
  }
}
</style>
