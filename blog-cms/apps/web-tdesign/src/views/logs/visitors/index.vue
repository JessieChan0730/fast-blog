<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type { VisitorLogRaw } from '#/api';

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
import { deleteVisitorLogApi, listVisitorLogsApi } from '#/api';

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

const isSuper = computed(() => userStore.userRoles.includes('super'));
const canDelete = computed(
  () => accessStore.accessCodes.includes('visitor_log:delete') || isSuper.value,
);

const columns: PrimaryTableCol[] = [
  { colKey: 'id', title: '日志ID', width: 90 },
  { colKey: 'ip', title: 'IP', width: 140 },
  { colKey: 'path', title: '访问内容', minWidth: 240 },
  { colKey: 'browser', title: '浏览器', width: 120 },
  { colKey: 'os', title: '系统', width: 110 },
  { colKey: 'referer', title: '来源', minWidth: 220 },
  { colKey: 'created_at', title: '时间', width: 180 },
  { colKey: 'actions', fixed: 'right', title: '操作', width: 90 },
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

async function handleDelete(row: VisitorLogRaw) {
  await deleteVisitorLogApi(row.id);
  message.success('访客日志已删除');
  if (items.value.length === 1 && page.value > 1) page.value -= 1;
  await load();
}

onMounted(load);
</script>

<template>
  <Page title="访客日志">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <span class="text-muted-foreground whitespace-nowrap text-sm">IP</span>
        <TInput
          v-model="ipFilter"
          class="w-40"
          clearable
          placeholder="127.0.0.1"
          @blur="handleFilterChange"
          @clear="handleFilterChange"
          @enter="handleFilterChange"
        />
        <span class="text-muted-foreground ml-2 whitespace-nowrap text-sm">路径</span>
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
        <TButton theme="primary" variant="outline" @click="load">刷新</TButton>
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
        <TPopconfirm
          v-if="canDelete"
          content="确认删除这条访客日志？"
          theme="danger"
          @confirm="handleDelete(row)"
        >
          <TButton size="small" theme="danger" variant="text">删除</TButton>
        </TPopconfirm>
      </template>
    </TPrimaryTable>
  </Page>
</template>
