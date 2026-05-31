<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type { OperationLogRaw } from '#/api';

import { computed, onMounted, ref } from 'vue';

import { Page } from '@vben/common-ui';
import { useAccessStore, useUserStore } from '@vben/stores';

import {
  Button as TButton,
  Input as TInput,
  Popconfirm as TPopconfirm,
  PrimaryTable as TPrimaryTable,
  Tag as TTag,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import { deleteOperationLogApi, listOperationLogsApi } from '#/api';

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

const isSuper = computed(() => userStore.userRoles.includes('super'));
const canDelete = computed(
  () => accessStore.accessCodes.includes('operation_log:delete') || isSuper.value,
);

const columns: PrimaryTableCol[] = [
  { colKey: 'id', title: '日志ID', width: 90 },
  { colKey: 'user_id', title: '用户ID', width: 100 },
  { colKey: 'ip', title: 'IP', width: 140 },
  { colKey: 'module', title: '模块', width: 130 },
  { colKey: 'action', title: '动作', width: 110 },
  { colKey: 'target', title: '目标', width: 140 },
  { colKey: 'detail', title: '详情', minWidth: 260 },
  { colKey: 'created_at', title: '时间', width: 180 },
  { colKey: 'actions', fixed: 'right', title: '操作', width: 90 },
];

function formatDate(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function formatDetailTitle(value: null | Record<string, any>): string {
  const title = value?.title;
  return typeof title === 'string' && title ? title : '----';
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

async function handleDelete(row: OperationLogRaw) {
  await deleteOperationLogApi(row.id);
  message.success('操作日志已删除');
  if (items.value.length === 1 && page.value > 1) page.value -= 1;
  await load();
}

onMounted(load);
</script>

<template>
  <Page title="操作日志">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <span class="text-muted-foreground whitespace-nowrap text-sm">模块</span>
        <TInput
          v-model="moduleFilter"
          class="w-40"
          clearable
          placeholder="blog"
          @blur="handleFilterChange"
          @clear="handleFilterChange"
          @enter="handleFilterChange"
        />
        <span class="text-muted-foreground ml-2 whitespace-nowrap text-sm">动作</span>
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
        <TButton theme="primary" variant="outline" @click="load">刷新</TButton>
      </div>
    </div>

    <TPrimaryTable
      :columns="columns"
      :data="items"
      :loading="loading"
      :pagination="{ current: page, pageSize: size, showJumper: true, showPageSize: true, total }"
      class="operation-log-table"
      row-key="id"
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
        <span class="font-mono text-xs">
          {{ row.target_type || '-' }}:{{ row.target_id || '-' }}
        </span>
      </template>
      <template #detail="{ row }">
        <span class="line-clamp-2 text-xs">{{ formatDetailTitle(row.detail) }}</span>
      </template>
      <template #actions="{ row }">
        <TPopconfirm
          v-if="canDelete"
          content="确认删除这条操作日志？"
          theme="danger"
          @confirm="handleDelete(row)"
        >
          <TButton size="small" theme="danger" variant="text">删除</TButton>
        </TPopconfirm>
      </template>
    </TPrimaryTable>
  </Page>
</template>

<style scoped>
:deep(.operation-log-table .t-table th),
:deep(.operation-log-table .t-table td) {
  padding-left: 36px;
  padding-right: 36px;
}
</style>
