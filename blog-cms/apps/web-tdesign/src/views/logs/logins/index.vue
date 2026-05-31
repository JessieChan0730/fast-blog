<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type { LoginLogRaw } from '#/api';

import { computed, onMounted, ref } from 'vue';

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
import { deleteLoginLogApi, listLoginLogsApi } from '#/api';

defineOptions({ name: 'LogLogins' });

const accessStore = useAccessStore();
const userStore = useUserStore();
const loading = ref(false);
const items = ref<LoginLogRaw[]>([]);
const page = ref(1);
const size = ref(20);
const total = ref(0);
const usernameFilter = ref('');
const successFilter = ref<boolean | string>('');

const isSuper = computed(() => userStore.userRoles.includes('super'));
const canDelete = computed(
  () => accessStore.accessCodes.includes('login_log:delete') || isSuper.value,
);

const successOptions = [
  { label: '全部', value: '' },
  { label: '成功', value: true },
  { label: '失败', value: false },
];

const columns: PrimaryTableCol[] = [
  { colKey: 'id', title: '日志ID', width: 90 },
  { colKey: 'username', title: '用户', minWidth: 150 },
  { colKey: 'ip', title: 'IP', width: 140 },
  { colKey: 'success', title: '结果', width: 100 },
  { colKey: 'reason', title: '失败原因', minWidth: 220 },
  { colKey: 'user_agent', title: 'User-Agent', minWidth: 260 },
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
    const res = await listLoginLogsApi({
      page: page.value,
      size: size.value,
      success: successFilter.value === '' ? null : Boolean(successFilter.value),
      username: usernameFilter.value.trim() || null,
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

async function handleDelete(row: LoginLogRaw) {
  await deleteLoginLogApi(row.id);
  message.success('登录日志已删除');
  if (items.value.length === 1 && page.value > 1) page.value -= 1;
  await load();
}

onMounted(load);
</script>

<template>
  <Page title="登录日志">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <span class="text-muted-foreground whitespace-nowrap text-sm">用户</span>
        <TInput
          v-model="usernameFilter"
          class="w-44"
          clearable
          placeholder="username"
          @blur="handleFilterChange"
          @clear="handleFilterChange"
          @enter="handleFilterChange"
        />
        <span class="text-muted-foreground ml-2 whitespace-nowrap text-sm">结果</span>
        <TSelect
          v-model="successFilter"
          :options="successOptions"
          class="w-28"
          @change="handleFilterChange"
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
      <template #username="{ row }">
        <span class="font-medium">
          {{ row.username || '-' }}
          <span v-if="row.user_id !== null" class="text-muted-foreground font-mono text-xs">
            (id: {{ row.user_id }})
          </span>
        </span>
      </template>
      <template #success="{ row }">
        <TTag :theme="row.success ? 'success' : 'danger'" size="small" variant="light">
          {{ row.success ? '成功' : '失败' }}
        </TTag>
      </template>
      <template #reason="{ row }">
        <span class="line-clamp-1 text-xs">{{ row.reason || '----' }}</span>
      </template>
      <template #user_agent="{ row }">
        <span class="line-clamp-1 font-mono text-xs">{{ row.user_agent || '-' }}</span>
      </template>
      <template #actions="{ row }">
        <TPopconfirm
          v-if="canDelete"
          content="确认删除这条登录日志？"
          theme="danger"
          @confirm="handleDelete(row)"
        >
          <TButton size="small" theme="danger" variant="text">删除</TButton>
        </TPopconfirm>
      </template>
    </TPrimaryTable>
  </Page>
</template>
