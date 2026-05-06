<script setup lang="ts">
import { RouterLink } from 'vue-router'
import { useTranslation } from 'i18next-vue'
import type { BlogPost } from '@/types/blog'
import { formatDate } from '@/utils/date'
import { formatViews } from '@/utils/number'

defineProps<{ post: BlogPost }>()

const { t } = useTranslation()
</script>

<template>
  <RouterLink
    :to="`/blog/${post.id}`"
    class="group block rounded-lg bg-bg-elevated px-6 py-5 ring-1 ring-border/70 shadow-soft transition-all duration-200 hover:-translate-y-0.5 hover:ring-fg/30"
  >
    <div class="flex items-center gap-4">
      <div class="min-w-0 flex-1">
        <!-- Title -->
        <h3 class="text-base font-semibold text-fg group-hover:text-brand md:text-lg">
          {{ post.title }}
        </h3>

        <!-- Excerpt -->
        <p
          v-if="post.excerpt"
          class="mt-2 line-clamp-2 text-sm leading-relaxed text-fg-muted"
        >
          {{ post.excerpt }}
        </p>

        <!-- Meta row: date + views + tags -->
        <div class="mt-4 flex flex-wrap items-center gap-x-3 gap-y-2">
          <span
            v-if="post.publishedAt"
            class="inline-flex items-center gap-1.5 text-xs text-fg-subtle"
          >
            <svg
              width="13"
              height="13"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <circle cx="12" cy="12" r="9" />
              <path d="M12 7v5l3 2" />
            </svg>
            {{ formatDate(post.publishedAt) }}
          </span>

          <span
            v-if="typeof post.views === 'number'"
            class="inline-flex items-center gap-1.5 text-xs text-fg-subtle"
            :aria-label="t('blog.views')"
          >
            <svg
              width="13"
              height="13"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" />
              <circle cx="12" cy="12" r="3" />
            </svg>
            {{ formatViews(post.views) }}
          </span>

          <ul
            v-if="post.tags && post.tags.length"
            class="flex flex-wrap items-center gap-2"
          >
            <li
              v-for="tag in post.tags"
              :key="tag.id"
              class="inline-flex h-6 items-center rounded-full bg-bg px-2.5 text-[11px] text-fg-muted ring-1 ring-border"
            >
              {{ tag.name }}
            </li>
          </ul>
        </div>
      </div>

      <!-- Chevron -->
      <span
        class="shrink-0 text-fg-subtle transition-transform duration-200 group-hover:translate-x-0.5 group-hover:text-fg"
        aria-hidden="true"
      >
        <svg
          width="18"
          height="18"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.8"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <path d="M9 6l6 6-6 6" />
        </svg>
      </span>
    </div>
  </RouterLink>
</template>
