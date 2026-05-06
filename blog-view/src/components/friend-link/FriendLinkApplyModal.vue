<script setup lang="ts">
import { reactive } from 'vue'
import { useTranslation } from 'i18next-vue'
import BaseDialog from '@/components/common/BaseDialog.vue'
import BaseButton from '@/components/common/BaseButton.vue'
import { isUrl, isBlank } from '@/utils/validate'
import type { FriendLinkApplyForm } from '@/types/friendLink'

const { t } = useTranslation()

const props = defineProps<{ modelValue: boolean }>()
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

function onSubmit() {
  if (isBlank(form.name) || !isUrl(form.url)) return
  emit('submit', { ...form })
  emit('update:modelValue', false)
}
</script>

<template>
  <BaseDialog
    :model-value="props.modelValue"
    :title="t('friends.applyModal.title')"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <form id="friend-link-apply-form" class="space-y-3" @submit.prevent="onSubmit">
      <input
        v-model="form.name"
        :placeholder="t('friends.applyModal.name')"
        class="w-full rounded-lg bg-bg-subtle px-3 py-2 text-sm ring-1 ring-border focus:outline-none focus:ring-fg/30"
      />
      <input
        v-model="form.url"
        :placeholder="t('friends.applyModal.url')"
        class="w-full rounded-lg bg-bg-subtle px-3 py-2 text-sm ring-1 ring-border focus:outline-none focus:ring-fg/30"
      />
      <input
        v-model="form.avatar"
        :placeholder="t('friends.applyModal.avatar')"
        class="w-full rounded-lg bg-bg-subtle px-3 py-2 text-sm ring-1 ring-border focus:outline-none focus:ring-fg/30"
      />
      <textarea
        v-model="form.description"
        :placeholder="t('friends.applyModal.description')"
        rows="3"
        class="w-full rounded-lg bg-bg-subtle px-3 py-2 text-sm ring-1 ring-border focus:outline-none focus:ring-fg/30"
      />
      <input
        v-model="form.email"
        :placeholder="t('friends.applyModal.email')"
        class="w-full rounded-lg bg-bg-subtle px-3 py-2 text-sm ring-1 ring-border focus:outline-none focus:ring-fg/30"
      />
    </form>

    <template #footer>
      <div class="flex justify-end gap-2">
        <BaseButton variant="ghost" size="md" @click="emit('update:modelValue', false)">
          {{ t('friends.applyModal.cancel') }}
        </BaseButton>
        <BaseButton type="submit" variant="primary" size="md" form="friend-link-apply-form">
          {{ t('friends.applyModal.submit') }}
        </BaseButton>
      </div>
    </template>
  </BaseDialog>
</template>
