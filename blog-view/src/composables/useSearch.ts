import { ref, watch } from 'vue'
import { useDebounceFn } from '@vueuse/core'

import { searchService, type SearchResult } from '@/services/search.service'

export function useSearch(debounceMs = 300, limit = 10) {
  const keyword = ref('')
  const loading = ref(false)
  const result = ref<SearchResult | null>(null)
  const error = ref<string | null>(null)
  let requestId = 0

  const run = useDebounceFn(async (q: string, currentRequestId: number) => {
    const query = q.trim()

    if (!query || currentRequestId !== requestId) {
      return
    }

    loading.value = true
    error.value = null

    try {
      const nextResult = await searchService.search(query, limit)
      if (currentRequestId === requestId) {
        result.value = nextResult
      }
    } catch (e) {
      if (currentRequestId === requestId) {
        error.value = (e as Error).message
        result.value = null
      }
    } finally {
      if (currentRequestId === requestId) {
        loading.value = false
      }
    }
  }, debounceMs)

  watch(keyword, (v) => {
    const currentRequestId = ++requestId
    if (!v.trim()) {
      result.value = null
      error.value = null
      loading.value = false
      return
    }
    result.value = null
    error.value = null
    loading.value = true
    void run(v, currentRequestId)
  })

  return { keyword, loading, result, error }
}
