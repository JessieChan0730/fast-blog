<script setup lang="ts">
import { useTranslation } from 'i18next-vue'
import { useThemeStore } from '@/stores/theme.store'

const theme = useThemeStore()
const { t } = useTranslation()
</script>

<template>
  <button
    class="relative inline-flex h-9 w-9 items-center justify-center rounded-full text-fg-muted ring-1 ring-border/60 transition-colors hover:bg-bg-subtle hover:text-fg hover:ring-border"
    :aria-label="theme.isDark ? t('common.switchToLight') : t('common.switchToDark')"
    @click="theme.toggle()"
  >
    <Transition name="theme-fade" mode="out-in">
      <svg
        v-if="!theme.isDark"
        key="sun"
        width="18"
        height="18"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.8"
        stroke-linecap="round"
      >
        <circle cx="12" cy="12" r="4" />
        <path
          d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M5.6 18.4L7 17M17 7l1.4-1.4"
        />
      </svg>
      <svg
        v-else
        key="moon"
        width="18"
        height="18"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.8"
        stroke-linecap="round"
        stroke-linejoin="round"
      >
        <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" />
      </svg>
    </Transition>
  </button>
</template>

<style scoped>
.theme-fade-enter-active,
.theme-fade-leave-active {
  transition:
    opacity 0.18s ease,
    transform 0.18s ease;
}
.theme-fade-enter-from {
  opacity: 0;
  transform: rotate(-30deg) scale(0.85);
}
.theme-fade-leave-to {
  opacity: 0;
  transform: rotate(30deg) scale(0.85);
}
</style>
