<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useTranslation } from 'i18next-vue'

import BlogCategoryTabs from '@/components/blog/BlogCategoryTabs.vue'
import BasePagination from '@/components/common/BasePagination.vue'
import LoadingState from '@/components/common/LoadingState.vue'
import BlogListItem from './components/BlogListItem.vue'
import type { BlogCategory, BlogPost } from '@/types/blog'
import { blogService } from '@/services/blog.service'
import { categoryService } from '@/services/category.service'
import { useAppStore } from '@/stores/app.store'

const { t } = useTranslation()
const app = useAppStore()

const categories = ref<BlogCategory[]>([])
const posts = ref<BlogPost[]>([])
const activeCategory = ref<string | number | null>(null)
const currentPage = ref(1)
const total = ref(0)
const loading = ref(false)
const error = ref<string | null>(null)
const pageSize = 6

async function loadCategories() {
  try {
    categories.value = await categoryService.list({ type: 'blog' })
  } catch (e) {
    console.error('[blog categories]', e)
    categories.value = []
  }
}

async function loadPosts(page = currentPage.value) {
  loading.value = true
  error.value = null
  try {
    const data = await blogService.list({
      page,
      pageSize,
      categoryId: activeCategory.value,
    })
    posts.value = data.list
    total.value = data.total
    currentPage.value = data.page
  } catch (e) {
    error.value = (e as Error).message || 'Failed to load posts'
    posts.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

function onCategoryChange(value: string | number | null) {
  activeCategory.value = value
  currentPage.value = 1
  void loadPosts(1)
}

function onPageChange(page: number) {
  currentPage.value = page
  void loadPosts(page)
}

onMounted(() => {
  document.title = `${app.siteConfig.siteName} - ${t('nav.blog')}`
  void Promise.all([loadCategories(), loadPosts(1)])
})
</script>

<template>
  <section class="mx-auto w-full max-w-5xl px-6 py-12 md:py-14">
    <!-- Page header -->
    <header>
      <h1 class="text-3xl font-bold tracking-tight text-fg md:text-4xl">
        {{ t('blog.title') }}
      </h1>
      <p class="mt-3 text-sm text-fg-muted md:text-base">
        {{ t('blog.subtitle') }}
      </p>
    </header>

    <!-- Category filter -->
    <div class="mt-10 flex flex-wrap items-center gap-x-3 gap-y-2">
      <span class="shrink-0 text-sm text-fg-muted">{{ t('blog.category') }}:</span>
      <BlogCategoryTabs
        :categories="categories"
        :model-value="activeCategory"
        @update:model-value="onCategoryChange"
      />
    </div>

    <div
      v-if="error"
      class="mt-6 rounded-lg border border-red-500/25 bg-red-500/5 px-4 py-3 text-sm text-red-600"
    >
      {{ error }}
    </div>

    <!-- Blog list -->
    <LoadingState
      v-if="loading && !posts.length"
      :text="t('common.loading')"
    />

    <ul v-else-if="posts.length" class="mt-8 space-y-4">
      <li v-for="post in posts" :key="post.id">
        <BlogListItem :post="post" />
      </li>
    </ul>

    <!-- Empty state -->
    <div
      v-else
      class="mt-16 flex items-center justify-center rounded-2xl border border-dashed border-border py-16 text-sm text-fg-subtle"
    >
      {{ t('blog.empty') }}
    </div>

    <!-- Pagination -->
    <div
      v-if="total > pageSize"
      class="mt-12 flex justify-center"
    >
      <BasePagination
        :model-value="currentPage"
        :total="total"
        :page-size="pageSize"
        @update:model-value="onPageChange"
      />
    </div>
  </section>
</template>
