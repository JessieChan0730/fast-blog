<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type { LoginLogRaw } from '#/api';

import { computed, onMounted, ref } from 'vue';

import { Page } from '@vben/common-ui';
import { useAccessStore, useUserStore } from '@vben/stores';

import {
  Button as TButton,
  Drawer as TDrawer,
  Input as TInput,
  Popconfirm as TPopconfirm,
  PrimaryTable as TPrimaryTable,
  Select as TSelect,
  Tag as TTag,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import { deleteLoginLogApi, listLoginLogsApi } from '#/api';
import { $t } from '#/locales';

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
const detailDrawerVisible = ref(false);
const viewing = ref<LoginLogRaw | null>(null);

const isSuper = computed(() => userStore.userRoles.includes('super'));
const canDelete = computed(
  () => accessStore.accessCodes.includes('login_log:delete') || isSuper.value,
);

const successOptions = [
  { label: $t('page.logs.loginForm.statusAll'), value: '' },
  { label: $t('page.logs.loginForm.success'), value: true },
  { label: $t('page.logs.loginForm.failed'), value: false },
];

const columns: PrimaryTableCol[] = [
  { colKey: 'id', title: $t('page.logs.loginForm.columnId'), width: 90 },
  { colKey: 'username', title: $t('page.logs.loginForm.user'), minWidth: 150 },
  { colKey: 'ip', title: $t('page.logs.common.ip'), width: 140 },
  { colKey: 'success', title: $t('page.logs.loginForm.result'), width: 100 },
  {
    colKey: 'reason',
    title: $t('page.logs.loginForm.reason'),
    minWidth: 180,
  },
  {
    colKey: 'user_agent',
    title: $t('page.logs.common.userAgent'),
    minWidth: 260,
  },
  { colKey: 'created_at', title: $t('page.logs.loginForm.columnTime'), width: 180 },
  {
    colKey: 'actions',
    fixed: 'right',
    title: $t('page.logs.loginForm.columnActions'),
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

function openDetail(row: LoginLogRaw) {
  viewing.value = row;
  detailDrawerVisible.value = true;
}

function closeDetail() {
  detailDrawerVisible.value = false;
}

async function handleDelete(row: LoginLogRaw) {
  await deleteLoginLogApi(row.id);
  if (viewing.value?.id === row.id) closeDetail();
  message.success($t('page.logs.loginForm.deleteSuccess'));
  if (items.value.length === 1 && page.value > 1) page.value -= 1;
  await load();
}

onMounted(load);
</script>

<template>
  <Page :title="$t('page.logs.loginForm.title')">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <span class="text-muted-foreground whitespace-nowrap text-sm">{{
          $t('page.logs.loginForm.user')
        }}</span>
        <TInput
          v-model="usernameFilter"
          class="w-44"
          clearable
          placeholder="username"
          @blur="handleFilterChange"
          @clear="handleFilterChange"
          @enter="handleFilterChange"
        />
        <span class="text-muted-foreground ml-2 whitespace-nowrap text-sm">{{
          $t('page.logs.loginForm.result')
        }}</span>
        <TSelect
          v-model="successFilter"
          :options="successOptions"
          class="w-28"
          @change="handleFilterChange"
        />
      </div>
      <div class="flex items-center gap-2">
        <TButton theme="primary" variant="outline" @click="load">{{
          $t('page.logs.loginForm.reload')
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
          {{
            row.success
              ? $t('page.logs.loginForm.success')
              : $t('page.logs.loginForm.failed')
          }}
        </TTag>
      </template>
      <template #reason="{ row }">
        <span class="line-clamp-1 text-xs">{{ row.reason || '----' }}</span>
      </template>
      <template #user_agent="{ row }">
        <span class="line-clamp-1 font-mono text-xs">{{ row.user_agent || '-' }}</span>
      </template>
      <template #actions="{ row }">
        <div class="flex items-center gap-3">
          <TButton size="small" theme="primary" variant="text" @click="openDetail(row)">
            {{ $t('page.logs.loginForm.detail') }}
          </TButton>
          <TPopconfirm
            v-if="canDelete"
            :content="$t('page.logs.loginForm.deleteConfirm')"
            theme="danger"
            @confirm="handleDelete(row)"
          >
            <TButton size="small" theme="danger" variant="text">{{
              $t('page.logs.loginForm.delete')
            }}</TButton>
          </TPopconfirm>
        </div>
      </template>
    </TPrimaryTable>

    <TDrawer
      :close-btn="true"
      :header="
        viewing
          ? $t('page.logs.loginForm.detailHeader', [viewing.id])
          : $t('page.logs.loginForm.detailTitle')
      "
      :visible="detailDrawerVisible"
      size="680px"
      @close="closeDetail"
    >
      <div v-if="viewing" class="space-y-4 text-sm">
        <div class="flex flex-wrap items-center gap-2">
          <TTag :theme="viewing.success ? 'success' : 'danger'" variant="light">
            {{
              viewing.success
                ? $t('page.logs.loginForm.success')
                : $t('page.logs.loginForm.failed')
            }}
          </TTag>
          <span class="text-muted-foreground">{{ formatDate(viewing.created_at) }}</span>
        </div>

        <div class="grid grid-cols-[110px_1fr] gap-x-3 gap-y-2">
          <span class="text-muted-foreground">{{ $t('page.logs.loginForm.user') }}</span>
          <span>{{ viewing.username || '-' }}</span>

          <span class="text-muted-foreground">{{ $t('page.logs.loginForm.fieldUserId') }}</span>
          <span class="font-mono">{{ viewing.user_id || '-' }}</span>

          <span class="text-muted-foreground">{{ $t('page.logs.common.ip') }}</span>
          <span class="font-mono">{{ viewing.ip || '-' }}</span>

          <span class="text-muted-foreground">{{ $t('page.logs.loginForm.reason') }}</span>
          <span class="break-words">{{ viewing.reason || '-' }}</span>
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
            :content="$t('page.logs.loginForm.deleteConfirm')"
            theme="danger"
            @confirm="handleDelete(viewing)"
          >
            <TButton theme="danger">{{ $t('page.logs.loginForm.delete') }}</TButton>
          </TPopconfirm>
        </div>
      </template>
    </TDrawer>
  </Page>
</template>
