<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useTranslation } from 'i18next-vue'

import BaseButton from '@/components/common/BaseButton.vue'
import FriendLinkCard from '@/components/friend-link/FriendLinkCard.vue'
import FriendLinkApplyModal from '@/components/friend-link/FriendLinkApplyModal.vue'
import { useModal } from '@/composables/useModal'
import { friendLinkService } from '@/services/friendLink.service'
import type { FriendLink, FriendLinkApplyForm } from '@/types/friendLink'
import { useAppStore } from '@/stores/app.store'

const { t } = useTranslation()
const app = useAppStore()

/**
 * Mock data — backend not ready yet. Once the API is wired we can replace this
 * with `friendLinkService.list()` in onMounted. Mirrors the layout shown in
 * `design/友情链接.png` 1:1 (12 entries, ordered).
 *
 * For brand sites we use their public favicon / cdn logo URL; for personal
 * blogs without a stable public avatar, we let `avatar` stay empty so the
 * card falls back to a 2-character initials disc (matches the "MD"/"TJ"
 * style cards in the design).
 */
const links = ref<FriendLink[]>([
  {
    id: 1,
    name: '程序员鱼皮',
    description: '分享编程知识、技术干货和职场经验。',
    url: 'https://github.com/cyberdelia',
    avatar: 'https://api.dicebear.com/7.x/avataaars/svg?seed=yupi',
  },
  {
    id: 2,
    name: 'MDN Web Docs',
    description: '权威的 Web 技术文档，开发者必备。',
    url: 'https://developer.mozilla.org',
    // intentionally empty → "MD" initials disc
    avatar: '',
  },
  {
    id: 3,
    name: '小林 Coding',
    description: '专注于计算机基础、算法和编程学习。',
    url: 'https://xiaolincoding.com',
    avatar: 'https://api.dicebear.com/7.x/fun-emoji/svg?seed=xiaolin&backgroundColor=fde7d4',
  },
  {
    id: 4,
    name: 'Vue.js',
    description: '渐进式 JavaScript 框架，构建用户界面的利器。',
    url: 'https://vuejs.org',
    avatar: 'https://vuejs.org/images/logo.png',
  },
  {
    id: 5,
    name: '阮一峰的网络日志',
    description: '关注科技、编程和互联网发展趋势。',
    url: 'https://www.ruanyifeng.com',
    avatar: 'https://api.dicebear.com/7.x/lorelei/svg?seed=ruanyifeng',
  },
  {
    id: 6,
    name: 'TypeScript 中文网',
    description: 'TypeScript 官方中文文档，学习 TS 的最佳资源。',
    url: 'https://www.typescriptlang.org',
    // intentionally empty → "TY" initials disc
    avatar: '',
  },
  {
    id: 7,
    name: 'Web.dev',
    description: 'Google 出品的现代 Web 开发学习平台。',
    url: 'https://web.dev',
    avatar: 'https://web.dev/images/favicon.png',
  },
  {
    id: 8,
    name: '独立开发者导航',
    description: '发现优质的独立开发者工具和资源。',
    url: 'https://solo.to/',
    avatar: 'https://api.dicebear.com/7.x/pixel-art/svg?seed=solo&backgroundColor=ffffff',
  },
  {
    id: 9,
    name: '思否',
    description: '程序员问答社区，解决技术难题的好地方。',
    url: 'https://segmentfault.com',
    avatar: 'https://api.dicebear.com/7.x/personas/svg?seed=sifou',
  },
  {
    id: 10,
    name: 'GitHub',
    description: '全球最大的代码托管平台，开源世界的中心。',
    url: 'https://github.com',
    avatar: 'https://github.githubassets.com/favicons/favicon-dark.png',
  },
  {
    id: 11,
    name: 'Vite',
    description: '下一代前端构建工具，极速的开发体验。',
    url: 'https://vitejs.dev',
    avatar: 'https://vitejs.dev/logo.svg',
  },
  {
    id: 12,
    name: '前端早读课',
    description: '每天 5 分钟，快速掌握前端新知识。',
    url: 'https://www.zaoduke.com',
    avatar: 'https://api.dicebear.com/7.x/micah/svg?seed=zaoduke',
  },
])

// Apply modal state
const { open, show, hide } = useModal()

async function onApplySubmit(form: FriendLinkApplyForm) {
  try {
    await friendLinkService.apply(form)
  } catch (e) {
    console.error('[friend-link apply]', e)
  }
}

onMounted(() => {
  document.title = `${app.siteConfig.siteName} · ${t('nav.friends')}`
})
</script>

<template>
  <section class="mx-auto w-full max-w-7xl px-6 py-12 md:py-14">
    <!-- Page header: title/subtitle on the left, apply button on the right -->
    <header class="flex items-start justify-between gap-4">
      <div class="min-w-0">
        <h1 class="text-3xl font-bold tracking-tight text-fg md:text-4xl">
          {{ t('friends.title') }}
        </h1>
        <p class="mt-3 max-w-2xl text-sm text-fg-muted md:text-base">
          {{ t('friends.subtitle') }}
        </p>
      </div>

      <BaseButton
        variant="primary"
        size="md"
        class="shrink-0 !rounded"
        :aria-label="t('friends.apply')"
        @click="show()"
      >
        <span>{{ t('friends.apply') }}</span>
        <!-- paper-plane / send icon -->
        <svg
          width="14"
          height="14"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.7"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path d="M22 2L11 13" />
          <path d="M22 2l-7 20-4-9-9-4 20-7z" />
        </svg>
      </BaseButton>
    </header>

    <!-- Friend-link grid (4 cols on lg, 2 on md, 1 on sm) -->
    <div
      class="mt-10 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4"
    >
      <FriendLinkCard
        v-for="link in links"
        :key="link.id"
        :link="link"
      />
    </div>

    <!-- Closing tagline -->
    <p
      class="mt-12 flex items-center justify-center gap-2 text-xs text-fg-subtle"
    >
      <svg
        width="14"
        height="14"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.7"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <path
          d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 1 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"
        />
      </svg>
      {{ t('friends.tagline') }}
    </p>

    <!-- Apply modal -->
    <FriendLinkApplyModal
      :model-value="open"
      @update:model-value="(v) => (v ? show() : hide())"
      @submit="onApplySubmit"
    />
  </section>
</template>
