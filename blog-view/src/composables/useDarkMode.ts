import { useThemeStore } from '@/stores/theme.store'
import { storeToRefs } from 'pinia'

export function useDarkMode() {
  const store = useThemeStore()
  const { isDark, mode } = storeToRefs(store)
  return {
    isDark,
    mode,
    toggle: store.toggle,
    setMode: store.setMode,
  }
}
