<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type {
  CommentAdminItemRaw,
  CommentStatus,
} from '#/api/core';

import { computed, onMounted, reactive, ref } from 'vue';

import { Page } from '@vben/common-ui';
import { ChevronRight } from '@vben/icons';
import { preferences } from '@vben/preferences';
import { useAccessStore, useUserStore } from '@vben/stores';

import {
  Button as TButton,
  Checkbox as TCheckbox,
  Dialog as TDialog,
  Drawer as TDrawer,
  EnhancedTable as TEnhancedTable,
  Input as TInput,
  Popconfirm as TPopconfirm,
  Select as TSelect,
  Tag as TTag,
  Textarea as TTextarea,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import {
  deleteCommentAdminApi,
  listCommentsAdminApi,
  replyCommentAdminApi,
  updateCommentStatusAdminApi,
} from '#/api/core';
import { $t } from '#/locales';

defineOptions({ name: 'ContentComments' });

type StatusFilter = '' | CommentStatus;
type VueCreateElement = typeof import('vue').h;
type CommentAdminDisplayItem = Omit<CommentAdminItemRaw, 'children'> & {
  _depth: number;
  _isDepthCapped: boolean;
  _parentNickname: string;
  children: CommentAdminDisplayItem[];
};

const TREE_INDENT = 16;
const TREE_DEPTH_CAP = 3;

const accessStore = useAccessStore();
const userStore = useUserStore();

const loading = ref(false);
const items = ref<CommentAdminDisplayItem[]>([]);
const total = ref(0);
const page = ref(1);
const pageSize = ref(20);
const keyword = ref('');
const statusFilter = ref<StatusFilter>('');

const viewDrawerVisible = ref(false);
const viewing = ref<CommentAdminItemRaw | null>(null);

const replyDialogVisible = ref(false);
const replying = ref<CommentAdminItemRaw | null>(null);
const replySubmitting = ref(false);
const replyForm = reactive({ content: '', subscribeReply: false });
const reviewingIds = ref<Set<number>>(new Set());

// Controlled tree expansion so the state survives `load()` reassigning items.
const expandedTreeNodes = ref<(number | string)[]>([]);

const isSuper = computed(() => userStore.userRoles.includes('super'));
const canReply = computed(
  () => accessStore.accessCodes.includes('comment:create') || isSuper.value,
);
const canReview = computed(
  () => accessStore.accessCodes.includes('comment:update') || isSuper.value,
);
const canDelete = computed(
  () => accessStore.accessCodes.includes('comment:delete') || isSuper.value,
);

const moderationStatusOptions = computed(() => [
  {
    label: $t('page.content.commentForm.statusPending'),
    value: 'pending',
  },
  {
    label: $t('page.content.commentForm.statusApproved'),
    value: 'approved',
  },
  {
    label: $t('page.content.commentForm.statusRejected'),
    value: 'rejected',
  },
  { label: $t('page.content.commentForm.statusSpam'), value: 'spam' },
]);

const statusOptions = computed(() => [
  { label: $t('page.content.commentForm.statusAll'), value: '' },
  ...moderationStatusOptions.value,
]);

const columns = computed<PrimaryTableCol[]>(() => [
  {
    colKey: 'author',
    title: $t('page.content.commentForm.columns.author'),
    minWidth: 200,
  },
  {
    colKey: 'content',
    minWidth: 280,
    title: $t('page.content.commentForm.columns.content'),
  },
  {
    colKey: 'blog_id',
    title: $t('page.content.commentForm.columns.blog'),
    width: 100,
  },
  {
    colKey: 'status',
    title: $t('page.content.commentForm.columns.status'),
    width: 150,
  },
  {
    colKey: 'created_at',
    title: $t('page.content.commentForm.columns.createdAt'),
    width: 170,
  },
  {
    colKey: 'actions',
    fixed: 'right',
    title: $t('page.content.commentForm.columns.actions'),
    width: 220,
  },
]);

function statusTheme(
  status: CommentStatus,
): 'danger' | 'default' | 'primary' | 'success' | 'warning' {
  switch (status) {
    case 'approved': {
      return 'success';
    }
    case 'pending': {
      return 'warning';
    }
    case 'rejected': {
      return 'danger';
    }
    case 'spam': {
      return 'default';
    }
    default: {
      return 'default';
    }
  }
}

function statusLabel(status: CommentStatus): string {
  switch (status) {
    case 'approved': {
      return $t('page.content.commentForm.statusApproved');
    }
    case 'pending': {
      return $t('page.content.commentForm.statusPending');
    }
    case 'rejected': {
      return $t('page.content.commentForm.statusRejected');
    }
    case 'spam': {
      return $t('page.content.commentForm.statusSpam');
    }
    default: {
      return status;
    }
  }
}

function formatDate(value: null | string): string {
  if (!value) return $t('page.content.commentForm.empty');
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? value : d.toLocaleString();
}

function canReplyTo(row: CommentAdminItemRaw): boolean {
  return canReply.value && row.status !== 'rejected' && row.status !== 'spam';
}

function canSetStatus(row: CommentAdminItemRaw, status: CommentStatus): boolean {
  return canReview.value && row.status !== status;
}

function isReviewing(row: CommentAdminItemRaw): boolean {
  return reviewingIds.value.has(row.id);
}

function addReviewingId(id: number) {
  reviewingIds.value = new Set([...reviewingIds.value, id]);
}

function removeReviewingId(id: number) {
  const next = new Set(reviewingIds.value);
  next.delete(id);
  reviewingIds.value = next;
}

function commentAvatar(row: CommentAdminItemRaw): string {
  return row.avatar || (row.is_admin ? preferences.app.defaultAvatar : '');
}

function decorateComments(
  rows: CommentAdminItemRaw[],
  depth = 0,
  parent: CommentAdminItemRaw | null = null,
): CommentAdminDisplayItem[] {
  return rows.map((row) => ({
    ...row,
    _depth: depth,
    _isDepthCapped: depth >= TREE_DEPTH_CAP,
    _parentNickname: parent?.nickname ?? '',
    children: decorateComments(row.children ?? [], depth + 1, row),
  }));
}

function depthLabel(row: CommentAdminDisplayItem): string {
  return `L${row._depth + 1}`;
}

function commentRowClassName({
  row,
}: {
  row?: CommentAdminDisplayItem;
}): string {
  return row?._isDepthCapped ? 'comment-tree-depth-capped' : '';
}

function collectCommentIds(
  rows: CommentAdminItemRaw[],
  ids = new Set<number | string>(),
): Set<number | string> {
  for (const row of rows) {
    ids.add(row.id);
    ids.add(String(row.id));
    if (row.children?.length) {
      collectCommentIds(row.children, ids);
    }
  }
  return ids;
}

function findCommentPath(
  rows: CommentAdminItemRaw[],
  targetId: number,
  path: number[] = [],
): number[] | null {
  for (const row of rows) {
    const currentPath = [...path, row.id];
    if (row.id === targetId) {
      return currentPath;
    }
    if (row.children?.length) {
      const childPath = findCommentPath(row.children, targetId, currentPath);
      if (childPath) return childPath;
    }
  }
  return null;
}

function normalizeExpandedTreeNodes() {
  const validIds = collectCommentIds(items.value);
  expandedTreeNodes.value = expandedTreeNodes.value.filter((id) =>
    validIds.has(id),
  );
}

function addExpandedTreeNodes(ids: number[]) {
  expandedTreeNodes.value = Array.from(
    new Set([...expandedTreeNodes.value, ...ids]),
  );
  normalizeExpandedTreeNodes();
}

function handleExpandedTreeNodesChange(nodes: (number | string)[]) {
  expandedTreeNodes.value = nodes;
}

function renderTreeExpandIcon(
  createElement: VueCreateElement,
  { type }: { type: 'expand' | 'fold' },
) {
  return createElement(ChevronRight, {
    class: [
      'size-4 text-muted-foreground transition-transform',
      type === 'fold' ? 'rotate-90' : '',
    ],
  });
}

async function load() {
  loading.value = true;
  try {
    const resp = await listCommentsAdminApi({
      page: page.value,
      pageSize: pageSize.value,
      q: keyword.value.trim() || undefined,
      status: statusFilter.value || undefined,
    });
    items.value = decorateComments(resp.list ?? []);
    total.value = resp.total ?? 0;
    normalizeExpandedTreeNodes();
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
  pageSize.value = info.pageSize;
  load();
}

function openView(row: CommentAdminItemRaw) {
  viewing.value = row;
  viewDrawerVisible.value = true;
}

function openReply(row: CommentAdminItemRaw) {
  replying.value = row;
  replyForm.content = '';
  replyForm.subscribeReply = false;
  replyDialogVisible.value = true;
}

async function handleReplyConfirm() {
  if (!replying.value) return;
  const content = replyForm.content.trim();
  if (!content) {
    message.warning($t('page.content.commentForm.replyEmpty'));
    return;
  }
  replySubmitting.value = true;
  try {
    const parentId = replying.value.id;
    const expandPath = findCommentPath(items.value, parentId) ?? [parentId];
    await replyCommentAdminApi(parentId, {
      content,
      subscribeReply: replyForm.subscribeReply,
    });
    message.success($t('page.content.commentForm.replySuccess'));
    replyDialogVisible.value = false;
    await load();
    addExpandedTreeNodes(expandPath);
  } finally {
    replySubmitting.value = false;
  }
}

async function handleDelete(row: CommentAdminItemRaw) {
  await deleteCommentAdminApi(row.id);
  message.success($t('page.content.commentForm.deleteSuccess'));
  await load();
}

async function handleStatusUpdate(row: CommentAdminItemRaw, status: CommentStatus) {
  if (!canSetStatus(row, status) || isReviewing(row)) return;
  addReviewingId(row.id);
  try {
    const updated = await updateCommentStatusAdminApi(row.id, { status });
    if (viewing.value?.id === updated.id) {
      viewing.value = { ...viewing.value, ...updated };
    }
    message.success($t('page.content.commentForm.reviewSuccess'));
    await load();
  } catch (error: any) {
    message.error(
      String(
        error?.response?.data?.err ??
          error?.response?.data?.msg ??
          error?.response?.data?.detail ??
          error?.err ??
          error?.msg ??
          error?.detail ??
          error?.message ??
          $t('page.content.commentForm.reviewFailed'),
      ),
    );
  } finally {
    removeReviewingId(row.id);
  }
}

onMounted(load);
</script>

<template>
  <Page :title="$t('page.content.commentForm.title')">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <span class="text-muted-foreground whitespace-nowrap text-sm">
          {{ $t('page.content.commentForm.searchLabel') }}
        </span>
        <TInput
          v-model="keyword"
          :placeholder="$t('page.content.commentForm.searchPlaceholder')"
          class="w-56"
          clearable
          @enter="handleFilterChange"
          @clear="handleFilterChange"
        />
        <span class="text-muted-foreground ml-2 whitespace-nowrap text-sm">
          {{ $t('page.content.commentForm.statusLabel') }}
        </span>
        <TSelect
          v-model="statusFilter"
          :options="statusOptions"
          class="w-32"
          @change="handleFilterChange"
        />
      </div>
      <div class="flex items-center gap-2">
        <TButton theme="primary" variant="outline" @click="load">
          {{ $t('page.content.commentForm.reload') }}
        </TButton>
      </div>
    </div>

    <TEnhancedTable
      :columns="columns"
      :data="items"
      :expanded-tree-nodes="expandedTreeNodes"
      :loading="loading"
      :pagination="{
        current: page,
        pageSize,
        total,
        showJumper: true,
        showPageSize: true,
      }"
      :row-class-name="commentRowClassName"
      :tree="{
        childrenKey: 'children',
        indent: TREE_INDENT,
        treeNodeColumnIndex: 0,
        expandTreeNodeOnClick: false,
      }"
      :tree-expand-and-fold-icon="renderTreeExpandIcon"
      row-key="id"
      @expanded-tree-nodes-change="handleExpandedTreeNodesChange"
      @page-change="handlePageChange"
    >
      <template #author="{ row }">
        <div v-if="row" class="min-w-0 flex items-center gap-2">
          <img
            v-if="commentAvatar(row)"
            :alt="row.nickname"
            :src="commentAvatar(row)"
            class="size-7 shrink-0 rounded-full border object-cover"
          />
          <span
            v-else
            class="bg-muted text-muted-foreground inline-flex size-7 shrink-0 items-center justify-center rounded-full text-xs"
          >
            {{ (row.nickname || '?').slice(0, 1).toUpperCase() }}
          </span>
          <div class="flex min-w-0 flex-col">
            <div class="flex min-w-0 items-center gap-1">
              <span class="truncate text-sm font-medium">
                {{ row.nickname }}
              </span>
              <TTag
                v-if="row.is_admin"
                class="shrink-0"
                size="small"
                theme="primary"
                variant="light"
              >
                {{ $t('page.content.commentForm.adminBadge') }}
              </TTag>
              <TTag
                v-if="row.subscribe_reply"
                class="shrink-0"
                size="small"
                theme="warning"
                variant="light"
              >
                {{ $t('page.content.commentForm.subscribeReplyBadge') }}
              </TTag>
              <TTag
                v-if="row._isDepthCapped"
                class="shrink-0"
                size="small"
                theme="default"
                variant="light"
              >
                {{ depthLabel(row) }}
              </TTag>
            </div>
            <span class="text-muted-foreground max-w-44 truncate text-xs">
              {{ row.email }}
            </span>
          </div>
        </div>
      </template>

      <template #content="{ row }">
        <div v-if="row" class="flex min-w-0 items-center text-sm">
          <span
            v-if="row._parentNickname"
            class="text-muted-foreground mr-1 shrink-0"
          >
            @{{ row._parentNickname }}
          </span>
          <span class="min-w-0 flex-1 truncate">
            {{ row.content }}
          </span>
        </div>
      </template>

      <template #blog_id="{ row }">
        <span v-if="row" class="text-sm">#{{ row.blog_id }}</span>
      </template>

      <template #status="{ row }">
        <TSelect
          v-if="row?.status && canReview"
          :disabled="isReviewing(row)"
          :model-value="row.status"
          :options="moderationStatusOptions"
          class="w-32"
          size="small"
          @change="(value) => handleStatusUpdate(row, value as CommentStatus)"
        />
        <TTag
          v-else-if="row?.status"
          :theme="statusTheme(row.status)"
          size="small"
          variant="light"
        >
          {{ statusLabel(row.status) }}
        </TTag>
      </template>

      <template #created_at="{ row }">
        {{ formatDate(row?.created_at ?? null) }}
      </template>

      <template #actions="{ row }">
        <div v-if="row" class="flex items-center gap-2">
          <TButton
            size="small"
            theme="primary"
            variant="text"
            @click="openView(row)"
          >
            {{ $t('page.content.commentForm.view') }}
          </TButton>
          <TButton
            v-if="canReplyTo(row)"
            size="small"
            theme="success"
            variant="text"
            @click="openReply(row)"
          >
            {{ $t('page.content.commentForm.reply') }}
          </TButton>
          <TPopconfirm
            v-if="canDelete"
            :content="`${$t('page.content.commentForm.deleteConfirm')} ${$t('page.content.commentForm.deleteCascadeWarning')}`"
            theme="danger"
            @confirm="handleDelete(row)"
          >
            <TButton size="small" theme="danger" variant="text">
              {{ $t('page.content.commentForm.delete') }}
            </TButton>
          </TPopconfirm>
        </div>
      </template>
    </TEnhancedTable>

    <TDrawer
      :close-btn="true"
      :header="
        viewing
          ? $t('page.content.commentForm.viewHeader', [viewing.nickname])
          : ''
      "
      :visible="viewDrawerVisible"
      size="520px"
      @close="viewDrawerVisible = false"
    >
      <div v-if="viewing" class="space-y-3 text-sm">
        <div class="flex items-center gap-3">
          <img
            v-if="commentAvatar(viewing)"
            :alt="viewing.nickname"
            :src="commentAvatar(viewing)"
            class="size-14 rounded-full border object-cover"
          />
          <div class="min-w-0">
            <div class="flex min-w-0 items-center gap-2">
              <span class="truncate text-base font-semibold">
                {{ viewing.nickname }}
              </span>
              <TTag
                v-if="viewing.is_admin"
                class="shrink-0"
                size="small"
                theme="primary"
                variant="light"
              >
                {{ $t('page.content.commentForm.adminBadge') }}
              </TTag>
              <TTag
                :theme="statusTheme(viewing.status)"
                class="shrink-0"
                size="small"
                variant="light"
              >
                {{ statusLabel(viewing.status) }}
              </TTag>
            </div>
          </div>
        </div>
        <div class="grid grid-cols-[120px_1fr] gap-y-2">
          <span class="text-muted-foreground">
            {{ $t('page.content.commentForm.fieldEmail') }}
          </span>
          <span>{{ viewing.email || $t('page.content.commentForm.empty') }}</span>

          <span class="text-muted-foreground">
            {{ $t('page.content.commentForm.fieldBlogId') }}
          </span>
          <span>#{{ viewing.blog_id }}</span>

          <span class="text-muted-foreground">
            {{ $t('page.content.commentForm.fieldIp') }}
          </span>
          <span>{{ viewing.ip || $t('page.content.commentForm.empty') }}</span>

          <span class="text-muted-foreground">
            {{ $t('page.content.commentForm.fieldUserAgent') }}
          </span>
          <span class="break-all">
            {{ viewing.user_agent || $t('page.content.commentForm.empty') }}
          </span>

          <span class="text-muted-foreground">
            {{ $t('page.content.commentForm.fieldSubscribeReply') }}
          </span>
          <span>
            <TTag
              :theme="viewing.subscribe_reply ? 'warning' : 'default'"
              size="small"
              variant="light"
            >
              {{
                viewing.subscribe_reply
                  ? $t('page.content.commentForm.subscribeReplyYes')
                  : $t('page.content.commentForm.subscribeReplyNo')
              }}
            </TTag>
          </span>

          <span class="text-muted-foreground">
            {{ $t('page.content.commentForm.fieldCreatedAt') }}
          </span>
          <span>{{ formatDate(viewing.created_at) }}</span>

          <span class="text-muted-foreground">
            {{ $t('page.content.commentForm.fieldUpdatedAt') }}
          </span>
          <span>{{ formatDate(viewing.updated_at) }}</span>
        </div>
        <div class="border-t pt-3">
          <div class="text-muted-foreground mb-1">
            {{ $t('page.content.commentForm.fieldContent') }}
          </div>
          <div class="whitespace-pre-wrap rounded border p-3">
            {{ viewing.content }}
          </div>
        </div>
      </div>
      <template #footer>
        <div class="flex justify-start">
          <TPopconfirm
            v-if="viewing && canDelete"
            :content="`${$t('page.content.commentForm.deleteConfirm')} ${$t('page.content.commentForm.deleteCascadeWarning')}`"
            theme="danger"
            @confirm="handleDelete(viewing)"
          >
            <TButton theme="danger">
              {{ $t('page.content.commentForm.delete') }}
            </TButton>
          </TPopconfirm>
        </div>
      </template>
    </TDrawer>

    <TDialog
      :close-on-overlay-click="false"
      :confirm-btn="{
        content: $t('page.content.commentForm.replySubmit'),
        loading: replySubmitting,
        theme: 'primary',
      }"
      :header="
        replying
          ? $t('page.content.commentForm.replyHeader', [replying.nickname])
          : ''
      "
      :visible="replyDialogVisible"
      width="520px"
      @close="replyDialogVisible = false"
      @confirm="handleReplyConfirm"
    >
      <div class="space-y-2">
        <div v-if="replying" class="text-muted-foreground rounded border p-2 text-xs">
          <span class="font-medium">{{ replying.nickname }}:</span>
          <span class="ml-1 line-clamp-3 whitespace-pre-wrap">{{ replying.content }}</span>
        </div>
        <TTextarea
          v-model="replyForm.content"
          :autosize="{ maxRows: 8, minRows: 4 }"
          :maxlength="2000"
          :placeholder="$t('page.content.commentForm.replyPlaceholder')"
        />
        <TCheckbox v-model="replyForm.subscribeReply">
          {{ $t('page.content.commentForm.replySubscribe') }}
        </TCheckbox>
      </div>
    </TDialog>
  </Page>
</template>

<style scoped>
:deep(.t-table__tree-col),
:deep(.t-table__tree-leaf-node) {
  position: relative;
  overflow: visible;
  transform: translateX(20px);
}

:deep(.t-table__tree-col > .t-table__tree-op-icon) {
  position: absolute;
  left: -21px;
  top: 50%;
  margin-right: 0;
  transform: translateY(-50%);
}

:deep(.t-table__tree-leaf-node > .t-table__tree-op-icon) {
  display: none;
}

:deep(.comment-tree-depth-capped .t-table__tree-col),
:deep(.comment-tree-depth-capped .t-table__tree-leaf-node) {
  padding-left: 48px !important;
}
</style>
