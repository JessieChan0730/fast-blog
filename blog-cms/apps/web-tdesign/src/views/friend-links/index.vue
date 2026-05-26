<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type {
  FriendLinkAdminItemRaw,
  FriendLinkStatus,
} from '#/api/core';

import { computed, onMounted, reactive, ref } from 'vue';

import { Page } from '@vben/common-ui';
import { useAccessStore, useUserStore } from '@vben/stores';

import {
  Button as TButton,
  Dialog as TDialog,
  Drawer as TDrawer,
  Input as TInput,
  Popconfirm as TPopconfirm,
  PrimaryTable as TPrimaryTable,
  Select as TSelect,
  Tag as TTag,
  Textarea as TTextarea,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import {
  deleteFriendLinkApi,
  listFriendLinksAdminApi,
  reviewFriendLinkApi,
} from '#/api/core';
import { $t } from '#/locales';

defineOptions({ name: 'FriendLinks' });

type StatusFilter = '' | FriendLinkStatus;

const accessStore = useAccessStore();
const userStore = useUserStore();

const loading = ref(false);
const items = ref<FriendLinkAdminItemRaw[]>([]);
const keyword = ref('');
const statusFilter = ref<StatusFilter>('');

const viewDrawerVisible = ref(false);
const viewing = ref<FriendLinkAdminItemRaw | null>(null);

const rejectDialogVisible = ref(false);
const rejecting = ref<FriendLinkAdminItemRaw | null>(null);
const rejectSubmitting = ref(false);
const rejectForm = reactive({ reason: '' });

const isSuper = computed(() => userStore.userRoles.includes('super'));
const canReview = computed(
  () => accessStore.accessCodes.includes('friend_link:update') || isSuper.value,
);
const canDelete = computed(
  () => accessStore.accessCodes.includes('friend_link:delete') || isSuper.value,
);

const statusOptions = computed(() => [
  { label: $t('page.friendLinks.friendLinkForm.statusAll'), value: '' },
  {
    label: $t('page.friendLinks.friendLinkForm.statusPending'),
    value: 'pending',
  },
  {
    label: $t('page.friendLinks.friendLinkForm.statusApproved'),
    value: 'approved',
  },
  {
    label: $t('page.friendLinks.friendLinkForm.statusRejected'),
    value: 'rejected',
  },
]);

const columns = computed<PrimaryTableCol[]>(() => [
  {
    colKey: 'avatar',
    title: $t('page.friendLinks.friendLinkForm.columns.avatar'),
    width: 80,
  },
  {
    colKey: 'name',
    minWidth: 140,
    title: $t('page.friendLinks.friendLinkForm.columns.name'),
  },
  {
    colKey: 'url',
    minWidth: 200,
    title: $t('page.friendLinks.friendLinkForm.columns.url'),
  },
  {
    colKey: 'description',
    minWidth: 180,
    title: $t('page.friendLinks.friendLinkForm.columns.description'),
  },
  {
    colKey: 'status',
    title: $t('page.friendLinks.friendLinkForm.columns.status'),
    width: 110,
  },
  {
    colKey: 'reviewed_at',
    title: $t('page.friendLinks.friendLinkForm.columns.reviewedAt'),
    width: 170,
  },
  {
    colKey: 'created_at',
    title: $t('page.friendLinks.friendLinkForm.columns.createdAt'),
    width: 170,
  },
  {
    colKey: 'actions',
    fixed: 'right',
    title: $t('page.friendLinks.friendLinkForm.columns.actions'),
    width: 220,
  },
]);

function statusTheme(
  status: FriendLinkStatus,
): 'danger' | 'default' | 'success' | 'warning' {
  switch (status) {
    case 'approved': {
      return 'success';
    }
    case 'rejected': {
      return 'danger';
    }
    default: {
      return 'warning';
    }
  }
}

function statusLabel(status: FriendLinkStatus): string {
  switch (status) {
    case 'approved': {
      return $t('page.friendLinks.friendLinkForm.statusApproved');
    }
    case 'rejected': {
      return $t('page.friendLinks.friendLinkForm.statusRejected');
    }
    default: {
      return $t('page.friendLinks.friendLinkForm.statusPending');
    }
  }
}

function formatDate(value: null | string): string {
  if (!value) return $t('page.friendLinks.friendLinkForm.empty');
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? value : d.toLocaleString();
}

async function load() {
  loading.value = true;
  try {
    items.value = await listFriendLinksAdminApi({
      q: keyword.value.trim() || undefined,
      status: statusFilter.value || undefined,
    });
  } finally {
    loading.value = false;
  }
}

function openView(row: FriendLinkAdminItemRaw) {
  viewing.value = row;
  viewDrawerVisible.value = true;
}

async function handleApprove(row: FriendLinkAdminItemRaw) {
  await reviewFriendLinkApi(row.id, { status: 'approved' });
  message.success($t('page.friendLinks.friendLinkForm.approveSuccess'));
  await load();
}

function openReject(row: FriendLinkAdminItemRaw) {
  rejecting.value = row;
  rejectForm.reason = '';
  rejectDialogVisible.value = true;
}

async function handleRejectConfirm() {
  if (!rejecting.value) return;
  const reason = rejectForm.reason.trim();
  if (!reason) {
    message.warning($t('page.friendLinks.friendLinkForm.rejectReasonRequired'));
    return;
  }
  rejectSubmitting.value = true;
  try {
    await reviewFriendLinkApi(rejecting.value.id, {
      reject_reason: reason,
      status: 'rejected',
    });
    message.success($t('page.friendLinks.friendLinkForm.rejectSuccess'));
    rejectDialogVisible.value = false;
    await load();
  } finally {
    rejectSubmitting.value = false;
  }
}

async function handleRelist(row: FriendLinkAdminItemRaw) {
  await reviewFriendLinkApi(row.id, { status: 'approved' });
  message.success($t('page.friendLinks.friendLinkForm.relistSuccess'));
  await load();
}

async function handleDelete(row: FriendLinkAdminItemRaw) {
  await deleteFriendLinkApi(row.id);
  message.success($t('page.friendLinks.friendLinkForm.deleteSuccess'));
  await load();
}

onMounted(load);
</script>

<template>
  <Page
    :title="$t('page.friendLinks.title')"
  >
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <span class="text-muted-foreground whitespace-nowrap text-sm">
          {{ $t('page.friendLinks.friendLinkForm.searchLabel') }}
        </span>
        <TInput
          v-model="keyword"
          :placeholder="$t('page.friendLinks.friendLinkForm.searchPlaceholder')"
          class="w-56"
          clearable
          @enter="load"
          @clear="load"
        />
        <span class="text-muted-foreground ml-2 whitespace-nowrap text-sm">
          {{ $t('page.friendLinks.friendLinkForm.statusLabel') }}
        </span>
        <TSelect
          v-model="statusFilter"
          :options="statusOptions"
          class="w-32"
          @change="load"
        />
      </div>
      <div class="flex items-center gap-2">
        <TButton theme="primary" variant="outline" @click="load">
          {{ $t('page.friendLinks.friendLinkForm.reload') }}
        </TButton>
      </div>
    </div>

    <TPrimaryTable
      :columns="columns"
      :data="items"
      :loading="loading"
      row-key="id"
    >
      <template #avatar="{ row }">
        <img
          v-if="row?.avatar"
          :alt="row?.name"
          :src="row.avatar"
          class="size-10 rounded-full border object-cover"
        />
        <span v-else class="text-muted-foreground text-xs">
          {{ $t('page.friendLinks.friendLinkForm.empty') }}
        </span>
      </template>

      <template #name="{ row }">
        <span class="font-medium">{{ row?.name }}</span>
      </template>

      <template #url="{ row }">
        <a
          v-if="row?.url"
          :href="row.url"
          class="text-primary break-all underline"
          rel="noopener noreferrer"
          target="_blank"
        >
          {{ row.url }}
        </a>
      </template>

      <template #description="{ row }">
        <span v-if="row?.description" class="text-sm">
          {{ row.description }}
        </span>
        <span v-else class="text-muted-foreground text-xs">
          {{ $t('page.friendLinks.friendLinkForm.empty') }}
        </span>
      </template>

      <template #status="{ row }">
        <TTag
          v-if="row?.status"
          :theme="statusTheme(row.status)"
          size="small"
          variant="light"
        >
          {{ statusLabel(row.status) }}
        </TTag>
      </template>

      <template #reviewed_at="{ row }">
        {{ formatDate(row?.reviewed_at ?? null) }}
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
            {{ $t('page.friendLinks.friendLinkForm.view') }}
          </TButton>
          <TButton
            v-if="canReview && row.status === 'pending'"
            size="small"
            theme="success"
            variant="text"
            @click="handleApprove(row)"
          >
            {{ $t('page.friendLinks.friendLinkForm.approve') }}
          </TButton>
          <TButton
            v-if="canReview && row.status === 'pending'"
            size="small"
            theme="warning"
            variant="text"
            @click="openReject(row)"
          >
            {{ $t('page.friendLinks.friendLinkForm.reject') }}
          </TButton>
          <TButton
            v-if="canReview && row.status === 'rejected'"
            size="small"
            theme="success"
            variant="text"
            @click="handleRelist(row)"
          >
            {{ $t('page.friendLinks.friendLinkForm.relist') }}
          </TButton>
          <TButton
            v-if="canReview && row.status === 'approved'"
            size="small"
            theme="warning"
            variant="text"
            @click="openReject(row)"
          >
            {{ $t('page.friendLinks.friendLinkForm.unlist') }}
          </TButton>
          <TPopconfirm
            v-if="canDelete"
            :content="
              $t('page.friendLinks.friendLinkForm.deleteConfirm', [row.name])
            "
            theme="danger"
            @confirm="handleDelete(row)"
          >
            <TButton size="small" theme="danger" variant="text">
              {{ $t('page.friendLinks.friendLinkForm.delete') }}
            </TButton>
          </TPopconfirm>
        </div>
      </template>
    </TPrimaryTable>

    <TDrawer
      :close-btn="true"
      :header="
        viewing
          ? $t('page.friendLinks.friendLinkForm.viewHeader', [viewing.name])
          : ''
      "
      :visible="viewDrawerVisible"
      size="520px"
      @close="viewDrawerVisible = false"
    >
      <div v-if="viewing" class="space-y-3 text-sm">
        <div class="flex items-center gap-3">
          <img
            v-if="viewing.avatar"
            :alt="viewing.name"
            :src="viewing.avatar"
            class="size-14 rounded-full border object-cover"
          />
          <div class="min-w-0">
            <div class="flex min-w-0 items-center gap-2">
              <span class="truncate text-base font-semibold">
                {{ viewing.name }}
              </span>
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
            {{ $t('page.friendLinks.friendLinkForm.fieldUrl') }}
          </span>
          <a
            :href="viewing.url"
            class="text-primary break-all underline"
            rel="noopener noreferrer"
            target="_blank"
          >
            {{ viewing.url }}
          </a>

          <span class="text-muted-foreground">
            {{ $t('page.friendLinks.friendLinkForm.fieldDescription') }}
          </span>
          <span>{{
            viewing.description ||
            $t('page.friendLinks.friendLinkForm.empty')
          }}</span>

          <span class="text-muted-foreground">
            {{ $t('page.friendLinks.friendLinkForm.fieldEmail') }}
          </span>
          <span>{{
            viewing.email || $t('page.friendLinks.friendLinkForm.empty')
          }}</span>

          <span class="text-muted-foreground">
            {{ $t('page.friendLinks.friendLinkForm.fieldRejectReason') }}
          </span>
          <span>{{
            viewing.reject_reason ||
            $t('page.friendLinks.friendLinkForm.empty')
          }}</span>

          <span class="text-muted-foreground">
            {{ $t('page.friendLinks.friendLinkForm.fieldSort') }}
          </span>
          <span>{{ viewing.sort }}</span>

          <span class="text-muted-foreground">
            {{ $t('page.friendLinks.friendLinkForm.fieldReviewedAt') }}
          </span>
          <span>{{ formatDate(viewing.reviewed_at) }}</span>

          <span class="text-muted-foreground">
            {{ $t('page.friendLinks.friendLinkForm.fieldCreatedAt') }}
          </span>
          <span>{{ formatDate(viewing.created_at) }}</span>

          <span class="text-muted-foreground">
            {{ $t('page.friendLinks.friendLinkForm.fieldUpdatedAt') }}
          </span>
          <span>{{ formatDate(viewing.updated_at) }}</span>
        </div>
      </div>
      <template #footer>
        <div class="flex justify-start">
          <TPopconfirm
            v-if="viewing && canDelete"
            :content="
              $t('page.friendLinks.friendLinkForm.deleteConfirm', [
                viewing.name,
              ])
            "
            theme="danger"
            @confirm="handleDelete(viewing)"
          >
            <TButton theme="danger">
              {{ $t('page.friendLinks.friendLinkForm.delete') }}
            </TButton>
          </TPopconfirm>
        </div>
      </template>
    </TDrawer>

    <TDialog
      :cancel-btn="$t('page.friendLinks.friendLinkForm.cancel')"
      :close-on-overlay-click="false"
      :confirm-btn="{
        content: $t('page.friendLinks.friendLinkForm.rejectSubmit'),
        loading: rejectSubmitting,
        theme: 'danger',
      }"
      :header="
        rejecting
          ? $t('page.friendLinks.friendLinkForm.rejectHeader', [rejecting.name])
          : ''
      "
      :visible="rejectDialogVisible"
      width="480px"
      @close="rejectDialogVisible = false"
      @confirm="handleRejectConfirm"
    >
      <div class="space-y-2">
        <div class="text-sm">
          {{ $t('page.friendLinks.friendLinkForm.rejectReasonLabel') }}
        </div>
        <TTextarea
          v-model="rejectForm.reason"
          :autosize="{ maxRows: 6, minRows: 3 }"
          :maxlength="255"
          :placeholder="
            $t('page.friendLinks.friendLinkForm.rejectReasonPlaceholder')
          "
        />
      </div>
    </TDialog>
  </Page>
</template>
