<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { useTranslation } from 'i18next-vue'

import { useAppStore } from '@/stores/app.store'
import type { SocialLink } from '@/stores/app.store'

import githubIcon from '@/assets/icons/github.svg?raw'
import twitterIcon from '@/assets/icons/twitter.svg?raw'
import instagramIcon from '@/assets/icons/ins.svg?raw'
import steamIcon from '@/assets/icons/steam.svg?raw'

const { t } = useTranslation()
const app = useAppStore()

const navItems = computed(() => [
  { to: '/readme', label: t('nav.readme') },
  { to: '/blog', label: t('nav.blog') },
  { to: '/photos', label: t('nav.photos') },
  { to: '/friends', label: t('nav.friends') },
])

const iconMap: Record<string, string> = {
  github: githubIcon,
  twitter: twitterIcon,
  instagram: instagramIcon,
  steam: steamIcon,
}

interface RenderSocialLink extends SocialLink {
  fallbackIcon?: string
}

const socialItems = computed<RenderSocialLink[]>(() =>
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

const copyrightText = computed(
  () => app.siteConfig.copyrightText || `© ${new Date().getFullYear()} neuromancer.club`,
)
</script>

<template>
  <footer class="bg-bg-subtle hairline-b border-b-0 border-t border-border-subtle">
    <div class="mx-auto max-w-7xl px-4 pb-5 pt-10 sm:px-6 sm:pt-12 lg:pt-14">
      <div class="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 lg:gap-10">
        <!-- About -->
        <div class="text-center sm:text-left">
          <div class="flex items-center justify-center gap-2 sm:justify-start">
            <img
              :src="app.siteConfig.authorAvatar"
              :alt="app.siteConfig.siteName"
              width="28"
              height="28"
              loading="lazy"
              decoding="async"
              class="h-7 w-7 rounded-full ring-1 ring-border object-cover"
            />
            <span class="text-sm font-semibold text-fg">
              {{ app.siteConfig.siteName }}
            </span>
          </div>
          <p
            class="mx-auto mt-3 max-w-xl text-xs leading-relaxed text-fg-muted sm:mx-0 lg:mt-4 lg:max-w-[15rem]"
          >
            {{ app.siteConfig.signature }}
          </p>
        </div>

        <!-- Nav -->
        <div class="hidden lg:block">
          <h4 class="text-sm font-semibold text-fg">
            {{ t('footer.nav') }}
          </h4>
          <ul class="mt-3 grid grid-cols-2 gap-x-5 gap-y-2 text-sm sm:block sm:space-y-2 lg:mt-4">
            <li v-for="item in navItems" :key="item.to">
              <RouterLink :to="item.to" class="text-fg-muted transition-colors hover:text-fg">
                {{ item.label }}
              </RouterLink>
            </li>
          </ul>
        </div>

        <!-- Contacts -->
        <div
          class="text-center sm:self-center sm:text-left sm:justify-self-end lg:self-auto lg:justify-self-auto"
        >
          <h4 class="hidden text-sm font-semibold text-fg lg:block">
            {{ t('footer.contact') }}
          </h4>
          <ul
            class="flex flex-wrap items-center justify-center gap-5 sm:justify-end sm:gap-6 lg:mt-4 lg:justify-start lg:gap-8"
          >
            <li v-for="item in socialItems" :key="item.key">
              <a
                :href="item.url"
                target="_blank"
                rel="noopener noreferrer"
                class="inline-flex h-5 w-5 items-center justify-center text-fg-muted transition-colors hover:text-fg sm:h-6 sm:w-6 [&_svg]:h-full [&_svg]:w-full"
                :aria-label="item.key"
              >
                <span
                  v-if="item.icon"
                  class="h-full w-full bg-current"
                  :style="iconMaskStyle(item.icon)"
                  aria-hidden="true"
                />
                <span v-else class="h-full w-full" aria-hidden="true" v-html="item.fallbackIcon" />
              </a>
            </li>
          </ul>
        </div>
      </div>

      <!-- Copyright -->
      <div
        class="mt-8 flex flex-wrap items-center justify-center gap-x-4 gap-y-2 border-t border-border-subtle pt-5 text-center text-xs text-fg-subtle sm:mt-10 lg:mt-12 lg:justify-between lg:pt-6"
      >
        <span>{{ copyrightText }}</span>
        <span v-if="app.siteConfig.icpRecord">{{ app.siteConfig.icpRecord }}</span>
        <span>{{ t('footer.rights') }}</span>
      </div>
    </div>
  </footer>
</template>
