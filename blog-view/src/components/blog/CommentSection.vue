<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useTranslation } from 'i18next-vue'
import BasePagination from '@/components/common/BasePagination.vue'
import LoadingState from '@/components/common/LoadingState.vue'
import type { Comment, CommentCreatePayload } from '@/types/comment'
import { fromNow } from '@/utils/date'

const props = withDefaults(
  defineProps<{
    postId: string | number
    comments: Comment[]
    total?: number
    page: number
    pageSize: number
    loading?: boolean
    submitting?: boolean
    error?: string | null
  }>(),
  {
    total: 0,
    loading: false,
    submitting: false,
    error: null,
  },
)

const emit = defineEmits<{
  'update:page': [value: number]
  submit: [payload: CommentCreatePayload]
}>()

const { t } = useTranslation()

const form = reactive({
  content: '',
  username: '',
  email: '',
  avatar: '',
  subscribe: false,
})

const replyForm = reactive({
  content: '',
  username: '',
  email: '',
  avatar: '',
  subscribe: false,
})

const activeReplyId = ref<string | number | null>(null)
const activeReplyParentId = ref<string | number | null>(null)

const total = computed(() => props.total)

function initial(name: string) {
  return name.charAt(0).toUpperCase()
}

function requiredPlaceholder(text: string) {
  return `${text}*`
}

function buildPayload(
  source: typeof form,
  parentId: string | number | null = null,
): CommentCreatePayload {
  return {
    parentId,
    authorName: source.username.trim(),
    authorEmail: source.email.trim(),
    avatar: source.avatar.trim() || null,
    content: source.content.trim(),
    subscribeReply: source.subscribe,
  }
}

function resetMainForm() {
  form.content = ''
  form.username = ''
  form.email = ''
  form.avatar = ''
  form.subscribe = false
}

function resetReplyForm() {
  replyForm.content = ''
  replyForm.username = ''
  replyForm.email = ''
  replyForm.avatar = ''
  replyForm.subscribe = false
}

function submit() {
  emit('submit', buildPayload(form))
}

function openReply(target: Comment, parent?: Comment) {
  if (activeReplyId.value === target.id) {
    closeReply()
    return
  }
  activeReplyId.value = target.id
  activeReplyParentId.value = parent?.id ?? target.id
  replyForm.content = `@${target.author.name} `
  replyForm.username = ''
  replyForm.email = ''
  replyForm.avatar = ''
  replyForm.subscribe = false
}

function closeReply() {
  activeReplyId.value = null
  activeReplyParentId.value = null
}

function submitReply() {
  if (activeReplyParentId.value === null) return
  emit('submit', buildPayload(replyForm, activeReplyParentId.value))
}

const inputBase =
  'w-full rounded bg-bg-elevated px-3 text-sm text-fg placeholder:text-fg-subtle ring-1 ring-border focus:outline-none focus:ring-fg/30 transition-shadow'
const inputHeight = 'h-10'
const replyInputBase =
  'w-full rounded bg-bg-elevated px-3 text-sm text-fg placeholder:text-fg-subtle ring-1 ring-border focus:outline-none focus:ring-fg/30 transition-shadow'
const replyInputHeight = 'h-9'

defineExpose({
  resetMainForm,
  resetReplyForm,
  closeReply,
})
</script>

<template>
  <section class="mt-10">
    <div>
      <h3 class="text-base font-semibold text-fg">
        {{ t('blog.detail.commentsTitle') }} ({{ total }})
      </h3>

      <form class="mt-6 grid gap-x-6 gap-y-5 md:grid-cols-2" @submit.prevent="submit">
        <div class="flex flex-col md:row-span-2">
          <label for="cmt-content" class="block text-sm font-medium text-fg">
            {{ t('blog.detail.composerLabel') }}
          </label>
          <textarea
            id="cmt-content"
            v-model="form.content"
            required
            :placeholder="t('blog.detail.composer')"
            :class="[inputBase, 'mt-2 min-h-[8rem] flex-1 resize-y py-2 leading-relaxed']"
          />
        </div>

        <div>
          <label for="cmt-username" class="block text-sm font-medium text-fg">
            {{ t('blog.detail.username') }}
            <span class="text-red-500" aria-hidden="true">*</span>
            <span class="sr-only">required</span>
          </label>
          <input
            id="cmt-username"
            v-model="form.username"
            type="text"
            required
            :placeholder="t('blog.detail.usernamePlaceholder')"
            :class="[inputBase, inputHeight, 'mt-2']"
          />
        </div>

        <div>
          <label for="cmt-email" class="block text-sm font-medium text-fg">
            {{ t('blog.detail.email') }}
            <span class="text-red-500" aria-hidden="true">*</span>
            <span class="sr-only">required</span>
          </label>
          <input
            id="cmt-email"
            v-model="form.email"
            type="email"
            required
            :placeholder="t('blog.detail.emailPlaceholder')"
            :class="[inputBase, inputHeight, 'mt-2']"
          />
        </div>

        <div>
          <label for="cmt-avatar" class="block text-sm font-medium text-fg">
            {{ t('blog.detail.avatarUrl') }}
          </label>
          <input
            id="cmt-avatar"
            v-model="form.avatar"
            type="url"
            :placeholder="t('blog.detail.avatarPlaceholder')"
            :class="[inputBase, inputHeight, 'mt-2']"
          />
        </div>

        <div
          class="flex flex-col justify-center self-stretch rounded bg-bg-subtle/60 px-4 py-4 ring-1 ring-border"
        >
          <label class="flex cursor-pointer items-center gap-2 text-sm text-fg">
            <input
              v-model="form.subscribe"
              type="checkbox"
              class="h-4 w-4 rounded border-border text-fg focus:ring-fg/30"
            />
            <span class="font-medium">
              {{ t('blog.detail.subscribeReplies') }}
            </span>
          </label>
          <p class="ml-6 mt-1 text-xs text-fg-subtle">
            {{ t('blog.detail.subscribeRepliesDesc') }}
          </p>
        </div>

        <div>
          <button
            type="submit"
            :disabled="submitting"
            class="inline-flex h-10 items-center justify-center rounded bg-fg px-5 text-sm font-medium text-bg transition-colors hover:bg-fg/85 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {{ t('blog.detail.publish') }}
          </button>
        </div>
      </form>

      <div
        v-if="error"
        class="mt-5 rounded-lg border border-red-500/25 bg-red-500/5 px-4 py-3 text-sm text-red-600"
      >
        {{ error }}
      </div>

      <hr class="my-8 border-t border-border-subtle" />

      <LoadingState v-if="loading" :text="t('common.loading')" size="sm" />

      <div
        v-else-if="!comments.length"
        class="flex items-center justify-center gap-2 py-6 text-sm text-fg-subtle"
      >
        <svg
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.8"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
        </svg>
        {{ t('blog.detail.empty') }}
      </div>

      <ul v-else class="space-y-6">
        <li v-for="c in comments" :key="c.id">
          <article class="flex items-start gap-3">
            <div
              class="flex h-9 w-9 shrink-0 items-center justify-center overflow-hidden rounded-full bg-bg-subtle text-sm font-medium text-fg-muted ring-1 ring-border/70"
            >
              <img
                v-if="c.author.avatar"
                :src="c.author.avatar"
                :alt="c.author.name"
                class="h-full w-full object-cover"
              />
              <span v-else>{{ initial(c.author.name) }}</span>
            </div>
            <div class="min-w-0 flex-1">
              <div class="flex items-center gap-2">
                <span class="text-sm font-semibold text-fg">
                  {{ c.author.name }}
                </span>
                <span class="text-xs text-fg-subtle">
                  {{ fromNow(c.createdAt) }}
                </span>
              </div>
              <p class="mt-1 text-sm leading-relaxed text-fg">
                {{ c.content }}
              </p>
              <div class="mt-2 text-xs text-fg-subtle">
                <button
                  type="button"
                  class="transition-colors hover:text-fg"
                  :aria-expanded="activeReplyId === c.id"
                  @click="openReply(c)"
                >
                  {{ t('blog.detail.reply') }}
                </button>
              </div>
            </div>
          </article>

          <form
            v-if="activeReplyId === c.id"
            class="ml-12 mt-3 rounded bg-bg-subtle/60 p-4 ring-1 ring-border"
            @submit.prevent="submitReply"
          >
            <div class="flex items-center justify-between">
              <span class="text-xs text-fg-subtle">
                {{ t('blog.detail.replyTo', { name: c.author.name }) }}
              </span>
              <button
                type="button"
                class="-m-1 inline-flex h-6 w-6 items-center justify-center rounded text-fg-subtle transition-colors hover:bg-bg-subtle hover:text-fg"
                :aria-label="t('blog.detail.closeReply')"
                @click="closeReply"
              >
                <svg
                  width="14"
                  height="14"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  aria-hidden="true"
                >
                  <path d="M6 6l12 12M6 18L18 6" />
                </svg>
              </button>
            </div>

            <div class="mt-3 grid gap-x-4 gap-y-3 md:grid-cols-2">
              <div class="flex flex-col md:row-span-2">
                <textarea
                  v-model="replyForm.content"
                  rows="3"
                  required
                  :placeholder="
                    requiredPlaceholder(t('blog.detail.replyPlaceholder', { name: c.author.name }))
                  "
                  :class="[replyInputBase, 'min-h-[5rem] flex-1 resize-y py-2 leading-relaxed']"
                />
              </div>

              <input
                v-model="replyForm.username"
                type="text"
                required
                :placeholder="requiredPlaceholder(t('blog.detail.username'))"
                :class="[replyInputBase, replyInputHeight]"
              />

              <input
                v-model="replyForm.email"
                type="email"
                required
                :placeholder="requiredPlaceholder(t('blog.detail.email'))"
                :class="[replyInputBase, replyInputHeight]"
              />

              <input
                v-model="replyForm.avatar"
                type="url"
                :placeholder="t('blog.detail.avatarPlaceholder')"
                :class="[replyInputBase, replyInputHeight]"
              />

              <label
                class="flex cursor-pointer items-center gap-2 self-center text-xs text-fg-muted"
              >
                <input
                  v-model="replyForm.subscribe"
                  type="checkbox"
                  class="h-3.5 w-3.5 rounded border-border text-fg focus:ring-fg/30"
                />
                {{ t('blog.detail.subscribeReplies') }}
              </label>
            </div>

            <div class="mt-4 flex items-center justify-end gap-2">
              <button
                type="button"
                class="inline-flex h-8 items-center justify-center rounded px-3 text-xs text-fg-muted ring-1 ring-border transition-colors hover:bg-bg-subtle hover:text-fg"
                @click="closeReply"
              >
                {{ t('blog.detail.cancel') }}
              </button>
              <button
                type="submit"
                :disabled="submitting"
                class="inline-flex h-8 items-center justify-center rounded bg-fg px-3 text-xs font-medium text-bg transition-colors hover:bg-fg/85 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {{ t('blog.detail.submitReply') }}
              </button>
            </div>
          </form>

          <ul
            v-if="c.children?.length"
            class="ml-10 mt-4 space-y-4 border-l border-border-subtle pl-4"
          >
            <li v-for="r in c.children" :key="r.id">
              <article class="flex items-start gap-3">
                <div
                  class="flex h-8 w-8 shrink-0 items-center justify-center overflow-hidden rounded-full bg-bg-subtle text-xs font-medium text-fg-muted ring-1 ring-border/70"
                >
                  <img
                    v-if="r.author.avatar"
                    :src="r.author.avatar"
                    :alt="r.author.name"
                    class="h-full w-full object-cover"
                  />
                  <span v-else>{{ initial(r.author.name) }}</span>
                </div>
                <div class="min-w-0 flex-1">
                  <div class="flex items-center gap-2">
                    <span class="text-sm font-semibold text-fg">
                      {{ r.author.name }}
                    </span>
                    <span class="text-xs text-fg-subtle">
                      {{ fromNow(r.createdAt) }}
                    </span>
                  </div>
                  <p class="mt-1 text-sm leading-relaxed text-fg">
                    {{ r.content }}
                  </p>
                  <div class="mt-2 text-xs text-fg-subtle">
                    <button
                      type="button"
                      class="transition-colors hover:text-fg"
                      :aria-expanded="activeReplyId === r.id"
                      @click="openReply(r, c)"
                    >
                      {{ t('blog.detail.reply') }}
                    </button>
                  </div>
                </div>
              </article>

              <form
                v-if="activeReplyId === r.id"
                class="ml-11 mt-3 rounded bg-bg-subtle/60 p-4 ring-1 ring-border"
                @submit.prevent="submitReply"
              >
                <div class="flex items-center justify-between">
                  <span class="text-xs text-fg-subtle">
                    {{ t('blog.detail.replyTo', { name: r.author.name }) }}
                  </span>
                  <button
                    type="button"
                    class="-m-1 inline-flex h-6 w-6 items-center justify-center rounded text-fg-subtle transition-colors hover:bg-bg-subtle hover:text-fg"
                    :aria-label="t('blog.detail.closeReply')"
                    @click="closeReply"
                  >
                    <svg
                      width="14"
                      height="14"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      stroke-width="1.8"
                      stroke-linecap="round"
                      stroke-linejoin="round"
                      aria-hidden="true"
                    >
                      <path d="M6 6l12 12M6 18L18 6" />
                    </svg>
                  </button>
                </div>

                <div class="mt-3 grid gap-x-4 gap-y-3 md:grid-cols-2">
                  <div class="flex flex-col md:row-span-2">
                    <textarea
                      v-model="replyForm.content"
                      rows="3"
                      required
                      :placeholder="
                        requiredPlaceholder(
                          t('blog.detail.replyPlaceholder', { name: r.author.name }),
                        )
                      "
                      :class="[replyInputBase, 'min-h-[5rem] flex-1 resize-y py-2 leading-relaxed']"
                    />
                  </div>

                  <input
                    v-model="replyForm.username"
                    type="text"
                    required
                    :placeholder="requiredPlaceholder(t('blog.detail.username'))"
                    :class="[replyInputBase, replyInputHeight]"
                  />

                  <input
                    v-model="replyForm.email"
                    type="email"
                    required
                    :placeholder="requiredPlaceholder(t('blog.detail.email'))"
                    :class="[replyInputBase, replyInputHeight]"
                  />

                  <input
                    v-model="replyForm.avatar"
                    type="url"
                    :placeholder="t('blog.detail.avatarPlaceholder')"
                    :class="[replyInputBase, replyInputHeight]"
                  />

                  <label
                    class="flex cursor-pointer items-center gap-2 self-center text-xs text-fg-muted"
                  >
                    <input
                      v-model="replyForm.subscribe"
                      type="checkbox"
                      class="h-3.5 w-3.5 rounded border-border text-fg focus:ring-fg/30"
                    />
                    {{ t('blog.detail.subscribeReplies') }}
                  </label>
                </div>

                <div class="mt-4 flex items-center justify-end gap-2">
                  <button
                    type="button"
                    class="inline-flex h-8 items-center justify-center rounded px-3 text-xs text-fg-muted ring-1 ring-border transition-colors hover:bg-bg-subtle hover:text-fg"
                    @click="closeReply"
                  >
                    {{ t('blog.detail.cancel') }}
                  </button>
                  <button
                    type="submit"
                    :disabled="submitting"
                    class="inline-flex h-8 items-center justify-center rounded bg-fg px-3 text-xs font-medium text-bg transition-colors hover:bg-fg/85 disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {{ t('blog.detail.submitReply') }}
                  </button>
                </div>
              </form>
            </li>
          </ul>
        </li>
      </ul>
    </div>

    <div v-if="total > pageSize" class="mt-8 flex justify-center">
      <BasePagination
        :model-value="page"
        :total="total"
        :page-size="pageSize"
        @update:model-value="$emit('update:page', $event)"
      />
    </div>
  </section>
</template>
