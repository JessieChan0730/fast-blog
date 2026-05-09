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
    <div class="mx-auto max-w-7xl px-6 pt-14 pb-6">
      <div class="grid gap-10 md:grid-cols-3">
        <!-- About -->
        <div>
          <div class="flex items-center gap-2">
            <img
              :src="app.siteConfig.authorAvatar"
              :alt="app.siteConfig.siteName"
              class="h-7 w-7 rounded-full ring-1 ring-border object-cover"
            />
            <span class="text-sm font-semibold text-fg">
              {{ app.siteConfig.siteName }}
            </span>
          </div>
          <p class="mt-4 max-w-[15rem] text-xs leading-relaxed text-fg-muted">
            {{ app.siteConfig.signature }}
          </p>
        </div>

        <!-- Nav -->
        <div>
          <h4 class="text-sm font-semibold text-fg">{{ t('footer.nav') }}</h4>
          <ul class="mt-4 space-y-2 text-sm">
            <li v-for="item in navItems" :key="item.to">
              <RouterLink :to="item.to" class="text-fg-muted transition-colors hover:text-fg">
                {{ item.label }}
              </RouterLink>
            </li>
          </ul>
        </div>

        <!-- Contacts -->
        <div>
          <h4 class="text-sm font-semibold text-fg">{{ t('footer.contact') }}</h4>
          <ul class="mt-4 flex flex-wrap items-center gap-8">
            <li v-for="item in socialItems" :key="item.key">
              <a
                :href="item.url"
                target="_blank"
                rel="noopener noreferrer"
                class="inline-flex h-6 w-6 items-center justify-center text-fg-muted transition-colors hover:text-fg [&_svg]:h-full [&_svg]:w-full"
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
        class="mt-12 flex flex-col items-center justify-between gap-2 border-t border-border-subtle pt-6 text-xs text-fg-subtle md:flex-row"
      >
        <span>{{ copyrightText }}</span>
        <span v-if="app.siteConfig.icpRecord">{{ app.siteConfig.icpRecord }}</span>
        <span>{{ t('footer.rights') }}</span>
      </div>
    </div>
  </footer>
</template>
