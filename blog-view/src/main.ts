import { createApp } from 'vue'
import { createPinia } from 'pinia'
import piniaPersistedstate from 'pinia-plugin-persistedstate'

import App from './App.vue'
import router from './router'
import { setupI18n } from './locales'
import { useAppStore } from './stores/app.store'

import './assets/styles/index.css'

async function bootstrap() {
  const app = createApp(App)

  const pinia = createPinia()
  pinia.use(piniaPersistedstate)
  app.use(pinia)

  const appStore = useAppStore()
  void appStore.loadProfile()
  void appStore.loadPublicSiteConfig()

  app.use(router)
  await setupI18n(app)

  app.mount('#app')
}

bootstrap().catch((err) => {
  // eslint-disable-next-line no-console
  console.error('[bootstrap] failed to start app:', err)
})
