<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useTranslation } from 'i18next-vue'

import type { PhotoImageItem, PhotoItem } from '@/types/photo'
import { formatDate } from '@/utils/date'

interface Props {
  modelValue: boolean
  photo: PhotoItem | null
}

const props = defineProps<Props>()
const emit = defineEmits<{ 'update:modelValue': [value: boolean] }>()

const { t } = useTranslation()
const currentIndex = ref(0)

const images = computed<PhotoImageItem[]>(() => {
  if (!props.photo) return []
  if (props.photo.images?.length) return props.photo.images
  return [
    {
      src: props.photo.src,
      thumb: props.photo.thumb,
      width: props.photo.width,
      height: props.photo.height,
    },
  ]
})

const currentImage = computed(() => images.value[currentIndex.value] ?? images.value[0])
const canNavigate = computed(() => images.value.length > 1)

function close() {
  emit('update:modelValue', false)
}

function showPrevious() {
  if (!canNavigate.value) return
  currentIndex.value = (currentIndex.value - 1 + images.value.length) % images.value.length
}

function showNext() {
  if (!canNavigate.value) return
  currentIndex.value = (currentIndex.value + 1) % images.value.length
}

function onKey(e: KeyboardEvent) {
  if (!props.modelValue) return
  if (e.key === 'Escape') close()
  if (e.key === 'ArrowLeft') showPrevious()
  if (e.key === 'ArrowRight') showNext()
}

onMounted(() => document.addEventListener('keydown', onKey))
onUnmounted(() => document.removeEventListener('keydown', onKey))

watch(
  () => props.modelValue,
  (v) => {
    document.body.style.overflow = v ? 'hidden' : ''
  },
)

watch(
  () => props.photo?.id,
  () => {
    currentIndex.value = 0
  },
)
</script>

<template>
  <Teleport to="body">
    <Transition name="photo-preview">
      <div
        v-if="modelValue && photo && currentImage"
        class="fixed inset-0 z-50 flex flex-col items-center justify-center gap-4 bg-black/85 p-4 backdrop-blur-sm xl:p-0"
        @click.self="close"
      >
        <figure
          class="relative flex max-h-[calc(100svh-7rem)] max-w-[95vw] flex-col items-center xl:max-h-[90vh]"
          @click.stop
        >
          <img
            :src="currentImage.src"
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

          <div
            v-if="canNavigate"
            class="absolute left-1/2 top-4 -translate-x-1/2 rounded bg-black/55 px-2 py-1 text-xs font-medium text-white/90"
          >
            {{ currentIndex + 1 }} / {{ images.length }}
          </div>
        </figure>

        <button
          v-if="canNavigate"
          type="button"
          class="absolute left-3 top-1/2 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-full bg-white/10 text-white/90 transition hover:bg-white/20 hover:text-white focus:outline-none focus:ring-2 focus:ring-white/40 md:left-6"
          :aria-label="t('common.previousPage')"
          @click.stop="showPrevious"
        >
          <svg
            width="22"
            height="22"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
          >
            <path d="M15 18l-6-6 6-6" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
        </button>

        <button
          v-if="canNavigate"
          type="button"
          class="absolute right-3 top-1/2 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-full bg-white/10 text-white/90 transition hover:bg-white/20 hover:text-white focus:outline-none focus:ring-2 focus:ring-white/40 md:right-6"
          :aria-label="t('common.nextPage')"
          @click.stop="showNext"
        >
          <svg
            width="22"
            height="22"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
          >
            <path d="M9 6l6 6-6 6" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
        </button>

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
