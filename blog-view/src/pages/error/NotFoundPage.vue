<script setup lang="ts">
import { useTranslation } from 'i18next-vue'
import { RouterLink } from 'vue-router'
const { t } = useTranslation()
</script>

<template>
  <section class="mx-auto flex max-w-3xl flex-col items-center px-6 py-32 text-center">
    <p class="font-mono text-7xl font-semibold tracking-tight text-fg">404</p>
    <h1 class="mt-6 text-2xl font-semibold text-fg">
      {{ t('notFound.title') }}
    </h1>
    <p class="mt-3 text-fg-muted">
      {{ t('notFound.desc') }}
    </p>
    <RouterLink
      to="/readme"
      class="mt-8 inline-flex items-center rounded-full bg-fg px-5 py-2 text-sm font-medium text-bg transition-colors hover:bg-fg/85"
    >
      {{ t('common.backHome') }}
    </RouterLink>
  </section>
</template>
