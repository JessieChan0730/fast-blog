<script setup lang="ts">
import { RouterLink } from 'vue-router'
import type { BlogPost } from '@/types/blog'
import { formatDate } from '@/utils/date'

defineProps<{ post: BlogPost }>()
</script>

<template>
  <RouterLink
    :to="`/blog/${post.id}`"
    class="group block card-surface overflow-hidden transition-all duration-200 hover:-translate-y-0.5 hover:ring-fg/30"
  >
    <div v-if="post.cover" class="aspect-[16/9] w-full overflow-hidden bg-bg-subtle">
      <img
        :src="post.cover"
        :alt="post.title"
        class="h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.02]"
      />
    </div>
    <div class="p-5">
      <h3 class="text-base font-semibold text-fg group-hover:text-brand">
        {{ post.title }}
      </h3>
      <p v-if="post.excerpt" class="mt-2 line-clamp-2 text-sm text-fg-muted">
        {{ post.excerpt }}
      </p>
      <div class="mt-4 flex items-center justify-between text-xs text-fg-subtle">
        <span v-if="post.publishedAt">{{ formatDate(post.publishedAt) }}</span>
        <span v-if="post.category">{{ post.category.name }}</span>
      </div>
    </div>
  </RouterLink>
</template>
