import { defineStore } from 'pinia'
import { ref } from 'vue'

interface SiteConfig {
  siteName: string
  authorName: string
  authorAvatar: string
  signature: string
  description: string
  copyrightYear: number
  icpRecord?: string
  socials: Array<{ key: string; url: string; account?: string }>
  skills: string[]
}

/**
 * App-wide UI flags + site-config (later fed from the backend / env-bootstrapped).
 */
export const useAppStore = defineStore('app', () => {
  const searchOpen = ref(false)
  const contactOpen = ref(false)

  const siteConfig = ref<SiteConfig>({
    siteName: 'Neuromancer',
    authorName: 'Neuromancer',
    authorAvatar:
      'https://api.dicebear.com/7.x/avataaars/svg?seed=Neuromancer&backgroundType=gradientLinear',
    signature: '热爱技术，写作与创造的开发者',
    description:
      '这里是我的数字花园，记录我在编程、技术探索、项目开发与生活思考中的点点滴滴。',
    copyrightYear: 2026,
    icpRecord: '赣ICP备2026000000号-1',
    socials: [
      { key: 'github', url: 'https://github.com/neuromancer', account: 'github.com/neuromancer' },
      { key: 'twitter', url: 'https://twitter.com/neuromancer', account: '@neuromancer' },
      { key: 'instagram', url: 'https://instagram.com/neuromancer', account: '@neuromancer_ins' },
      { key: 'steam', url: 'https://steamcommunity.com/id/neuromancer', account: 'neuromancer' },
    ],
    skills: ['FastAPI', 'SpringBoot', 'LLM', 'Next.js', 'Linux', 'Docker'],
  })

  function openSearch() {
    searchOpen.value = true
  }
  function closeSearch() {
    searchOpen.value = false
  }
  function toggleContact(v?: boolean) {
    contactOpen.value = v ?? !contactOpen.value
  }

  return { searchOpen, contactOpen, siteConfig, openSearch, closeSearch, toggleContact }
})
