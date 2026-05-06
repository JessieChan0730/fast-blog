<script setup lang="ts">
import type { PhotoItem } from '@/types/photo'
import PhotoCard from './PhotoCard.vue'

defineProps<{ photos: PhotoItem[] }>()
</script>

<template>
  <div class="columns-2 gap-4 md:columns-3 lg:columns-4 [&>*]:mb-4">
    <PhotoCard v-for="p in photos" :key="p.id" :photo="p" />
  </div>
</template>
