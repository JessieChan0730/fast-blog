<script setup lang="ts">
import { computed, nextTick, onUnmounted, ref, watch } from 'vue'
import { onKeyStroke } from '@vueuse/core'
import { useTranslation } from 'i18next-vue'
import { useRouter } from 'vue-router'

import BaseDialog from '@/components/common/BaseDialog.vue'
import { useSearch } from '@/composables/useSearch'
import { useAppStore } from '@/stores/app.store'
import type { BlogSearchResult } from '@/types/blog'

const app = useAppStore()
const router = useRouter()
const { t } = useTranslation()
const open = computed({
  get: () => app.searchOpen,
  set: (v) => (v ? app.openSearch() : app.closeSearch()),
})

const { keyword, loading, result, error } = useSearch(300, 10)
const inputRef = ref<HTMLInputElement | null>(null)
const resultListRef = ref<HTMLUListElement | null>(null)
const posts = computed(() => result.value?.posts ?? [])
const activeIndex = ref(-1)
const activeResultId = computed(() =>
  activeIndex.value >= 0 ? `search-result-option-${activeIndex.value}` : undefined,
)
const isScrolling = ref(false)
let scrollTimer: number | undefined

watch(open, async (v) => {
  if (v) {
    await nextTick()
    inputRef.value?.focus()
  } else {
    keyword.value = ''
  }
})

watch(posts, async (items) => {
  activeIndex.value = items.length ? 0 : -1
  await nextTick()
  scrollActiveResultIntoView()
})

function onResultScroll() {
  isScrolling.value = true
  if (scrollTimer) {
    window.clearTimeout(scrollTimer)
  }
  scrollTimer = window.setTimeout(() => {
    isScrolling.value = false
  }, 900)
}

function scrollActiveResultIntoView() {
  if (activeIndex.value < 0) return
  const activeElement = resultListRef.value?.querySelector<HTMLElement>(
    `[data-search-result-index="${activeIndex.value}"]`,
  )
  activeElement?.scrollIntoView({ block: 'nearest' })
}

function moveActiveResult(offset: number) {
  if (!posts.value.length) return
  const nextIndex = activeIndex.value < 0 ? 0 : activeIndex.value + offset
  activeIndex.value = (nextIndex + posts.value.length) % posts.value.length
  void nextTick(scrollActiveResultIntoView)
}

function onSearchKeydown(event: KeyboardEvent) {
  if (event.isComposing) return
  if (!posts.value.length) return

  if (event.key === 'ArrowDown') {
    event.preventDefault()
    moveActiveResult(1)
    return
  }

  if (event.key === 'ArrowUp') {
    event.preventDefault()
    moveActiveResult(-1)
    return
  }

  if (event.key === 'Enter' && activeIndex.value >= 0) {
    event.preventDefault()
    void goToPost(posts.value[activeIndex.value])
  }
}

function closeSearch() {
  app.closeSearch()
  keyword.value = ''
  activeIndex.value = -1
}

async function goToPost(post: BlogSearchResult) {
  await router.push({ name: 'blog-detail', params: { id: post.id } })
  closeSearch()
}

// Cmd+K / Ctrl+K opens
onKeyStroke('k', (e) => {
  if (e.metaKey || e.ctrlKey) {
    e.preventDefault()
    app.openSearch()
  }
})

onUnmounted(() => {
  if (scrollTimer) {
    window.clearTimeout(scrollTimer)
  }
})
</script>

<template>
  <BaseDialog
    v-model="open"
    :title="t('search.title')"
    size="md"
    mobile-variant="fullscreen"
    panel-class="md:!rounded-lg"
  >
    <div class="flex flex-col h-full md:h-auto">
      <div
        class="shrink-0 flex items-center rounded-md bg-bg-subtle pl-3 focus-within:ring-2 focus-within:ring-fg/20"
      >
        <svg
          class="shrink-0 text-fg-subtle"
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
        >
          <circle cx="11" cy="11" r="7" />
          <path d="M20 20l-3-3" stroke-linecap="round" />
        </svg>
        <input
          ref="inputRef"
          v-model="keyword"
          type="text"
          role="combobox"
          aria-controls="search-result-list"
          :aria-expanded="posts.length > 0"
          :aria-activedescendant="activeResultId"
          :placeholder="t('search.placeholder')"
          class="flex-1 bg-transparent py-3 pl-[5px] pr-4 text-sm text-fg placeholder:text-fg-subtle focus:outline-none"
          @keydown="onSearchKeydown"
        />
      </div>

      <div
        class="mt-3 flex-1 min-h-0 flex flex-col md:block md:flex-none"
        :class="{ 'min-h-24': keyword.trim() }"
      >
        <p v-if="!keyword.trim()" class="px-1 text-xs text-fg-subtle">
          {{ t('search.idle') }}
        </p>

        <div
          v-else-if="error"
          class="rounded-md border border-red-500/25 bg-red-500/5 px-3 py-2 text-xs text-red-600"
        >
          {{ error }}
        </div>

        <div
          v-else-if="loading && !posts.length"
          class="flex items-center gap-2 px-1 py-4 text-xs text-fg-subtle"
        >
          <span
            class="h-3.5 w-3.5 animate-spin rounded-full border-2 border-current border-t-transparent"
            aria-hidden="true"
          />
          {{ t('search.loading') }}
        </div>

        <p v-else-if="result && !posts.length" class="px-1 py-4 text-xs text-fg-subtle">
          {{ t('search.empty') }}
        </p>

        <ul
          v-else
          id="search-result-list"
          ref="resultListRef"
          role="listbox"
          class="search-result-list flex-1 min-h-0 overflow-y-auto rounded-md border border-border/70 md:flex-none md:max-h-80"
          :class="{ 'is-scrolling': isScrolling }"
          @scroll="onResultScroll"
        >
          <li
            v-for="(post, index) in posts"
            :key="post.id"
            class="border-b border-border/60 last:border-b-0"
          >
            <button
              :id="`search-result-option-${index}`"
              type="button"
              role="option"
              :aria-selected="activeIndex === index"
              :data-search-result-index="index"
              class="block w-full px-3 py-3 text-left transition-colors focus:outline-none"
              :class="
                activeIndex === index
                  ? 'bg-bg-subtle ring-1 ring-inset ring-fg/10'
                  : 'hover:bg-bg-subtle focus:bg-bg-subtle'
              "
              @mouseenter="activeIndex = index"
              @click="goToPost(post)"
            >
              <span class="block text-sm font-medium text-fg">{{ post.title }}</span>
              <span
                v-if="post.excerpt"
                class="mt-1 line-clamp-2 block text-xs leading-5 text-fg-muted"
              >
                {{ post.excerpt }}
              </span>
            </button>
          </li>
        </ul>
      </div>
    </div>
  </BaseDialog>
</template>

<style scoped>
.search-result-list {
  scrollbar-color: transparent transparent;
  scrollbar-width: thin;
  transition: scrollbar-color 0.2s ease;
}

.search-result-list:hover,
.search-result-list:focus-within,
.search-result-list.is-scrolling {
  scrollbar-color: color-mix(in srgb, currentColor 24%, transparent) transparent;
}

.search-result-list::-webkit-scrollbar {
  width: 8px;
}

.search-result-list::-webkit-scrollbar-track {
  background: transparent;
}

.search-result-list::-webkit-scrollbar-thumb {
  min-height: 40px;
  border: 2px solid transparent;
  border-radius: 999px;
  background-color: transparent;
  background-clip: content-box;
}

.search-result-list:hover::-webkit-scrollbar-thumb,
.search-result-list:focus-within::-webkit-scrollbar-thumb,
.search-result-list.is-scrolling::-webkit-scrollbar-thumb {
  background-color: rgb(120 120 120 / 38%);
}

.search-result-list::-webkit-scrollbar-thumb:hover {
  background-color: rgb(120 120 120 / 52%);
}
</style>
