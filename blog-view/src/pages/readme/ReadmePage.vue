<script setup lang="ts">
import { computed, watchEffect } from 'vue'
import { useTranslation } from 'i18next-vue'

import BaseTag from '@/components/common/BaseTag.vue'
import { useAppStore } from '@/stores/app.store'

const { t } = useTranslation()
const app = useAppStore()

const skills = computed(() => app.siteConfig.skills)
const fullRowMetaTextLimit = 16

function getMetaTextLength(value: string) {
  return Array.from(value).reduce((total, char) => {
    return total + (char.charCodeAt(0) > 0xff ? 2 : 1)
  }, 0)
}

function usesFullMobileRow(value: string) {
  return getMetaTextLength(value) >= fullRowMetaTextLimit
}

const profileMeta = computed(() => {
  const visibleMeta = [
    { key: 'location', value: app.siteConfig.location },
    { key: 'mbti', value: app.siteConfig.mbti },
    { key: 'job', value: app.siteConfig.job },
  ]
    .map((item) => ({ ...item, value: item.value?.trim() }))
    .filter((item): item is { key: string; value: string } => Boolean(item.value))
    .map((item) => ({
      ...item,
      fullMobileRow: usesFullMobileRow(item.value),
    }))

  const compactCount = visibleMeta.filter((item) => !item.fullMobileRow).length
  let compactIndex = 0

  return visibleMeta.map((item) => {
    if (item.fullMobileRow) {
      return {
        ...item,
        compactIndex: -1,
        compactTail: false,
      }
    }

    const currentCompactIndex = compactIndex
    compactIndex += 1

    return {
      ...item,
      compactIndex: currentCompactIndex,
      compactTail: compactCount % 2 === 1 && currentCompactIndex === compactCount - 1,
    }
  })
})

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
        width="128"
        height="128"
        fetchpriority="high"
        decoding="async"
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
      class="mt-9 grid w-full max-w-sm grid-cols-[minmax(0,auto)_minmax(0,auto)] items-center justify-center gap-x-6 gap-y-3 text-sm text-fg-muted sm:flex sm:w-auto sm:max-w-none sm:flex-wrap sm:justify-center sm:gap-x-8"
    >
      <li
        v-for="item in profileMeta"
        :key="item.key"
        class="inline-flex min-w-0 items-center gap-1.5 sm:col-auto sm:max-w-none sm:justify-center sm:justify-self-auto sm:text-left"
        :class="
          item.fullMobileRow || item.compactTail
            ? 'col-span-2 max-w-full justify-center justify-self-center text-center'
            : item.compactIndex % 2 === 0
              ? 'max-w-[42vw] justify-start justify-self-start text-left'
              : 'max-w-[42vw] justify-end justify-self-end text-right'
        "
      >
        <svg
          v-if="item.key === 'location'"
          class="shrink-0"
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
          class="shrink-0"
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
          class="shrink-0"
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
        <span class="min-w-0 max-w-full break-words leading-relaxed">
          {{ item.value }}
        </span>
      </li>
    </ul>

    <!-- Skill tags (smaller) -->
    <ul class="mt-7 flex flex-wrap items-center justify-center gap-2">
      <li v-for="skill in skills" :key="skill">
        <BaseTag size="sm">
          {{ skill }}
        </BaseTag>
      </li>
    </ul>
  </section>
</template>
