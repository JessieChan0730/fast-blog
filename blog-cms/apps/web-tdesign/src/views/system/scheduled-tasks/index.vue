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
  editingId.value === null ? '新建定时任务' : `编辑定时任务 #${editingId.value}`,
);
const runsDrawerTitle = computed(() => {
  if (selectedRun.value) return `执行详情 #${selectedRun.value.id}`;
  return runsTask.value ? `执行记录：${runsTask.value.name}` : '执行记录';
});

const statusOptions = [
  { label: '全部状态', value: '' },
  { label: '启用', value: STATUS_ENABLED },
  { label: '停用', value: STATUS_DISABLED },
];

const formStatusOptions = [
  { label: '启用', value: STATUS_ENABLED },
  { label: '停用', value: STATUS_DISABLED },
];

const runStatusOptions = [
  { label: '全部状态', value: '' },
  { label: '运行中', value: 'running' },
  { label: '成功', value: 'success' },
  { label: '失败', value: 'failed' },
  { label: '超时', value: 'timeout' },
  { label: '跳过', value: 'skipped' },
];

const columns: PrimaryTableCol[] = [
  { colKey: 'name', ellipsis: true, minWidth: 220, title: '任务' },
  { colKey: 'schedule', minWidth: 210, title: '调度' },
  { colKey: 'status', title: '状态', width: 90 },
  { colKey: 'last_run_at', title: '上次运行', width: 170 },
  { colKey: 'next_run_at', title: '下次运行', width: 170 },
  { colKey: 'timeout_seconds', title: '超时', width: 90 },
  { colKey: 'updated_at', title: '更新时间', width: 170 },
  { colKey: 'actions', fixed: 'right', title: '操作', width: 300 },
];

const runColumns: PrimaryTableCol[] = [
  { colKey: 'id', title: 'Run ID', width: 90 },
  { colKey: 'trigger_type', title: '触发', width: 90 },
  { colKey: 'status', title: '状态', width: 90 },
  { colKey: 'started_at', title: '开始时间', width: 170 },
  { colKey: 'duration_ms', title: '耗时', width: 100 },
  { colKey: 'error', ellipsis: true, minWidth: 220, title: '错误' },
  { colKey: 'actions', fixed: 'right', title: '操作', width: 90 },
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
  if (status === STATUS_ENABLED) return '启用';
  if (status === STATUS_DISABLED) return '停用';
  return status || '-';
}

function taskStatusTheme(status: string) {
  if (status === STATUS_ENABLED) return 'success';
  if (status === STATUS_DISABLED) return 'default';
  return 'warning';
}

function runStatusLabel(status: string): string {
  if (status === 'running') return '运行中';
  if (status === 'success') return '成功';
  if (status === 'failed') return '失败';
  if (status === 'timeout') return '超时';
  if (status === 'skipped') return '跳过';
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
  if (triggerType === 'manual') return '手动';
  if (triggerType === 'schedule') return '计划';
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
      message.warning('参数必须是 JSON 对象');
      return null;
    }
    return parsed as Record<string, unknown>;
  } catch {
    message.warning('参数不是合法 JSON');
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
    message.warning('请输入任务名称');
    return null;
  }
  if (!cronExpr) {
    message.warning('请输入 Cron 表达式');
    return null;
  }
  if (!timezone) {
    message.warning('请输入时区');
    return null;
  }
  if (!code) {
    message.warning('请输入执行代码');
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
    message.error(extractError(error, '定时任务加载失败'));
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
    message.error(extractError(error, '定时任务详情加载失败'));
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
    message.warning('没有编辑权限');
    return;
  }
  if (!isEditing && !canCreate.value) {
    message.warning('没有新建权限');
    return;
  }

  saving.value = true;
  try {
    if (isEditing && editingId.value !== null) {
      await updateScheduledTaskApi(editingId.value, payload);
      message.success('定时任务已保存');
    } else {
      await createScheduledTaskApi(payload);
      page.value = 1;
      message.success('定时任务已创建');
    }
    drawerVisible.value = false;
    await load();
  } catch (error: any) {
    message.error(extractError(error, '定时任务保存失败'));
  } finally {
    saving.value = false;
  }
}

async function handleDelete(row: ScheduledTaskSummaryRaw) {
  try {
    await deleteScheduledTaskApi(row.id);
    message.success('定时任务已删除');
    if (items.value.length === 1 && page.value > 1) page.value -= 1;
    await load();
  } catch (error: any) {
    message.error(extractError(error, '定时任务删除失败'));
  }
}

async function handleToggleStatus(row: ScheduledTaskSummaryRaw) {
  if (!canUpdate.value) return;
  addToSet(statusChangingIds, row.id);
  try {
    if (row.status === STATUS_ENABLED) {
      await disableScheduledTaskApi(row.id);
      message.success('定时任务已停用');
    } else {
      await enableScheduledTaskApi(row.id);
      message.success('定时任务已启用');
    }
    await load();
  } catch (error: any) {
    message.error(extractError(error, '状态更新失败'));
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
      message.success('定时任务执行完成');
    } else if (run.status === 'skipped') {
      message.warning('定时任务已跳过');
    } else {
      message.warning(`定时任务执行结果：${runStatusLabel(run.status)}`);
    }
    await load();
    if (runsDrawerVisible.value && runsTask.value?.id === row.id) {
      await loadRuns();
    }
  } catch (error: any) {
    message.error(extractError(error, '定时任务执行失败'));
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
    message.error(extractError(error, '执行记录加载失败'));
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
  <Page title="定时任务">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <TInput
          v-model="keyword"
          class="w-52"
          clearable
          placeholder="搜索任务名称"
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
          搜索
        </TButton>
      </div>
      <div class="flex items-center gap-2">
        <TButton :loading="loading" variant="outline" @click="load">
          <template #icon>
            <RotateCw class="size-4" />
          </template>
          刷新
        </TButton>
        <TButton v-if="canCreate" theme="primary" @click="openCreate">
          新建任务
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
            记录
          </TButton>
          <TButton
            v-if="canExecute"
            :loading="isInSet(runningIds, row.id)"
            size="small"
            theme="success"
            variant="text"
            @click="handleRun(row)"
          >
            执行
          </TButton>
          <TButton
            v-if="canUpdate"
            :loading="isInSet(statusChangingIds, row.id)"
            size="small"
            theme="warning"
            variant="text"
            @click="handleToggleStatus(row)"
          >
            {{ row.status === STATUS_ENABLED ? '停用' : '启用' }}
          </TButton>
          <TButton
            v-if="canUpdate"
            :loading="detailLoading"
            size="small"
            theme="primary"
            variant="text"
            @click="openEdit(row)"
          >
            编辑
          </TButton>
          <TPopconfirm
            v-if="canDelete"
            content="确认删除这个定时任务？"
            theme="danger"
            @confirm="handleDelete(row)"
          >
            <TButton size="small" theme="danger" variant="text">删除</TButton>
          </TPopconfirm>
        </div>
      </template>
    </TPrimaryTable>

    <TDrawer
      :close-on-overlay-click="false"
      :confirm-btn="{ content: '保存', loading: saving, theme: 'primary' }"
      :header="drawerTitle"
      :visible="drawerVisible"
      cancel-btn="取消"
      size="760px"
      @cancel="closeDrawer"
      @close="closeDrawer"
      @confirm="handleSave"
    >
      <TForm :data="form" label-align="top">
        <TFormItem name="name">
          <template #label>
            <span>任务名称<RequiredMark /></span>
          </template>
          <TInput v-model="form.name" placeholder="请输入任务名称" />
        </TFormItem>

        <TFormItem label="描述" name="description">
          <TTextarea
            v-model="form.description"
            :autosize="{ maxRows: 3, minRows: 2 }"
            :maxlength="512"
            placeholder="可选"
          />
        </TFormItem>

        <div class="grid grid-cols-1 gap-x-4 md:grid-cols-2">
          <TFormItem name="cronExpr">
            <template #label>
              <span>Cron 表达式<RequiredMark /></span>
            </template>
            <TInput v-model="form.cronExpr" placeholder="*/5 * * * *" />
          </TFormItem>

          <TFormItem name="timezone">
            <template #label>
              <span>时区<RequiredMark /></span>
            </template>
            <TInput v-model="form.timezone" placeholder="Asia/Shanghai" />
          </TFormItem>

          <TFormItem label="状态" name="status">
            <TSelect v-model="form.status" :options="formStatusOptions" />
          </TFormItem>

          <TFormItem label="超时时间(秒)" name="timeoutSeconds">
            <TInputNumber
              v-model="form.timeoutSeconds"
              :max="86_400"
              :min="1"
              class="w-full"
              theme="column"
            />
          </TFormItem>
        </div>

        <TFormItem label="参数(JSON)" name="paramsText">
          <TTextarea
            v-model="form.paramsText"
            :autosize="{ maxRows: 8, minRows: 4 }"
            class="params-editor"
          />
        </TFormItem>

        <TFormItem name="code">
          <template #label>
            <span>执行代码<RequiredMark /></span>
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
          <span class="text-muted-foreground">任务ID</span>
          <span class="font-mono">{{ selectedRun.task_id }}</span>

          <span class="text-muted-foreground">锁定者</span>
          <span class="font-mono">{{ selectedRun.locked_by || '-' }}</span>

          <span class="text-muted-foreground">开始时间</span>
          <span>{{ formatDate(selectedRun.started_at) }}</span>

          <span class="text-muted-foreground">结束时间</span>
          <span>{{ formatDate(selectedRun.finished_at) }}</span>

          <span class="text-muted-foreground">耗时</span>
          <span class="font-mono">{{ formatDuration(selectedRun.duration_ms) }}</span>
        </div>

        <div>
          <div class="text-muted-foreground mb-1">返回结果</div>
          <pre class="run-output">{{ formatJson(selectedRun.result) }}</pre>
        </div>

        <div>
          <div class="text-muted-foreground mb-1">标准输出</div>
          <pre class="run-output">{{ selectedRun.stdout || '-' }}</pre>
        </div>

        <div>
          <div class="text-muted-foreground mb-1">标准错误</div>
          <pre class="run-output">{{ selectedRun.stderr || '-' }}</pre>
        </div>

        <div>
          <div class="text-muted-foreground mb-1">错误</div>
          <pre class="run-output">{{ selectedRun.error || '-' }}</pre>
        </div>
      </div>

      <template v-else>
        <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
          <div class="flex items-center gap-2">
            <span class="text-muted-foreground whitespace-nowrap text-sm">状态</span>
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
            刷新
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
              详情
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
