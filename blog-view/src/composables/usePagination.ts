import { computed, ref } from 'vue'

export interface UsePaginationOptions {
  initialPage?: number
  pageSize?: number
}

export function usePagination(options: UsePaginationOptions = {}) {
  const page = ref(options.initialPage ?? 1)
  const pageSize = ref(options.pageSize ?? 10)
  const total = ref(0)

  const totalPages = computed(() =>
    Math.max(1, Math.ceil(total.value / pageSize.value)),
  )

  function goTo(p: number) {
    if (p < 1 || p > totalPages.value) return
    page.value = p
  }
  function next() {
    goTo(page.value + 1)
  }
  function prev() {
    goTo(page.value - 1)
  }
  function reset() {
    page.value = 1
  }

  return { page, pageSize, total, totalPages, goTo, next, prev, reset }
}
