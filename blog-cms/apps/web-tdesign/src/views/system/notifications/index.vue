<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type { NotificationRaw } from '#/api';

import { computed, onMounted, ref } from 'vue';

import { Page } from '@vben/common-ui';

import {
  Button as TButton,
  Popconfirm as TPopconfirm,
  PrimaryTable as TPrimaryTable,
  Switch as TSwitch,
  Tag as TTag,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import {
  deleteNotificationApi,
  listNotificationsApi,
  markAllNotificationsReadApi,
  markNotificationReadApi,
} from '#/api';
import { $t } from '#/locales';

defineOptions({ name: 'SystemNotifications' });

const loading = ref(false);
const items = ref<NotificationRaw[]>([]);
const page = ref(1);
const size = ref(20);
const total = ref(0);
const unreadOnly = ref(false);

interface ParsedContent {
  code?: string;
  email?: null | string;
  expires_at?: string;
  user_id?: number;
  username?: string;
}

function tryParseJson(value: null | string | undefined): null | ParsedContent {
  if (!value) return null;
  try {
    return JSON.parse(value) as ParsedContent;
  } catch {
    return null;
  }
}

function formatDate(value: string): string {
  if (!value) return '';
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return d.toLocaleString();
}

async function load() {
  loading.value = true;
  try {
    const res = await listNotificationsApi({
      page: page.value,
      size: size.value,
      unread_only: unreadOnly.value,
    });
    items.value = res.items;
    total.value = res.total;
  } finally {
    loading.value = false;
  }
}

async function handleMarkRead(row: NotificationRaw) {
  if (row.read) return;
  await markNotificationReadApi(row.id);
  row.read = true;
}

async function handleMarkAllRead() {
  await markAllNotificationsReadApi();
  message.success('已全部标记为已读');
  await load();
}

async function handleDelete(row: NotificationRaw) {
  await deleteNotificationApi(row.id);
  message.success('已删除通知');
  if (items.value.length === 1 && page.value > 1) {
    page.value -= 1;
  }
  await load();
}

function handleToggleUnread(value: boolean | number | string) {
  unreadOnly.value = Boolean(value);
  page.value = 1;
  load();
}

function handlePageChange(info: { current: number; pageSize: number }) {
  page.value = info.current;
  size.value = info.pageSize;
  load();
}

const columns: PrimaryTableCol[] = [
  { colKey: 'read', title: '状态', width: 100 },
  { colKey: 'created_at', title: '时间', width: 180 },
  { colKey: 'title', title: '标题', minWidth: 200 },
  { colKey: 'content', title: '内容', minWidth: 320 },
  { colKey: 'actions', title: '操作', width: 170 },
];

const codeLabel = computed(() =>
  $t('authentication.verificationCodeLabel'),
);

onMounted(load);
</script>

<template>
  <Page :title="$t('page.system.notifications')" description="">
    <div class="mb-3 flex items-center justify-between gap-3">
      <div class="flex items-center gap-2 text-sm">
        <span class="text-muted-foreground">仅看未读</span>
        <TSwitch :value="unreadOnly" @change="handleToggleUnread" />
      </div>
      <TButton theme="primary" variant="outline" @click="handleMarkAllRead">
        全部标记已读
      </TButton>
    </div>
    <TPrimaryTable
      :columns="columns"
      :data="items"
      :loading="loading"
      :pagination="{
        current: page,
        pageSize: size,
        showJumper: true,
        showPageSize: true,
        total,
      }"
      row-key="id"
      @page-change="handlePageChange"
    >
      <template #read="{ row }">
        <TTag v-if="row.read" theme="default" variant="light">已读</TTag>
        <TTag v-else theme="primary" variant="light">未读</TTag>
      </template>
      <template #created_at="{ row }">
        {{ formatDate(row.created_at) }}
      </template>
      <template #content="{ row }">
        <template
          v-if="
            tryParseJson(row.content) &&
            (tryParseJson(row.content)?.code ||
              tryParseJson(row.content)?.username)
          "
        >
          <div class="space-y-1">
            <div v-if="tryParseJson(row.content)?.username">
              <span class="text-muted-foreground">用户：</span>
              <span class="font-medium">
                {{ tryParseJson(row.content)?.username }}
              </span>
              <span
                v-if="tryParseJson(row.content)?.email"
                class="text-muted-foreground"
              >
                ({{ tryParseJson(row.content)?.email }})
              </span>
            </div>
            <div v-if="tryParseJson(row.content)?.code">
              <span class="text-muted-foreground">{{ codeLabel }}：</span>
              <span class="font-mono text-base font-bold tracking-widest">
                {{ tryParseJson(row.content)?.code }}
              </span>
            </div>
            <div
              v-if="tryParseJson(row.content)?.expires_at"
              class="text-muted-foreground text-xs"
            >
              有效期至：{{ formatDate(tryParseJson(row.content)!.expires_at!) }}
            </div>
          </div>
        </template>
        <template v-else>{{ row.content ?? '' }}</template>
      </template>
      <template #actions="{ row }">
        <div class="flex items-center gap-2">
          <TButton
            v-if="!row.read"
            size="small"
            theme="primary"
            variant="text"
            @click="handleMarkRead(row)"
          >
            标记已读
          </TButton>
          <TPopconfirm content="确认删除这条通知吗？" @confirm="handleDelete(row)">
            <TButton size="small" theme="danger" variant="text">
              删除
            </TButton>
          </TPopconfirm>
        </div>
      </template>
    </TPrimaryTable>
  </Page>
</template>
