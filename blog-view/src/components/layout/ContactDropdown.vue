<script setup lang="ts">
import { computed, ref } from 'vue'
import { onClickOutside } from '@vueuse/core'
import { useTranslation } from 'i18next-vue'

import { useAppStore } from '@/stores/app.store'
import type { SocialLink } from '@/stores/app.store'

import githubIcon from '@/assets/icons/github.svg?raw'
import twitterIcon from '@/assets/icons/twitter.svg?raw'
import instagramIcon from '@/assets/icons/ins.svg?raw'
import steamIcon from '@/assets/icons/steam.svg?raw'

const { t } = useTranslation()
const app = useAppStore()
const open = ref(false)
const wrapper = ref<HTMLElement | null>(null)

onClickOutside(wrapper, () => (open.value = false))

const iconMap: Record<string, string> = {
  github: githubIcon,
  twitter: twitterIcon,
  instagram: instagramIcon,
  steam: steamIcon,
}

interface RenderSocialLink extends SocialLink {
  fallbackIcon?: string
}

const socials = computed<RenderSocialLink[]>(() =>
  app.siteConfig.socials
    .map((item) => ({ ...item, fallbackIcon: iconMap[item.key] }))
    .filter((item) => item.icon || item.fallbackIcon),
)

function iconMaskStyle(icon: string) {
  return {
    mask: `url("${icon}") center / contain no-repeat`,
    WebkitMask: `url("${icon}") center / contain no-repeat`,
  }
}
</script>

<template>
  <div ref="wrapper" class="relative">
    <button
      class="inline-flex h-9 items-center gap-1.5 rounded-full bg-fg px-4 text-xs font-medium text-bg transition-all duration-200 hover:bg-fg/85"
      :aria-expanded="open"
      @click="open = !open"
    >
      <span>{{ t('common.contactMe') }}</span>
      <svg
        width="12"
        height="12"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        :class="['transition-transform duration-200', open ? 'rotate-180' : '']"
      >
        <path d="M6 9l6 6 6-6" stroke-linecap="round" stroke-linejoin="round" />
      </svg>
    </button>

    <Transition name="dropdown">
      <div
        v-if="open"
        class="absolute right-0 top-full z-30 mt-2 w-64 origin-top-right card-surface overflow-hidden"
      >
        <ul class="py-1.5">
          <li v-for="item in socials" :key="item.key">
            <a
              :href="item.url"
              target="_blank"
              rel="noopener noreferrer"
              class="grid grid-cols-[1.75rem_minmax(0,1fr)_minmax(0,8rem)] items-center gap-3 px-4 py-2.5 text-sm text-fg transition-colors hover:bg-bg-subtle"
            >
              <span
                class="flex h-7 w-7 items-center justify-center rounded-full bg-bg-subtle text-fg [&_svg]:h-3.5 [&_svg]:w-3.5"
              >
                <span
                  v-if="item.icon"
                  class="h-3.5 w-3.5 bg-current"
                  :style="iconMaskStyle(item.icon)"
                  aria-hidden="true"
                />
                <span v-else aria-hidden="true" v-html="item.fallbackIcon" />
              </span>
              <span class="min-w-0 truncate capitalize">{{ item.key }}</span>
              <span
                class="min-w-0 truncate text-right text-xs text-fg-subtle"
                :title="item.account ?? undefined"
              >
                {{ item.account }}
              </span>
            </a>
          </li>
        </ul>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.dropdown-enter-active,
.dropdown-leave-active {
  transition:
    opacity 0.18s ease,
    transform 0.18s ease;
}
.dropdown-enter-from,
.dropdown-leave-to {
  opacity: 0;
  transform: translateY(-6px) scale(0.98);
}
</style>
