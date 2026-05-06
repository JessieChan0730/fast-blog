<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useTranslation } from 'i18next-vue'

import PhotoCategoryTabs from '@/components/photo/PhotoCategoryTabs.vue'
import PhotoCard from '@/components/photo/PhotoCard.vue'
import PhotoPreviewModal from '@/components/photo/PhotoPreviewModal.vue'
import { useModal } from '@/composables/useModal'
import type { PhotoItem } from '@/types/photo'
import { useAppStore } from '@/stores/app.store'

import image1 from '@/assets/images/image1.png'
import image2 from '@/assets/images/image2.png'
import image3 from '@/assets/images/image3.png'

const { t } = useTranslation()
const app = useAppStore()

const categories = ref([
  { id: 'travel', labelKey: 'photo.filters.travel' },
  { id: 'city', labelKey: 'photo.filters.city' },
  { id: 'nature', labelKey: 'photo.filters.nature' },
  { id: 'life', labelKey: 'photo.filters.life' },
  { id: 'photography', labelKey: 'photo.filters.photography' },
  { id: 'other', labelKey: 'photo.filters.other' },
])

const active = ref<string | null>(null)

interface MockPhoto extends PhotoItem {
  aspect: string
}

const photos = ref<MockPhoto[]>([
  {
    id: 1,
    src: image1,
    title: '高山湖泊',
    description: '雪山映照下的碧蓝湖泊，静谧而辽阔。',
    takenAt: '2024-07-18',
    location: '加拿大 · 班夫',
    tags: ['travel', 'nature'],
    aspect: '4 / 3',
  },
  {
    id: 2,
    src: image2,
    title: '青翠山丘',
    description: '云层缓缓掠过山脊，绿意延伸至天际。',
    takenAt: '2024-06-02',
    location: '冰岛 · 南部',
    tags: ['nature'],
    aspect: '5 / 4',
  },
  {
    id: 3,
    src: image3,
    title: '城市黄昏',
    description: '夕阳西下，城市被染上了温柔的色彩。',
    takenAt: '2024-05-12',
    location: '上海',
    tags: ['city'],
    aspect: '4 / 5',
  },
  {
    id: 4,
    src: image1,
    title: '清晨的书桌',
    description: '一杯热茶、一本书，安静的阅读时光。',
    takenAt: '2024-08-21',
    location: '家中',
    tags: ['life'],
    aspect: '16 / 9',
  },
  {
    id: 5,
    src: image2,
    title: '古城小巷',
    description: '青石板路与木质屋檐，光影交错的街角。',
    takenAt: '2024-03-10',
    location: '日本 · 京都',
    tags: ['travel', 'photography'],
    aspect: '3 / 4',
  },
  {
    id: 6,
    src: image3,
    title: '海岸公路',
    description: '蜿蜒的公路与无垠的海平线，是自由的形状。',
    takenAt: '2024-04-05',
    location: '美国 · 加州 1 号公路',
    tags: ['travel'],
    aspect: '4 / 3',
  },
  {
    id: 7,
    src: image1,
    title: '阿尔卑斯之巅',
    description: '云层之上，巍峨的雪峰寂静矗立。',
    takenAt: '2024-02-14',
    location: '瑞士 · 采尔马特',
    tags: ['nature', 'travel'],
    aspect: '4 / 5',
  },
  {
    id: 8,
    src: image2,
    title: '湖上扁舟',
    description: '晴日的湖面静如镜，远山在水中倒影。',
    takenAt: '2024-09-08',
    location: '云南 · 大理',
    tags: ['travel', 'nature'],
    aspect: '16 / 9',
  },
  {
    id: 9,
    src: image3,
    title: '林间小径',
    description: '阳光穿过树梢，铺出一条通往远方的金色小径。',
    takenAt: '2024-10-19',
    location: '德国 · 黑森林',
    tags: ['nature', 'photography'],
    aspect: '4 / 5',
  },
  {
    id: 10,
    src: image1,
    title: '专注的小猫',
    description: '它正盯着窗外飞过的一只鸟。',
    takenAt: '2024-11-02',
    location: '家中',
    tags: ['life', 'other'],
    aspect: '5 / 4',
  },
  {
    id: 11,
    src: image2,
    title: '山雾缭绕',
    description: '清晨的山谷里，云雾尚未散去。',
    takenAt: '2024-01-22',
    location: '黄山',
    tags: ['nature'],
    aspect: '4 / 3',
  },
])

const filteredPhotos = computed(() =>
  active.value === null
    ? photos.value
    : photos.value.filter((p) => p.tags?.includes(active.value as string)),
)

const { open: previewOpen, show, hide } = useModal()
const selectedPhoto = ref<MockPhoto | null>(null)

function onPhotoClick(photo: PhotoItem) {
  selectedPhoto.value = photo as MockPhoto
  show()
}

onMounted(() => {
  document.title = `${app.siteConfig.siteName} · ${t('nav.photos')}`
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
      v-model="active"
      :categories="categories"
      class="mt-8"
    />

    <div class="mt-8 columns-2 gap-4 md:columns-3 lg:columns-4 [&>*]:mb-4">
      <PhotoCard
        v-for="p in filteredPhotos"
        :key="p.id"
        :photo="p"
        :aspect="p.aspect"
        @click="onPhotoClick"
      />
    </div>

    <PhotoPreviewModal
      :model-value="previewOpen"
      :photo="selectedPhoto"
      @update:model-value="(v) => (v ? show() : hide())"
    />
  </section>
</template>
