<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type { VisitorLogRaw } from '#/api';

import { computed, onMounted, ref } from 'vue';

import { Page } from '@vben/common-ui';
import { useAccessStore, useUserStore } from '@vben/stores';

import {
  Button as TButton,
  Drawer as TDrawer,
  Input as TInput,
  Popconfirm as TPopconfirm,
  PrimaryTable as TPrimaryTable,
  Tag as TTag,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import { deleteVisitorLogApi, listVisitorLogsApi } from '#/api';
import { $t } from '#/locales';

defineOptions({ name: 'LogVisitors' });

const accessStore = useAccessStore();
const userStore = useUserStore();
const loading = ref(false);
const items = ref<VisitorLogRaw[]>([]);
const page = ref(1);
const size = ref(20);
const total = ref(0);
const ipFilter = ref('');
const pathFilter = ref('');
const detailDrawerVisible = ref(false);
const viewing = ref<VisitorLogRaw | null>(null);

const isSuper = computed(() => userStore.userRoles.includes('super'));
const canDelete = computed(
  () => accessStore.accessCodes.includes('visitor_log:delete') || isSuper.value,
);

const columns: PrimaryTableCol[] = [
  { colKey: 'id', title: $t('page.logs.visitorForm.columnId'), width: 90 },
  { colKey: 'ip', title: $t('page.logs.common.ip'), width: 140 },
  {
    colKey: 'path',
    title: $t('page.logs.visitorForm.columnPath'),
    minWidth: 240,
  },
  {
    colKey: 'browser',
    title: $t('page.logs.visitorForm.columnBrowser'),
    width: 120,
  },
  { colKey: 'os', title: $t('page.logs.visitorForm.columnOs'), width: 110 },
  {
    colKey: 'referer',
    title: $t('page.logs.visitorForm.referer'),
    minWidth: 180,
  },
  {
    colKey: 'created_at',
    title: $t('page.logs.visitorForm.columnTime'),
    width: 180,
  },
  {
    colKey: 'actions',
    fixed: 'right',
    title: $t('page.logs.visitorForm.columnActions'),
    width: 150,
  },
];

function formatDate(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

async function load() {
  loading.value = true;
  try {
    const res = await listVisitorLogsApi({
      ip: ipFilter.value.trim() || null,
      page: page.value,
      path: pathFilter.value.trim() || null,
      size: size.value,
    });
    items.value = res.items;
    total.value = res.total;
  } finally {
    loading.value = false;
  }
}

function handleFilterChange() {
  page.value = 1;
  load();
}

function handlePageChange(info: { current: number; pageSize: number }) {
  page.value = info.current;
  size.value = info.pageSize;
  load();
}

function openDetail(row: VisitorLogRaw) {
  viewing.value = row;
  detailDrawerVisible.value = true;
}

function closeDetail() {
  detailDrawerVisible.value = false;
}

async function handleDelete(row: VisitorLogRaw) {
  await deleteVisitorLogApi(row.id);
  if (viewing.value?.id === row.id) closeDetail();
  message.success($t('page.logs.visitorForm.deleteSuccess'));
  if (items.value.length === 1 && page.value > 1) page.value -= 1;
  await load();
}

onMounted(load);
</script>

<template>
  <Page :title="$t('page.logs.visitorForm.title')">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <span class="text-muted-foreground whitespace-nowrap text-sm">{{
          $t('page.logs.common.ip')
        }}</span>
        <TInput
          v-model="ipFilter"
          class="w-40"
          clearable
          placeholder="127.0.0.1"
          @blur="handleFilterChange"
          @clear="handleFilterChange"
          @enter="handleFilterChange"
        />
        <span class="text-muted-foreground ml-2 whitespace-nowrap text-sm">{{
          $t('page.logs.visitorForm.path')
        }}</span>
        <TInput
          v-model="pathFilter"
          class="w-56"
          clearable
          placeholder="/blog"
          @blur="handleFilterChange"
          @clear="handleFilterChange"
          @enter="handleFilterChange"
        />
      </div>
      <div class="flex items-center gap-2">
        <TButton theme="primary" variant="outline" @click="load">{{
          $t('page.logs.visitorForm.reload')
        }}</TButton>
      </div>
    </div>

    <TPrimaryTable
      :columns="columns"
      :data="items"
      :loading="loading"
      :pagination="{ current: page, pageSize: size, showJumper: true, showPageSize: true, total }"
      row-key="id"
      vertical-align="middle"
      @page-change="handlePageChange"
    >
      <template #created_at="{ row }">{{ formatDate(row.created_at) }}</template>
      <template #path="{ row }">
        <div class="flex min-w-0 flex-col">
          <span class="truncate font-medium">{{ row.title || row.path }}</span>
          <span class="text-muted-foreground truncate font-mono text-xs">{{ row.path }}</span>
        </div>
      </template>
      <template #browser="{ row }">
        <TTag size="small" variant="light">{{ row.browser || '-' }}</TTag>
      </template>
      <template #referer="{ row }">
        <span class="line-clamp-1 font-mono text-xs">{{ row.referer || '-' }}</span>
      </template>
      <template #actions="{ row }">
        <div class="flex items-center gap-3">
          <TButton size="small" theme="primary" variant="text" @click="openDetail(row)">
            {{ $t('page.logs.visitorForm.detail') }}
          </TButton>
          <TPopconfirm
            v-if="canDelete"
            :content="$t('page.logs.visitorForm.deleteConfirm')"
            theme="danger"
            @confirm="handleDelete(row)"
          >
            <TButton size="small" theme="danger" variant="text">{{
              $t('page.logs.visitorForm.delete')
            }}</TButton>
          </TPopconfirm>
        </div>
      </template>
    </TPrimaryTable>

    <TDrawer
      :close-btn="true"
      :header="
        viewing
          ? $t('page.logs.visitorForm.detailHeader', [viewing.id])
          : $t('page.logs.visitorForm.detailTitle')
      "
      :visible="detailDrawerVisible"
      size="680px"
      @close="closeDetail"
    >
      <div v-if="viewing" class="space-y-4 text-sm">
        <div class="flex flex-wrap items-center gap-2">
          <TTag size="small" variant="light">{{ viewing.browser || '-' }}</TTag>
          <TTag size="small" variant="light">{{ viewing.os || '-' }}</TTag>
          <span class="text-muted-foreground">{{ formatDate(viewing.created_at) }}</span>
        </div>

        <div class="grid grid-cols-[110px_1fr] gap-x-3 gap-y-2">
          <span class="text-muted-foreground">{{ $t('page.logs.visitorForm.fieldTitle') }}</span>
          <span class="break-words">{{ viewing.title || '-' }}</span>

          <span class="text-muted-foreground">{{ $t('page.logs.visitorForm.fieldMethod') }}</span>
          <span class="font-mono">{{ viewing.method || '-' }}</span>

          <span class="text-muted-foreground">{{ $t('page.logs.visitorForm.fieldPath') }}</span>
          <span class="break-all font-mono">{{ viewing.path || '-' }}</span>

          <span class="text-muted-foreground">{{ $t('page.logs.common.ip') }}</span>
          <span class="font-mono">{{ viewing.ip || '-' }}</span>

          <span class="text-muted-foreground">{{ $t('page.logs.visitorForm.referer') }}</span>
          <span class="break-all font-mono text-xs">{{ viewing.referer || '-' }}</span>
        </div>

        <div>
          <div class="text-muted-foreground mb-1">{{ $t('page.logs.common.userAgent') }}</div>
          <div class="whitespace-pre-wrap break-all rounded border p-3 font-mono text-xs">
            {{ viewing.user_agent || '-' }}
          </div>
        </div>
      </div>
      <template #footer>
        <div class="flex justify-start">
          <TPopconfirm
            v-if="viewing && canDelete"
            :content="$t('page.logs.visitorForm.deleteConfirm')"
            theme="danger"
            @confirm="handleDelete(viewing)"
          >
            <TButton theme="danger">{{ $t('page.logs.visitorForm.delete') }}</TButton>
          </TPopconfirm>
        </div>
      </template>
    </TDrawer>
  </Page>
</template>
