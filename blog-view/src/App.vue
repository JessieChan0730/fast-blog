<script setup lang="ts">
import { onMounted } from 'vue'
import { RouterView } from 'vue-router'
import AppHeader from '@/components/layout/AppHeader.vue'
import AppFooter from '@/components/layout/AppFooter.vue'
import { useThemeStore } from '@/stores/theme.store'

const theme = useThemeStore()

onMounted(() => {
  theme.init()
})
</script>

<template>
  <div class="min-h-screen flex flex-col bg-bg text-fg">
    <AppHeader />

    <main class="flex-1 w-full">
      <RouterView v-slot="{ Component, route }">
        <transition name="page" mode="out-in">
          <!--
            The transition wraps a stable <div> rather than wrapping
            <component :is> directly. Reason:
            When both `Component` (different route component) AND `:key`
            on <component :is> change in the same tick, Vue's out-in patch
            can race and leave the new element stuck with `.page-enter-from`
            (opacity:0) — visible as "header + footer show, middle blank
            until F5". By moving the key onto a same-type wrapper element,
            <transition> always diffs identical tag types and the enter
            class is reliably cleared.

            The wrapper is `block w-full` (a real box) so opacity/transform
            in the page-enter/leave classes actually apply — `display:contents`
            would suppress its own box and break the animation.

            Keyed by `route.name` so different routes re-mount + transition,
            while same-name param navigation (e.g. /blog/1 → /blog/2) reuses
            the instance and lets the page handle params via watchers.
          -->
          <div
            :key="route.name?.toString() ?? route.path"
            class="block w-full"
          >
            <component :is="Component" />
          </div>
        </transition>
      </RouterView>
    </main>

    <AppFooter />
  </div>
</template>

<style>
.page-enter-active,
.page-leave-active {
  transition:
    opacity 0.25s ease,
    transform 0.25s ease;
}
.page-enter-from {
  opacity: 0;
  transform: translateY(8px);
}
.page-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
</style>
