<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { useTranslation } from 'i18next-vue'

import BlogToc from '@/components/blog/BlogToc.vue'
import RelatedArticleList from '@/components/blog/RelatedArticleList.vue'
import MarkdownRenderer from '@/components/blog/MarkdownRenderer.vue'
import CommentSection from '@/components/blog/CommentSection.vue'
import LoadingState from '@/components/common/LoadingState.vue'
import type { BlogPost } from '@/types/blog'
import type { Comment, CommentCreatePayload } from '@/types/comment'
import { blogService } from '@/services/blog.service'
import { commentService } from '@/services/comment.service'
import { formatDate } from '@/utils/date'
import { useAppStore } from '@/stores/app.store'

type CommentSectionExpose = {
  resetMainForm: () => void
  resetReplyForm: () => void
  closeReply: () => void
}

type BlogTocExpose = {
  build: () => void
  clear: () => void
}

const { t } = useTranslation()
const app = useAppStore()
const route = useRoute()
const router = useRouter()

const post = ref<BlogPost | null>(null)
const relatedPosts = ref<BlogPost[]>([])
const comments = ref<Comment[]>([])
const totalComments = ref(0)
const commentPage = ref(1)
const commentPageSize = 5
const loading = ref(false)
const commentsLoading = ref(false)
const submittingComment = ref(false)
const error = ref<string | null>(null)
const commentError = ref<string | null>(null)
const commentSectionRef = ref<CommentSectionExpose | null>(null)
const tocRef = ref<BlogTocExpose | null>(null)

const postId = computed(() => String(route.params.id ?? ''))

async function loadComments(page = commentPage.value) {
  if (!postId.value) return
  commentsLoading.value = true
  commentError.value = null
  try {
    const data = await commentService.list(postId.value, {
      page,
      pageSize: commentPageSize,
    })
    comments.value = data.list
    totalComments.value = data.total
    commentPage.value = data.page
  } catch (e) {
    commentError.value = (e as Error).message || 'Failed to load comments'
    comments.value = []
    totalComments.value = 0
  } finally {
    commentsLoading.value = false
  }
}

async function loadDetail() {
  if (!postId.value) return
  loading.value = true
  error.value = null
  commentError.value = null
  comments.value = []
  totalComments.value = 0
  commentPage.value = 1
  try {
    const [detail, related] = await Promise.all([
      blogService.detail(postId.value),
      blogService.related(postId.value),
    ])
    post.value = detail
    relatedPosts.value = related
    document.title = `${detail.title} - ${app.siteConfig.siteName}`
    await nextTick()
    tocRef.value?.build()
    await loadComments(1)
  } catch (e) {
    const message = (e as Error).message || 'Failed to load post'
    error.value = message
    post.value = null
    relatedPosts.value = []
    tocRef.value?.clear()
  } finally {
    loading.value = false
  }
}

function onCommentPageChange(page: number) {
  commentPage.value = page
  void loadComments(page)
}

async function onSubmitComment(payload: CommentCreatePayload) {
  if (!postId.value) return
  submittingComment.value = true
  commentError.value = null
  try {
    await commentService.create(postId.value, payload)
    commentPage.value = 1
    await loadComments(1)
    if (payload.parentId == null) {
      commentSectionRef.value?.resetMainForm()
    } else {
      commentSectionRef.value?.resetReplyForm()
      commentSectionRef.value?.closeReply()
    }
  } catch (e) {
    commentError.value = (e as Error).message || 'Failed to submit comment'
  } finally {
    submittingComment.value = false
  }
}

watch(
  () => route.params.id,
  async () => {
    await loadDetail()
  },
)

onMounted(() => {
  document.title = `${app.siteConfig.siteName} - ${t('nav.blog')}`
  void loadDetail()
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

    <LoadingState
      v-if="loading && !post"
      :text="t('common.loading')"
    />

    <div
      v-else-if="error"
      class="mt-10 rounded-lg border border-red-500/25 bg-red-500/5 px-4 py-3 text-sm text-red-600"
    >
      {{ error }}
      <button
        type="button"
        class="ml-3 underline underline-offset-4"
        @click="router.push('/blog')"
      >
        {{ t('blog.backToList') }}
      </button>
    </div>

    <!-- Three-column layout -->
    <div
      v-else-if="post"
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
          ref="commentSectionRef"
          :post-id="post.id"
          :comments="comments"
          :total="totalComments"
          :page="commentPage"
          :page-size="commentPageSize"
          :loading="commentsLoading"
          :submitting="submittingComment"
          :error="commentError"
          @update:page="onCommentPageChange"
          @submit="onSubmitComment"
        />
      </article>

      <!-- Right: TOC -->
      <aside class="hidden lg:block">
        <div class="sticky top-24">
          <BlogToc
            ref="tocRef"
            :title="t('blog.tocTitle')"
          />
        </div>
      </aside>
    </div>
  </section>
</template>
