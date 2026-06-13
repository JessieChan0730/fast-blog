<script setup lang="ts">
import { computed, ref } from 'vue'
import { onClickOutside } from '@vueuse/core'
import { useTranslation } from 'i18next-vue'

import { currentLocale, setLocale, type LocaleCode } from '@/locales'

const { t } = useTranslation()
const open = ref(false)
const wrapper = ref<HTMLElement | null>(null)

const languageOptions = computed<Array<{ label: string; value: LocaleCode }>>(() => [
  { label: t('common.languageChinese'), value: 'zh-CN' },
  { label: t('common.languageEnglish'), value: 'en-US' },
])

const currentOption = computed(
  () =>
    languageOptions.value.find((item) => item.value === currentLocale.value) ??
    languageOptions.value[0],
)

onClickOutside(wrapper, () => {
  open.value = false
})

function selectLocale(locale: LocaleCode) {
  if (locale !== currentLocale.value) {
    setLocale(locale)
  }
  open.value = false
}
</script>

<template>
  <div ref="wrapper" class="relative">
    <button
      type="button"
      class="inline-flex h-9 w-9 items-center justify-center rounded-full text-fg-muted ring-1 ring-border/60 transition-colors hover:bg-bg-subtle hover:text-fg hover:ring-border"
      :aria-label="t('common.language')"
      :aria-expanded="open"
      aria-haspopup="menu"
      :title="currentOption?.label"
      @click="open = !open"
      @keydown.escape.stop="open = false"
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
        aria-hidden="true"
      >
        <circle cx="12" cy="12" r="9" />
        <path d="M3 12h18" />
        <path d="M12 3a13.5 13.5 0 0 1 0 18" />
        <path d="M12 3a13.5 13.5 0 0 0 0 18" />
      </svg>
    </button>

    <Transition name="dropdown">
      <div
        v-if="open"
        class="absolute right-0 top-full z-30 mt-2 w-40 origin-top-right card-surface overflow-hidden"
        role="menu"
      >
        <ul class="py-1.5">
          <li v-for="item in languageOptions" :key="item.value">
            <button
              type="button"
              class="flex w-full items-center gap-3 px-3 py-2.5 text-left text-sm text-fg transition-colors hover:bg-bg-subtle"
              role="menuitemradio"
              :aria-checked="currentLocale === item.value"
              @click="selectLocale(item.value)"
            >
              <span class="flex-1">{{ item.label }}</span>
              <svg
                v-if="currentLocale === item.value"
                width="15"
                height="15"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
                class="text-fg"
                aria-hidden="true"
              >
                <path d="M20 6 9 17l-5-5" />
              </svg>
            </button>
          </li>
        </ul>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.dropdown-enter-active,
.dropdown-leave-active {
  transition:
    opacity 0.18s ease,
    transform 0.18s ease;
}

.dropdown-enter-from,
.dropdown-leave-to {
  opacity: 0;
  transform: translateY(-6px) scale(0.98);
}
</style>
