<script setup lang="ts">
import { computed, watchEffect } from 'vue'
import { useTranslation } from 'i18next-vue'

import BaseTag from '@/components/common/BaseTag.vue'
import { useAppStore } from '@/stores/app.store'

const { t } = useTranslation()
const app = useAppStore()

const skills = computed(() => app.siteConfig.skills)
const profileMeta = computed(() =>
  [
    { key: 'location', value: app.siteConfig.location },
    { key: 'mbti', value: app.siteConfig.mbti },
    { key: 'job', value: app.siteConfig.job },
  ].filter((item) => item.value),
)

watchEffect(() => {
  document.title = `${app.siteConfig.siteName} · ${t('nav.readme')}`
})
</script>

<template>
  <!--
    min-h-[calc(100vh-4rem)] makes the README fill the entire viewport
    below the 64px sticky header, pushing the footer below the fold.
  -->
  <section
    class="mx-auto flex min-h-[calc(100vh-4rem)] max-w-3xl flex-col items-center justify-center px-6 py-12"
  >
    <!-- Avatar -->
    <div class="relative h-28 w-28 overflow-hidden rounded-full ring-1 ring-border md:h-32 md:w-32">
      <img
        :src="app.siteConfig.authorAvatar"
        :alt="app.siteConfig.authorName"
        class="h-full w-full object-cover"
      />
    </div>

    <!-- Name -->
    <h1 class="mt-7 text-center text-3xl font-semibold tracking-tight text-fg md:text-4xl">
      {{ app.siteConfig.authorName }}
    </h1>

    <!-- Signature -->
    <p class="mt-3 text-center text-sm text-fg-muted">
      {{ app.siteConfig.signature }}
    </p>

    <!-- Description (same muted color as signature for visual consistency) -->
    <div
      class="mx-auto mt-9 max-w-2xl space-y-4 text-center text-[13px] leading-relaxed text-fg-muted md:text-sm"
    >
      <p>{{ app.siteConfig.description }}</p>
    </div>

    <!-- Meta row -->
    <ul
      v-if="profileMeta.length > 0"
      class="mt-9 flex flex-wrap items-center justify-center gap-x-8 gap-y-3 text-sm text-fg-muted"
    >
      <li v-for="item in profileMeta" :key="item.key" class="inline-flex items-center gap-1.5">
        <svg
          v-if="item.key === 'location'"
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.7"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <path d="M12 22s7-6.5 7-12a7 7 0 0 0-14 0c0 5.5 7 12 7 12z" />
          <circle cx="12" cy="10" r="2.5" />
        </svg>
        <svg
          v-else-if="item.key === 'mbti'"
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.7"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <circle cx="12" cy="12" r="9" />
          <path d="M12 7v5l3 2" />
        </svg>
        <svg
          v-else
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.7"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <path d="M9 8l-4 4 4 4M15 8l4 4-4 4" />
        </svg>
        {{ item.value }}
      </li>
    </ul>

    <!-- Skill tags (smaller) -->
    <ul class="mt-7 flex flex-wrap items-center justify-center gap-2">
      <li v-for="skill in skills" :key="skill">
        <BaseTag size="sm">{{ skill }}</BaseTag>
      </li>
    </ul>
  </section>
</template>
