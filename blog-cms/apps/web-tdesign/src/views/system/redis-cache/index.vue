<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type {
  RedisCacheKeySummaryRaw,
  RedisCacheValueRaw,
} from '#/api/core';

import { computed, onMounted, ref } from 'vue';

import { Page } from '@vben/common-ui';
import { ChevronRight } from '@vben/icons';
import { useAccessStore, useUserStore } from '@vben/stores';

import {
  Button as TButton,
  Input as TInput,
  Popconfirm as TPopconfirm,
  PrimaryTable as TPrimaryTable,
  Tag as TTag,
  Tooltip as TTooltip,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import {
  deleteRedisCacheKeyApi,
  listRedisCacheKeysApi,
} from '#/api/core';
import { $t } from '#/locales';

defineOptions({ name: 'SystemRedisCache' });

type TreeNodeId = number | string;

interface RedisTreeRow {
  children?: RedisTreeRow[];
  id: string;
  key: null | string;
  label: string;
  path: string;
  ttl: null | number;
  truncated: boolean;
  type: null | string;
  value: RedisCacheValueRaw;
}

interface RedisVisibleTreeRow extends RedisTreeRow {
  depth: number;
}

const BATCH_COUNT = 200;
const TREE_INDENT = 20;
const TOOLTIP_OVERLAY_INNER_STYLE = {
  maxWidth: '560px',
  whiteSpace: 'pre-wrap',
  wordBreak: 'break-all',
};

const accessStore = useAccessStore();
const userStore = useUserStore();
const loading = ref(false);
const keys = ref<RedisCacheKeySummaryRaw[]>([]);
const pattern = ref('*');
const nextCursor = ref(0);
const expandedTreeNodes = ref<TreeNodeId[]>([]);

const isSuper = computed(() => userStore.userRoles.includes('super'));
const canDelete = computed(
  () => accessStore.accessCodes.includes('redis_cache:delete') || isSuper.value,
);
const hasMore = computed(() => nextCursor.value !== 0);
const treeRows = computed(() => buildKeyTree(keys.value));
const visibleTreeRows = computed(() => flattenTreeRows(treeRows.value));

const columns: PrimaryTableCol[] = [
  {
    colKey: 'key',
    ellipsis: true,
    minWidth: 300,
    title: $t('page.system.redisCache.columnKey'),
    width: 360,
  },
  {
    colKey: 'value',
    ellipsis: true,
    minWidth: 360,
    title: $t('page.system.redisCache.columnValue'),
  },
  { colKey: 'type', title: $t('page.system.redisCache.columnType'), width: 110 },
  { colKey: 'ttl', title: $t('page.system.redisCache.columnTtl'), width: 130 },
  {
    colKey: 'actions',
    fixed: 'right',
    title: $t('page.system.redisCache.columnActions'),
    width: 100,
  },
];

function sortRows(rows: RedisTreeRow[]) {
  rows.sort((a, b) => {
    const aGroup = Boolean(a.children?.length);
    const bGroup = Boolean(b.children?.length);
    if (aGroup !== bGroup) return aGroup ? -1 : 1;
    return a.label.localeCompare(b.label);
  });
  for (const row of rows) {
    if (row.children?.length) sortRows(row.children);
  }
}

function buildKeyTree(items: RedisCacheKeySummaryRaw[]): RedisTreeRow[] {
  const roots: RedisTreeRow[] = [];
  const byId = new Map<string, RedisTreeRow>();

  for (const item of items) {
    const parts = item.key.split(':');
    let siblings = roots;
    const pathParts: string[] = [];

    for (let index = 0; index < parts.length; index += 1) {
      const part = parts[index] ?? '';
      pathParts.push(part);
      const path = pathParts.join(':');
      const id = `node:${path}`;
      let node = byId.get(id);

      if (!node) {
        node = {
          children: [],
          id,
          key: null,
          label: part || '(empty)',
          path,
          ttl: null,
          truncated: false,
          type: null,
          value: null,
        };
        byId.set(id, node);
        siblings.push(node);
      }

      if (index === parts.length - 1) {
        node.key = item.key;
        node.ttl = item.ttl;
        node.truncated = item.truncated;
        node.type = item.type;
        node.value = item.value;
      }

      siblings = node.children ?? [];
    }
  }

  sortRows(roots);
  return roots;
}

function collectGroupIds(rows: RedisTreeRow[], output: TreeNodeId[] = []) {
  for (const row of rows) {
    if (row.children?.length) {
      output.push(row.id);
      collectGroupIds(row.children, output);
    }
  }
  return output;
}

function flattenTreeRows(
  rows: RedisTreeRow[],
  depth = 0,
  output: RedisVisibleTreeRow[] = [],
) {
  for (const row of rows) {
    output.push({ ...row, depth });
    if (hasChildren(row) && isExpanded(row)) {
      flattenTreeRows(row.children ?? [], depth + 1, output);
    }
  }
  return output;
}

function hasChildren(row: RedisTreeRow) {
  return Boolean(row.children?.length);
}

function isExpanded(row: RedisTreeRow) {
  return expandedTreeNodes.value.includes(row.id);
}

function toggleExpand(row: RedisTreeRow) {
  if (!hasChildren(row)) return;
  const next = new Set(expandedTreeNodes.value);
  if (next.has(row.id)) {
    next.delete(row.id);
  } else {
    next.add(row.id);
  }
  expandedTreeNodes.value = [...next];
}

function mergeKeys(nextItems: RedisCacheKeySummaryRaw[]) {
  const map = new Map(keys.value.map((item) => [item.key, item]));
  for (const item of nextItems) map.set(item.key, item);
  keys.value = [...map.values()].sort((a, b) => a.key.localeCompare(b.key));
  expandedTreeNodes.value = [
    ...new Set([...expandedTreeNodes.value, ...collectGroupIds(treeRows.value)]),
  ];
}

async function load(reset = true) {
  if (loading.value) return;
  loading.value = true;
  try {
    const response = await listRedisCacheKeysApi({
      count: BATCH_COUNT,
      cursor: reset ? 0 : nextCursor.value,
      pattern: pattern.value.trim() || '*',
    });
    if (reset) {
      keys.value = [];
      expandedTreeNodes.value = [];
    }
    nextCursor.value = response.cursor;
    mergeKeys(response.items);
  } finally {
    loading.value = false;
  }
}

function handleSearch() {
  load(true);
}

async function handleDelete(key: string) {
  await deleteRedisCacheKeyApi(key);
  message.success($t('page.system.redisCache.deleteSuccess'));
  keys.value = keys.value.filter((item) => item.key !== key);
}

function typeTheme(type: null | string) {
  if (type === 'string') return 'primary';
  if (type === 'hash') return 'success';
  if (type === 'list') return 'warning';
  if (type === 'set') return 'default';
  if (type === 'zset') return 'danger';
  return 'default';
}

function formatTtl(ttl: null | number): string {
  if (ttl === null || ttl === undefined) return '-';
  if (ttl === -1) return $t('page.system.redisCache.ttlForever');
  if (ttl === -2) return $t('page.system.redisCache.ttlExpired');
  if (ttl < 60) return `${ttl}s`;
  if (ttl < 3600) return `${Math.floor(ttl / 60)}m ${ttl % 60}s`;
  const hours = Math.floor(ttl / 3600);
  const minutes = Math.floor((ttl % 3600) / 60);
  return `${hours}h ${minutes}m`;
}

function formatValue(value: RedisCacheValueRaw): string {
  if (value === null) return '-';
  if (typeof value === 'string') return value || '(empty string)';
  return JSON.stringify(value);
}

onMounted(() => load(true));
</script>

<template>
  <Page :title="$t('page.system.redisCache.title')">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex min-w-0 flex-wrap items-center gap-2">
        <span class="text-muted-foreground whitespace-nowrap text-sm">{{
          $t('page.system.redisCache.patternLabel')
        }}</span>
        <TInput
          v-model="pattern"
          class="w-64"
          clearable
          :placeholder="$t('page.system.redisCache.patternPlaceholder')"
          @clear="handleSearch"
          @enter="handleSearch"
        />
        <span class="text-muted-foreground text-sm">
          {{ $t('page.system.redisCache.loadedCount', [keys.length]) }}
        </span>
      </div>
      <div class="flex items-center gap-2">
        <TButton theme="primary" variant="outline" @click="load(true)">
          {{ $t('page.system.redisCache.reload') }}
        </TButton>
        <TButton :disabled="!hasMore" :loading="loading" @click="load(false)">
          {{ $t('page.system.redisCache.loadMore') }}
        </TButton>
      </div>
    </div>

    <TPrimaryTable
      :columns="columns"
      :data="visibleTreeRows"
      :loading="loading"
      row-key="id"
      size="small"
      vertical-align="middle"
    >
      <template #key="{ row }">
        <div class="flex min-w-0 items-center gap-2">
          <span
            class="inline-block shrink-0"
            :style="{ width: `${row.depth * TREE_INDENT}px` }"
          />
          <button
            v-if="hasChildren(row)"
            :aria-label="
              isExpanded(row)
                ? $t('page.system.redisCache.collapse')
                : $t('page.system.redisCache.expand')
            "
            :class="{ 'rotate-90': isExpanded(row) }"
            class="hover:bg-muted inline-flex size-7 shrink-0 items-center justify-center rounded transition-colors"
            type="button"
            @click.stop="toggleExpand(row)"
          >
            <ChevronRight class="size-4 transition-transform" />
          </button>
          <span v-else class="inline-block size-7 shrink-0" />
          <TTooltip
            :content="row.key || row.path"
            :overlay-inner-style="TOOLTIP_OVERLAY_INNER_STYLE"
            placement="top-left"
            show-arrow
          >
            <span
              :class="[
                'block min-w-0 truncate font-mono text-xs',
                row.key ? '' : 'text-muted-foreground',
              ]"
            >
              {{ row.key || row.path }}
            </span>
          </TTooltip>
          <TTag
            v-if="row.key && row.children?.length"
            size="small"
            theme="default"
            variant="light"
          >
            key
          </TTag>
        </div>
      </template>
      <template #value="{ row }">
        <div v-if="row.key" class="flex min-w-0 items-center gap-2">
          <TTooltip
            :content="formatValue(row.value)"
            :overlay-inner-style="TOOLTIP_OVERLAY_INNER_STYLE"
            placement="top-left"
            show-arrow
          >
            <span class="block min-w-0 truncate font-mono text-xs">
              {{ formatValue(row.value) }}
            </span>
          </TTooltip>
          <TTag v-if="row.truncated" size="small" theme="warning" variant="light">
            {{ $t('page.system.redisCache.truncated') }}
          </TTag>
        </div>
        <span v-else class="text-muted-foreground">-</span>
      </template>
      <template #type="{ row }">
        <TTag v-if="row.type" :theme="typeTheme(row.type)" size="small" variant="light">
          {{ row.type }}
        </TTag>
        <span v-else class="text-muted-foreground">-</span>
      </template>
      <template #ttl="{ row }">
        <span class="font-mono text-xs">{{ formatTtl(row.ttl) }}</span>
      </template>
      <template #actions="{ row }">
        <div v-if="row.key" class="flex items-center gap-3">
          <TPopconfirm
            v-if="canDelete"
            :content="$t('page.system.redisCache.deleteConfirm')"
            theme="danger"
            @confirm="handleDelete(row.key)"
          >
            <TButton size="small" theme="danger" variant="text">{{
              $t('page.system.redisCache.delete')
            }}</TButton>
          </TPopconfirm>
        </div>
        <span v-else class="text-muted-foreground">-</span>
      </template>
    </TPrimaryTable>
  </Page>
</template>
