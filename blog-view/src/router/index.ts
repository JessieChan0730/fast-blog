import { createRouter, createWebHistory } from 'vue-router'
import { routes } from './routes'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior(to, _from, savedPosition) {
    if (savedPosition) return savedPosition
    if (to.hash) return { el: to.hash, behavior: 'smooth', top: 96 }
    return { top: 0, behavior: 'smooth' }
  },
})

router.afterEach((to) => {
  const baseTitle = import.meta.env.VITE_APP_TITLE || 'Blog'
  // The actual locale-aware title is set inside pages when needed.
  document.title = to.meta?.titleKey ? `${baseTitle}` : baseTitle
})

export default router
