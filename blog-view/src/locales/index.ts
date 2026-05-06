import type { App } from 'vue'
import i18next from 'i18next'
import I18NextVue from 'i18next-vue'

import zhCN from './zh-CN'
import enUS from './en-US'

const STORAGE_KEY = 'blog:locale'

export type LocaleCode = 'zh-CN' | 'en-US'

function detectLocale(): LocaleCode {
  try {
    const saved = localStorage.getItem(STORAGE_KEY) as LocaleCode | null
    if (saved === 'zh-CN' || saved === 'en-US') return saved
  } catch {
    /* ignore */
  }
  const lang = navigator.language || 'zh-CN'
  return lang.toLowerCase().startsWith('zh') ? 'zh-CN' : 'en-US'
}

export async function setupI18n(app: App) {
  const lng = detectLocale()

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
  return i18next
}

export function setLocale(code: LocaleCode) {
  i18next.changeLanguage(code)
  try {
    localStorage.setItem(STORAGE_KEY, code)
  } catch {
    /* ignore */
  }
}
