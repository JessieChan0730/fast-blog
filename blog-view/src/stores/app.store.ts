import { defineStore } from 'pinia'
import i18next from 'i18next'
import { ref, watch } from 'vue'

import { currentLocale } from '@/locales'
import { profileService } from '@/services/profile.service'
import { siteConfigService } from '@/services/siteConfig.service'
import type { ProfileRead } from '@/types/profile'
import type { PublicSiteConfigRead } from '@/types/siteConfig'
import { resolveAssetUrl } from '@/utils/asset'

export interface SocialLink {
  key: string
  url: string
  account?: string | null
  icon?: string | null
}

function resolveSocialIcons(socials: SocialLink[]) {
  return socials.map((item) => ({
    ...item,
    icon: resolveAssetUrl(item.icon),
  }))
}

interface SiteConfig {
  siteName: string
  authorName: string
  authorAvatar: string
  signature: string
  description: string
  location?: string | null
  mbti?: string | null
  job?: string | null
  copyrightText?: string | null
  icpRecord?: string | null
  socials: SocialLink[]
  skills: string[]
}

function createDefaultSiteConfig(): SiteConfig {
  return {
    siteName: 'Neuromancer',
    authorName: 'Neuromancer',
    authorAvatar:
      'https://thf.bing.com/th/id/OIP.H1_jkHc2ysw1OG38suBcEgHaHa?w=189&h=189&c=7&r=0&o=7&cb=thfc1&dpr=1.5&pid=1.7&rm=3',
    signature: i18next.t('site.defaultSignature'),
    description: i18next.t('site.defaultDescription'),
    location: i18next.t('site.defaultLocation'),
    mbti: 'ESTJ',
    job: i18next.t('site.defaultJob'),
    copyrightText: null,
    icpRecord: null,
    socials: [
      {
        key: 'github',
        url: 'https://github.com/neuromancer',
        account: 'github.com/neuromancer',
        icon: '/static/icons/github.svg',
      },
      {
        key: 'twitter',
        url: 'https://twitter.com/neuromancer',
        account: '@neuromancer',
        icon: '/static/icons/twitter.svg',
      },
      {
        key: 'instagram',
        url: 'https://instagram.com/neuromancer',
        account: '@neuromancer_ins',
        icon: '/static/icons/ins.svg',
      },
      {
        key: 'steam',
        url: 'https://steamcommunity.com/id/neuromancer',
        account: 'neuromancer',
        icon: '/static/icons/steam.svg',
      },
    ],
    skills: ['FastAPI', 'SpringBoot', 'LLM', 'Next.js', 'Linux', 'Docker'],
  }
}

/**
 * App-wide UI flags + site-config hydrated from public APIs.
 */
export const useAppStore = defineStore('app', () => {
  const searchOpen = ref(false)
  const contactOpen = ref(false)
  const profileLoaded = ref(false)
  let localizedDefaults = createDefaultSiteConfig()

  const siteConfig = ref<SiteConfig>({
    ...localizedDefaults,
    authorAvatar: resolveAssetUrl(localizedDefaults.authorAvatar) ?? localizedDefaults.authorAvatar,
    icpRecord: null,
    socials: resolveSocialIcons(localizedDefaults.socials),
  })

  function refreshLocalizedDefaults() {
    const nextDefaults = createDefaultSiteConfig()

    siteConfig.value = {
      ...siteConfig.value,
      description:
        siteConfig.value.description === localizedDefaults.description
          ? nextDefaults.description
          : siteConfig.value.description,
      job: siteConfig.value.job === localizedDefaults.job ? nextDefaults.job : siteConfig.value.job,
      location:
        siteConfig.value.location === localizedDefaults.location
          ? nextDefaults.location
          : siteConfig.value.location,
      signature:
        siteConfig.value.signature === localizedDefaults.signature
          ? nextDefaults.signature
          : siteConfig.value.signature,
    }
    localizedDefaults = nextDefaults
  }

  watch(currentLocale, refreshLocalizedDefaults)

  function applyProfile(profile: ProfileRead) {
    const contacts = [...profile.contacts]
      .sort((a, b) => a.sort - b.sort)
      .map<SocialLink>((contact) => ({
        key: contact.platformKey,
        url: contact.url,
        account: contact.label,
        icon: resolveAssetUrl(contact.icon),
      }))

    siteConfig.value = {
      ...siteConfig.value,
      siteName: profile.nickname,
      authorName: profile.nickname,
      authorAvatar: resolveAssetUrl(profile.avatar) ?? siteConfig.value.authorAvatar,
      signature: profile.signature ?? siteConfig.value.signature,
      description: profile.bio ?? siteConfig.value.description,
      location: profile.location ?? siteConfig.value.location,
      mbti: profile.mbti ?? siteConfig.value.mbti,
      job: profile.job ?? siteConfig.value.job,
      socials: contacts.length > 0 ? contacts : siteConfig.value.socials,
      skills:
        profile.tags.length > 0 ? profile.tags.map((tag) => tag.name) : siteConfig.value.skills,
    }
  }

  function applyPublicSiteConfig(config: PublicSiteConfigRead) {
    siteConfig.value = {
      ...siteConfig.value,
      copyrightText: config.copyrightText,
      icpRecord: config.icpRecord,
    }
  }

  async function loadProfile() {
    try {
      const profile = await profileService.get()
      applyProfile(profile)
      profileLoaded.value = true
      return profile
    } catch (error) {
      console.error('[profile] failed to load public profile', error)
      profileLoaded.value = false
      return null
    }
  }

  async function loadPublicSiteConfig() {
    try {
      const config = await siteConfigService.getPublic()
      applyPublicSiteConfig(config)
      return config
    } catch (error) {
      console.error('[site-config] failed to load public site config', error)
      return null
    }
  }

  function openSearch() {
    searchOpen.value = true
  }
  function closeSearch() {
    searchOpen.value = false
  }
  function toggleContact(v?: boolean) {
    contactOpen.value = v ?? !contactOpen.value
  }

  return {
    searchOpen,
    contactOpen,
    profileLoaded,
    siteConfig,
    loadProfile,
    loadPublicSiteConfig,
    openSearch,
    closeSearch,
    toggleContact,
  }
})
