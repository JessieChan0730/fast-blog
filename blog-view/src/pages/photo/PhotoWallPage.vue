<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useTranslation } from 'i18next-vue'

import PhotoCategoryTabs from '@/components/photo/PhotoCategoryTabs.vue'
import PhotoCard from '@/components/photo/PhotoCard.vue'
import PhotoPreviewModal from '@/components/photo/PhotoPreviewModal.vue'
import BaseButton from '@/components/common/BaseButton.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import LoadingState from '@/components/common/LoadingState.vue'
import { useModal } from '@/composables/useModal'
import { categoryService } from '@/services/category.service'
import { photoService } from '@/services/photo.service'
import { useAppStore } from '@/stores/app.store'
import type { CategoryItem } from '@/types/category'
import type { PhotoApiItem, PhotoItem } from '@/types/photo'

const { t } = useTranslation()
const app = useAppStore()

const categories = ref<CategoryItem[]>([])
const activeCategory = ref<string | number | null>(null)
const photos = ref<PhotoApiItem[]>([])
const currentPage = ref(1)
const hasMore = ref(false)
const total = ref(0)
const loading = ref(false)
const loadingMore = ref(false)
const error = ref<string | null>(null)
const pageSize = 12
let photoRequestSeq = 0

const { open: previewOpen, show, hide } = useModal()
const selectedPhoto = ref<PhotoApiItem | null>(null)

async function loadCategories() {
  try {
    categories.value = await categoryService.list({ type: 'photo' })
  } catch (e) {
    console.error('[photo categories]', e)
    categories.value = []
  }
}

async function loadPhotos(page = 1, append = false) {
  const requestSeq = ++photoRequestSeq

  if (append) {
    loadingMore.value = true
  } else {
    loading.value = true
  }
  error.value = null

  try {
    const data = await photoService.list({
      page,
      pageSize,
      categoryId: activeCategory.value,
    })
    if (requestSeq !== photoRequestSeq) return

    photos.value = append ? [...photos.value, ...data.list] : data.list
    currentPage.value = data.page
    hasMore.value = data.hasMore
    total.value = data.total
  } catch (e) {
    if (requestSeq !== photoRequestSeq) return

    error.value = (e as Error).message || t('photo.loadFailed')
    if (!append) {
      photos.value = []
      hasMore.value = false
      total.value = 0
    }
  } finally {
    if (requestSeq === photoRequestSeq) {
      loading.value = false
      loadingMore.value = false
    }
  }
}

function onCategoryChange(value: string | number | null) {
  activeCategory.value = value
  currentPage.value = 1
  photos.value = []
  hasMore.value = false
  void loadPhotos(1)
}

function onLoadMore() {
  if (loading.value || loadingMore.value || !hasMore.value) return
  void loadPhotos(currentPage.value + 1, true)
}

function onRetry() {
  void loadPhotos(currentPage.value || 1, Boolean(photos.value.length))
}

function getPhotoAspect(photo: PhotoItem) {
  if (photo.width && photo.height) return `${photo.width} / ${photo.height}`
  return '4 / 3'
}

function onPhotoClick(photo: PhotoItem) {
  selectedPhoto.value = photo as PhotoApiItem
  show()
}

onMounted(() => {
  document.title = `${app.siteConfig.siteName} - ${t('nav.photos')}`
  void Promise.all([loadCategories(), loadPhotos(1)])
})
</script>

<template>
  <section class="mx-auto w-full max-w-7xl px-6 py-12 md:py-14">
    <header>
      <h1 class="text-3xl font-bold tracking-tight text-fg md:text-4xl">
        {{ t('photo.title') }}
      </h1>
      <p class="mt-3 text-sm text-fg-muted md:text-base">
        {{ t('photo.subtitle') }}
      </p>
    </header>

    <PhotoCategoryTabs
      :model-value="activeCategory"
      :categories="categories"
      class="mt-8"
      @update:model-value="onCategoryChange"
    />

    <div
      v-if="error"
      class="mt-6 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-red-500/25 bg-red-500/5 px-4 py-3 text-sm text-red-600"
    >
      <span>{{ error }}</span>
      <BaseButton
        variant="ghost"
        size="sm"
        :loading="loading || loadingMore"
        @click="onRetry"
      >
        {{ t('photo.retry') }}
      </BaseButton>
    </div>

    <LoadingState
      v-if="loading && !photos.length"
      :text="t('common.loading')"
    />

    <div
      v-else-if="photos.length"
      class="mt-8 columns-2 gap-4 md:columns-3 lg:columns-4 [&>*]:mb-4"
    >
      <PhotoCard
        v-for="p in photos"
        :key="p.id"
        :photo="p"
        :aspect="getPhotoAspect(p)"
        @click="onPhotoClick"
      />
    </div>

    <EmptyState
      v-else-if="!error"
      :title="t('photo.empty')"
      :description="t('photo.emptyDescription')"
    />

    <div
      v-if="photos.length && hasMore"
      class="mt-10 flex justify-center"
    >
      <BaseButton
        class="load-more-button"
        variant="primary"
        :loading="loadingMore"
        :disabled="loadingMore"
        @click="onLoadMore"
      >
        {{ loadingMore ? t('photo.loadingMore') : t('photo.loadMore') }}
      </BaseButton>
    </div>

    <p
      v-else-if="photos.length && total > 0"
      class="mt-10 text-center text-xs text-fg-subtle"
    >
      {{ t('photo.noMore') }}
    </p>

    <PhotoPreviewModal
      :model-value="previewOpen"
      :photo="selectedPhoto"
      @update:model-value="(v) => (v ? show() : hide())"
    />
  </section>
</template>

<style scoped>
.load-more-button {
  border-radius: 6px;
}
</style>
