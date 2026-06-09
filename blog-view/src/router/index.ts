import { createRouter, createWebHistory } from 'vue-router'
import { routes } from './routes'

function runAfterFirstPaint(callback: () => void) {
  window.setTimeout(() => {
    const { requestIdleCallback } = window

    if (requestIdleCallback) {
      requestIdleCallback(callback)
      return
    }

    window.setTimeout(callback, 0)
  }, 0)
}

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

  const payload = {
    path: to.fullPath,
    title: typeof to.meta?.titleKey === 'string' ? to.meta.titleKey : undefined,
  }

  runAfterFirstPaint(() => {
    void import('@/services/visitorLog.service')
      .then(({ trackVisitor }) => trackVisitor(payload))
      .catch(() => {})
  })
})

export default router
