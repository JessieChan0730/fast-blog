<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { useTranslation } from 'i18next-vue'

import ThemeToggle from './ThemeToggle.vue'
import ContactDropdown from './ContactDropdown.vue'
import SearchModal from './SearchModal.vue'
import { useAppStore } from '@/stores/app.store'

const { t } = useTranslation()
const app = useAppStore()
const route = useRoute()

const navItems = computed(() => [
  { key: 'readme', to: '/readme', label: t('nav.readme') },
  { key: 'blog', to: '/blog', label: t('nav.blog') },
  { key: 'photos', to: '/photos', label: t('nav.photos') },
  { key: 'friends', to: '/friends', label: t('nav.friends') },
])

const isMac = /Mac|iPhone|iPad/i.test(navigator.platform)
</script>

<template>
  <header class="sticky top-0 z-40 w-full bg-bg/80 backdrop-blur-island hairline-b">
    <div class="relative mx-auto flex h-16 max-w-7xl items-center px-6">
      <!-- Brand (left) -->
      <RouterLink to="/readme" class="flex items-center gap-2 shrink-0">
        <img
          :src="app.siteConfig.authorAvatar"
          :alt="app.siteConfig.siteName"
          class="h-8 w-8 rounded-full ring-1 ring-border object-cover"
        />
        <span class="text-base font-semibold tracking-tight text-fg">
          {{ app.siteConfig.siteName }}
        </span>
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" class="text-fg-subtle">
          <path
            d="M12 3l1.5 5.5L19 10l-5.5 1.5L12 17l-1.5-5.5L5 10l5.5-1.5L12 3z"
            fill="currentColor"
          />
        </svg>
      </RouterLink>

      <!-- Nav (absolute center → visually centered on page) -->
      <nav
        class="pointer-events-none absolute left-1/2 top-1/2 hidden -translate-x-1/2 -translate-y-1/2 items-center gap-1 md:flex"
      >
        <RouterLink
          v-for="item in navItems"
          :key="item.key"
          :to="item.to"
          class="group pointer-events-auto relative inline-flex h-10 items-center px-4 text-sm font-medium transition-colors"
          :class="
            route.meta?.tab === item.key
              ? 'text-fg'
              : 'text-fg-muted hover:text-fg'
          "
        >
          {{ item.label }}
          <span
            class="pointer-events-none absolute bottom-0 left-1/2 h-0.5 w-6 -translate-x-1/2 rounded-full bg-fg transition-opacity"
            :class="route.meta?.tab === item.key ? 'opacity-100' : 'opacity-0'"
          />
        </RouterLink>
      </nav>

      <!-- Right cluster -->
      <div class="ml-auto flex items-center gap-2">
        <!-- Search button (shorter) -->
        <button
          class="hidden md:inline-flex h-8 w-44 items-center gap-2 rounded-full bg-bg-subtle px-3 text-xs text-fg-subtle ring-1 ring-border/60 transition-colors hover:ring-border hover:text-fg-muted"
          @click="app.openSearch()"
        >
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="11" cy="11" r="7" />
            <path d="M20 20l-3-3" stroke-linecap="round" />
          </svg>
          <span class="flex-1 text-left">{{ t('common.search') }}</span>
          <kbd
            class="rounded-md bg-bg px-1.5 py-0.5 font-mono text-[10px] leading-none text-fg-muted ring-1 ring-border/60"
          >
            {{ isMac ? '⌘' : 'Ctrl' }} K
          </kbd>
        </button>

        <ThemeToggle />
        <ContactDropdown />
      </div>
    </div>

    <SearchModal />
  </header>
</template>
