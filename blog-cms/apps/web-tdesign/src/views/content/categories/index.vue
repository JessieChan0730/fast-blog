<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type {
  CategoryDetailRaw,
  CreateCategoryPayload,
  UpdateCategoryPayload,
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
  InputNumber as TInputNumber,
  Option as TOption,
  Popconfirm as TPopconfirm,
  PrimaryTable as TPrimaryTable,
  Select as TSelect,
  Tag as TTag,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import {
  createCategoryApi,
  deleteCategoryApi,
  listCategoriesAdminApi,
  updateCategoryApi,
} from '#/api/core';
import RequiredMark from '#/components/required-mark/index.vue';
import { $t } from '#/locales';

defineOptions({ name: 'ContentCategories' });

const accessStore = useAccessStore();
const userStore = useUserStore();

const TYPE_BLOG = 'blog';
const TYPE_PHOTO = 'photo';
const SLUG_RE = /^[a-z0-9]+(?:[-_][a-z0-9]+)*$/;

const loading = ref(false);
const saving = ref(false);
const drawerVisible = ref(false);
const items = ref<CategoryDetailRaw[]>([]);
const editing = ref<null | CategoryDetailRaw>(null);
const keyword = ref('');
const typeFilter = ref<string>('');

interface CategoryFormState {
  name: string;
  slug: string;
  sort: number;
  type: string;
}

const form = reactive<CategoryFormState>({
  name: '',
  slug: '',
  sort: 0,
  type: TYPE_BLOG,
});

const isSuper = computed(() => userStore.userRoles.includes('super'));

const canCreate = computed(
  () => accessStore.accessCodes.includes('category:create') || isSuper.value,
);
const canUpdate = computed(
  () => accessStore.accessCodes.includes('category:update') || isSuper.value,
);
const canDelete = computed(
  () => accessStore.accessCodes.includes('category:delete') || isSuper.value,
);

const typeOptions = computed(() => [
  { label: $t('page.content.categoryForm.typeBlog'), value: TYPE_BLOG },
  { label: $t('page.content.categoryForm.typePhoto'), value: TYPE_PHOTO },
]);

const typeFilterOptions = computed(() => [
  { label: $t('page.content.categoryForm.typeFilterAll'), value: '' },
  ...typeOptions.value,
]);

const filteredItems = computed(() => {
  const list = (items.value ?? []).filter((c): c is CategoryDetailRaw => !!c);
  const kw = keyword.value.trim().toLowerCase();
  const tf = typeFilter.value;
  return list.filter((c) => {
    if (tf && c.type !== tf) return false;
    if (!kw) return true;
    return (
      (c.name ?? '').toLowerCase().includes(kw) ||
      (c.slug ?? '').toLowerCase().includes(kw)
    );
  });
});

function typeLabel(value: string): string {
  if (value === TYPE_BLOG) return $t('page.content.categoryForm.typeBlog');
  if (value === TYPE_PHOTO) return $t('page.content.categoryForm.typePhoto');
  return value;
}

function typeTheme(value: string): 'primary' | 'success' | 'default' {
  if (value === TYPE_BLOG) return 'primary';
  if (value === TYPE_PHOTO) return 'success';
  return 'default';
}

function formatDate(value: string): string {
  if (!value) return '';
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? value : d.toLocaleString();
}

const columns: PrimaryTableCol[] = [
  {
    colKey: 'type',
    title: $t('page.content.categoryForm.type'),
    width: 100,
  },
  {
    colKey: 'name',
    minWidth: 160,
    title: $t('page.content.categoryForm.name'),
  },
  {
    colKey: 'slug',
    minWidth: 160,
    title: $t('page.content.categoryForm.slug'),
  },
  {
    align: 'left',
    colKey: 'sort',
    title: $t('page.content.categoryForm.sort'),
    width: 90,
  },
  {
    colKey: 'usage',
    minWidth: 200,
    title: $t('page.content.categoryForm.usage'),
  },
  {
    colKey: 'created_at',
    title: $t('page.content.categoryForm.createdAt'),
    width: 180,
  },
  {
    colKey: 'actions',
    fixed: 'right',
    title: $t('page.content.categoryForm.actions'),
    width: 150,
  },
];

function resetForm(row?: CategoryDetailRaw) {
  form.name = row?.name ?? '';
  form.slug = row?.slug ?? '';
  form.sort = row?.sort ?? 0;
  form.type = row?.type ?? TYPE_BLOG;
}

function openCreate() {
  editing.value = null;
  resetForm();
  drawerVisible.value = true;
}

function openEdit(row: CategoryDetailRaw) {
  editing.value = row;
  resetForm(row);
  drawerVisible.value = true;
}

function closeDrawer() {
  drawerVisible.value = false;
}

function validate(): boolean {
  if (!form.type) {
    message.warning($t('page.content.categoryForm.typeRequired'));
    return false;
  }
  if (!form.name.trim()) {
    message.warning($t('page.content.categoryForm.nameRequired'));
    return false;
  }
  if (form.slug.trim() && !SLUG_RE.test(form.slug.trim())) {
    message.warning($t('page.content.categoryForm.slugInvalid'));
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
    const sort = Number.isFinite(form.sort) ? Number(form.sort) : 0;
    if (editing.value) {
      const payload: UpdateCategoryPayload = {
        name,
        slug: slug || null,
        sort,
      };
      await updateCategoryApi(editing.value.id, payload);
      message.success($t('page.content.categoryForm.updateSuccess'));
    } else {
      const payload: CreateCategoryPayload = {
        name,
        slug: slug || null,
        sort,
        type: form.type,
      };
      await createCategoryApi(payload);
      message.success($t('page.content.categoryForm.createSuccess'));
    }
    drawerVisible.value = false;
    await load();
  } finally {
    saving.value = false;
  }
}

function onDeleteClick(row: CategoryDetailRaw, ev: Event) {
  const usage = row?.usage;
  if (usage && usage.total > 0) {
    ev.stopPropagation();
    ev.preventDefault();
    message.warning(
      $t('page.content.categoryForm.deleteBlockedByUsage', [
        row.name ?? '',
        usage.blogs,
        usage.photos,
      ]),
    );
  }
}

async function handleDelete(row: CategoryDetailRaw) {
  if (row?.usage && row.usage.total > 0) {
    message.warning(
      $t('page.content.categoryForm.deleteBlockedByUsage', [
        row.name ?? '',
        row.usage.blogs,
        row.usage.photos,
      ]),
    );
    return;
  }
  await deleteCategoryApi(row.id);
  message.success($t('page.content.categoryForm.deleteSuccess'));
  await load();
}

async function load() {
  loading.value = true;
  try {
    items.value = await listCategoriesAdminApi();
  } finally {
    loading.value = false;
  }
}

onMounted(load);
</script>

<template>
  <Page :title="$t('page.content.categories')">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <span class="text-muted-foreground whitespace-nowrap text-sm">
          {{ $t('page.content.categoryForm.searchLabel') }}
        </span>
        <TInput
          v-model="keyword"
          :placeholder="$t('page.content.categoryForm.searchPlaceholder')"
          class="w-56"
          clearable
        />
        <span class="text-muted-foreground ml-2 whitespace-nowrap text-sm">
          {{ $t('page.content.categoryForm.typeFilterLabel') }}
        </span>
        <TSelect
          v-model="typeFilter"
          :options="typeFilterOptions"
          class="w-32"
        />
      </div>
      <div class="flex items-center gap-2">
        <TButton theme="primary" variant="outline" @click="load">
          {{ $t('page.content.categoryForm.reload') }}
        </TButton>
        <TButton v-if="canCreate" theme="primary" @click="openCreate">
          {{ $t('page.content.categoryForm.create') }}
        </TButton>
      </div>
    </div>

    <TPrimaryTable
      :columns="columns"
      :data="filteredItems"
      :loading="loading"
      row-key="id"
    >
      <template #type="{ row }">
        <TTag
          v-if="row?.type"
          :theme="typeTheme(row.type)"
          size="small"
          variant="light"
        >
          {{ typeLabel(row.type) }}
        </TTag>
      </template>

      <template #name="{ row }">
        <span class="font-medium">{{ row?.name }}</span>
      </template>

      <template #slug="{ row }">
        <span class="font-mono text-sm">{{ row?.slug }}</span>
      </template>

      <template #sort="{ row }">
        <span class="font-mono text-sm">{{ row?.sort ?? 0 }}</span>
      </template>

      <template #usage="{ row }">
        <div v-if="row?.usage" class="flex flex-wrap items-center gap-1">
          <TTag size="small" theme="primary" variant="light">
            {{ $t('page.content.categoryForm.usageTotal', [row.usage.total]) }}
          </TTag>
          <TTag size="small" theme="default" variant="light">
            {{ $t('page.content.categoryForm.usageBlogs', [row.usage.blogs]) }}
          </TTag>
          <TTag size="small" theme="default" variant="light">
            {{ $t('page.content.categoryForm.usagePhotos', [row.usage.photos]) }}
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
            {{ $t('page.content.categoryForm.edit') }}
          </TButton>
          <template v-if="canDelete">
            <TPopconfirm
              v-if="!row.usage || row.usage.total === 0"
              :content="
                $t('page.content.categoryForm.deleteConfirmEmpty', [row.name])
              "
              theme="danger"
              @confirm="handleDelete(row)"
            >
              <TButton size="small" theme="danger" variant="text">
                {{ $t('page.content.categoryForm.delete') }}
              </TButton>
            </TPopconfirm>
            <TButton
              v-else
              size="small"
              theme="danger"
              variant="text"
              @click="(ev: Event) => onDeleteClick(row, ev)"
            >
              {{ $t('page.content.categoryForm.delete') }}
            </TButton>
          </template>
        </div>
      </template>
    </TPrimaryTable>

    <TDrawer
      :close-on-overlay-click="false"
      :confirm-btn="{
        content: $t('page.content.categoryForm.save'),
        loading: saving,
        theme: 'primary',
      }"
      :header="
        editing
          ? $t('page.content.categoryForm.editHeader', [editing.name])
          : $t('page.content.categoryForm.createHeader')
      "
      :visible="drawerVisible"
      :cancel-btn="$t('page.content.categoryForm.cancel')"
      size="520px"
      @cancel="closeDrawer"
      @close="closeDrawer"
      @confirm="handleSave"
    >
      <TForm :data="form" label-align="top">
        <TFormItem name="type">
          <template #label>
            <span class="flex flex-wrap items-baseline gap-x-2">
              <span>
                {{ $t('page.content.categoryForm.type') }}<RequiredMark />
              </span>
              <span
                v-if="editing"
                class="text-muted-foreground text-xs font-normal"
              >
                {{ $t('page.content.categoryForm.typeImmutableHint') }}
              </span>
            </span>
          </template>
          <TSelect v-model="form.type" :disabled="!!editing">
            <TOption
              v-for="opt in typeOptions"
              :key="opt.value"
              :label="opt.label"
              :value="opt.value"
            />
          </TSelect>
        </TFormItem>

        <TFormItem name="name">
          <template #label>
            <span>
              {{ $t('page.content.categoryForm.name') }}<RequiredMark />
            </span>
          </template>
          <TInput
            v-model="form.name"
            :placeholder="$t('page.content.categoryForm.namePlaceholder')"
          />
        </TFormItem>

        <TFormItem name="slug">
          <template #label>
            <span class="flex flex-wrap items-baseline gap-x-2">
              <span>{{ $t('page.content.categoryForm.slug') }}</span>
              <span class="text-muted-foreground text-xs font-normal">
                {{ $t('page.content.categoryForm.slugHint') }}
              </span>
            </span>
          </template>
          <TInput
            v-model="form.slug"
            :placeholder="$t('page.content.categoryForm.slugPlaceholder')"
          />
        </TFormItem>

        <TFormItem name="sort">
          <template #label>
            <span class="flex flex-wrap items-baseline gap-x-2">
              <span>{{ $t('page.content.categoryForm.sort') }}</span>
              <span class="text-muted-foreground text-xs font-normal">
                {{ $t('page.content.categoryForm.sortHint') }}
              </span>
            </span>
          </template>
          <TInputNumber v-model="form.sort" :min="0" theme="column" />
        </TFormItem>
      </TForm>
    </TDrawer>
  </Page>
</template>
