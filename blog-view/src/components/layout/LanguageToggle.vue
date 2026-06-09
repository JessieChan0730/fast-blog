<script setup lang="ts">
import { computed } from 'vue'
import { useTranslation } from 'i18next-vue'

import { currentLocale, setLocale, type LocaleCode } from '@/locales'

const { t } = useTranslation()

const nextLocale = computed<LocaleCode>(() => (currentLocale.value === 'zh-CN' ? 'en-US' : 'zh-CN'))
const currentLabel = computed(() => (currentLocale.value === 'zh-CN' ? '中' : 'EN'))
const targetLanguageLabel = computed(() =>
  nextLocale.value === 'zh-CN' ? t('common.languageChinese') : t('common.languageEnglish'),
)
const buttonLabel = computed(() =>
  t('common.switchLanguageTo', { language: targetLanguageLabel.value }),
)

function toggleLocale() {
  setLocale(nextLocale.value)
}
</script>

<template>
  <button
    type="button"
    class="inline-flex h-9 min-w-9 items-center justify-center gap-1 rounded-full px-2 text-[11px] font-semibold uppercase leading-none text-fg-muted ring-1 ring-border/60 transition-colors hover:bg-bg-subtle hover:text-fg hover:ring-border"
    :aria-label="buttonLabel"
    :title="buttonLabel"
    @click="toggleLocale"
  >
    <svg
      width="15"
      height="15"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      stroke-width="1.8"
      stroke-linecap="round"
      stroke-linejoin="round"
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18" />
      <path d="M12 3a13.5 13.5 0 0 1 0 18" />
      <path d="M12 3a13.5 13.5 0 0 0 0 18" />
    </svg>
    <span>{{ currentLabel }}</span>
  </button>
</template>
