<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch, type CSSProperties } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { useTranslation } from 'i18next-vue'

import BlogToc from '@/components/blog/BlogToc.vue'
import RelatedArticleList from '@/components/blog/RelatedArticleList.vue'
import MarkdownRenderer from '@/components/blog/MarkdownRenderer.vue'
import CommentSection from '@/components/blog/CommentSection.vue'
import LoadingState from '@/components/common/LoadingState.vue'
import BaseTooltip from '@/components/common/BaseTooltip.vue'
import BaseDrawer from '@/components/common/BaseDrawer.vue'
import arrowUpIcon from '@/assets/icons/arrow-up.svg'
import commentIcon from '@/assets/icons/comment.svg'
import linkIcon from '@/assets/icons/link.svg'
import linuxdoIcon from '@/assets/icons/linuxdo.svg'
import quickActionsIcon from '@/assets/icons/quick-actions.svg'
import redbookIcon from '@/assets/icons/redbook.svg'
import tocIcon from '@/assets/icons/toc.svg?raw'
import type { BlogPost } from '@/types/blog'
import type { Comment, CommentCreatePayload } from '@/types/comment'
import { blogService } from '@/services/blog.service'
import { commentService } from '@/services/comment.service'
import { useToc } from '@/composables/useToc'
import { formatDate } from '@/utils/date'
import { useAppStore } from '@/stores/app.store'

type CommentSectionExpose = {
  resetMainForm: () => void
  resetReplyForm: () => void
  closeReply: () => void
}

const { t } = useTranslation()
const app = useAppStore()
const route = useRoute()
const router = useRouter()
const { items: tocItems, activeId: tocActiveId, build: buildToc, clear: clearToc } = useToc()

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
const commentsAnchorRef = ref<HTMLElement | null>(null)
const copyToastVisible = ref(false)
const tocDrawerOpen = ref(false)
const quickToolbarOpen = ref(false)
const showQuickToolbar = ref(false)
let copyToastTimer: number | undefined

const postId = computed(() => String(route.params.id ?? ''))

function iconMaskStyle(icon: string): CSSProperties {
  return { '--quick-toolbar-icon': `url("${icon}")` } as CSSProperties
}

function getArticleUrl() {
  if (typeof window === 'undefined') return ''
  return `${window.location.origin}${route.fullPath}`
}

function showCopyToast() {
  copyToastVisible.value = true
  if (copyToastTimer != null) {
    window.clearTimeout(copyToastTimer)
  }
  copyToastTimer = window.setTimeout(() => {
    copyToastVisible.value = false
    copyToastTimer = undefined
  }, 1800)
}

async function copyArticleLink() {
  const url = getArticleUrl()
  if (!url) return

  try {
    if (navigator.clipboard?.writeText && window.isSecureContext) {
      await navigator.clipboard.writeText(url)
    } else {
      const textarea = document.createElement('textarea')
      textarea.value = url
      textarea.setAttribute('readonly', '')
      textarea.style.position = 'fixed'
      textarea.style.left = '-9999px'
      document.body.appendChild(textarea)
      textarea.select()
      document.execCommand('copy')
      document.body.removeChild(textarea)
    }
    showCopyToast()
  } catch {
    showCopyToast()
  }
}

function getShareUrl(platform: 'linuxdo' | 'x' | 'xiaohongshu') {
  const url = getArticleUrl()
  const title = post.value?.title ?? app.siteConfig.siteName
  const encodedUrl = encodeURIComponent(url)
  const encodedTitle = encodeURIComponent(title)

  if (platform === 'linuxdo') {
    const body = encodeURIComponent(`${title}\n\n${url}`)
    return `https://linux.do/new-topic?title=${encodedTitle}&body=${body}`
  }

  if (platform === 'x') {
    return `https://x.com/intent/tweet?text=${encodedTitle}&url=${encodedUrl}`
  }

  return 'https://www.xiaohongshu.com'
}

function onSharePlatform(platform: 'linuxdo' | 'x' | 'xiaohongshu') {
  void copyArticleLink()
  window.open(getShareUrl(platform), '_blank', 'noopener,noreferrer')
}

function updateQuickToolbarVisibility() {
  showQuickToolbar.value = window.scrollY > 360
  if (!showQuickToolbar.value) {
    quickToolbarOpen.value = false
  }
}

function scrollToTop() {
  quickToolbarOpen.value = false
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function scrollToComments() {
  quickToolbarOpen.value = false
  commentsAnchorRef.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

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
    commentError.value = (e as Error).message || t('blog.detail.loadCommentsFailed')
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
  tocDrawerOpen.value = false
  quickToolbarOpen.value = false
  showQuickToolbar.value = false
  clearToc()
  try {
    const [detail, related] = await Promise.all([
      blogService.detail(postId.value),
      blogService.related(postId.value),
    ])
    post.value = detail
    relatedPosts.value = related
    document.title = `${detail.title} - ${app.siteConfig.siteName}`
    await nextTick()
    buildToc()
    await loadComments(1)
  } catch (e) {
    const message = (e as Error).message || t('blog.detail.loadPostFailed')
    error.value = message
    post.value = null
    relatedPosts.value = []
    clearToc()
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
    commentError.value = (e as Error).message || t('blog.detail.submitCommentFailed')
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
  updateQuickToolbarVisibility()
  window.addEventListener('scroll', updateQuickToolbarVisibility, { passive: true })
  void loadDetail()
})

onUnmounted(() => {
  window.removeEventListener('scroll', updateQuickToolbarVisibility)
  if (copyToastTimer != null) {
    window.clearTimeout(copyToastTimer)
  }
})
</script>

<template>
  <section class="mx-auto w-full max-w-7xl px-6 py-10 md:py-12">
    <Transition name="copy-toast">
      <div
        v-if="copyToastVisible"
        class="fixed left-1/2 top-5 z-50 -translate-x-1/2 rounded-full bg-fg px-4 py-2 text-sm font-medium text-bg shadow-soft ring-1 ring-border"
        role="status"
        aria-live="polite"
      >
        {{ t('blog.detail.copyLinkSuccess') }}
      </div>
    </Transition>

    <!-- Back to list -->
    <div class="flex items-center justify-between gap-4">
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

      <button
        v-if="tocItems.length"
        type="button"
        class="inline-flex h-8 w-8 items-center justify-center rounded-full text-fg-muted ring-1 ring-border/60 transition-colors hover:bg-bg-subtle hover:text-fg hover:ring-border md:hidden"
        :aria-label="t('blog.tocTitle')"
        @click="tocDrawerOpen = true"
      >
        <span
          class="h-[15px] w-[15px] [&_svg]:h-full [&_svg]:w-full"
          aria-hidden="true"
          v-html="tocIcon"
        />
      </button>
    </div>

    <LoadingState v-if="loading && !post" :text="t('common.loading')" />

    <div
      v-else-if="error"
      class="mt-10 rounded-lg border border-red-500/25 bg-red-500/5 px-4 py-3 text-sm text-red-600"
    >
      {{ error }}
      <button type="button" class="ml-3 underline underline-offset-4" @click="router.push('/blog')">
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
        <div
          class="sticky top-24 max-h-[calc(100vh-7rem)] space-y-8 overflow-y-auto pr-2 lg:max-h-none lg:overflow-visible lg:pr-0"
        >
          <BlogToc
            class="lg:hidden [&_h3]:text-sm"
            :items="tocItems"
            :active-id="tocActiveId"
            :title="t('blog.tocTitle')"
          />
          <RelatedArticleList :list="relatedPosts" :title="t('blog.relatedTitle')" />
        </div>
      </aside>

      <!-- Middle: article -->
      <article class="min-w-0">
        <header>
          <h1 class="text-2xl font-bold leading-tight tracking-tight text-fg md:text-3xl">
            {{ post.title }}
          </h1>
          <p v-if="post.excerpt" class="mt-4 text-sm leading-relaxed text-fg-muted md:text-base">
            {{ post.excerpt }}
          </p>

          <!-- Meta row -->
          <div class="mt-5 flex flex-wrap items-center gap-x-3 gap-y-2 text-xs text-fg-subtle">
            <span v-if="post.publishedAt" class="inline-flex items-center gap-1.5">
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

            <ul v-if="post.tags && post.tags.length" class="flex flex-wrap items-center gap-2">
              <li
                v-for="tag in post.tags"
                :key="tag.id"
                class="inline-flex h-6 items-center rounded-full bg-bg-subtle px-2.5 text-[11px] text-fg-muted ring-1 ring-border"
              >
                {{ tag.name }}
              </li>
            </ul>

            <span v-if="post.readingMinutes" class="inline-flex items-center gap-1.5">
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
            <BaseTooltip :text="t('blog.detail.shareCopyLink')">
              <button
                type="button"
                :aria-label="t('blog.detail.shareCopyLink')"
                class="inline-flex h-8 w-8 items-center justify-center rounded-full ring-1 ring-border transition-colors hover:bg-bg-subtle hover:text-fg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fg/30"
                @click="copyArticleLink"
              >
                <img :src="linkIcon" alt="" class="h-4 w-4" aria-hidden="true" />
              </button>
            </BaseTooltip>
            <BaseTooltip :text="t('blog.detail.shareToLinuxDo')">
              <button
                type="button"
                :aria-label="t('blog.detail.shareToLinuxDo')"
                class="inline-flex h-8 w-8 items-center justify-center rounded-full ring-1 ring-border transition-colors hover:bg-bg-subtle hover:text-fg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fg/30"
                @click="onSharePlatform('linuxdo')"
              >
                <img :src="linuxdoIcon" alt="" class="h-4 w-4" aria-hidden="true" />
              </button>
            </BaseTooltip>
            <BaseTooltip :text="t('blog.detail.shareToX')">
              <button
                type="button"
                :aria-label="t('blog.detail.shareToX')"
                class="inline-flex h-8 w-8 items-center justify-center rounded-full ring-1 ring-border transition-colors hover:bg-bg-subtle hover:text-fg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fg/30"
                @click="onSharePlatform('x')"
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
              </button>
            </BaseTooltip>
            <BaseTooltip :text="t('blog.detail.shareToXiaohongshu')">
              <button
                type="button"
                :aria-label="t('blog.detail.shareToXiaohongshu')"
                class="inline-flex h-8 w-8 items-center justify-center rounded-full ring-1 ring-border transition-colors hover:bg-bg-subtle hover:text-fg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fg/30"
                @click="onSharePlatform('xiaohongshu')"
              >
                <img :src="redbookIcon" alt="" class="h-4 w-4" aria-hidden="true" />
              </button>
            </BaseTooltip>
          </div>
        </footer>

        <!-- Mobile related articles -->
        <div v-if="relatedPosts.length" class="mt-10 border-t border-border-subtle pt-8 md:hidden">
          <RelatedArticleList :list="relatedPosts" :title="t('blog.relatedTitle')" />
        </div>

        <!-- Comments -->
        <div ref="commentsAnchorRef" class="scroll-mt-24">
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
        </div>
      </article>

      <!-- Right: TOC -->
      <aside class="hidden lg:block">
        <div class="sticky top-24">
          <BlogToc :items="tocItems" :active-id="tocActiveId" :title="t('blog.tocTitle')" />
        </div>
      </aside>
    </div>

    <BaseDrawer v-model="tocDrawerOpen" :title="t('blog.tocTitle')" panel-class="max-w-[22rem]">
      <BlogToc
        :items="tocItems"
        :active-id="tocActiveId"
        :title="t('blog.tocTitle')"
        :show-title="false"
        @navigate="tocDrawerOpen = false"
      />
    </BaseDrawer>

    <Teleport to="body">
      <Transition name="quick-toolbar">
        <div
          v-if="showQuickToolbar"
          class="fixed bottom-[calc(1rem+env(safe-area-inset-bottom))] right-6 z-40 flex flex-col items-end gap-2 lg:hidden"
        >
          <Transition name="quick-toolbar-actions">
            <div
              v-if="quickToolbarOpen"
              id="blog-detail-quick-toolbar"
              class="flex flex-col items-center gap-1.5 rounded-full bg-bg-elevated/95 p-1.5 shadow-soft ring-1 ring-border backdrop-blur-island"
            >
              <button
                type="button"
                class="inline-flex h-10 w-10 items-center justify-center rounded-full text-fg-muted transition-colors hover:bg-bg-subtle hover:text-fg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fg/30"
                :aria-label="t('common.backToTop')"
                @click="scrollToTop"
              >
                <span
                  class="quick-toolbar-icon h-[17px] w-[17px]"
                  :style="iconMaskStyle(arrowUpIcon)"
                  aria-hidden="true"
                />
              </button>
              <button
                type="button"
                class="inline-flex h-10 w-10 items-center justify-center rounded-full text-fg-muted transition-colors hover:bg-bg-subtle hover:text-fg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fg/30"
                :aria-label="t('blog.detail.commentsTitle')"
                @click="scrollToComments"
              >
                <span
                  class="quick-toolbar-icon h-[18px] w-[18px]"
                  :style="iconMaskStyle(commentIcon)"
                  aria-hidden="true"
                />
              </button>
            </div>
          </Transition>

          <button
            type="button"
            class="inline-flex h-11 w-11 items-center justify-center rounded-full bg-bg-elevated text-fg-muted shadow-soft ring-1 ring-border transition-colors hover:bg-bg-subtle hover:text-fg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fg/30"
            aria-controls="blog-detail-quick-toolbar"
            :aria-label="t('common.quickActions')"
            :aria-expanded="quickToolbarOpen"
            @click="quickToolbarOpen = !quickToolbarOpen"
          >
            <span
              class="quick-toolbar-icon h-[19px] w-[19px]"
              :style="iconMaskStyle(quickActionsIcon)"
              aria-hidden="true"
            />
          </button>
        </div>
      </Transition>
    </Teleport>
  </section>
</template>

<style scoped>
.copy-toast-enter-active,
.copy-toast-leave-active {
  transition:
    opacity 0.18s ease,
    transform 0.18s ease;
}

.copy-toast-enter-from,
.copy-toast-leave-to {
  opacity: 0;
  transform: translate(-50%, -8px);
}

.quick-toolbar-enter-active,
.quick-toolbar-leave-active,
.quick-toolbar-actions-enter-active,
.quick-toolbar-actions-leave-active {
  transition:
    opacity 0.18s ease,
    transform 0.18s ease;
}

.quick-toolbar-enter-from,
.quick-toolbar-leave-to,
.quick-toolbar-actions-enter-from,
.quick-toolbar-actions-leave-to {
  opacity: 0;
  transform: translateY(8px);
}

.quick-toolbar-icon {
  display: inline-block;
  background-color: currentColor;
  mask: var(--quick-toolbar-icon) center / contain no-repeat;
  -webkit-mask: var(--quick-toolbar-icon) center / contain no-repeat;
}
</style>
