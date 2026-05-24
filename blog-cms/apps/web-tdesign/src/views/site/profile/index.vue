<script lang="ts" setup>
import type {
  ProfileRaw,
  TagRaw,
  UpdateProfilePayload,
} from '#/api/core';

import { computed, onMounted, reactive, ref } from 'vue';

import { Page, VbenAvatar } from '@vben/common-ui';
import {
  ArrowDown,
  ArrowUp,
  ExternalLink,
  Link2,
  Pencil,
  Plus,
  Trash2,
} from '@vben/icons';
import { preferences } from '@vben/preferences';
import { useAccessStore, useUserStore } from '@vben/stores';

import {
  Button as TButton,
  Card as TCard,
  Drawer as TDrawer,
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

interface ContactEditorState {
  icon: string;
  label: string;
  url: string;
}

interface ContactItem extends ContactEditorState {
  platformKey: string;
}

interface ProfileFormState {
  avatar: string;
  bio: string;
  contacts: ContactItem[];
  job: string;
  location: string;
  mbti: string;
  nickname: string;
  signature: string;
  tagIds: number[];
}

function blankContactEditor(): ContactEditorState {
  return { icon: '', label: '', url: '' };
}

const form = reactive<ProfileFormState>({
  avatar: '',
  bio: '',
  contacts: [],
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
const contactDrawerVisible = ref(false);
const editingContactIndex = ref<number | null>(null);
const contactForm = reactive<ContactEditorState>(blankContactEditor());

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

const contactDrawerTitle = computed(() =>
  editingContactIndex.value === null
    ? $t('page.site.profileForm.contactAdd')
    : $t('page.site.profileForm.contactEdit'),
);

function resetContactForm(contact?: ContactEditorState) {
  contactForm.icon = contact?.icon ?? '';
  contactForm.label = contact?.label ?? '';
  contactForm.url = contact?.url ?? '';
}

function getUrlHost(url: string): string {
  const value = url.trim();
  if (!value) return '';

  try {
    const normalized = /^[a-z][\d+.a-z-]*:/i.test(value)
      ? value
      : `https://${value}`;
    return new URL(normalized).hostname.replace(/^www\./i, '');
  } catch {
    return '';
  }
}

function getContactLabel(contact: ContactEditorState & { platformKey?: string }) {
  return (
    contact.label.trim() ||
    getUrlHost(contact.url) ||
    contact.platformKey ||
    $t('page.site.profileForm.contactUntitled')
  );
}

function getContactUrlLabel(url: string) {
  return url.trim() || $t('page.site.profileForm.contactUrlMissing');
}

function getOpenableUrl(url: string): string {
  const value = url.trim();
  if (/^(https?:)?\/\//i.test(value) || /^[a-z][\d+.a-z-]*:/i.test(value)) {
    return value;
  }
  return `https://${value}`;
}

function normalizePlatformKey(value: string): string {
  return value
    .trim()
    .normalize('NFKD')
    .toLowerCase()
    .replace(/[\u0300-\u036F]/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 32);
}

function allocatePlatformKey(
  preferred: string,
  label: string,
  url: string,
  usedKeys: Set<string>,
): string {
  const source =
    normalizePlatformKey(preferred) ||
    normalizePlatformKey(label) ||
    normalizePlatformKey(getUrlHost(url)) ||
    'contact';
  let candidate = source.slice(0, 32);
  let suffix = 2;

  while (usedKeys.has(candidate)) {
    const ending = `-${suffix}`;
    candidate = `${source.slice(0, 32 - ending.length)}${ending}`;
    suffix += 1;
  }

  usedKeys.add(candidate);
  return candidate;
}

function createPlatformKey(label: string, url: string): string {
  const usedKeys = new Set(form.contacts.map((contact) => contact.platformKey));
  return allocatePlatformKey('', label, url, usedKeys);
}

function openAddContact() {
  if (!canEdit.value) {
    message.warning($t('page.site.profileForm.noEditPermission'));
    return;
  }
  editingContactIndex.value = null;
  resetContactForm();
  contactDrawerVisible.value = true;
}

function openEditContact(index: number) {
  if (!canEdit.value) {
    message.warning($t('page.site.profileForm.noEditPermission'));
    return;
  }
  const contact = form.contacts[index];
  if (!contact) return;

  editingContactIndex.value = index;
  resetContactForm(contact);
  contactDrawerVisible.value = true;
}

function closeContactDrawer() {
  contactDrawerVisible.value = false;
}

function confirmContactDrawer() {
  const url = contactForm.url.trim();
  if (!url) {
    message.warning($t('page.site.profileForm.contactUrlRequired'));
    return;
  }

  const next: ContactEditorState = {
    icon: contactForm.icon.trim(),
    label: contactForm.label.trim(),
    url,
  };

  if (editingContactIndex.value === null) {
    form.contacts.push({
      ...next,
      platformKey: createPlatformKey(next.label, next.url),
    });
  } else {
    const current = form.contacts[editingContactIndex.value];
    if (current) {
      form.contacts[editingContactIndex.value] = {
        ...next,
        platformKey: current.platformKey,
      };
    }
  }

  contactDrawerVisible.value = false;
}

function removeContact(index: number) {
  if (!canEdit.value) {
    message.warning($t('page.site.profileForm.noEditPermission'));
    return;
  }
  form.contacts.splice(index, 1);
}

function moveContact(index: number, direction: -1 | 1) {
  if (!canEdit.value) return;
  const targetIndex = index + direction;
  if (targetIndex < 0 || targetIndex >= form.contacts.length) return;

  const [contact] = form.contacts.splice(index, 1);
  if (contact) {
    form.contacts.splice(targetIndex, 0, contact);
  }
}

function openContactUrl(url: string) {
  const value = url.trim();
  if (!value) return;
  window.open(getOpenableUrl(value), '_blank', 'noopener,noreferrer');
}

function applyProfile(profile: ProfileRaw) {
  form.avatar = profile.avatar ?? '';
  form.bio = profile.bio ?? '';
  form.job = profile.job ?? '';
  form.location = profile.location ?? '';
  form.mbti = profile.mbti ?? '';
  form.nickname = profile.nickname;
  form.signature = profile.signature ?? '';

  form.contacts = profile.contacts
    .slice()
    .sort((a, b) => a.sort - b.sort)
    .map((contact) => ({
      icon: contact.icon ?? '',
      label: contact.label ?? '',
      platformKey: contact.platformKey,
      url: contact.url,
    }));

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
  for (const [index, contact] of form.contacts.entries()) {
    if (!contact.url.trim()) {
      message.warning(
        $t('page.site.profileForm.contactUrlRequiredFor', [
          getContactLabel({
            ...contact,
            platformKey: contact.platformKey || String(index + 1),
          }),
        ]),
      );
      return false;
    }
  }
  return true;
}

function buildPayload(): UpdateProfilePayload {
  const usedKeys = new Set<string>();
  const contacts = form.contacts.map((contact, index) => {
    const url = contact.url.trim();
    return {
      icon: contact.icon.trim() || null,
      label: contact.label.trim() || null,
      platformKey: allocatePlatformKey(
        contact.platformKey,
        contact.label,
        url,
        usedKeys,
      ),
      sort: index,
      url,
    };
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
        <template #actions>
          <TButton
            :disabled="!canEdit"
            size="medium"
            theme="primary"
            @click="openAddContact"
          >
            <template #icon>
              <Plus class="size-4" />
            </template>
            {{ $t('page.site.profileForm.contactAdd') }}
          </TButton>
        </template>

        <div
          v-if="form.contacts.length === 0"
          class="border-border bg-muted/30 flex min-h-24 flex-col items-center justify-center rounded border border-dashed px-4 py-6 text-center"
        >
          <Link2 class="text-muted-foreground mb-2 size-5" />
          <div class="text-sm font-medium">
            {{ $t('page.site.profileForm.contactsEmpty') }}
          </div>
          <div class="text-muted-foreground mt-1 text-xs">
            {{ $t('page.site.profileForm.contactsEmptyHint') }}
          </div>
        </div>

        <div v-else class="divide-border rounded border">
          <div
            v-for="(contact, index) in form.contacts"
            :key="contact.platformKey"
            class="flex flex-col gap-3 px-3 py-3 md:flex-row md:items-center"
          >
            <div class="flex min-w-0 flex-1 items-center gap-3">
              <div
                class="bg-muted flex size-10 shrink-0 items-center justify-center overflow-hidden rounded"
              >
                <img
                  v-if="contact.icon.trim()"
                  :alt="getContactLabel(contact)"
                  :src="contact.icon"
                  class="size-5 object-contain"
                />
                <Link2 v-else class="text-muted-foreground size-5" />
              </div>

              <div class="min-w-0 flex-1">
                <div class="truncate text-sm font-medium">
                  {{ getContactLabel(contact) }}
                </div>
                <button
                  :title="getContactUrlLabel(contact.url)"
                  class="text-muted-foreground hover:text-primary mt-1 block max-w-full truncate text-left text-xs"
                  type="button"
                  @click="openContactUrl(contact.url)"
                >
                  {{ getContactUrlLabel(contact.url) }}
                </button>
              </div>
            </div>

            <div class="flex shrink-0 items-center justify-end gap-1">
              <TButton
                :aria-label="$t('page.site.profileForm.contactOpen')"
                :title="$t('page.site.profileForm.contactOpen')"
                shape="square"
                size="small"
                variant="text"
                @click="openContactUrl(contact.url)"
              >
                <ExternalLink class="size-4" />
              </TButton>
              <TButton
                :aria-label="$t('page.site.profileForm.contactMoveUp')"
                :disabled="!canEdit || index === 0"
                :title="$t('page.site.profileForm.contactMoveUp')"
                shape="square"
                size="small"
                variant="text"
                @click="moveContact(index, -1)"
              >
                <ArrowUp class="size-4" />
              </TButton>
              <TButton
                :aria-label="$t('page.site.profileForm.contactMoveDown')"
                :disabled="!canEdit || index === form.contacts.length - 1"
                :title="$t('page.site.profileForm.contactMoveDown')"
                shape="square"
                size="small"
                variant="text"
                @click="moveContact(index, 1)"
              >
                <ArrowDown class="size-4" />
              </TButton>
              <TButton
                :aria-label="$t('page.site.profileForm.contactEdit')"
                :disabled="!canEdit"
                :title="$t('page.site.profileForm.contactEdit')"
                shape="square"
                size="small"
                theme="primary"
                variant="text"
                @click="openEditContact(index)"
              >
                <Pencil class="size-4" />
              </TButton>
              <TButton
                :aria-label="$t('page.site.profileForm.contactDelete')"
                :disabled="!canEdit"
                :title="$t('page.site.profileForm.contactDelete')"
                shape="square"
                size="small"
                theme="danger"
                variant="text"
                @click="removeContact(index)"
              >
                <Trash2 class="size-4" />
              </TButton>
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

    <TDrawer
      :close-on-overlay-click="false"
      :confirm-btn="{
        content: $t('page.site.profileForm.contactConfirm'),
        theme: 'primary',
      }"
      :header="contactDrawerTitle"
      :visible="contactDrawerVisible"
      :cancel-btn="$t('page.site.profileForm.contactCancel')"
      size="520px"
      @cancel="closeContactDrawer"
      @close="closeContactDrawer"
      @confirm="confirmContactDrawer"
    >
      <TForm :data="contactForm" label-align="top">
        <TFormItem name="url">
          <template #label>
            <span
              >{{ $t('page.site.profileForm.contactUrl') }}<RequiredMark
            /></span>
          </template>
          <TInput
            v-model="contactForm.url"
            :placeholder="$t('page.site.profileForm.contactUrlPlaceholder')"
          />
        </TFormItem>

        <TFormItem
          :label="$t('page.site.profileForm.contactLabel')"
          name="label"
        >
          <TInput
            v-model="contactForm.label"
            :placeholder="$t('page.site.profileForm.contactLabelPlaceholder')"
          />
        </TFormItem>

        <TFormItem :label="$t('page.site.profileForm.contactIcon')" name="icon">
          <TInput
            v-model="contactForm.icon"
            :placeholder="$t('page.site.profileForm.contactIconPlaceholder')"
          />
        </TFormItem>

        <div class="bg-muted/40 mt-2 rounded px-3 py-3">
          <div class="text-muted-foreground mb-2 text-xs">
            {{ $t('page.site.profileForm.contactPreview') }}
          </div>
          <div class="flex min-w-0 items-center gap-3">
            <div
              class="bg-background flex size-10 shrink-0 items-center justify-center overflow-hidden rounded border"
            >
              <img
                v-if="contactForm.icon.trim()"
                :alt="getContactLabel(contactForm)"
                :src="contactForm.icon"
                class="size-5 object-contain"
              />
              <Link2 v-else class="text-muted-foreground size-5" />
            </div>
            <div class="min-w-0">
              <div class="truncate text-sm font-medium">
                {{ getContactLabel(contactForm) }}
              </div>
              <div class="text-muted-foreground mt-1 truncate text-xs">
                {{ getContactUrlLabel(contactForm.url) }}
              </div>
            </div>
          </div>
        </div>
      </TForm>
    </TDrawer>
  </Page>
</template>
