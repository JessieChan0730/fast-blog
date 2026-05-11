<script setup lang="ts">
import { onMounted, onUnmounted, watch } from 'vue'
import { useTranslation } from 'i18next-vue'

import type { PhotoItem } from '@/types/photo'
import { formatDate } from '@/utils/date'

interface Props {
  modelValue: boolean
  photo: PhotoItem | null
}

const props = defineProps<Props>()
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
    <Transition name="photo-preview">
      <div
        v-if="modelValue && photo"
        class="fixed inset-0 z-50 flex flex-col items-center justify-center gap-4 bg-black/85 p-4 backdrop-blur-sm xl:p-0"
        @click.self="close"
      >
        <figure
          class="relative flex max-h-[calc(100svh-7rem)] max-w-[95vw] flex-col items-center xl:max-h-[90vh]"
          @click.stop
        >
          <img
            :src="photo.src"
            :alt="photo.title ?? ''"
            class="max-h-[calc(100svh-7rem)] max-w-[95vw] rounded-xl object-contain shadow-2xl xl:max-h-[90vh]"
          />

          <figcaption
            v-if="photo.title || photo.description || photo.takenAt || photo.location"
            class="pointer-events-none absolute inset-x-0 bottom-0 rounded-b-xl bg-gradient-to-t from-black/80 via-black/45 to-transparent px-6 pb-5 pt-12"
          >
            <h3 v-if="photo.title" class="text-lg font-semibold text-white">
              {{ photo.title }}
            </h3>
            <p v-if="photo.description" class="mt-1 text-sm text-white/80">
              {{ photo.description }}
            </p>
            <p v-if="photo.takenAt || photo.location" class="mt-2 text-xs text-white/60">
              <span v-if="photo.takenAt">{{ formatDate(photo.takenAt) }}</span>
              <span v-if="photo.takenAt && photo.location" class="px-1.5">·</span>
              <span v-if="photo.location">{{ photo.location }}</span>
            </p>
          </figcaption>
        </figure>

        <button
          type="button"
          class="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-white/10 text-white/90 transition hover:bg-white/20 hover:text-white focus:outline-none focus:ring-2 focus:ring-white/40 xl:absolute xl:right-4 xl:top-4"
          :aria-label="t('photo.closePreview')"
          @click="close"
        >
          <svg
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
          >
            <path d="M6 6l12 12M6 18L18 6" stroke-linecap="round" />
          </svg>
        </button>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.photo-preview-enter-active,
.photo-preview-leave-active {
  transition: opacity 0.2s ease;
}
.photo-preview-enter-active > figure,
.photo-preview-leave-active > figure {
  transition: transform 0.25s ease;
}
.photo-preview-enter-from,
.photo-preview-leave-to {
  opacity: 0;
}
.photo-preview-enter-from > figure,
.photo-preview-leave-to > figure {
  transform: scale(0.96);
}
</style>
