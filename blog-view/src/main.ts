import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'
import { setupI18n } from './locales'
import { useAppStore } from './stores/app.store'

import './assets/styles/index.css'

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

async function bootstrap() {
  const app = createApp(App)

  const pinia = createPinia()
  app.use(pinia)

  app.use(router)
  await setupI18n(app)

  const appStore = useAppStore()
  app.mount('#app')

  runAfterFirstPaint(() => {
    void appStore.loadProfile()
    void appStore.loadPublicSiteConfig()
  })
}

bootstrap().catch((err) => {
  console.error('[bootstrap] failed to start app:', err)
})
