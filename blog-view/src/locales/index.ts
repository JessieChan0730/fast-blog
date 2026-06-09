import type { App } from 'vue'
import { ref } from 'vue'
import i18next from 'i18next'
import I18NextVue from 'i18next-vue'

import zhCN from './zh-CN'
import enUS from './en-US'

const STORAGE_KEY = 'blog:locale'

export type LocaleCode = 'zh-CN' | 'en-US'

export const currentLocale = ref<LocaleCode>('zh-CN')

let browserLanguageListenerReady = false
let i18nextLanguageListenerReady = false

function normalizeLocale(code?: null | string): LocaleCode {
  return code?.toLowerCase().startsWith('zh') ? 'zh-CN' : 'en-US'
}

function readSavedLocale(): LocaleCode | null {
  try {
    if (typeof window === 'undefined') return null
    const saved = window.localStorage.getItem(STORAGE_KEY) as LocaleCode | null
    if (saved === 'zh-CN' || saved === 'en-US') return saved
  } catch {
    /* ignore */
  }
  return null
}

function getBrowserLocale(): LocaleCode {
  if (typeof navigator === 'undefined') return 'zh-CN'
  return normalizeLocale(navigator.languages?.[0] ?? navigator.language)
}

function detectLocale(): LocaleCode {
  return readSavedLocale() ?? getBrowserLocale()
}

function writeSavedLocale(code: LocaleCode) {
  try {
    if (typeof window === 'undefined') return
    window.localStorage.setItem(STORAGE_KEY, code)
  } catch {
    /* ignore */
  }
}

function bindBrowserLanguageListener() {
  if (browserLanguageListenerReady || typeof window === 'undefined') return

  window.addEventListener('languagechange', () => {
    if (readSavedLocale()) return
    setLocale(getBrowserLocale(), { persist: false })
  })
  browserLanguageListenerReady = true
}

function bindI18nextLanguageListener() {
  if (i18nextLanguageListenerReady) return

  i18next.on('languageChanged', (language) => {
    currentLocale.value = normalizeLocale(language)
  })
  i18nextLanguageListenerReady = true
}

export async function setupI18n(app: App) {
  const lng = detectLocale()
  currentLocale.value = lng
  bindI18nextLanguageListener()

  await i18next.init({
    lng,
    fallbackLng: 'zh-CN',
    resources: {
      'zh-CN': { translation: zhCN },
      'en-US': { translation: enUS },
    },
    interpolation: { escapeValue: false },
  })

  app.use(I18NextVue, { i18next })
  bindBrowserLanguageListener()
  return i18next
}

export function setLocale(code: LocaleCode, options: { persist?: boolean } = {}) {
  void i18next.changeLanguage(code)
  if (options.persist ?? true) writeSavedLocale(code)
}
