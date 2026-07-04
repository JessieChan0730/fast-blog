<script setup lang="ts">
import type { PhotoItem } from '@/types/photo'
import { formatDate } from '@/utils/date'

interface Props {
  photo: PhotoItem
  aspect?: string
}

withDefaults(defineProps<Props>(), { aspect: undefined })
defineEmits<{ click: [photo: PhotoItem] }>()
</script>

<template>
  <figure
    class="group relative break-inside-avoid cursor-pointer overflow-hidden rounded-xl bg-bg-subtle ring-1 ring-border transition-transform duration-300 hover:-translate-y-0.5"
    :style="aspect ? { aspectRatio: aspect } : undefined"
    @click="$emit('click', photo)"
  >
    <img
      :src="photo.thumb ?? photo.src"
      :alt="photo.title ?? ''"
      class="block h-full w-full object-cover transition-transform duration-500 group-hover:scale-[1.03]"
      loading="lazy"
    />

    <span
      v-if="(photo.images?.length ?? 0) > 1"
      class="absolute right-3 top-3 rounded bg-black/60 px-2 py-0.5 text-xs font-medium text-white shadow-sm"
    >
      {{ photo.images?.length }}
    </span>

    <figcaption
      v-if="photo.title || photo.description || photo.takenAt || photo.location"
      class="pointer-events-none absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/75 via-black/45 to-transparent px-4 pb-4 pt-10 opacity-0 transition-opacity duration-300 group-hover:opacity-100"
    >
      <h3 v-if="photo.title" class="text-base font-semibold text-white">
        {{ photo.title }}
      </h3>
      <p v-if="photo.description" class="mt-1 line-clamp-2 text-sm text-white/80">
        {{ photo.description }}
      </p>
      <p v-if="photo.takenAt || photo.location" class="mt-2 text-xs text-white/60">
        <span v-if="photo.takenAt">{{ formatDate(photo.takenAt) }}</span>
        <span v-if="photo.takenAt && photo.location" class="px-1.5">·</span>
        <span v-if="photo.location">{{ photo.location }}</span>
      </p>
    </figcaption>
  </figure>
</template>
