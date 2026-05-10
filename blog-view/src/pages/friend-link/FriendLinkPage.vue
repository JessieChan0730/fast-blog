<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useTranslation } from 'i18next-vue'

import BaseButton from '@/components/common/BaseButton.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import LoadingState from '@/components/common/LoadingState.vue'
import FriendLinkCard from '@/components/friend-link/FriendLinkCard.vue'
import FriendLinkApplyModal from '@/components/friend-link/FriendLinkApplyModal.vue'
import { useModal } from '@/composables/useModal'
import { friendLinkService } from '@/services/friendLink.service'
import { useAppStore } from '@/stores/app.store'
import type { FriendLink, FriendLinkApplyForm } from '@/types/friendLink'

const { t } = useTranslation()
const app = useAppStore()

const links = ref<FriendLink[]>([])
const loading = ref(false)
const error = ref<string | null>(null)
const applyLoading = ref(false)
const applyError = ref<string | null>(null)
const applySuccess = ref<string | null>(null)

const { open, show, hide } = useModal()

function normalizeLink(link: FriendLink): FriendLink {
  return {
    id: link.id,
    name: link.name,
    url: link.url,
    avatar: link.avatar,
    description: link.description,
  }
}

async function loadLinks() {
  loading.value = true
  error.value = null

  try {
    const data = await friendLinkService.list()
    links.value = data.map(normalizeLink)
  } catch (e) {
    console.error('[friend-link list]', e)
    error.value = (e as Error).message || t('friends.loadFailed')
    links.value = []
  } finally {
    loading.value = false
  }
}

function onRetry() {
  void loadLinks()
}

function onApplyOpen() {
  applyError.value = null
  applySuccess.value = null
  show()
}

function onApplyVisibleChange(value: boolean) {
  if (value) {
    onApplyOpen()
    return
  }

  if (applyLoading.value) return
  hide()
}

async function onApplySubmit(form: FriendLinkApplyForm) {
  applyLoading.value = true
  applyError.value = null
  applySuccess.value = null

  try {
    await friendLinkService.apply(form)
    hide()
    applySuccess.value = t('friends.applySuccess')
  } catch (e) {
    console.error('[friend-link apply]', e)
    applyError.value = (e as Error).message || t('friends.applyFailed')
  } finally {
    applyLoading.value = false
  }
}

onMounted(() => {
  document.title = `${app.siteConfig.siteName} - ${t('nav.friends')}`
  void loadLinks()
})
</script>

<template>
  <section class="mx-auto w-full max-w-7xl px-6 py-12 md:py-14">
    <header class="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between lg:gap-6">
      <div class="min-w-0 w-full lg:w-auto">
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
        class="w-full shrink-0 self-stretch !rounded sm:w-auto sm:self-start"
        :aria-label="t('friends.apply')"
        @click="onApplyOpen"
      >
        <span>{{ t('friends.apply') }}</span>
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

    <div
      v-if="applySuccess"
      class="mt-6 rounded-lg border border-emerald-500/25 bg-emerald-500/5 px-4 py-3 text-sm text-emerald-600"
    >
      {{ applySuccess }}
    </div>

    <div
      v-if="error"
      class="mt-6 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-red-500/25 bg-red-500/5 px-4 py-3 text-sm text-red-600"
    >
      <span>{{ error }}</span>
      <BaseButton
        variant="ghost"
        size="sm"
        :loading="loading"
        @click="onRetry"
      >
        {{ t('friends.retry') }}
      </BaseButton>
    </div>

    <LoadingState
      v-if="loading && !links.length"
      :text="t('common.loading')"
    />

    <div
      v-else-if="links.length"
      class="mt-10 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4"
    >
      <FriendLinkCard
        v-for="link in links"
        :key="link.id"
        :link="link"
      />
    </div>

    <EmptyState
      v-else-if="!error"
      :title="t('friends.empty')"
      :description="t('friends.emptyDescription')"
    />

    <p
      v-if="links.length"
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

    <FriendLinkApplyModal
      :model-value="open"
      :loading="applyLoading"
      :error="applyError"
      @update:model-value="onApplyVisibleChange"
      @submit="onApplySubmit"
    />
  </section>
</template>
