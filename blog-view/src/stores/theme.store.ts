import { defineStore } from 'pinia'
import { ref, watch } from 'vue'

type ThemeMode = 'light' | 'dark' | 'system'

const STORAGE_KEY = 'blog:theme'

function applyDarkClass(isDark: boolean) {
  const root = document.documentElement
  root.classList.toggle('dark', isDark)
  // keep meta theme-color in sync for mobile
  const meta = document.querySelector('meta[name="theme-color"]')
  if (meta) meta.setAttribute('content', isDark ? '#0c0c0e' : '#ffffff')
}

export const useThemeStore = defineStore('theme', () => {
  const mode = ref<ThemeMode>('system')
  const isDark = ref(false)

  function resolveDark(currentMode: ThemeMode): boolean {
    if (currentMode === 'dark') return true
    if (currentMode === 'light') return false
    return window.matchMedia('(prefers-color-scheme: dark)').matches
  }

  function init() {
    const saved = localStorage.getItem(STORAGE_KEY) as ThemeMode | null
    mode.value = saved ?? 'system'
    isDark.value = resolveDark(mode.value)
    applyDarkClass(isDark.value)

    // System preference watcher (only relevant when mode === 'system')
    const mql = window.matchMedia('(prefers-color-scheme: dark)')
    const handler = (e: MediaQueryListEvent) => {
      if (mode.value === 'system') {
        isDark.value = e.matches
        applyDarkClass(isDark.value)
      }
    }
    if (mql.addEventListener) mql.addEventListener('change', handler)
    else mql.addListener(handler)
  }

  function setMode(next: ThemeMode) {
    mode.value = next
    localStorage.setItem(STORAGE_KEY, next === 'system' ? 'system' : next)
    isDark.value = resolveDark(next)
    applyDarkClass(isDark.value)
  }

  function toggle() {
    // Toggling explicitly between light/dark – breaking out of "system".
    setMode(isDark.value ? 'light' : 'dark')
  }

  watch(isDark, (v) => {
    applyDarkClass(v)
  })

  return { mode, isDark, init, setMode, toggle }
})
