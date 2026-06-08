<script setup lang="ts">
import { RouterLink } from 'vue-router'
import { useTranslation } from 'i18next-vue'
import type { BlogPost } from '@/types/blog'

const { t } = useTranslation()

defineProps<{
  list: BlogPost[]
  title?: string
}>()
</script>

<template>
  <section v-if="list.length">
    <h3 class="mb-4 text-sm font-bold text-fg">
      {{ title ?? t('blog.relatedTitle') }}
    </h3>
    <ul class="space-y-1.5">
      <li v-for="p in list" :key="p.id">
        <RouterLink
          :to="`/blog/${p.id}`"
          class="block py-1 pr-2 text-sm leading-snug text-fg-muted no-underline transition-colors hover:text-fg hover:underline hover:underline-offset-4"
        >
          {{ p.title }}
        </RouterLink>
      </li>
    </ul>
  </section>
</template>
