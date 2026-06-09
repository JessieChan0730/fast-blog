<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type { OperationLogRaw } from '#/api';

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
import { deleteOperationLogApi, listOperationLogsApi } from '#/api';
import { $t } from '#/locales';

defineOptions({ name: 'LogOperations' });

const accessStore = useAccessStore();
const userStore = useUserStore();
const loading = ref(false);
const items = ref<OperationLogRaw[]>([]);
const page = ref(1);
const size = ref(20);
const total = ref(0);
const moduleFilter = ref('');
const actionFilter = ref('');
const detailDrawerVisible = ref(false);
const viewing = ref<OperationLogRaw | null>(null);

const isSuper = computed(() => userStore.userRoles.includes('super'));
const canDelete = computed(
  () => accessStore.accessCodes.includes('operation_log:delete') || isSuper.value,
);

const columns: PrimaryTableCol[] = [
  {
    colKey: 'id',
    ellipsis: true,
    title: $t('page.logs.operationForm.columnId'),
    width: 72,
  },
  {
    colKey: 'user_id',
    ellipsis: true,
    title: $t('page.logs.operationForm.userId'),
    width: 76,
  },
  {
    colKey: 'ip',
    ellipsis: true,
    title: $t('page.logs.common.ip'),
    width: 120,
  },
  {
    colKey: 'module',
    ellipsis: true,
    title: $t('page.logs.operationForm.module'),
    width: 90,
  },
  { colKey: 'action', title: $t('page.logs.operationForm.action'), width: 86 },
  {
    colKey: 'target',
    ellipsis: true,
    title: $t('page.logs.operationForm.columnTarget'),
    width: 118,
  },
  {
    colKey: 'detail',
    ellipsis: true,
    title: $t('page.logs.operationForm.detail'),
    width: 160,
  },
  {
    colKey: 'created_at',
    ellipsis: true,
    title: $t('page.logs.operationForm.columnTime'),
    width: 150,
  },
  {
    colKey: 'actions',
    title: $t('page.logs.operationForm.columnActions'),
    width: 120,
  },
];

function formatDate(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function formatDetailTitle(value: null | Record<string, any>): string {
  const title = value?.title;
  return typeof title === 'string' && title ? title : '----';
}

function formatDetail(value: null | Record<string, any>): string {
  if (!value) return '-';
  return JSON.stringify(value, null, 2);
}

function actionTheme(action: null | string) {
  if (action === 'delete') return 'danger';
  if (action === 'update') return 'warning';
  if (action === 'create') return 'success';
  return 'default';
}

async function load() {
  loading.value = true;
  try {
    const res = await listOperationLogsApi({
      action: actionFilter.value.trim() || null,
      module: moduleFilter.value.trim() || null,
      page: page.value,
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

function openDetail(row: OperationLogRaw) {
  viewing.value = row;
  detailDrawerVisible.value = true;
}

function closeDetail() {
  detailDrawerVisible.value = false;
}

async function handleDelete(row: OperationLogRaw) {
  await deleteOperationLogApi(row.id);
  if (viewing.value?.id === row.id) closeDetail();
  message.success($t('page.logs.operationForm.deleteSuccess'));
  if (items.value.length === 1 && page.value > 1) page.value -= 1;
  await load();
}

onMounted(load);
</script>

<template>
  <Page :title="$t('page.logs.operationForm.title')">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <span class="text-muted-foreground whitespace-nowrap text-sm">{{
          $t('page.logs.operationForm.module')
        }}</span>
        <TInput
          v-model="moduleFilter"
          class="w-40"
          clearable
          placeholder="blog"
          @blur="handleFilterChange"
          @clear="handleFilterChange"
          @enter="handleFilterChange"
        />
        <span class="text-muted-foreground ml-2 whitespace-nowrap text-sm">{{
          $t('page.logs.operationForm.action')
        }}</span>
        <TInput
          v-model="actionFilter"
          class="w-36"
          clearable
          placeholder="create/update/delete"
          @blur="handleFilterChange"
          @clear="handleFilterChange"
          @enter="handleFilterChange"
        />
      </div>
      <div class="flex items-center gap-2">
        <TButton theme="primary" variant="outline" @click="load">{{
          $t('page.logs.operationForm.reload')
        }}</TButton>
      </div>
    </div>

    <TPrimaryTable
      :columns="columns"
      :data="items"
      :loading="loading"
      :pagination="{ current: page, pageSize: size, showJumper: true, showPageSize: true, total }"
      class="operation-log-table"
      row-key="id"
      size="small"
      vertical-align="middle"
      @page-change="handlePageChange"
    >
      <template #created_at="{ row }">{{ formatDate(row.created_at) }}</template>
      <template #action="{ row }">
        <TTag :theme="actionTheme(row.action)" size="small" variant="light">
          {{ row.action || '-' }}
        </TTag>
      </template>
      <template #target="{ row }">
        <span class="block truncate font-mono text-xs">
          {{ row.target_type || '-' }}:{{ row.target_id || '-' }}
        </span>
      </template>
      <template #detail="{ row }">
        <span class="block truncate text-xs">{{ formatDetailTitle(row.detail) }}</span>
      </template>
      <template #actions="{ row }">
        <div class="flex items-center gap-3">
          <TButton size="small" theme="primary" variant="text" @click="openDetail(row)">
            {{ $t('page.logs.operationForm.detail') }}
          </TButton>
          <TPopconfirm
            v-if="canDelete"
            :content="$t('page.logs.operationForm.deleteConfirm')"
            theme="danger"
            @confirm="handleDelete(row)"
          >
            <TButton size="small" theme="danger" variant="text">{{
              $t('page.logs.operationForm.delete')
            }}</TButton>
          </TPopconfirm>
        </div>
      </template>
    </TPrimaryTable>

    <TDrawer
      :close-btn="true"
      :header="
        viewing
          ? $t('page.logs.operationForm.detailHeader', [viewing.id])
          : $t('page.logs.operationForm.detailTitle')
      "
      :visible="detailDrawerVisible"
      size="680px"
      @close="closeDetail"
    >
      <div v-if="viewing" class="space-y-4 text-sm">
        <div class="flex flex-wrap items-center gap-2">
          <TTag :theme="actionTheme(viewing.action)" variant="light">
            {{ viewing.action || '-' }}
          </TTag>
          <span class="text-muted-foreground">{{ formatDate(viewing.created_at) }}</span>
        </div>

        <div class="grid grid-cols-[110px_1fr] gap-x-3 gap-y-2">
          <span class="text-muted-foreground">{{ $t('page.logs.operationForm.userId') }}</span>
          <span class="font-mono">{{ viewing.user_id || '-' }}</span>

          <span class="text-muted-foreground">{{ $t('page.logs.common.ip') }}</span>
          <span class="font-mono">{{ viewing.ip || '-' }}</span>

          <span class="text-muted-foreground">{{ $t('page.logs.operationForm.module') }}</span>
          <span>{{ viewing.module || '-' }}</span>

          <span class="text-muted-foreground">{{ $t('page.logs.operationForm.fieldTargetType') }}</span>
          <span class="font-mono">{{ viewing.target_type || '-' }}</span>

          <span class="text-muted-foreground">{{ $t('page.logs.operationForm.fieldTargetId') }}</span>
          <span class="font-mono">{{ viewing.target_id || '-' }}</span>
        </div>

        <div>
          <div class="text-muted-foreground mb-1">{{ $t('page.logs.operationForm.detail') }}</div>
          <pre class="operation-detail-json">{{ formatDetail(viewing.detail) }}</pre>
        </div>
      </div>
      <template #footer>
        <div class="flex justify-start">
          <TPopconfirm
            v-if="viewing && canDelete"
            :content="$t('page.logs.operationForm.deleteConfirm')"
            theme="danger"
            @confirm="handleDelete(viewing)"
          >
            <TButton theme="danger">{{ $t('page.logs.operationForm.delete') }}</TButton>
          </TPopconfirm>
        </div>
      </template>
    </TDrawer>
  </Page>
</template>

<style scoped>
:deep(.operation-log-table .t-table th),
:deep(.operation-log-table .t-table td) {
  padding-left: 12px;
  padding-right: 12px;
}

.operation-detail-json {
  max-height: 52vh;
  overflow: auto;
  padding: 12px;
  font-family:
    ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono',
    'Courier New', monospace;
  font-size: 12px;
  line-height: 1.65;
  white-space: pre-wrap;
  word-break: break-word;
  border: 1px solid hsl(var(--border));
  border-radius: 6px;
  background: hsl(var(--muted) / 0.35);
}
</style>
