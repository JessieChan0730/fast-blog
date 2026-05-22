<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type {
  PermissionRaw,
  UpdatePermissionPayload,
} from '#/api/core/permission';

import { computed, onMounted, reactive, ref } from 'vue';

import { Page } from '@vben/common-ui';
import { useAccessStore, useUserStore } from '@vben/stores';

import {
  Button as TButton,
  Drawer as TDrawer,
  Form as TForm,
  FormItem as TFormItem,
  Input as TInput,
  PrimaryTable as TPrimaryTable,
  Select as TSelect,
  Tag as TTag,
  Textarea as TTextarea,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import {
  listPermissionsApi,
  updatePermissionApi,
} from '#/api/core/permission';
import RequiredMark from '#/components/required-mark/index.vue';
import { $t } from '#/locales';

defineOptions({ name: 'SystemPermissions' });

const accessStore = useAccessStore();
const userStore = useUserStore();

const loading = ref(false);
const saving = ref(false);
const drawerVisible = ref(false);
const items = ref<PermissionRaw[]>([]);
const editing = ref<null | PermissionRaw>(null);
const groupFilter = ref<string | undefined>(undefined);

interface PermissionFormState {
  description: string;
  group: string;
  name: string;
}

const form = reactive<PermissionFormState>({
  description: '',
  group: '',
  name: '',
});

const isSuper = computed(() => userStore.userRoles.includes('super'));

const canUpdate = computed(
  () => accessStore.accessCodes.includes('permission:update') || isSuper.value,
);

const filteredItems = computed(() =>
  groupFilter.value
    ? items.value.filter((item) => item.group === groupFilter.value)
    : items.value,
);

const groupOptions = computed(() => {
  const seen = new Set<string>();
  const list: { label: string; value: string }[] = [];
  for (const item of items.value) {
    if (item.group && !seen.has(item.group)) {
      seen.add(item.group);
      list.push({ label: item.group, value: item.group });
    }
  }
  return list;
});

const tagThemes = [
  'primary',
  'success',
  'warning',
  'danger',
  'default',
] as const;

function groupTheme(group: string): (typeof tagThemes)[number] {
  if (!group) return 'default';
  let hash = 0;
  for (let i = 0; i < group.length; i++) {
    hash = (hash * 31 + group.charCodeAt(i)) | 0;
  }
  return tagThemes[Math.abs(hash) % tagThemes.length]!;
}

function formatDate(value: string): string {
  if (!value) return '';
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? value : d.toLocaleString();
}

const columns: PrimaryTableCol[] = [
  { colKey: 'code', minWidth: 220, title: '权限码' },
  { colKey: 'name', minWidth: 160, title: '名称' },
  { colKey: 'group', title: '分组', width: 130 },
  { colKey: 'description', minWidth: 240, title: '描述' },
  { colKey: 'created_at', title: '创建时间', width: 180 },
  { colKey: 'actions', fixed: 'right', title: '操作', width: 100 },
];

function openEdit(row: PermissionRaw) {
  editing.value = row;
  form.name = row.name;
  form.group = row.group;
  form.description = row.description ?? '';
  drawerVisible.value = true;
}

function closeDrawer() {
  drawerVisible.value = false;
}

function validate(): boolean {
  if (!form.name.trim()) {
    message.warning('请输入权限名称');
    return false;
  }
  if (!form.group.trim()) {
    message.warning('请输入权限分组');
    return false;
  }
  return true;
}

async function handleSave() {
  if (!editing.value) return;
  if (!validate()) return;
  saving.value = true;
  try {
    const payload: UpdatePermissionPayload = {
      description: form.description.trim() || null,
      group: form.group.trim(),
      name: form.name.trim(),
    };
    await updatePermissionApi(editing.value.id, payload);
    message.success('权限已更新');
    drawerVisible.value = false;
    await load();
  } finally {
    saving.value = false;
  }
}

async function load() {
  loading.value = true;
  try {
    items.value = await listPermissionsApi();
  } finally {
    loading.value = false;
  }
}

function handleGroupFilterChange(value: unknown) {
  groupFilter.value = (value as string | undefined) || undefined;
}

onMounted(load);
</script>

<template>
  <Page :title="$t('page.system.permissions')" description="">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <span class="text-muted-foreground whitespace-nowrap text-sm">
          按分组筛选
        </span>
        <TSelect
          :options="groupOptions"
          :value="groupFilter"
          class="w-44"
          clearable
          placeholder="全部分组"
          @change="handleGroupFilterChange"
        />
      </div>
      <TButton theme="primary" variant="outline" @click="load">刷新</TButton>
    </div>

    <div
      class="bg-muted/40 text-muted-foreground mb-3 rounded-md border px-3 py-2 text-xs"
    >
      权限码由后端代码定义并通过
      <span class="font-mono">sync_rbac</span>
      同步，仅支持在此修改名称 / 分组 / 描述；新增与删除请通过后端迁移完成。
    </div>

    <TPrimaryTable
      :columns="columns"
      :data="filteredItems"
      :loading="loading"
      row-key="id"
    >
      <template #code="{ row }">
        <span class="font-mono text-sm">{{ row.code }}</span>
      </template>

      <template #group="{ row }">
        <TTag :theme="groupTheme(row.group)" variant="light">
          {{ row.group }}
        </TTag>
      </template>

      <template #description="{ row }">
        <span
          v-if="row.description"
          :title="row.description"
          class="text-muted-foreground block max-w-[24rem] truncate text-sm"
        >
          {{ row.description }}
        </span>
        <span v-else class="text-muted-foreground text-xs">—</span>
      </template>

      <template #created_at="{ row }">
        {{ formatDate(row.created_at) }}
      </template>

      <template #actions="{ row }">
        <TButton
          v-if="canUpdate"
          size="small"
          theme="primary"
          variant="text"
          @click="openEdit(row)"
        >
          编辑
        </TButton>
      </template>
    </TPrimaryTable>

    <TDrawer
      :close-on-overlay-click="false"
      :confirm-btn="{ content: '保存', loading: saving, theme: 'primary' }"
      :header="editing ? `编辑权限：${editing.code}` : '编辑权限'"
      :visible="drawerVisible"
      cancel-btn="取消"
      size="520px"
      @cancel="closeDrawer"
      @close="closeDrawer"
      @confirm="handleSave"
    >
      <TForm :data="form" label-align="top">
        <TFormItem name="code">
          <template #label>
            <span class="flex flex-wrap items-baseline gap-x-2">
              <span>权限码</span>
              <span class="text-muted-foreground text-xs font-normal">
                由后端代码定义，不可在此修改。
              </span>
            </span>
          </template>
          <TInput :value="editing?.code ?? ''" disabled />
        </TFormItem>

        <TFormItem name="name">
          <template #label>
            <span>名称<RequiredMark /></span>
          </template>
          <TInput v-model="form.name" placeholder="例如 查看用户" />
        </TFormItem>

        <TFormItem name="group">
          <template #label>
            <span class="flex flex-wrap items-baseline gap-x-2">
              <span>分组<RequiredMark /></span>
              <span class="text-muted-foreground text-xs font-normal">
                建议与权限码的 resource 部分保持一致。
              </span>
            </span>
          </template>
          <TInput v-model="form.group" placeholder="例如 user" />
        </TFormItem>

        <TFormItem label="描述" name="description">
          <TTextarea
            v-model="form.description"
            :autosize="{ minRows: 3, maxRows: 6 }"
            placeholder="可留空"
          />
        </TFormItem>
      </TForm>
    </TDrawer>
  </Page>
</template>
