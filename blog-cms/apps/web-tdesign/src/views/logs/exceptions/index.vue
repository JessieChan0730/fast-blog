<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type { ExceptionLogRaw } from '#/api';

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
import { deleteExceptionLogApi, listExceptionLogsApi } from '#/api';

defineOptions({ name: 'LogExceptions' });

const accessStore = useAccessStore();
const userStore = useUserStore();
const loading = ref(false);
const items = ref<ExceptionLogRaw[]>([]);
const page = ref(1);
const size = ref(20);
const total = ref(0);
const pathFilter = ref('');
const typeFilter = ref('');
const detailDrawerVisible = ref(false);
const viewing = ref<ExceptionLogRaw | null>(null);

const isSuper = computed(() => userStore.userRoles.includes('super'));
const canDelete = computed(
  () => accessStore.accessCodes.includes('exception_log:delete') || isSuper.value,
);

const columns: PrimaryTableCol[] = [
  { colKey: 'id', title: '日志ID', width: 90 },
  { colKey: 'status_code', title: '状态', width: 90 },
  { colKey: 'ip', title: 'IP', width: 140 },
  { colKey: 'method', title: '方法', width: 80 },
  { colKey: 'path', title: '路径', minWidth: 220 },
  { colKey: 'exception_type', title: '异常类型', width: 180 },
  { colKey: 'message', title: '消息', minWidth: 260 },
  { colKey: 'created_at', title: '时间', width: 180 },
  { colKey: 'actions', fixed: 'right', title: '操作', width: 160 },
];

function formatDate(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

async function load() {
  loading.value = true;
  try {
    const res = await listExceptionLogsApi({
      exception_type: typeFilter.value.trim() || null,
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

function openDetail(row: ExceptionLogRaw) {
  viewing.value = row;
  detailDrawerVisible.value = true;
}

function closeDetail() {
  detailDrawerVisible.value = false;
}

async function handleDelete(row: ExceptionLogRaw) {
  await deleteExceptionLogApi(row.id);
  if (viewing.value?.id === row.id) closeDetail();
  message.success('错误日志已删除');
  if (items.value.length === 1 && page.value > 1) page.value -= 1;
  await load();
}

onMounted(load);
</script>

<template>
  <Page title="错误日志">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <span class="text-muted-foreground whitespace-nowrap text-sm">路径</span>
        <TInput
          v-model="pathFilter"
          class="w-56"
          clearable
          placeholder="/api"
          @blur="handleFilterChange"
          @clear="handleFilterChange"
          @enter="handleFilterChange"
        />
        <span class="text-muted-foreground ml-2 whitespace-nowrap text-sm">类型</span>
        <TInput
          v-model="typeFilter"
          class="w-44"
          clearable
          placeholder="Exception"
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
      <template #status_code="{ row }">
        <TTag theme="danger" size="small" variant="light">
          {{ row.status_code || '-' }}
        </TTag>
      </template>
      <template #path="{ row }">
        <span class="font-mono text-xs">{{ row.path }}</span>
      </template>
      <template #message="{ row }">
        <span class="line-clamp-2 text-xs">{{ row.message || '-' }}</span>
      </template>
      <template #actions="{ row }">
        <div class="flex items-center gap-3">
          <TButton size="small" theme="primary" variant="text" @click="openDetail(row)">
            详情
          </TButton>
          <TPopconfirm
            v-if="canDelete"
            content="确认删除这条错误日志？"
            theme="danger"
            @confirm="handleDelete(row)"
          >
            <TButton size="small" theme="danger" variant="text">删除</TButton>
          </TPopconfirm>
        </div>
      </template>
    </TPrimaryTable>

    <TDrawer
      :close-btn="true"
      :header="viewing ? `异常详情 #${viewing.id}` : '异常详情'"
      :visible="detailDrawerVisible"
      size="760px"
      @close="closeDetail"
    >
      <div v-if="viewing" class="space-y-4 text-sm">
        <div class="flex flex-wrap items-center gap-2">
          <TTag theme="danger" variant="light">
            {{ viewing.status_code || '-' }}
          </TTag>
          <TTag theme="warning" variant="light">
            {{ viewing.exception_type }}
          </TTag>
          <span class="text-muted-foreground">{{ formatDate(viewing.created_at) }}</span>
        </div>

        <div class="grid grid-cols-[110px_1fr] gap-x-3 gap-y-2">
          <span class="text-muted-foreground">请求方法</span>
          <span class="font-mono">{{ viewing.method || '-' }}</span>

          <span class="text-muted-foreground">请求路径</span>
          <span class="break-all font-mono">{{ viewing.path || '-' }}</span>

          <span class="text-muted-foreground">查询参数</span>
          <span class="break-all font-mono">{{ viewing.query_string || '-' }}</span>

          <span class="text-muted-foreground">IP</span>
          <span class="font-mono">{{ viewing.ip || '-' }}</span>

          <span class="text-muted-foreground">User-Agent</span>
          <span class="break-all font-mono text-xs">{{ viewing.user_agent || '-' }}</span>
        </div>

        <div>
          <div class="text-muted-foreground mb-1">异常消息</div>
          <div class="whitespace-pre-wrap break-words rounded border p-3">
            {{ viewing.message || '-' }}
          </div>
        </div>

        <div>
          <div class="text-muted-foreground mb-1">调用栈</div>
          <pre class="exception-traceback">{{ viewing.traceback || '-' }}</pre>
        </div>
      </div>
      <template #footer>
        <div class="flex justify-start">
          <TPopconfirm
            v-if="viewing && canDelete"
            content="确认删除这条错误日志？"
            theme="danger"
            @confirm="handleDelete(viewing)"
          >
            <TButton theme="danger">删除</TButton>
          </TPopconfirm>
        </div>
      </template>
    </TDrawer>
  </Page>
</template>

<style scoped>
.exception-traceback {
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
