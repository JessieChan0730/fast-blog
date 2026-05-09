<script setup lang="ts">
import { computed } from 'vue'
import type { FriendLink } from '@/types/friendLink'

const props = defineProps<{ link: FriendLink }>()

/**
 * Two-character initials fallback for cards without an avatar image.
 * "MDN Web Docs" → "MD", "TypeScript 中文网" → "TY".
 */
const initials = computed(() => {
  const name = props.link.name?.trim() ?? ''
  if (!name) return '?'
  // Strip whitespace, take first two characters, upper-case latin only.
  const chars = name.replace(/\s+/g, '').slice(0, 2)
  return chars.toUpperCase()
})
</script>

<template>
  <a
    :href="link.url"
    target="_blank"
    rel="noopener noreferrer"
    :aria-label="link.name"
    class="group flex h-full min-h-36 flex-col rounded-xl bg-bg-elevated px-5 py-5 ring-1 ring-border/70 shadow-soft transition-all duration-200 hover:-translate-y-0.5 hover:ring-fg/30"
  >
    <!-- Top: avatar + meta -->
    <div class="flex items-start gap-4">
      <img
        v-if="link.avatar"
        :src="link.avatar"
        :alt="link.name"
        loading="lazy"
        class="h-12 w-12 shrink-0 rounded-full object-cover ring-1 ring-border bg-bg-subtle"
      />
      <div
        v-else
        class="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-fg text-bg text-sm font-semibold tracking-tight"
        aria-hidden="true"
      >
        {{ initials }}
      </div>

      <div class="min-w-0 flex-1">
        <p
          class="truncate text-base font-semibold text-fg transition-colors group-hover:text-brand"
        >
          {{ link.name }}
        </p>
        <p
          v-if="link.description"
          class="mt-1.5 line-clamp-2 text-xs leading-relaxed text-fg-muted"
        >
          {{ link.description }}
        </p>
      </div>
    </div>

    <!-- Bottom: link icon + URL -->
    <div class="mt-auto flex items-center gap-2 pt-4 text-xs text-fg-subtle">
      <svg
        width="14"
        height="14"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.7"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
        class="shrink-0"
      >
        <path d="M10 14a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1" />
        <path d="M14 10a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1" />
      </svg>
      <span class="truncate">{{ link.url }}</span>
    </div>
  </a>
</template>
