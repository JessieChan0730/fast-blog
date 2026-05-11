<script setup lang="ts">
import BaseModal from '@/components/common/BaseModal.vue'

interface Props {
  modelValue: boolean
  /** Dialog title shown in the header. Use the `header` slot for custom content. */
  title?: string
  /** Optional subtitle rendered under the title. */
  description?: string
  size?: 'sm' | 'md' | 'lg'
  closeOnBackdrop?: boolean
  panelClass?: string
  mobileVariant?: 'fullscreen' | 'bottom-sheet' | 'center'
}

withDefaults(defineProps<Props>(), {
  size: 'md',
  closeOnBackdrop: true,
  mobileVariant: 'center',
})

const emit = defineEmits<{
  'update:modelValue': [v: boolean]
}>()
</script>

<template>
  <BaseModal
    :model-value="modelValue"
    :size="size"
    :close-on-backdrop="closeOnBackdrop"
    :panel-class="panelClass"
    :mobile-variant="mobileVariant"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <template v-if="title || description || $slots.header" #header>
      <slot name="header">
        <div class="flex flex-col gap-0.5">
          <h3 class="text-sm font-medium text-fg">
            {{ title }}
          </h3>
          <p v-if="description" class="text-xs text-fg-muted">
            {{ description }}
          </p>
        </div>
      </slot>
    </template>

    <slot />

    <template v-if="$slots.footer" #footer>
      <slot name="footer" />
    </template>
  </BaseModal>
</template>
