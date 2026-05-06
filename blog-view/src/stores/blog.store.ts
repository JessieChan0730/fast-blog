import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import type { BlogCategory } from '@/types/blog'

/**
 * Local UI state for the blog list view (active category, page, etc.).
 * Server data is fetched ad-hoc by the page using services.
 */
export const useBlogStore = defineStore('blog', () => {
  const categories = ref<BlogCategory[]>([])
  const activeCategoryId = ref<string | number | null>(null)
  const page = ref(1)
  const pageSize = ref(10)

  const activeCategory = computed(() =>
    categories.value.find((c) => c.id === activeCategoryId.value) ?? null,
  )

  function setCategories(list: BlogCategory[]) {
    categories.value = list
  }
  function selectCategory(id: string | number | null) {
    activeCategoryId.value = id
    page.value = 1
  }
  function setPage(p: number) {
    page.value = p
  }

  return {
    categories,
    activeCategoryId,
    activeCategory,
    page,
    pageSize,
    setCategories,
    selectCategory,
    setPage,
  }
})
