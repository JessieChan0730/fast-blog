<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type {
  CreateTagPayload,
  TagDetailRaw,
  UpdateTagPayload,
} from '#/api/core';

import { computed, onMounted, reactive, ref } from 'vue';

import { Page } from '@vben/common-ui';
import { useAccessStore, useUserStore } from '@vben/stores';

import {
  Button as TButton,
  Drawer as TDrawer,
  Form as TForm,
  FormItem as TFormItem,
  Input as TInput,
  Popconfirm as TPopconfirm,
  PrimaryTable as TPrimaryTable,
  Tag as TTag,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import {
  createTagApi,
  deleteTagApi,
  listTagsAdminApi,
  updateTagApi,
} from '#/api/core';
import RequiredMark from '#/components/required-mark/index.vue';
import { $t } from '#/locales';

defineOptions({ name: 'ContentTags' });

const accessStore = useAccessStore();
const userStore = useUserStore();

const loading = ref(false);
const saving = ref(false);
const drawerVisible = ref(false);
const items = ref<TagDetailRaw[]>([]);
const editing = ref<null | TagDetailRaw>(null);
const keyword = ref('');

const COLOR_HEX_RE = /^#(?:[\dA-Fa-f]{3}|[\dA-Fa-f]{6}|[\dA-Fa-f]{8})$/;
const SLUG_RE = /^[a-z0-9]+(?:[-_][a-z0-9]+)*$/;

interface TagFormState {
  color: string;
  name: string;
  slug: string;
}

const form = reactive<TagFormState>({
  color: '',
  name: '',
  slug: '',
});

const isSuper = computed(() => userStore.userRoles.includes('super'));

const canCreate = computed(
  () => accessStore.accessCodes.includes('tag:create') || isSuper.value,
);
const canUpdate = computed(
  () => accessStore.accessCodes.includes('tag:update') || isSuper.value,
);
const canDelete = computed(
  () => accessStore.accessCodes.includes('tag:delete') || isSuper.value,
);

const filteredItems = computed(() => {
  const list = (items.value ?? []).filter((t): t is TagDetailRaw => !!t);
  const kw = keyword.value.trim().toLowerCase();
  if (!kw) return list;
  return list.filter(
    (t) =>
      (t.name ?? '').toLowerCase().includes(kw) ||
      (t.slug ?? '').toLowerCase().includes(kw),
  );
});

function formatDate(value: string): string {
  if (!value) return '';
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? value : d.toLocaleString();
}

function deleteConfirmContent(row: TagDetailRaw): string {
  const usage = row?.usage;
  const name = row?.name ?? '';
  if (!usage || usage.total <= 0) {
    return $t('page.content.tagForm.deleteConfirmEmpty', [name]);
  }
  return $t('page.content.tagForm.deleteConfirmWithUsage', [
    name,
    usage.blogs,
    usage.photos,
    usage.profiles,
  ]);
}

const columns: PrimaryTableCol[] = [
  { colKey: 'name', minWidth: 160, title: $t('page.content.tagForm.name') },
  { colKey: 'slug', minWidth: 160, title: $t('page.content.tagForm.slug') },
  { colKey: 'color', title: $t('page.content.tagForm.color'), width: 100 },
  {
    colKey: 'usage',
    minWidth: 220,
    title: $t('page.content.tagForm.usage'),
  },
  {
    colKey: 'created_at',
    title: $t('page.content.tagForm.createdAt'),
    width: 180,
  },
  {
    colKey: 'actions',
    fixed: 'right',
    title: $t('page.content.tagForm.actions'),
    width: 150,
  },
];

function resetForm(row?: TagDetailRaw) {
  form.name = row?.name ?? '';
  form.slug = row?.slug ?? '';
  form.color = row?.color ?? '';
}

function openCreate() {
  editing.value = null;
  resetForm();
  drawerVisible.value = true;
}

function openEdit(row: TagDetailRaw) {
  editing.value = row;
  resetForm(row);
  drawerVisible.value = true;
}

function closeDrawer() {
  drawerVisible.value = false;
}

function validate(): boolean {
  if (!form.name.trim()) {
    message.warning($t('page.content.tagForm.nameRequired'));
    return false;
  }
  if (form.slug.trim() && !SLUG_RE.test(form.slug.trim())) {
    message.warning($t('page.content.tagForm.slugInvalid'));
    return false;
  }
  const color = form.color.trim();
  if (color && !COLOR_HEX_RE.test(color)) {
    message.warning($t('page.content.tagForm.colorInvalid'));
    return false;
  }
  return true;
}

async function handleSave() {
  if (!validate()) return;
  saving.value = true;
  try {
    const name = form.name.trim();
    const slug = form.slug.trim();
    const color = form.color.trim();
    if (editing.value) {
      const payload: UpdateTagPayload = {
        color: color || null,
        name,
        slug: slug || null,
      };
      await updateTagApi(editing.value.id, payload);
      message.success($t('page.content.tagForm.updateSuccess'));
    } else {
      const payload: CreateTagPayload = {
        color: color || null,
        name,
        slug: slug || null,
      };
      await createTagApi(payload);
      message.success($t('page.content.tagForm.createSuccess'));
    }
    drawerVisible.value = false;
    await load();
  } finally {
    saving.value = false;
  }
}

async function handleDelete(row: TagDetailRaw) {
  await deleteTagApi(row.id, row.usage.total > 0);
  message.success($t('page.content.tagForm.deleteSuccess'));
  await load();
}

async function load() {
  loading.value = true;
  try {
    items.value = await listTagsAdminApi();
  } finally {
    loading.value = false;
  }
}

onMounted(load);
</script>

<template>
  <Page :title="$t('page.content.tags')">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <span class="text-muted-foreground whitespace-nowrap text-sm">
          {{ $t('page.content.tagForm.searchLabel') }}
        </span>
        <TInput
          v-model="keyword"
          :placeholder="$t('page.content.tagForm.searchPlaceholder')"
          class="w-56"
          clearable
        />
      </div>
      <div class="flex items-center gap-2">
        <TButton theme="primary" variant="outline" @click="load">
          {{ $t('page.content.tagForm.reload') }}
        </TButton>
        <TButton v-if="canCreate" theme="primary" @click="openCreate">
          {{ $t('page.content.tagForm.create') }}
        </TButton>
      </div>
    </div>

    <TPrimaryTable
      :columns="columns"
      :data="filteredItems"
      :loading="loading"
      row-key="id"
    >
      <template #name="{ row }">
        <span class="font-medium">{{ row?.name }}</span>
      </template>

      <template #slug="{ row }">
        <span class="font-mono text-sm">{{ row?.slug }}</span>
      </template>

      <template #color="{ row }">
        <div v-if="row?.color" class="flex items-center gap-2">
          <span
            :style="{ backgroundColor: row.color }"
            class="inline-block size-4 rounded border"
          />
          <span class="font-mono text-xs">{{ row.color }}</span>
        </div>
        <span v-else class="text-muted-foreground text-xs">—</span>
      </template>

      <template #usage="{ row }">
        <div v-if="row?.usage" class="flex flex-wrap items-center gap-1">
          <TTag size="small" theme="primary" variant="light">
            {{ $t('page.content.tagForm.usageTotal', [row.usage.total]) }}
          </TTag>
          <TTag size="small" theme="default" variant="light">
            {{ $t('page.content.tagForm.usageBlogs', [row.usage.blogs]) }}
          </TTag>
          <TTag size="small" theme="default" variant="light">
            {{ $t('page.content.tagForm.usagePhotos', [row.usage.photos]) }}
          </TTag>
          <TTag size="small" theme="default" variant="light">
            {{ $t('page.content.tagForm.usageProfiles', [row.usage.profiles]) }}
          </TTag>
        </div>
        <span v-else class="text-muted-foreground text-xs">—</span>
      </template>

      <template #created_at="{ row }">
        {{ formatDate(row?.created_at ?? '') }}
      </template>

      <template #actions="{ row }">
        <div v-if="row" class="flex items-center gap-2">
          <TButton
            v-if="canUpdate"
            size="small"
            theme="primary"
            variant="text"
            @click="openEdit(row)"
          >
            {{ $t('page.content.tagForm.edit') }}
          </TButton>
          <TPopconfirm
            v-if="canDelete"
            :content="deleteConfirmContent(row)"
            theme="danger"
            @confirm="handleDelete(row)"
          >
            <TButton size="small" theme="danger" variant="text">
              {{ $t('page.content.tagForm.delete') }}
            </TButton>
          </TPopconfirm>
        </div>
      </template>
    </TPrimaryTable>

    <TDrawer
      :close-on-overlay-click="false"
      :confirm-btn="{
        content: $t('page.content.tagForm.save'),
        loading: saving,
        theme: 'primary',
      }"
      :header="
        editing
          ? $t('page.content.tagForm.editHeader', [editing.name])
          : $t('page.content.tagForm.createHeader')
      "
      :visible="drawerVisible"
      :cancel-btn="$t('page.content.tagForm.cancel')"
      size="520px"
      @cancel="closeDrawer"
      @close="closeDrawer"
      @confirm="handleSave"
    >
      <TForm :data="form" label-align="top">
        <TFormItem name="name">
          <template #label>
            <span>{{ $t('page.content.tagForm.name') }}<RequiredMark /></span>
          </template>
          <TInput
            v-model="form.name"
            :placeholder="$t('page.content.tagForm.namePlaceholder')"
          />
        </TFormItem>

        <TFormItem name="slug">
          <template #label>
            <span class="flex flex-wrap items-baseline gap-x-2">
              <span>{{ $t('page.content.tagForm.slug') }}</span>
              <span class="text-muted-foreground text-xs font-normal">
                {{ $t('page.content.tagForm.slugHint') }}
              </span>
            </span>
          </template>
          <TInput
            v-model="form.slug"
            :placeholder="$t('page.content.tagForm.slugPlaceholder')"
          />
        </TFormItem>

        <TFormItem name="color">
          <template #label>
            <span class="flex flex-wrap items-baseline gap-x-2">
              <span>{{ $t('page.content.tagForm.color') }}</span>
              <span class="text-muted-foreground text-xs font-normal">
                {{ $t('page.content.tagForm.colorHint') }}
              </span>
            </span>
          </template>
          <div class="flex items-center gap-3">
            <TInput
              v-model="form.color"
              :placeholder="$t('page.content.tagForm.colorPlaceholder')"
              class="flex-1"
            />
            <input
              v-model="form.color"
              class="border-border h-9 w-12 cursor-pointer rounded border bg-transparent p-0"
              type="color"
            />
          </div>
        </TFormItem>
      </TForm>
    </TDrawer>
  </Page>
</template>
