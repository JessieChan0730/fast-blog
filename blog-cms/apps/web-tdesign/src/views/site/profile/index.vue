<script lang="ts" setup>
import type {
  ProfileRaw,
  TagRaw,
  UpdateProfilePayload,
} from '#/api/core';

import { computed, onMounted, reactive, ref } from 'vue';

import { Page, VbenAvatar } from '@vben/common-ui';
import { preferences } from '@vben/preferences';
import { useAccessStore, useUserStore } from '@vben/stores';

import {
  Button as TButton,
  Card as TCard,
  Form as TForm,
  FormItem as TFormItem,
  Input as TInput,
  Select as TSelect,
  Tag as TTag,
  Textarea as TTextarea,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import {
  fetchProfileApi,
  listTagsApi,
  updateProfileApi,
  uploadMediaApi,
} from '#/api/core';
import RequiredMark from '#/components/required-mark/index.vue';
import { $t } from '#/locales';

defineOptions({ name: 'SiteProfile' });

const accessStore = useAccessStore();
const userStore = useUserStore();

// Site profile exposes a fixed set of social channels. Keep the order
// stable — it becomes the `sort` column on the backend.
const CONTACT_PLATFORMS = [
  { defaultIcon: '/static/icons/github.svg', key: 'github', label: 'GitHub' },
  { defaultIcon: '/static/icons/twitter.svg', key: 'twitter', label: 'Twitter' },
  { defaultIcon: '/static/icons/ins.svg', key: 'instagram', label: 'Instagram' },
  { defaultIcon: '/static/icons/steam.svg', key: 'steam', label: 'Steam' },
] as const;

type PlatformKey = (typeof CONTACT_PLATFORMS)[number]['key'];

interface ContactSlot {
  icon: string;
  label: string;
  url: string;
}

interface ProfileFormState {
  avatar: string;
  bio: string;
  contacts: Record<PlatformKey, ContactSlot>;
  job: string;
  location: string;
  mbti: string;
  nickname: string;
  signature: string;
  tagIds: number[];
}

function blankSlot(): ContactSlot {
  return { icon: '', label: '', url: '' };
}

function blankContacts(): Record<PlatformKey, ContactSlot> {
  return Object.fromEntries(
    CONTACT_PLATFORMS.map((p) => [p.key, blankSlot()]),
  ) as Record<PlatformKey, ContactSlot>;
}

const form = reactive<ProfileFormState>({
  avatar: '',
  bio: '',
  contacts: blankContacts(),
  job: '',
  location: '',
  mbti: '',
  nickname: '',
  signature: '',
  tagIds: [],
});

const loading = ref(false);
const saving = ref(false);
const uploading = ref(false);
const notConfigured = ref(false);
const allTags = ref<TagRaw[]>([]);
const fileInputRef = ref<HTMLInputElement | null>(null);

const isSuper = computed(() => userStore.userRoles.includes('super'));
const canEdit = computed(
  () => accessStore.accessCodes.includes('site_profile:update') || isSuper.value,
);

const tagOptions = computed(() =>
  allTags.value.map((tag) => ({ label: tag.name, value: tag.id })),
);

const selectedTags = computed(() =>
  form.tagIds
    .map((id) => allTags.value.find((t) => t.id === id))
    .filter((t): t is TagRaw => !!t),
);

function applyProfile(profile: ProfileRaw) {
  form.avatar = profile.avatar ?? '';
  form.bio = profile.bio ?? '';
  form.job = profile.job ?? '';
  form.location = profile.location ?? '';
  form.mbti = profile.mbti ?? '';
  form.nickname = profile.nickname;
  form.signature = profile.signature ?? '';

  // Reset all 4 slots, then fill the ones that exist server-side.
  // Unknown platform keys in the response are intentionally dropped —
  // the CMS only exposes the canonical four.
  const next = blankContacts();
  for (const c of profile.contacts) {
    if (c.platformKey in next) {
      next[c.platformKey as PlatformKey] = {
        icon: c.icon ?? '',
        label: c.label ?? '',
        url: c.url,
      };
    }
  }
  form.contacts = next;

  form.tagIds = profile.tags
    .slice()
    .sort((a, b) => a.sort - b.sort)
    .map((t) => t.id);
  notConfigured.value = false;
}

function extractError(error: any, fallback: string): string {
  return String(
    error?.response?.data?.err ??
      error?.response?.data?.msg ??
      error?.response?.data?.detail ??
      error?.err ??
      error?.msg ??
      error?.detail ??
      error?.message ??
      fallback,
  );
}

async function loadProfile() {
  try {
    const profile = await fetchProfileApi();
    applyProfile(profile);
  } catch (error: any) {
    const status = error?.response?.status ?? error?.status;
    if (status === 404) {
      notConfigured.value = true;
      return;
    }
    message.error(extractError(error, $t('page.site.profileForm.loadFailed')));
  }
}

async function loadTags() {
  try {
    allTags.value = await listTagsApi();
  } catch (error: any) {
    message.error(extractError(error, $t('page.site.profileForm.tagsLoadFailed')));
  }
}

async function load() {
  loading.value = true;
  try {
    await Promise.all([loadProfile(), loadTags()]);
  } finally {
    loading.value = false;
  }
}

function pickAvatar() {
  if (!canEdit.value || uploading.value) return;
  fileInputRef.value?.click();
}

async function onAvatarChosen(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = '';
  if (!file) return;

  if (!/^image\/(png|jpe?g|webp|gif)$/i.test(file.type)) {
    message.error($t('page.site.profileForm.avatarTypeError'));
    return;
  }
  if (file.size > 5 * 1024 * 1024) {
    message.error($t('page.site.profileForm.avatarSizeError'));
    return;
  }

  uploading.value = true;
  try {
    const { url } = await uploadMediaApi(file);
    form.avatar = url;
  } catch (error: any) {
    message.error(
      extractError(error, $t('page.site.profileForm.avatarUploadFailed')),
    );
  } finally {
    uploading.value = false;
  }
}

function validate(): boolean {
  if (!form.nickname.trim()) {
    message.warning($t('page.site.profileForm.nicknameRequired'));
    return false;
  }
  // Per-platform URL is optional, but if a label or icon is filled in
  // without a URL the row is meaningless — flag it.
  for (const platform of CONTACT_PLATFORMS) {
    const slot = form.contacts[platform.key];
    const hasMeta = slot.label.trim() || slot.icon.trim();
    if (hasMeta && !slot.url.trim()) {
      message.warning(
        $t('page.site.profileForm.contactUrlRequiredFor', [platform.label]),
      );
      return false;
    }
  }
  return true;
}

function buildPayload(): UpdateProfilePayload {
  // Only platforms with a URL get persisted — empty slots are dropped.
  const contacts = CONTACT_PLATFORMS.flatMap((platform, idx) => {
    const slot = form.contacts[platform.key];
    const url = slot.url.trim();
    if (!url) return [];
    return [
      {
        icon: slot.icon.trim() || platform.defaultIcon,
        label: slot.label.trim() || null,
        platformKey: platform.key,
        sort: idx,
        url,
      },
    ];
  });
  return {
    avatar: form.avatar.trim() || null,
    bio: form.bio.trim() || null,
    contacts,
    job: form.job.trim() || null,
    location: form.location.trim() || null,
    mbti: form.mbti.trim() || null,
    nickname: form.nickname.trim(),
    signature: form.signature.trim() || null,
    tagIds: [...form.tagIds],
  };
}

async function handleSave() {
  if (!canEdit.value) {
    message.warning($t('page.site.profileForm.noEditPermission'));
    return;
  }
  if (!validate()) return;

  saving.value = true;
  try {
    const updated = await updateProfileApi(buildPayload());
    applyProfile(updated);
    message.success($t('page.site.profileForm.saveSuccess'));
  } catch (error: any) {
    message.error(extractError(error, $t('page.site.profileForm.saveFailed')));
  } finally {
    saving.value = false;
  }
}

onMounted(load);
</script>

<template>
  <Page :title="$t('page.site.profile')" description="">
    <div
      v-if="notConfigured"
      class="rounded border border-yellow-400 bg-yellow-50 p-4 text-yellow-800 dark:border-yellow-600 dark:bg-yellow-950/40 dark:text-yellow-300"
    >
      {{ $t('page.site.profileForm.notConfigured') }}
    </div>

    <div v-else class="flex flex-col gap-4 pb-20">
      <TCard :title="$t('page.site.profileForm.basicInfo')" :bordered="false">
        <div class="flex flex-col gap-6 lg:flex-row">
          <div class="flex flex-col items-center gap-2">
            <div
              class="group relative size-24 cursor-pointer overflow-hidden rounded-full"
              :class="!canEdit && 'cursor-not-allowed opacity-80'"
              @click="pickAvatar"
            >
              <VbenAvatar
                :src="form.avatar || preferences.app.defaultAvatar"
                class="size-24"
              />
              <div
                v-if="canEdit"
                class="absolute inset-0 flex items-center justify-center rounded-full bg-black/45 text-xs text-white opacity-0 transition-opacity group-hover:opacity-100"
              >
                {{
                  uploading
                    ? $t('page.site.profileForm.avatarUploading')
                    : $t('page.site.profileForm.avatarReplace')
                }}
              </div>
            </div>
            <span class="text-muted-foreground max-w-36 text-center text-xs leading-5">
              {{ $t('page.site.profileForm.avatarHint') }}
            </span>
            <input
              ref="fileInputRef"
              accept="image/png,image/jpeg,image/webp,image/gif"
              class="hidden"
              type="file"
              @change="onAvatarChosen"
            />
          </div>

          <TForm :data="form" class="flex-1" label-align="top">
            <div class="grid grid-cols-1 gap-x-4 md:grid-cols-2">
              <TFormItem name="nickname">
                <template #label>
                  <span
                    >{{ $t('page.site.profileForm.nickname')
                    }}<RequiredMark
                  /></span>
                </template>
                <TInput
                  v-model="form.nickname"
                  :disabled="!canEdit"
                  :placeholder="
                    $t('page.site.profileForm.nicknamePlaceholder')
                  "
                />
              </TFormItem>
              <TFormItem
                :label="$t('page.site.profileForm.signature')"
                name="signature"
              >
                <TInput
                  v-model="form.signature"
                  :disabled="!canEdit"
                  :placeholder="
                    $t('page.site.profileForm.signaturePlaceholder')
                  "
                />
              </TFormItem>
              <TFormItem
                :label="$t('page.site.profileForm.job')"
                name="job"
              >
                <TInput
                  v-model="form.job"
                  :disabled="!canEdit"
                  :placeholder="$t('page.site.profileForm.jobPlaceholder')"
                />
              </TFormItem>
              <TFormItem
                :label="$t('page.site.profileForm.location')"
                name="location"
              >
                <TInput
                  v-model="form.location"
                  :disabled="!canEdit"
                  :placeholder="
                    $t('page.site.profileForm.locationPlaceholder')
                  "
                />
              </TFormItem>
              <TFormItem :label="$t('page.site.profileForm.mbti')" name="mbti">
                <TInput
                  v-model="form.mbti"
                  :disabled="!canEdit"
                  :placeholder="$t('page.site.profileForm.mbtiPlaceholder')"
                />
              </TFormItem>
              <TFormItem
                :label="$t('page.site.profileForm.bio')"
                class="md:col-span-2"
                name="bio"
              >
                <TTextarea
                  v-model="form.bio"
                  :autosize="{ minRows: 4, maxRows: 10 }"
                  :disabled="!canEdit"
                  :placeholder="$t('page.site.profileForm.bioPlaceholder')"
                />
              </TFormItem>
            </div>
          </TForm>
        </div>
      </TCard>

      <TCard
        :bordered="false"
        :subtitle="$t('page.site.profileForm.contactsHint')"
        :title="$t('page.site.profileForm.contacts')"
      >
        <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <div
            v-for="platform in CONTACT_PLATFORMS"
            :key="platform.key"
            class="border-border rounded border p-3"
          >
            <div class="mb-2 text-sm font-medium">{{ platform.label }}</div>
            <div class="flex flex-col gap-2">
              <TFormItem
                :label="$t('page.site.profileForm.contactUrl')"
                class="mb-0"
              >
                <TInput
                  v-model="form.contacts[platform.key].url"
                  :disabled="!canEdit"
                  :placeholder="
                    $t('page.site.profileForm.contactUrlPlaceholder')
                  "
                />
              </TFormItem>
              <TFormItem
                :label="$t('page.site.profileForm.contactLabel')"
                class="mb-0"
              >
                <TInput
                  v-model="form.contacts[platform.key].label"
                  :disabled="!canEdit"
                  :placeholder="
                    $t('page.site.profileForm.contactLabelPlaceholder')
                  "
                />
              </TFormItem>
              <TFormItem
                :label="$t('page.site.profileForm.contactIcon')"
                class="mb-0"
              >
                <TInput
                  v-model="form.contacts[platform.key].icon"
                  :disabled="!canEdit"
                  :placeholder="platform.defaultIcon"
                />
              </TFormItem>
            </div>
          </div>
        </div>
      </TCard>

      <TCard :title="$t('page.site.profileForm.tags')" :bordered="false">
        <TSelect
          v-model="form.tagIds"
          :disabled="!canEdit"
          :options="tagOptions"
          :placeholder="$t('page.site.profileForm.tagsPlaceholder')"
          filterable
          multiple
        />
        <div v-if="selectedTags.length > 0" class="mt-3 flex flex-wrap gap-2">
          <TTag
            v-for="tag in selectedTags"
            :key="tag.id"
            :style="
              tag.color ? { borderColor: tag.color, color: tag.color } : {}
            "
            variant="outline"
          >
            {{ tag.name }}
          </TTag>
        </div>
        <div
          v-else
          class="text-muted-foreground mt-3 text-sm"
        >
          {{ $t('page.site.profileForm.tagsEmpty') }}
        </div>
      </TCard>

      <div
        class="bg-background sticky bottom-0 -mx-4 flex items-center justify-end gap-2 border-t px-4 py-3"
      >
        <span
          v-if="!canEdit"
          class="text-muted-foreground mr-auto text-sm"
        >
          {{ $t('page.site.profileForm.noEditPermission') }}
        </span>
        <TButton variant="outline" @click="load">
          {{ $t('page.site.profileForm.reload') }}
        </TButton>
        <TButton
          :disabled="!canEdit"
          :loading="saving"
          theme="primary"
          @click="handleSave"
        >
          {{
            saving
              ? $t('page.site.profileForm.saving')
              : $t('page.site.profileForm.save')
          }}
        </TButton>
      </div>
    </div>
  </Page>
</template>
