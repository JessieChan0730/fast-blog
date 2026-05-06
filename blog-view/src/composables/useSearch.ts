import { ref, watch } from 'vue'
import { useDebounceFn } from '@vueuse/core'

import { searchService, type SearchResult } from '@/services/search.service'

export function useSearch(debounceMs = 300) {
  const keyword = ref('')
  const loading = ref(false)
  const result = ref<SearchResult | null>(null)
  const error = ref<string | null>(null)

  const run = useDebounceFn(async (q: string) => {
    if (!q.trim()) {
      result.value = null
      return
    }
    loading.value = true
    error.value = null
    try {
      result.value = await searchService.search(q.trim())
    } catch (e) {
      error.value = (e as Error).message
    } finally {
      loading.value = false
    }
  }, debounceMs)

  watch(keyword, (v) => run(v))

  return { keyword, loading, result, error }
}
