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
  message.success($t('page.system.notificationForm.markAllReadSuccess'));
  await load();
}

async function handleDelete(row: NotificationRaw) {
  await deleteNotificationApi(row.id);
  message.success($t('page.system.notificationForm.deleteSuccess'));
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
  {
    colKey: 'read',
    title: $t('page.system.notificationForm.columnStatus'),
    width: 100,
  },
  {
    colKey: 'created_at',
    title: $t('page.system.notificationForm.columnTime'),
    width: 180,
  },
  {
    colKey: 'title',
    title: $t('page.system.notificationForm.columnTitle'),
    minWidth: 200,
  },
  {
    colKey: 'content',
    title: $t('page.system.notificationForm.columnContent'),
    minWidth: 320,
  },
  {
    colKey: 'actions',
    title: $t('page.system.notificationForm.columnActions'),
    width: 170,
  },
];

const codeLabel = computed(() =>
  $t('authentication.verificationCodeLabel'),
);

onMounted(load);
</script>

<template>
  <Page :title="$t('page.system.notifications')">
    <div class="mb-3 flex items-center justify-between gap-3">
      <div class="flex items-center gap-2 text-sm">
        <span class="text-muted-foreground">{{
          $t('page.system.notificationForm.unreadOnly')
        }}</span>
        <TSwitch :value="unreadOnly" @change="handleToggleUnread" />
      </div>
      <TButton theme="primary" variant="outline" @click="handleMarkAllRead">
        {{ $t('page.system.notificationForm.markAllRead') }}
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
        <TTag v-if="row.read" theme="default" variant="light">{{
          $t('page.system.notificationForm.read')
        }}</TTag>
        <TTag v-else theme="primary" variant="light">{{
          $t('page.system.notificationForm.unread')
        }}</TTag>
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
              <span class="text-muted-foreground">{{
                $t('page.system.notificationForm.fieldUser')
              }}：</span>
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
              {{ $t('page.system.notificationForm.expiresAt') }}：{{
                formatDate(tryParseJson(row.content)!.expires_at!)
              }}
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
            {{ $t('page.system.notificationForm.markRead') }}
          </TButton>
          <TPopconfirm
            :content="$t('page.system.notificationForm.deleteConfirm')"
            @confirm="handleDelete(row)"
          >
            <TButton size="small" theme="danger" variant="text">
              {{ $t('page.system.notificationForm.delete') }}
            </TButton>
          </TPopconfirm>
        </div>
      </template>
    </TPrimaryTable>
  </Page>
</template>
