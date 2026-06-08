<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type {
  ScheduledTaskDetailRaw,
  ScheduledTaskPayload,
  ScheduledTaskRunRaw,
  ScheduledTaskSummaryRaw,
} from '#/api/core';

import { computed, onMounted, reactive, ref } from 'vue';

import { Page } from '@vben/common-ui';
import { ArrowLeft, RotateCw } from '@vben/icons';
import { useAccessStore, useUserStore } from '@vben/stores';

import {
  Button as TButton,
  Drawer as TDrawer,
  Form as TForm,
  FormItem as TFormItem,
  Input as TInput,
  InputNumber as TInputNumber,
  Popconfirm as TPopconfirm,
  PrimaryTable as TPrimaryTable,
  Select as TSelect,
  Tag as TTag,
  Textarea as TTextarea,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import {
  createScheduledTaskApi,
  deleteScheduledTaskApi,
  disableScheduledTaskApi,
  enableScheduledTaskApi,
  getScheduledTaskApi,
  listScheduledTaskRunsApi,
  listScheduledTasksApi,
  runScheduledTaskApi,
  updateScheduledTaskApi,
} from '#/api/core';
import RequiredMark from '#/components/required-mark/index.vue';
import { $t } from '#/locales';

defineOptions({ name: 'SystemScheduledTasks' });

const STATUS_ENABLED = 'enabled';
const STATUS_DISABLED = 'disabled';
const DEFAULT_TIMEZONE = 'Asia/Shanghai';
const DEFAULT_CODE = `async def run(ctx):
    ctx.logger.info("scheduled task started")
    return {"ok": True}`;

interface ScheduledTaskFormState {
  code: string;
  cronExpr: string;
  description: string;
  name: string;
  paramsText: string;
  status: string;
  timeoutSeconds: number;
  timezone: string;
}

const accessStore = useAccessStore();
const userStore = useUserStore();

const loading = ref(false);
const detailLoading = ref(false);
const saving = ref(false);
const items = ref<ScheduledTaskSummaryRaw[]>([]);
const page = ref(1);
const size = ref(20);
const total = ref(0);
const keyword = ref('');
const statusFilter = ref('');

const drawerVisible = ref(false);
const editingId = ref<null | number>(null);

const runningIds = ref<Set<number>>(new Set());
const statusChangingIds = ref<Set<number>>(new Set());

const runsDrawerVisible = ref(false);
const runsLoading = ref(false);
const runsTask = ref<null | ScheduledTaskSummaryRaw>(null);
const runs = ref<ScheduledTaskRunRaw[]>([]);
const runsPage = ref(1);
const runsSize = ref(20);
const runsTotal = ref(0);
const runsStatusFilter = ref('');

const selectedRun = ref<null | ScheduledTaskRunRaw>(null);

const form = reactive<ScheduledTaskFormState>({
  code: DEFAULT_CODE,
  cronExpr: '*/5 * * * *',
  description: '',
  name: '',
  paramsText: '{}',
  status: STATUS_DISABLED,
  timeoutSeconds: 300,
  timezone: DEFAULT_TIMEZONE,
});

const isSuper = computed(() => userStore.userRoles.includes('super'));
const canCreate = computed(
  () => accessStore.accessCodes.includes('scheduled_task:create') || isSuper.value,
);
const canUpdate = computed(
  () => accessStore.accessCodes.includes('scheduled_task:update') || isSuper.value,
);
const canDelete = computed(
  () => accessStore.accessCodes.includes('scheduled_task:delete') || isSuper.value,
);
const canExecute = computed(
  () => accessStore.accessCodes.includes('scheduled_task:execute') || isSuper.value,
);

const drawerTitle = computed(() =>
  editingId.value === null
    ? $t('page.system.scheduledTaskForm.createHeader')
    : $t('page.system.scheduledTaskForm.editHeader', [editingId.value]),
);
const runsDrawerTitle = computed(() => {
  if (selectedRun.value)
    return $t('page.system.scheduledTaskForm.runDetailHeader', [
      selectedRun.value.id,
    ]);
  return runsTask.value
    ? $t('page.system.scheduledTaskForm.runsHeader', [runsTask.value.name])
    : $t('page.system.scheduledTaskForm.runsTitle');
});

const statusOptions = [
  { label: $t('page.system.scheduledTaskForm.statusAll'), value: '' },
  {
    label: $t('page.system.scheduledTaskForm.statusEnabled'),
    value: STATUS_ENABLED,
  },
  {
    label: $t('page.system.scheduledTaskForm.statusDisabled'),
    value: STATUS_DISABLED,
  },
];

const formStatusOptions = [
  {
    label: $t('page.system.scheduledTaskForm.statusEnabled'),
    value: STATUS_ENABLED,
  },
  {
    label: $t('page.system.scheduledTaskForm.statusDisabled'),
    value: STATUS_DISABLED,
  },
];

const runStatusOptions = [
  { label: $t('page.system.scheduledTaskForm.statusAll'), value: '' },
  { label: $t('page.system.scheduledTaskForm.runRunning'), value: 'running' },
  { label: $t('page.system.scheduledTaskForm.runSuccess'), value: 'success' },
  { label: $t('page.system.scheduledTaskForm.runFailed'), value: 'failed' },
  { label: $t('page.system.scheduledTaskForm.runTimeout'), value: 'timeout' },
  { label: $t('page.system.scheduledTaskForm.runSkipped'), value: 'skipped' },
];

const columns: PrimaryTableCol[] = [
  {
    colKey: 'name',
    ellipsis: true,
    minWidth: 220,
    title: $t('page.system.scheduledTaskForm.columnName'),
  },
  {
    colKey: 'schedule',
    minWidth: 210,
    title: $t('page.system.scheduledTaskForm.columnSchedule'),
  },
  {
    colKey: 'status',
    title: $t('page.system.scheduledTaskForm.status'),
    width: 90,
  },
  {
    colKey: 'last_run_at',
    title: $t('page.system.scheduledTaskForm.columnLastRun'),
    width: 170,
  },
  {
    colKey: 'next_run_at',
    title: $t('page.system.scheduledTaskForm.columnNextRun'),
    width: 170,
  },
  {
    colKey: 'timeout_seconds',
    title: $t('page.system.scheduledTaskForm.columnTimeout'),
    width: 90,
  },
  {
    colKey: 'updated_at',
    title: $t('page.system.scheduledTaskForm.columnUpdatedAt'),
    width: 170,
  },
  {
    colKey: 'actions',
    fixed: 'right',
    title: $t('page.system.scheduledTaskForm.actions'),
    width: 300,
  },
];

const runColumns: PrimaryTableCol[] = [
  { colKey: 'id', title: $t('page.system.scheduledTaskForm.runId'), width: 90 },
  {
    colKey: 'trigger_type',
    title: $t('page.system.scheduledTaskForm.runColumnTrigger'),
    width: 90,
  },
  {
    colKey: 'status',
    title: $t('page.system.scheduledTaskForm.status'),
    width: 90,
  },
  {
    colKey: 'started_at',
    title: $t('page.system.scheduledTaskForm.startedAt'),
    width: 170,
  },
  {
    colKey: 'duration_ms',
    title: $t('page.system.scheduledTaskForm.duration'),
    width: 100,
  },
  {
    colKey: 'error',
    ellipsis: true,
    minWidth: 220,
    title: $t('page.system.scheduledTaskForm.error'),
  },
  {
    colKey: 'actions',
    fixed: 'right',
    title: $t('page.system.scheduledTaskForm.actions'),
    width: 90,
  },
];

function extractError(error: any, fallback: string): string {
  return String(
    error?.response?.data?.err ??
      error?.response?.data?.msg ??
      error?.response?.data?.detail ??
      error?.err ??
      error?.msg ??
      error?.detail ??
      error?.message ??
      fallback,
  );
}

function formatDate(value: null | string): string {
  if (!value) return '-';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function formatDuration(value: null | number): string {
  if (value === null || value === undefined) return '-';
  if (value < 1000) return `${value}ms`;
  return `${(value / 1000).toFixed(2)}s`;
}

function formatJson(value: unknown): string {
  if (value === null || value === undefined || value === '') return '-';
  if (typeof value === 'string') return value;
  return JSON.stringify(value, null, 2);
}

function taskStatusLabel(status: string): string {
  if (status === STATUS_ENABLED)
    return $t('page.system.scheduledTaskForm.statusEnabled');
  if (status === STATUS_DISABLED)
    return $t('page.system.scheduledTaskForm.statusDisabled');
  return status || '-';
}

function taskStatusTheme(status: string) {
  if (status === STATUS_ENABLED) return 'success';
  if (status === STATUS_DISABLED) return 'default';
  return 'warning';
}

function runStatusLabel(status: string): string {
  if (status === 'running')
    return $t('page.system.scheduledTaskForm.runRunning');
  if (status === 'success')
    return $t('page.system.scheduledTaskForm.runSuccess');
  if (status === 'failed') return $t('page.system.scheduledTaskForm.runFailed');
  if (status === 'timeout')
    return $t('page.system.scheduledTaskForm.runTimeout');
  if (status === 'skipped')
    return $t('page.system.scheduledTaskForm.runSkipped');
  return status || '-';
}

function runStatusTheme(status: string) {
  if (status === 'success') return 'success';
  if (status === 'running') return 'primary';
  if (status === 'failed' || status === 'timeout') return 'danger';
  if (status === 'skipped') return 'warning';
  return 'default';
}

function triggerLabel(triggerType: string): string {
  if (triggerType === 'manual')
    return $t('page.system.scheduledTaskForm.triggerManual');
  if (triggerType === 'schedule')
    return $t('page.system.scheduledTaskForm.triggerSchedule');
  return triggerType || '-';
}

function isInSet(set: Set<number>, id: number): boolean {
  return set.has(id);
}

function addToSet(target: typeof runningIds, id: number) {
  target.value = new Set([...target.value, id]);
}

function removeFromSet(target: typeof runningIds, id: number) {
  const next = new Set(target.value);
  next.delete(id);
  target.value = next;
}

function resetForm(task?: ScheduledTaskDetailRaw) {
  form.name = task?.name ?? '';
  form.description = task?.description ?? '';
  form.cronExpr = task?.cron_expr ?? '*/5 * * * *';
  form.timezone = task?.timezone ?? DEFAULT_TIMEZONE;
  form.status = task?.status ?? STATUS_DISABLED;
  form.timeoutSeconds = task?.timeout_seconds ?? 300;
  form.code = task?.code ?? DEFAULT_CODE;
  form.paramsText = JSON.stringify(task?.params ?? {}, null, 2);
}

function parseParams(): null | Record<string, unknown> {
  const raw = form.paramsText.trim();
  if (!raw) return {};
  try {
    const parsed = JSON.parse(raw);
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      message.warning($t('page.system.scheduledTaskForm.paramsNotObject'));
      return null;
    }
    return parsed as Record<string, unknown>;
  } catch {
    message.warning($t('page.system.scheduledTaskForm.paramsInvalidJson'));
    return null;
  }
}

function validate(): null | ScheduledTaskPayload {
  const name = form.name.trim();
  const cronExpr = form.cronExpr.trim();
  const timezone = form.timezone.trim();
  const code = form.code.trim();
  const params = parseParams();

  if (!name) {
    message.warning($t('page.system.scheduledTaskForm.nameRequired'));
    return null;
  }
  if (!cronExpr) {
    message.warning($t('page.system.scheduledTaskForm.cronRequired'));
    return null;
  }
  if (!timezone) {
    message.warning($t('page.system.scheduledTaskForm.timezoneRequired'));
    return null;
  }
  if (!code) {
    message.warning($t('page.system.scheduledTaskForm.codeRequired'));
    return null;
  }
  if (params === null) return null;

  return {
    code,
    cron_expr: cronExpr,
    description: form.description.trim() || null,
    name,
    params,
    status: form.status,
    timeout_seconds: Number(form.timeoutSeconds || 300),
    timezone,
  };
}

async function load() {
  loading.value = true;
  try {
    const response = await listScheduledTasksApi({
      keyword: keyword.value.trim() || undefined,
      page: page.value,
      size: size.value,
      status: statusFilter.value || undefined,
    });
    items.value = response.items;
    total.value = response.total;
  } catch (error: any) {
    message.error(
      extractError(error, $t('page.system.scheduledTaskForm.loadFailed')),
    );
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

function openCreate() {
  editingId.value = null;
  resetForm();
  drawerVisible.value = true;
}

async function openEdit(row: ScheduledTaskSummaryRaw) {
  if (!canUpdate.value) return;
  detailLoading.value = true;
  try {
    const detail = await getScheduledTaskApi(row.id);
    editingId.value = detail.id;
    resetForm(detail);
    drawerVisible.value = true;
  } catch (error: any) {
    message.error(
      extractError(error, $t('page.system.scheduledTaskForm.detailLoadFailed')),
    );
  } finally {
    detailLoading.value = false;
  }
}

function closeDrawer() {
  drawerVisible.value = false;
}

async function handleSave() {
  const payload = validate();
  if (!payload) return;

  const isEditing = editingId.value !== null;
  if (isEditing && !canUpdate.value) {
    message.warning($t('page.system.scheduledTaskForm.noUpdatePermission'));
    return;
  }
  if (!isEditing && !canCreate.value) {
    message.warning($t('page.system.scheduledTaskForm.noCreatePermission'));
    return;
  }

  saving.value = true;
  try {
    if (isEditing && editingId.value !== null) {
      await updateScheduledTaskApi(editingId.value, payload);
      message.success($t('page.system.scheduledTaskForm.saveSuccess'));
    } else {
      await createScheduledTaskApi(payload);
      page.value = 1;
      message.success($t('page.system.scheduledTaskForm.createSuccess'));
    }
    drawerVisible.value = false;
    await load();
  } catch (error: any) {
    message.error(
      extractError(error, $t('page.system.scheduledTaskForm.saveFailed')),
    );
  } finally {
    saving.value = false;
  }
}

async function handleDelete(row: ScheduledTaskSummaryRaw) {
  try {
    await deleteScheduledTaskApi(row.id);
    message.success($t('page.system.scheduledTaskForm.deleteSuccess'));
    if (items.value.length === 1 && page.value > 1) page.value -= 1;
    await load();
  } catch (error: any) {
    message.error(
      extractError(error, $t('page.system.scheduledTaskForm.deleteFailed')),
    );
  }
}

async function handleToggleStatus(row: ScheduledTaskSummaryRaw) {
  if (!canUpdate.value) return;
  addToSet(statusChangingIds, row.id);
  try {
    if (row.status === STATUS_ENABLED) {
      await disableScheduledTaskApi(row.id);
      message.success($t('page.system.scheduledTaskForm.disableSuccess'));
    } else {
      await enableScheduledTaskApi(row.id);
      message.success($t('page.system.scheduledTaskForm.enableSuccess'));
    }
    await load();
  } catch (error: any) {
    message.error(
      extractError(error, $t('page.system.scheduledTaskForm.statusUpdateFailed')),
    );
  } finally {
    removeFromSet(statusChangingIds, row.id);
  }
}

async function handleRun(row: ScheduledTaskSummaryRaw) {
  if (!canExecute.value) return;
  addToSet(runningIds, row.id);
  try {
    const run = await runScheduledTaskApi(row.id);
    selectedRun.value = run;
    runsTask.value = row;
    runsDrawerVisible.value = true;
    if (run.status === 'success') {
      message.success($t('page.system.scheduledTaskForm.runSuccessMsg'));
    } else if (run.status === 'skipped') {
      message.warning($t('page.system.scheduledTaskForm.runSkippedMsg'));
    } else {
      message.warning(
        $t('page.system.scheduledTaskForm.runResultMsg', [
          runStatusLabel(run.status),
        ]),
      );
    }
    await load();
    if (runsDrawerVisible.value && runsTask.value?.id === row.id) {
      await loadRuns();
    }
  } catch (error: any) {
    message.error(
      extractError(error, $t('page.system.scheduledTaskForm.runFailedMsg')),
    );
  } finally {
    removeFromSet(runningIds, row.id);
  }
}

async function loadRuns() {
  if (!runsTask.value) return;
  runsLoading.value = true;
  try {
    const response = await listScheduledTaskRunsApi(runsTask.value.id, {
      page: runsPage.value,
      size: runsSize.value,
      status: runsStatusFilter.value || undefined,
    });
    runs.value = response.items;
    runsTotal.value = response.total;
  } catch (error: any) {
    message.error(
      extractError(error, $t('page.system.scheduledTaskForm.runsLoadFailed')),
    );
  } finally {
    runsLoading.value = false;
  }
}

function openRuns(row: ScheduledTaskSummaryRaw) {
  runsTask.value = row;
  selectedRun.value = null;
  runsPage.value = 1;
  runsStatusFilter.value = '';
  runsDrawerVisible.value = true;
  loadRuns();
}

function closeRunsDrawer() {
  runsDrawerVisible.value = false;
  selectedRun.value = null;
}

function backToRuns() {
  selectedRun.value = null;
}

function handleRunFilterChange() {
  runsPage.value = 1;
  loadRuns();
}

function handleRunPageChange(info: { current: number; pageSize: number }) {
  runsPage.value = info.current;
  runsSize.value = info.pageSize;
  loadRuns();
}

function openRunDetail(row: ScheduledTaskRunRaw) {
  selectedRun.value = row;
}

onMounted(load);
</script>

<template>
  <Page :title="$t('page.system.scheduledTaskForm.title')">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <TInput
          v-model="keyword"
          class="w-52"
          clearable
          :placeholder="$t('page.system.scheduledTaskForm.searchPlaceholder')"
          @clear="handleFilterChange"
          @enter="handleFilterChange"
        />
        <TSelect
          v-model="statusFilter"
          :options="statusOptions"
          class="w-28"
          @change="handleFilterChange"
        />
        <TButton theme="primary" variant="outline" @click="handleFilterChange">
          {{ $t('page.system.scheduledTaskForm.search') }}
        </TButton>
      </div>
      <div class="flex items-center gap-2">
        <TButton :loading="loading" variant="outline" @click="load">
          <template #icon>
            <RotateCw class="size-4" />
          </template>
          {{ $t('page.system.scheduledTaskForm.reload') }}
        </TButton>
        <TButton v-if="canCreate" theme="primary" @click="openCreate">
          {{ $t('page.system.scheduledTaskForm.create') }}
        </TButton>
      </div>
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
      class="scheduled-task-table"
      row-key="id"
      size="small"
      vertical-align="middle"
      @page-change="handlePageChange"
    >
      <template #name="{ row }">
        <div class="flex min-w-0 flex-col gap-1">
          <span class="truncate font-medium">{{ row.name }}</span>
          <span class="text-muted-foreground truncate text-xs">
            {{ row.description || `#${row.id}` }}
          </span>
        </div>
      </template>

      <template #schedule="{ row }">
        <div class="flex min-w-0 flex-col gap-1">
          <span class="truncate font-mono text-xs">{{ row.cron_expr }}</span>
          <span class="text-muted-foreground truncate text-xs">
            {{ row.timezone }}
          </span>
        </div>
      </template>

      <template #status="{ row }">
        <TTag :theme="taskStatusTheme(row.status)" size="small" variant="light">
          {{ taskStatusLabel(row.status) }}
        </TTag>
      </template>

      <template #last_run_at="{ row }">
        <span class="text-xs">{{ formatDate(row.last_run_at) }}</span>
      </template>

      <template #next_run_at="{ row }">
        <span class="text-xs">{{ formatDate(row.next_run_at) }}</span>
      </template>

      <template #timeout_seconds="{ row }">
        <span class="font-mono text-xs">{{ row.timeout_seconds }}s</span>
      </template>

      <template #updated_at="{ row }">
        <span class="text-xs">{{ formatDate(row.updated_at) }}</span>
      </template>

      <template #actions="{ row }">
        <div class="flex flex-wrap items-center gap-2">
          <TButton size="small" theme="primary" variant="text" @click="openRuns(row)">
            {{ $t('page.system.scheduledTaskForm.runs') }}
          </TButton>
          <TButton
            v-if="canExecute"
            :loading="isInSet(runningIds, row.id)"
            size="small"
            theme="success"
            variant="text"
            @click="handleRun(row)"
          >
            {{ $t('page.system.scheduledTaskForm.run') }}
          </TButton>
          <TButton
            v-if="canUpdate"
            :loading="isInSet(statusChangingIds, row.id)"
            size="small"
            theme="warning"
            variant="text"
            @click="handleToggleStatus(row)"
          >
            {{
              row.status === STATUS_ENABLED
                ? $t('page.system.scheduledTaskForm.statusDisabled')
                : $t('page.system.scheduledTaskForm.statusEnabled')
            }}
          </TButton>
          <TButton
            v-if="canUpdate"
            :loading="detailLoading"
            size="small"
            theme="primary"
            variant="text"
            @click="openEdit(row)"
          >
            {{ $t('page.system.scheduledTaskForm.edit') }}
          </TButton>
          <TPopconfirm
            v-if="canDelete"
            :content="$t('page.system.scheduledTaskForm.deleteConfirm')"
            theme="danger"
            @confirm="handleDelete(row)"
          >
            <TButton size="small" theme="danger" variant="text">{{
              $t('page.system.scheduledTaskForm.delete')
            }}</TButton>
          </TPopconfirm>
        </div>
      </template>
    </TPrimaryTable>

    <TDrawer
      :close-on-overlay-click="false"
      :confirm-btn="{
        content: $t('page.system.scheduledTaskForm.save'),
        loading: saving,
        theme: 'primary',
      }"
      :header="drawerTitle"
      :visible="drawerVisible"
      :cancel-btn="$t('page.system.scheduledTaskForm.cancel')"
      size="760px"
      @cancel="closeDrawer"
      @close="closeDrawer"
      @confirm="handleSave"
    >
      <TForm :data="form" label-align="top">
        <TFormItem name="name">
          <template #label>
            <span>{{ $t('page.system.scheduledTaskForm.fieldName')
            }}<RequiredMark /></span>
          </template>
          <TInput
            v-model="form.name"
            :placeholder="$t('page.system.scheduledTaskForm.namePlaceholder')"
          />
        </TFormItem>

        <TFormItem
          :label="$t('page.system.scheduledTaskForm.fieldDescription')"
          name="description"
        >
          <TTextarea
            v-model="form.description"
            :autosize="{ maxRows: 3, minRows: 2 }"
            :maxlength="512"
            :placeholder="$t('page.system.scheduledTaskForm.descriptionPlaceholder')"
          />
        </TFormItem>

        <div class="grid grid-cols-1 gap-x-4 md:grid-cols-2">
          <TFormItem name="cronExpr">
            <template #label>
              <span>{{ $t('page.system.scheduledTaskForm.fieldCron')
              }}<RequiredMark /></span>
            </template>
            <TInput v-model="form.cronExpr" placeholder="*/5 * * * *" />
          </TFormItem>

          <TFormItem name="timezone">
            <template #label>
              <span>{{ $t('page.system.scheduledTaskForm.fieldTimezone')
              }}<RequiredMark /></span>
            </template>
            <TInput v-model="form.timezone" placeholder="Asia/Shanghai" />
          </TFormItem>

          <TFormItem
            :label="$t('page.system.scheduledTaskForm.status')"
            name="status"
          >
            <TSelect v-model="form.status" :options="formStatusOptions" />
          </TFormItem>

          <TFormItem
            :label="$t('page.system.scheduledTaskForm.fieldTimeout')"
            name="timeoutSeconds"
          >
            <TInputNumber
              v-model="form.timeoutSeconds"
              :max="86_400"
              :min="1"
              class="w-full"
              theme="column"
            />
          </TFormItem>
        </div>

        <TFormItem
          :label="$t('page.system.scheduledTaskForm.fieldParams')"
          name="paramsText"
        >
          <TTextarea
            v-model="form.paramsText"
            :autosize="{ maxRows: 8, minRows: 4 }"
            class="params-editor"
          />
        </TFormItem>

        <TFormItem name="code">
          <template #label>
            <span>{{ $t('page.system.scheduledTaskForm.fieldCode')
            }}<RequiredMark /></span>
          </template>
          <TTextarea
            v-model="form.code"
            :autosize="{ maxRows: 22, minRows: 12 }"
            class="scheduled-code-editor"
          />
        </TFormItem>
      </TForm>
    </TDrawer>

    <TDrawer
      :close-btn="true"
      :visible="runsDrawerVisible"
      size="920px"
      @close="closeRunsDrawer"
    >
      <template #header>
        <div class="flex min-w-0 items-center gap-2">
          <TButton
            v-if="selectedRun"
            shape="square"
            size="small"
            variant="text"
            @click="backToRuns"
          >
            <template #icon>
              <ArrowLeft class="size-4" />
            </template>
          </TButton>
          <span class="truncate">{{ runsDrawerTitle }}</span>
        </div>
      </template>

      <div v-if="selectedRun" class="space-y-4 text-sm">
        <div class="flex flex-wrap items-center gap-2">
          <TTag :theme="runStatusTheme(selectedRun.status)" variant="light">
            {{ runStatusLabel(selectedRun.status) }}
          </TTag>
          <TTag theme="primary" variant="light">
            {{ triggerLabel(selectedRun.trigger_type) }}
          </TTag>
          <span class="text-muted-foreground">
            {{ formatDate(selectedRun.created_at) }}
          </span>
        </div>

        <div class="grid grid-cols-[120px_1fr] gap-x-3 gap-y-2">
          <span class="text-muted-foreground">{{
            $t('page.system.scheduledTaskForm.runFieldTaskId')
          }}</span>
          <span class="font-mono">{{ selectedRun.task_id }}</span>

          <span class="text-muted-foreground">{{
            $t('page.system.scheduledTaskForm.runFieldLockedBy')
          }}</span>
          <span class="font-mono">{{ selectedRun.locked_by || '-' }}</span>

          <span class="text-muted-foreground">{{
            $t('page.system.scheduledTaskForm.startedAt')
          }}</span>
          <span>{{ formatDate(selectedRun.started_at) }}</span>

          <span class="text-muted-foreground">{{
            $t('page.system.scheduledTaskForm.runFieldFinishedAt')
          }}</span>
          <span>{{ formatDate(selectedRun.finished_at) }}</span>

          <span class="text-muted-foreground">{{
            $t('page.system.scheduledTaskForm.duration')
          }}</span>
          <span class="font-mono">{{ formatDuration(selectedRun.duration_ms) }}</span>
        </div>

        <div>
          <div class="text-muted-foreground mb-1">{{
            $t('page.system.scheduledTaskForm.runFieldResult')
          }}</div>
          <pre class="run-output">{{ formatJson(selectedRun.result) }}</pre>
        </div>

        <div>
          <div class="text-muted-foreground mb-1">{{
            $t('page.system.scheduledTaskForm.runFieldStdout')
          }}</div>
          <pre class="run-output">{{ selectedRun.stdout || '-' }}</pre>
        </div>

        <div>
          <div class="text-muted-foreground mb-1">{{
            $t('page.system.scheduledTaskForm.runFieldStderr')
          }}</div>
          <pre class="run-output">{{ selectedRun.stderr || '-' }}</pre>
        </div>

        <div>
          <div class="text-muted-foreground mb-1">{{
            $t('page.system.scheduledTaskForm.error')
          }}</div>
          <pre class="run-output">{{ selectedRun.error || '-' }}</pre>
        </div>
      </div>

      <template v-else>
        <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
          <div class="flex items-center gap-2">
            <span class="text-muted-foreground whitespace-nowrap text-sm">{{
              $t('page.system.scheduledTaskForm.status')
            }}</span>
            <TSelect
              v-model="runsStatusFilter"
              :options="runStatusOptions"
              class="w-32"
              @change="handleRunFilterChange"
            />
          </div>
          <TButton :loading="runsLoading" variant="outline" @click="loadRuns">
            <template #icon>
              <RotateCw class="size-4" />
            </template>
            {{ $t('page.system.scheduledTaskForm.reload') }}
          </TButton>
        </div>

        <TPrimaryTable
          :columns="runColumns"
          :data="runs"
          :loading="runsLoading"
          :pagination="{
            current: runsPage,
            pageSize: runsSize,
            showJumper: true,
            showPageSize: true,
            total: runsTotal,
          }"
          row-key="id"
          size="small"
          vertical-align="middle"
          @page-change="handleRunPageChange"
        >
          <template #trigger_type="{ row }">
            <span>{{ triggerLabel(row.trigger_type) }}</span>
          </template>

          <template #status="{ row }">
            <TTag :theme="runStatusTheme(row.status)" size="small" variant="light">
              {{ runStatusLabel(row.status) }}
            </TTag>
          </template>

          <template #started_at="{ row }">
            <span class="text-xs">{{ formatDate(row.started_at) }}</span>
          </template>

          <template #duration_ms="{ row }">
            <span class="font-mono text-xs">{{ formatDuration(row.duration_ms) }}</span>
          </template>

          <template #error="{ row }">
            <span class="block truncate text-xs">
              {{ row.error || row.stderr || '-' }}
            </span>
          </template>

          <template #actions="{ row }">
            <TButton size="small" theme="primary" variant="text" @click="openRunDetail(row)">
              {{ $t('page.system.scheduledTaskForm.runDetail') }}
            </TButton>
          </template>
        </TPrimaryTable>
      </template>
    </TDrawer>
  </Page>
</template>

<style scoped>
:deep(.scheduled-task-table .t-table th),
:deep(.scheduled-task-table .t-table td) {
  padding-left: 12px;
  padding-right: 12px;
}

:deep(.params-editor textarea),
:deep(.scheduled-code-editor textarea) {
  font-family:
    ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono',
    'Courier New', monospace;
  font-size: 12px;
  line-height: 1.6;
}

.run-output {
  max-height: 240px;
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
