<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { useTranslation } from 'i18next-vue'

import BlogToc from '@/components/blog/BlogToc.vue'
import RelatedArticleList from '@/components/blog/RelatedArticleList.vue'
import MarkdownRenderer from '@/components/blog/MarkdownRenderer.vue'
import CommentSection from '@/components/blog/CommentSection.vue'
import type { BlogPost } from '@/types/blog'
import type { Comment } from '@/types/comment'
import { formatDate } from '@/utils/date'
import { useAppStore } from '@/stores/app.store'

const { t } = useTranslation()
const app = useAppStore()

/**
 * Mock data — backend not ready yet. Once the corresponding services
 * (`blog.service.ts`, `comment.service.ts`) are wired up these constants
 * will be replaced by real API calls.
 */
const relatedPosts = ref<BlogPost[]>([
  { id: 2, title: '使用 Docker 构建高效的开发环境' },
  { id: 3, title: '基于 Next.js 14 构建个人博客' },
  { id: 1, title: 'FastAPI 依赖注入深度解析' },
  { id: 4, title: 'LLM 应用开发入门指南' },
  { id: 5, title: 'Python 异步编程完全指南' },
  { id: 6, title: '从 0 到 1 设计一个 Web 框架' },
  { id: 7, title: '数据库索引优化最佳实践' },
  { id: 8, title: '微服务架构设计的思考' },
  { id: 9, title: 'Git 分支管理策略与最佳实践' },
  { id: 10, title: '浅谈系统设计中的缓存设计' },
])

const articleMarkdown = `## 1. 什么是依赖注入

依赖注入（Dependency Injection，DI）是一种设计模式，它通过将依赖的创建和管理交由外部容器来实现解耦。在 FastAPI 中，依赖注入是其核心特性之一。

\`\`\`python
from fastapi import FastAPI, Depends

def get_db():
    db = Database()
    try:
        yield db
    finally:
        db.close()

app = FastAPI()

@app.get("/items/")
def read_items(db: Database = Depends(get_db)):
    return db.query_items()
\`\`\`

## 2. 核心原理

FastAPI 的依赖注入基于函数参数的声明式定义。通过 Depends，我们可以将依赖项注入到路径操作函数中。其核心流程如下：

- 分析路径操作函数的参数
- 识别使用 Depends 的依赖项
- 解析并执行依赖函数
- 将结果注入到路径操作函数中

## 3. 进阶用法

我们可以在依赖中嵌套依赖：

\`\`\`python
def get_current_user(token: str = Depends(oauth2_scheme)):
    user = get_user(token)
    if not user:
        raise HTTPException(status_code=401)
    return user

def get_current_active_user(
    user: User = Depends(get_current_user),
):
    if not user.is_active:
        raise HTTPException(status_code=400)
    return user
\`\`\`

### 3.1 嵌套依赖

依赖可以嵌套使用，FastAPI 会自动按顺序解析。

### 3.2 带参数的依赖

通过类作为依赖，可以接受外部参数。

### 3.3 全局依赖

在应用层面注册的依赖会作用于所有路由。

## 4. 总结

依赖注入使得 FastAPI 应用更加模块化、可测试和可维护。合理使用依赖注入，可以显著提升代码的可读性和可扩展性。
`

const post = ref<BlogPost>({
  id: 1,
  title: '深入理解 FastAPI 依赖注入',
  excerpt:
    '本文详细介绍了 FastAPI 中依赖注入的核心原理与使用方法，并通过实际案例帮助你更好地理解其在项目开发中的应用。',
  publishedAt: '2024-05-20',
  readingMinutes: 12,
  views: 1234,
  tags: [
    { id: 't1', name: 'FastAPI' },
    { id: 't2', name: 'Python' },
    { id: 't3', name: '后端开发' },
  ],
  content: articleMarkdown,
})

const comments = ref<Comment[]>([
  {
    id: 'c1',
    postId: 1,
    author: { name: 'Alice' },
    content: '写得非常清晰！对理解 FastAPI 的依赖注入帮助很大 👍',
    createdAt: new Date(Date.now() - 1000 * 60 * 60 * 24 * 2).toISOString(),
    likes: 6,
    children: [
      {
        id: 'c1-r1',
        postId: 1,
        parentId: 'c1',
        author: { name: 'Bob' },
        content: '@Alice 我也这么觉得，文章里的嵌套依赖那段尤其有用。',
        createdAt: new Date(Date.now() - 1000 * 60 * 60 * 24 * 1).toISOString(),
        likes: 2,
      },
      {
        id: 'c1-r2',
        postId: 1,
        parentId: 'c1',
        author: { name: 'Carol' },
        content: '@Alice 同感，期待作者写续篇 ✨',
        createdAt: new Date(Date.now() - 1000 * 60 * 60 * 12).toISOString(),
        likes: 0,
      },
    ],
  },
  {
    id: 'c2',
    postId: 1,
    author: { name: 'Bob' },
    content: '请问在实际项目中，依赖的粒度如何划分比较合适？',
    createdAt: new Date(Date.now() - 1000 * 60 * 60 * 24 * 3).toISOString(),
    likes: 2,
  },
  {
    id: 'c3',
    postId: 1,
    author: { name: 'Cathy' },
    content: '收藏了，下次写 API 的时候来对照实践 💪',
    createdAt: new Date(Date.now() - 1000 * 60 * 60 * 24 * 5).toISOString(),
    likes: 1,
  },
  {
    id: 'c4',
    postId: 1,
    author: { name: 'David' },
    content: '请教下嵌套依赖会不会带来性能问题？',
    createdAt: new Date(Date.now() - 1000 * 60 * 60 * 24 * 7).toISOString(),
    likes: 0,
  },
])

const totalComments = ref(12)

watch(
  () => post.value.title,
  (title) => {
    document.title = `${title} · ${app.siteConfig.siteName}`
  },
  { immediate: false },
)

onMounted(() => {
  document.title = `${post.value.title} · ${app.siteConfig.siteName}`
})
</script>

<template>
  <section class="mx-auto w-full max-w-7xl px-6 py-10 md:py-12">
    <!-- Back to list -->
    <div>
      <RouterLink
        to="/blog"
        class="inline-flex items-center gap-1.5 text-sm text-fg-muted transition-colors hover:text-fg"
      >
        <svg
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.8"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path d="M15 6l-6 6 6 6" />
        </svg>
        {{ t('blog.backToList') }}
      </RouterLink>
    </div>

    <!-- Three-column layout -->
    <div
      class="mt-6 grid gap-10 md:grid-cols-[200px_minmax(0,1fr)] lg:grid-cols-[200px_minmax(0,1fr)_200px]"
    >
      <!-- Left: related articles -->
      <aside class="hidden md:block">
        <div class="sticky top-24">
          <RelatedArticleList
            :list="relatedPosts"
            :title="t('blog.relatedTitle')"
          />
        </div>
      </aside>

      <!-- Middle: article -->
      <article class="min-w-0">
        <header>
          <h1 class="text-2xl font-bold leading-tight tracking-tight text-fg md:text-3xl">
            {{ post.title }}
          </h1>
          <p
            v-if="post.excerpt"
            class="mt-4 text-sm leading-relaxed text-fg-muted md:text-base"
          >
            {{ post.excerpt }}
          </p>

          <!-- Meta row -->
          <div
            class="mt-5 flex flex-wrap items-center gap-x-3 gap-y-2 text-xs text-fg-subtle"
          >
            <span
              v-if="post.publishedAt"
              class="inline-flex items-center gap-1.5"
            >
              <svg
                width="13"
                height="13"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <circle cx="12" cy="12" r="9" />
                <path d="M12 7v5l3 2" />
              </svg>
              {{ formatDate(post.publishedAt) }}
            </span>

            <ul
              v-if="post.tags && post.tags.length"
              class="flex flex-wrap items-center gap-2"
            >
              <li
                v-for="tag in post.tags"
                :key="tag.id"
                class="inline-flex h-6 items-center rounded-full bg-bg-subtle px-2.5 text-[11px] text-fg-muted ring-1 ring-border"
              >
                {{ tag.name }}
              </li>
            </ul>

            <span
              v-if="post.readingMinutes"
              class="inline-flex items-center gap-1.5"
            >
              <svg
                width="13"
                height="13"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <path d="M2 12h6l2-3 4 6 2-3h6" />
              </svg>
              {{ t('blog.readingMinutes', { minutes: post.readingMinutes }) }}
            </span>
          </div>
        </header>

        <!-- Body -->
        <div class="mt-8">
          <MarkdownRenderer :source="post.content ?? ''" />
        </div>

        <!-- Footer: views + share -->
        <footer
          class="mt-12 flex flex-wrap items-center justify-between gap-4 border-t border-border-subtle pt-6"
        >
          <span class="inline-flex items-center gap-1.5 text-sm text-fg-muted">
            <svg
              width="16"
              height="16"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" />
              <circle cx="12" cy="12" r="3" />
            </svg>
            <span class="font-medium text-fg">{{ post.views ?? 0 }}</span>
            <span>{{ t('blog.views') }}</span>
          </span>

          <div class="flex items-center gap-3 text-fg-muted">
            <span class="text-sm">{{ t('blog.share') }}:</span>
            <a
              href="#"
              aria-label="Copy link"
              class="inline-flex h-8 w-8 items-center justify-center rounded-full ring-1 ring-border transition-colors hover:bg-bg-subtle hover:text-fg"
            >
              <svg
                width="14"
                height="14"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <path d="M10 13a5 5 0 0 0 7.07 0l3-3a5 5 0 0 0-7.07-7.07l-1.5 1.5" />
                <path d="M14 11a5 5 0 0 0-7.07 0l-3 3a5 5 0 0 0 7.07 7.07l1.5-1.5" />
              </svg>
            </a>
            <a
              href="#"
              aria-label="Share on GitHub"
              class="inline-flex h-8 w-8 items-center justify-center rounded-full ring-1 ring-border transition-colors hover:bg-bg-subtle hover:text-fg"
            >
              <svg
                width="14"
                height="14"
                viewBox="0 0 24 24"
                fill="currentColor"
                aria-hidden="true"
              >
                <path
                  d="M12 .5C5.7.5.5 5.7.5 12c0 5.1 3.3 9.4 7.8 10.9.6.1.8-.2.8-.6v-2c-3.2.7-3.9-1.4-3.9-1.4-.5-1.3-1.3-1.7-1.3-1.7-1.1-.7.1-.7.1-.7 1.2.1 1.8 1.2 1.8 1.2 1 1.7 2.7 1.2 3.4.9.1-.7.4-1.2.7-1.5-2.5-.3-5.2-1.3-5.2-5.6 0-1.2.4-2.2 1.2-3-.1-.3-.5-1.5.1-3.1 0 0 1-.3 3.3 1.2 1-.3 2-.4 3-.4s2 .1 3 .4c2.3-1.5 3.3-1.2 3.3-1.2.7 1.6.2 2.8.1 3.1.7.8 1.2 1.8 1.2 3 0 4.3-2.7 5.3-5.2 5.6.4.3.8 1 .8 2v3c0 .3.2.7.8.6 4.5-1.5 7.8-5.8 7.8-10.9C23.5 5.7 18.3.5 12 .5z"
                />
              </svg>
            </a>
            <a
              href="#"
              aria-label="Share on X"
              class="inline-flex h-8 w-8 items-center justify-center rounded-full ring-1 ring-border transition-colors hover:bg-bg-subtle hover:text-fg"
            >
              <svg
                width="13"
                height="13"
                viewBox="0 0 24 24"
                fill="currentColor"
                aria-hidden="true"
              >
                <path
                  d="M18.244 2H21.5l-7.5 8.57L22.5 22h-6.78l-5.31-6.94L4.32 22H1.06l8.02-9.16L1.5 2h6.94l4.8 6.34L18.244 2zm-1.18 18h1.86L7.04 4H5.06l11.99 16z"
                />
              </svg>
            </a>
            <a
              href="#"
              aria-label="Share on LinkedIn"
              class="inline-flex h-8 w-8 items-center justify-center rounded-full ring-1 ring-border transition-colors hover:bg-bg-subtle hover:text-fg"
            >
              <svg
                width="14"
                height="14"
                viewBox="0 0 24 24"
                fill="currentColor"
                aria-hidden="true"
              >
                <path
                  d="M20.45 20.45h-3.55v-5.57c0-1.33-.03-3.05-1.86-3.05-1.86 0-2.15 1.45-2.15 2.95v5.67h-3.55V9h3.41v1.56h.05c.48-.9 1.65-1.86 3.4-1.86 3.64 0 4.31 2.4 4.31 5.52v6.23zM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13zM7.12 20.45H3.56V9h3.56v11.45zM22.22 0H1.78C.8 0 0 .77 0 1.73v20.54C0 23.22.8 24 1.78 24h20.44c.98 0 1.78-.78 1.78-1.73V1.73C24 .77 23.2 0 22.22 0z"
                />
              </svg>
            </a>
          </div>
        </footer>

        <!-- Comments -->
        <CommentSection
          :post-id="post.id"
          :comments="comments"
          :total="totalComments"
        />
      </article>

      <!-- Right: TOC -->
      <aside class="hidden lg:block">
        <div class="sticky top-24">
          <BlogToc :title="t('blog.tocTitle')" />
        </div>
      </aside>
    </div>
  </section>
</template>
