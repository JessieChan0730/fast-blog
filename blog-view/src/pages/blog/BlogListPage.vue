<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useTranslation } from 'i18next-vue'

import BlogCategoryTabs from '@/components/blog/BlogCategoryTabs.vue'
import BasePagination from '@/components/common/BasePagination.vue'
import BlogListItem from './components/BlogListItem.vue'
import type { BlogCategory, BlogPost } from '@/types/blog'
import { useAppStore } from '@/stores/app.store'

const { t } = useTranslation()
const app = useAppStore()

/**
 * Mock data — backend not ready yet. Once `services/blog.service.ts` is
 * wired up these constants will be replaced by API calls.
 */
const categories = ref<BlogCategory[]>([
  { id: 'agent', name: 'Agent' },
  { id: 'csapp', name: 'CSAPP' },
  { id: 'database', name: 'DataBase' },
  { id: 'llm', name: 'LLM' },
  { id: 'rag', name: 'RAG' },
  { id: 'agent-lower', name: 'agent' },
  { id: 'algs4', name: 'algs4' },
  { id: 'cs231n', name: 'cs231n' },
  { id: 'langgraph', name: 'langgraph' },
  { id: 'misc', name: '杂项' },
  { id: 'deep-learning', name: '深度学习' },
  { id: 'algorithm', name: '算法' },
])

const allPosts = ref<BlogPost[]>([
  {
    id: 1,
    title: '深入理解 FastAPI 依赖注入',
    excerpt:
      '本文详细介绍了 FastAPI 中依赖注入的核心原理与使用方法，并通过实际案例帮助你更好地理解其在项目开发中的应用。',
    publishedAt: '2024-05-20',
    views: 1234,
    tags: [
      { id: 't1', name: 'FastAPI' },
      { id: 't2', name: 'Python' },
      { id: 't3', name: '后端开发' },
    ],
  },
  {
    id: 2,
    title: '使用 Docker 构建高效的开发环境',
    excerpt:
      '记录了如何使用 Docker 快速搭建一个一致、可复现的开发环境，提升开发效率，避免「在我机器上可以运行」的问题。',
    publishedAt: '2024-05-12',
    views: 860,
    tags: [
      { id: 't4', name: 'Docker' },
      { id: 't5', name: 'DevOps' },
      { id: 't6', name: '环境搭建' },
    ],
  },
  {
    id: 3,
    title: '基于 Next.js 14 构建个人博客',
    excerpt:
      '分享基于 Next.js 14 + Tailwind CSS + Markdown 构建个人博客的完整过程，包括项目结构设计、性能优化与部署实践。',
    publishedAt: '2024-04-28',
    views: 2100,
    tags: [
      { id: 't7', name: 'Next.js' },
      { id: 't8', name: '前端开发' },
      { id: 't9', name: '部署' },
    ],
  },
  {
    id: 4,
    title: 'LLM 应用开发入门指南',
    excerpt:
      '从零开始了解大语言模型应用开发，涵盖 Prompt 设计、模型调用、流式响应等基础知识与实战技巧。',
    publishedAt: '2024-04-15',
    views: 540,
    tags: [
      { id: 't10', name: 'LLM' },
      { id: 't11', name: 'AI' },
      { id: 't12', name: '应用开发' },
    ],
  },
])

const activeCategory = ref<string | number | null>(null)
const currentPage = ref(1)
const pageSize = 4

const filtered = computed(() =>
  activeCategory.value === null
    ? allPosts.value
    : allPosts.value.filter((p) => p.category?.id === activeCategory.value),
)

// Mocked total to match the design (10 pages of "…")
const total = computed(() => Math.max(filtered.value.length, 40))

const pagedPosts = computed(() => {
  const start = (currentPage.value - 1) * pageSize
  return filtered.value.slice(start, start + pageSize)
})

function onCategoryChange(v: string | number | null) {
  activeCategory.value = v
  currentPage.value = 1
}

onMounted(() => {
  document.title = `${app.siteConfig.siteName} · ${t('nav.blog')}`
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

    <!-- Blog list -->
    <ul v-if="pagedPosts.length" class="mt-8 space-y-4">
      <li v-for="post in pagedPosts" :key="post.id">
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
    <div class="mt-12 flex justify-center">
      <BasePagination
        v-model="currentPage"
        :total="total"
        :page-size="pageSize"
      />
    </div>
  </section>
</template>
