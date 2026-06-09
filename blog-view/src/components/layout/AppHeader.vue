<script setup lang="ts">
import { computed, defineAsyncComponent, onBeforeUnmount, onMounted, ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { useTranslation } from 'i18next-vue'

import ThemeToggle from './ThemeToggle.vue'
import LanguageToggle from './LanguageToggle.vue'
import ContactDropdown from './ContactDropdown.vue'
import { useAppStore } from '@/stores/app.store'

const { t } = useTranslation()
const app = useAppStore()
const route = useRoute()
const mobileMenuOpen = ref(false)
const searchModalReady = ref(false)

const SearchModal = defineAsyncComponent(() => import('./SearchModal.vue'))

const navItems = computed(() => [
  { key: 'readme', to: '/readme', label: t('nav.readme') },
  { key: 'blog', to: '/blog', label: t('nav.blog') },
  { key: 'photos', to: '/photos', label: t('nav.photos') },
  { key: 'friends', to: '/friends', label: t('nav.friends') },
])

const mobileContactItems = computed(() => app.siteConfig.socials.filter((item) => item.url))

const isMac = /Mac|iPhone|iPad/i.test(navigator.platform)

function closeMobileMenu() {
  mobileMenuOpen.value = false
}

function openSearch() {
  searchModalReady.value = true
  app.openSearch()
}

function openMobileSearch() {
  closeMobileMenu()
  openSearch()
}

function handleSearchShortcut(event: KeyboardEvent) {
  if (event.isComposing) return
  if (!(event.metaKey || event.ctrlKey)) return
  if (event.key.toLowerCase() !== 'k') return

  event.preventDefault()
  openSearch()
}

onMounted(() => {
  window.addEventListener('keydown', handleSearchShortcut)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', handleSearchShortcut)
})
</script>

<template>
  <header class="sticky top-0 z-40 w-full bg-bg/80 backdrop-blur-island hairline-b relative">
    <div class="relative mx-auto flex h-16 max-w-7xl items-center px-4 sm:px-6">
      <!-- Brand (left) -->
      <RouterLink
        to="/readme"
        class="flex min-w-0 shrink items-center gap-2 lg:shrink-0"
        @click="closeMobileMenu"
      >
        <img
          :src="app.siteConfig.authorAvatar"
          :alt="app.siteConfig.siteName"
          width="32"
          height="32"
          decoding="async"
          class="h-8 w-8 shrink-0 rounded-full ring-1 ring-border object-cover"
        />
        <span class="truncate text-base font-semibold text-fg">
          {{ app.siteConfig.siteName }}
        </span>
        <svg
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          class="hidden shrink-0 text-fg-subtle sm:block"
        >
          <path
            d="M12 3l1.5 5.5L19 10l-5.5 1.5L12 17l-1.5-5.5L5 10l5.5-1.5L12 3z"
            fill="currentColor"
          />
        </svg>
      </RouterLink>

      <!-- Nav (absolute center → visually centered on page) -->
      <nav
        class="pointer-events-none absolute left-1/2 top-1/2 hidden -translate-x-1/2 -translate-y-1/2 items-center gap-1 lg:flex"
      >
        <RouterLink
          v-for="item in navItems"
          :key="item.key"
          :to="item.to"
          class="group pointer-events-auto relative inline-flex h-10 items-center px-4 text-sm font-medium transition-colors"
          :class="route.meta?.tab === item.key ? 'text-fg' : 'text-fg-muted hover:text-fg'"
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
          class="hidden h-8 w-44 items-center gap-2 rounded-full bg-bg-subtle px-3 text-xs text-fg-subtle ring-1 ring-border/60 transition-colors hover:ring-border hover:text-fg-muted lg:inline-flex"
          @click="openSearch"
        >
          <svg
            width="13"
            height="13"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            class="shrink-0"
          >
            <circle cx="11" cy="11" r="7" />
            <path d="M20 20l-3-3" stroke-linecap="round" />
          </svg>
          <span class="min-w-0 flex-1 truncate whitespace-nowrap text-left">
            {{ t('common.search') }}
          </span>
          <kbd
            class="shrink-0 rounded-md bg-bg px-1.5 py-0.5 font-mono text-[10px] leading-none text-fg-muted ring-1 ring-border/60"
          >
            {{ isMac ? '⌘' : 'Ctrl' }} K
          </kbd>
        </button>

        <button
          class="inline-flex h-9 w-9 items-center justify-center rounded-full text-fg-muted ring-1 ring-border/60 transition-colors hover:bg-bg-subtle hover:text-fg hover:ring-border lg:hidden"
          :aria-label="t('common.search')"
          @click="openMobileSearch"
        >
          <svg
            width="17"
            height="17"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.9"
            aria-hidden="true"
          >
            <circle cx="11" cy="11" r="7" />
            <path d="M20 20l-3-3" stroke-linecap="round" />
          </svg>
        </button>

        <ThemeToggle />
        <LanguageToggle />
        <ContactDropdown class="hidden lg:block" />

        <button
          class="inline-flex h-9 w-9 items-center justify-center rounded-full text-fg-muted ring-1 ring-border/60 transition-colors hover:bg-bg-subtle hover:text-fg hover:ring-border lg:hidden"
          :aria-expanded="mobileMenuOpen"
          :aria-label="t('common.toggleNavigation')"
          @click="mobileMenuOpen = !mobileMenuOpen"
        >
          <svg
            v-if="!mobileMenuOpen"
            key="menu"
            width="18"
            height="18"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.9"
            stroke-linecap="round"
            aria-hidden="true"
          >
            <path d="M4 7h16M4 12h16M4 17h16" />
          </svg>
          <svg
            v-else
            key="close"
            width="18"
            height="18"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.9"
            stroke-linecap="round"
            aria-hidden="true"
          >
            <path d="M6 6l12 12M18 6L6 18" />
          </svg>
        </button>
      </div>
    </div>

    <Transition name="mobile-menu">
      <div
        v-if="mobileMenuOpen"
        class="absolute inset-x-0 top-full max-h-[calc(100vh-4rem)] overflow-y-auto border-t border-border-subtle bg-bg shadow-island lg:hidden"
      >
        <div class="mx-auto max-w-7xl px-4 py-4 sm:px-6">
          <nav class="grid gap-1" :aria-label="t('common.mobileNavigation')">
            <RouterLink
              v-for="item in navItems"
              :key="item.key"
              :to="item.to"
              class="flex h-11 items-center justify-between rounded-lg px-3 text-sm font-medium transition-colors"
              :class="
                route.meta?.tab === item.key
                  ? 'bg-bg-subtle text-fg'
                  : 'text-fg-muted hover:bg-bg-subtle hover:text-fg'
              "
              @click="closeMobileMenu"
            >
              <span>{{ item.label }}</span>
              <span
                class="h-1.5 w-1.5 rounded-full bg-fg transition-opacity"
                :class="route.meta?.tab === item.key ? 'opacity-100' : 'opacity-0'"
              />
            </RouterLink>
          </nav>

          <div v-if="mobileContactItems.length > 0" class="mt-4 border-t border-border-subtle pt-4">
            <div class="grid gap-1">
              <a
                v-for="item in mobileContactItems"
                :key="item.key"
                :href="item.url"
                target="_blank"
                rel="noopener noreferrer"
                class="flex min-h-11 items-center justify-between gap-3 rounded-lg px-3 py-2 text-sm text-fg-muted transition-colors hover:bg-bg-subtle hover:text-fg"
                @click="closeMobileMenu"
              >
                <span class="capitalize">{{ item.key }}</span>
                <span class="truncate text-xs text-fg-subtle">{{ item.account }}</span>
              </a>
            </div>
          </div>
        </div>
      </div>
    </Transition>

    <SearchModal v-if="searchModalReady" />
  </header>
</template>

<style scoped>
.mobile-menu-enter-active,
.mobile-menu-leave-active {
  transition:
    opacity 0.18s ease,
    transform 0.18s ease;
}

.mobile-menu-enter-from,
.mobile-menu-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}
</style>
