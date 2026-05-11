<script setup lang="ts">
import { reactive, watch } from 'vue'
import { useTranslation } from 'i18next-vue'
import BaseDialog from '@/components/common/BaseDialog.vue'
import BaseButton from '@/components/common/BaseButton.vue'
import { isBlank, isEmail } from '@/utils/validate'
import type { FriendLinkApplyForm } from '@/types/friendLink'

const { t } = useTranslation()

const props = withDefaults(
  defineProps<{
    modelValue: boolean
    loading?: boolean
    error?: string | null
  }>(),
  {
    loading: false,
    error: null,
  },
)
const emit = defineEmits<{
  'update:modelValue': [v: boolean]
  submit: [form: FriendLinkApplyForm]
}>()

const form = reactive<FriendLinkApplyForm>({
  name: '',
  url: '',
  avatar: '',
  description: '',
  email: '',
})

const errors = reactive({
  name: '',
  url: '',
  avatar: '',
  email: '',
})

function clearErrors() {
  errors.name = ''
  errors.url = ''
  errors.avatar = ''
  errors.email = ''
}

function resetForm() {
  form.name = ''
  form.url = ''
  form.avatar = ''
  form.description = ''
  form.email = ''
  clearErrors()
}

function optionalText(value: string | undefined) {
  const text = value?.trim()
  return text || undefined
}

function isHttpUrl(value: string) {
  try {
    const url = new URL(value)
    return url.protocol === 'http:' || url.protocol === 'https:'
  } catch {
    return false
  }
}

function validateForm() {
  clearErrors()

  if (isBlank(form.name)) {
    errors.name = t('friends.applyModal.nameRequired')
  }

  if (isBlank(form.url)) {
    errors.url = t('friends.applyModal.urlRequired')
  } else if (!isHttpUrl(form.url)) {
    errors.url = t('friends.applyModal.urlInvalid')
  }

  if (!isBlank(form.avatar) && !isHttpUrl(form.avatar ?? '')) {
    errors.avatar = t('friends.applyModal.avatarInvalid')
  }

  if (!isBlank(form.email) && !isEmail(form.email ?? '')) {
    errors.email = t('friends.applyModal.emailInvalid')
  }

  return !errors.name && !errors.url && !errors.avatar && !errors.email
}

function onSubmit() {
  if (props.loading || !validateForm()) return

  emit('submit', {
    name: form.name.trim(),
    url: form.url.trim(),
    avatar: optionalText(form.avatar),
    description: optionalText(form.description),
    email: optionalText(form.email),
  })
}

watch(
  () => props.modelValue,
  (visible, previousVisible) => {
    if (previousVisible && !visible && !props.loading) {
      resetForm()
    }
  },
)
</script>

<template>
  <BaseDialog
    :model-value="props.modelValue"
    :title="t('friends.applyModal.title')"
    mobile-variant="bottom-sheet"
    panel-class="md:!rounded-lg"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <form id="friend-link-apply-form" class="space-y-3" @submit.prevent="onSubmit">
      <div>
        <input
          v-model="form.name"
          :disabled="props.loading"
          :placeholder="t('friends.applyModal.name')"
          class="w-full rounded-md bg-bg-subtle px-3 py-2 text-sm ring-1 ring-border focus:outline-none focus:ring-fg/30 disabled:cursor-not-allowed disabled:opacity-60"
        />
        <p v-if="errors.name" class="mt-1 text-xs text-red-600">
          {{ errors.name }}
        </p>
      </div>
      <div>
        <input
          v-model="form.url"
          :disabled="props.loading"
          :placeholder="t('friends.applyModal.url')"
          class="w-full rounded-md bg-bg-subtle px-3 py-2 text-sm ring-1 ring-border focus:outline-none focus:ring-fg/30 disabled:cursor-not-allowed disabled:opacity-60"
        />
        <p v-if="errors.url" class="mt-1 text-xs text-red-600">
          {{ errors.url }}
        </p>
      </div>
      <div>
        <input
          v-model="form.avatar"
          :disabled="props.loading"
          :placeholder="t('friends.applyModal.avatar')"
          class="w-full rounded-md bg-bg-subtle px-3 py-2 text-sm ring-1 ring-border focus:outline-none focus:ring-fg/30 disabled:cursor-not-allowed disabled:opacity-60"
        />
        <p v-if="errors.avatar" class="mt-1 text-xs text-red-600">
          {{ errors.avatar }}
        </p>
      </div>
      <textarea
        v-model="form.description"
        :disabled="props.loading"
        :placeholder="t('friends.applyModal.description')"
        rows="3"
        class="w-full rounded-md bg-bg-subtle px-3 py-2 text-sm ring-1 ring-border focus:outline-none focus:ring-fg/30 disabled:cursor-not-allowed disabled:opacity-60"
      />
      <input
        v-model="form.email"
        :disabled="props.loading"
        :placeholder="t('friends.applyModal.email')"
        class="w-full rounded-md bg-bg-subtle px-3 py-2 text-sm ring-1 ring-border focus:outline-none focus:ring-fg/30 disabled:cursor-not-allowed disabled:opacity-60"
      />
      <p v-if="errors.email" class="mt-1 text-xs text-red-600">
        {{ errors.email }}
      </p>

      <p v-if="props.error" class="rounded-md bg-red-500/5 px-3 py-2 text-xs text-red-600">
        {{ props.error }}
      </p>
    </form>

    <template #footer>
      <div class="flex justify-end gap-2">
        <BaseButton
          variant="ghost"
          size="sm"
          class="min-w-24 !h-9"
          :disabled="props.loading"
          @click="emit('update:modelValue', false)"
        >
          {{ t('friends.applyModal.cancel') }}
        </BaseButton>
        <BaseButton
          type="submit"
          variant="primary"
          size="sm"
          class="min-w-24 !h-9"
          form="friend-link-apply-form"
          :loading="props.loading"
        >
          {{ props.loading ? t('friends.applyModal.submitting') : t('friends.applyModal.submit') }}
        </BaseButton>
      </div>
    </template>
  </BaseDialog>
</template>
