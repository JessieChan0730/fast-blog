<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type { BlogAdminRaw, CategoryRaw } from '#/api/core';

import { computed, onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';

import { Page } from '@vben/common-ui';
import { useAccessStore, useUserStore } from '@vben/stores';

import {
  Button as TButton,
  Input as TInput,
  Popconfirm as TPopconfirm,
  PrimaryTable as TPrimaryTable,
  Select as TSelect,
  Tag as TTag,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import {
  deleteBlogApi,
  listBlogsAdminApi,
  listCategoriesApi,
} from '#/api/core';
import { $t } from '#/locales';

defineOptions({ name: 'ContentArticles' });

const accessStore = useAccessStore();
const userStore = useUserStore();
const router = useRouter();

const items = ref<BlogAdminRaw[]>([]);
const total = ref(0);
const page = ref(1);
const pageSize = ref(20);
const loading = ref(false);
const keyword = ref('');
const statusFilter = ref<string>('');
const categoryFilter = ref<number | undefined>(undefined);
const categoryOptions = ref<CategoryRaw[]>([]);

const isSuper = computed(() => userStore.userRoles.includes('super'));

const canCreate = computed(
  () => accessStore.accessCodes.includes('article:create') || isSuper.value,
);
const canUpdate = computed(
  () => accessStore.accessCodes.includes('article:update') || isSuper.value,
);
const canDelete = computed(
  () => accessStore.accessCodes.includes('article:delete') || isSuper.value,
);

const statusFilterOptions = computed(() => [
  { label: $t('page.content.articleForm.statusAll'), value: '' },
  { label: $t('page.content.articleForm.statusDraft'), value: 'draft' },
  { label: $t('page.content.articleForm.statusPublished'), value: 'published' },
  { label: $t('page.content.articleForm.statusArchived'), value: 'archived' },
]);

const categoryFilterOptions = computed(() => [
  {
    label: $t('page.content.articleForm.categoryFilterAll'),
    value: undefined as number | undefined,
  },
  ...categoryOptions.value.map((c) => ({ label: c.name, value: c.id })),
]);

const columns: PrimaryTableCol[] = [
  {
    colKey: 'title',
    minWidth: 280,
    title: $t('page.content.articleForm.columnTitle'),
  },
  {
    colKey: 'category',
    title: $t('page.content.articleForm.columnCategory'),
    width: 140,
  },
  {
    colKey: 'tags',
    minWidth: 180,
    title: $t('page.content.articleForm.columnTags'),
  },
  {
    colKey: 'status',
    title: $t('page.content.articleForm.columnStatus'),
    width: 110,
  },
  {
    colKey: 'published_at',
    title: $t('page.content.articleForm.columnPublishedAt'),
    width: 170,
  },
  {
    colKey: 'created_at',
    title: $t('page.content.articleForm.columnCreatedAt'),
    width: 170,
  },
  {
    colKey: 'actions',
    fixed: 'right',
    title: $t('page.content.articleForm.columnActions'),
    width: 140,
  },
];

function formatDate(value: null | string): string {
  if (!value) return '';
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? value : d.toLocaleString();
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

function statusLabel(value: string): string {
  switch (value) {
    case 'archived': {
      return $t('page.content.articleForm.statusArchived');
    }
    case 'draft': {
      return $t('page.content.articleForm.statusDraft');
    }
    case 'published': {
      return $t('page.content.articleForm.statusPublished');
    }
    default: {
      return value;
    }
  }
}

function statusTheme(value: string): 'default' | 'primary' | 'success' {
  if (value === 'published') return 'success';
  if (value === 'draft') return 'primary';
  return 'default';
}

async function load() {
  loading.value = true;
  try {
    const params = {
      categoryId: categoryFilter.value ?? null,
      page: page.value,
      pageSize: pageSize.value,
      q: keyword.value.trim() || null,
      status: statusFilter.value || null,
    };
    const data = await listBlogsAdminApi(params);
    items.value = data.list ?? [];
    total.value = data.total ?? 0;
  } catch (error: any) {
    message.error(
      extractError(error, $t('page.content.articleForm.loadFailed')),
    );
  } finally {
    loading.value = false;
  }
}

async function loadCategories() {
  try {
    categoryOptions.value = await listCategoriesApi('blog');
  } catch {
    categoryOptions.value = [];
  }
}

function handleFilterChange() {
  page.value = 1;
  load();
}

function handlePageChange(info: { current: number; pageSize: number }) {
  page.value = info.current;
  pageSize.value = info.pageSize;
  load();
}

function openCreate() {
  router.push('/content/articles/edit');
}

function openEdit(row: BlogAdminRaw) {
  router.push(`/content/articles/edit/${row.id}`);
}

async function handleDelete(row: BlogAdminRaw) {
  try {
    await deleteBlogApi(row.id);
    message.success($t('page.content.articleForm.deleteSuccess'));
    if (items.value.length === 1 && page.value > 1) {
      page.value -= 1;
    }
    await load();
  } catch (error: any) {
    message.error(
      extractError(error, $t('page.content.articleForm.loadFailed')),
    );
  }
}

onMounted(() => {
  loadCategories();
  load();
});
</script>

<template>
  <Page :title="$t('page.content.articles')">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <span class="text-muted-foreground whitespace-nowrap text-sm">
          {{ $t('page.content.articleForm.searchLabel') }}
        </span>
        <TInput
          v-model="keyword"
          :placeholder="$t('page.content.articleForm.searchPlaceholder')"
          class="w-56"
          clearable
          @blur="handleFilterChange"
          @clear="handleFilterChange"
          @enter="handleFilterChange"
        />
        <span class="text-muted-foreground ml-2 whitespace-nowrap text-sm">
          {{ $t('page.content.articleForm.statusLabel') }}
        </span>
        <TSelect
          v-model="statusFilter"
          :options="statusFilterOptions"
          class="w-32"
          @change="handleFilterChange"
        />
        <span class="text-muted-foreground ml-2 whitespace-nowrap text-sm">
          {{ $t('page.content.articleForm.categoryFilterLabel') }}
        </span>
        <TSelect
          v-model="categoryFilter"
          :options="categoryFilterOptions"
          class="w-40"
          @change="handleFilterChange"
        />
      </div>
      <div class="flex items-center gap-2">
        <TButton theme="primary" variant="outline" @click="load">
          {{ $t('page.content.articleForm.reload') }}
        </TButton>
        <TButton v-if="canCreate" theme="primary" @click="openCreate">
          {{ $t('page.content.articleForm.create') }}
        </TButton>
      </div>
    </div>

    <TPrimaryTable
      :columns="columns"
      :data="items"
      :loading="loading"
      :pagination="{
        current: page,
        pageSize,
        showJumper: true,
        showPageSize: true,
        total,
      }"
      row-key="id"
      vertical-align="middle"
      @page-change="handlePageChange"
    >
      <template #title="{ row }">
        <div v-if="row" class="flex min-w-0 flex-col gap-1">
          <div class="flex min-w-0 items-center gap-2">
            <TTag
              v-if="row.is_pinned"
              class="shrink-0"
              size="small"
              theme="warning"
              variant="light"
            >
              {{ $t('page.content.articleForm.pinnedBadge') }}
            </TTag>
            <TTag
              v-if="row.is_featured"
              class="shrink-0"
              size="small"
              theme="success"
              variant="light"
            >
              {{ $t('page.content.articleForm.featuredBadge') }}
            </TTag>
            <span class="min-w-0 truncate font-medium">
              {{ row.title || $t('page.content.articleForm.untitled') }}
            </span>
          </div>
          <div
            v-if="row.summary"
            class="text-muted-foreground line-clamp-1 text-xs"
          >
            {{ row.summary }}
          </div>
          <div v-else class="text-muted-foreground text-xs font-mono">
            {{ row.slug }}
          </div>
        </div>
      </template>

      <template #category="{ row }">
        <TTag
          v-if="row?.category"
          size="small"
          theme="primary"
          variant="light"
        >
          {{ row.category.name }}
        </TTag>
        <span v-else class="text-muted-foreground text-xs">
          {{ $t('page.content.articleForm.empty') }}
        </span>
      </template>

      <template #tags="{ row }">
        <div v-if="row" class="flex flex-wrap items-center gap-1">
          <TTag
            v-for="tag in row.tags ?? []"
            :key="tag.id"
            :style="
              tag.color ? { borderColor: tag.color, color: tag.color } : {}
            "
            size="small"
            variant="outline"
          >
            {{ tag.name }}
          </TTag>
          <span
            v-if="(row.tags ?? []).length === 0"
            class="text-muted-foreground text-xs"
          >
            {{ $t('page.content.articleForm.empty') }}
          </span>
        </div>
      </template>

      <template #status="{ row }">
        <TTag
          v-if="row"
          :theme="statusTheme(row.status)"
          size="small"
          variant="light"
        >
          {{ statusLabel(row.status) }}
        </TTag>
      </template>

      <template #published_at="{ row }">
        <span v-if="row?.published_at" class="text-sm">
          {{ formatDate(row.published_at) }}
        </span>
        <span v-else class="text-muted-foreground text-xs">
          {{ $t('page.content.articleForm.empty') }}
        </span>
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
            {{ $t('page.content.articleForm.edit') }}
          </TButton>
          <TPopconfirm
            v-if="canDelete"
            :content="
              $t('page.content.articleForm.deleteConfirm', [
                row.title || $t('page.content.articleForm.untitled'),
              ])
            "
            theme="danger"
            @confirm="handleDelete(row)"
          >
            <TButton size="small" theme="danger" variant="text">
              {{ $t('page.content.articleForm.delete') }}
            </TButton>
          </TPopconfirm>
        </div>
      </template>
    </TPrimaryTable>
  </Page>
</template>
