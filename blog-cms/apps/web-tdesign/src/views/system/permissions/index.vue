<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type {
  CreatePermissionPayload,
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
  Popconfirm as TPopconfirm,
  PrimaryTable as TPrimaryTable,
  Select as TSelect,
  Tag as TTag,
  Textarea as TTextarea,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import {
  createPermissionApi,
  deletePermissionApi,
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
  code: string;
  description: string;
  group: string;
  name: string;
}

const form = reactive<PermissionFormState>({
  code: '',
  description: '',
  group: '',
  name: '',
});

const isSuper = computed(() => userStore.userRoles.includes('super'));

const canUpdate = computed(
  () => accessStore.accessCodes.includes('permission:update') || isSuper.value,
);
const canCreate = computed(
  () => accessStore.accessCodes.includes('permission:create') || isSuper.value,
);
const canDelete = computed(
  () => accessStore.accessCodes.includes('permission:delete') || isSuper.value,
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
  {
    colKey: 'code',
    minWidth: 220,
    title: $t('page.system.permissionForm.code'),
  },
  {
    colKey: 'name',
    minWidth: 160,
    title: $t('page.system.permissionForm.name'),
  },
  { colKey: 'group', title: $t('page.system.permissionForm.group'), width: 130 },
  {
    colKey: 'description',
    minWidth: 240,
    title: $t('page.system.permissionForm.description'),
  },
  {
    colKey: 'created_at',
    title: $t('page.system.permissionForm.columnCreatedAt'),
    width: 180,
  },
  {
    colKey: 'actions',
    fixed: 'right',
    title: $t('page.system.permissionForm.columnActions'),
    width: 100,
  },
];

function resetForm(row?: PermissionRaw) {
  form.code = row?.code ?? '';
  form.name = row?.name ?? '';
  form.group = row?.group ?? '';
  form.description = row?.description ?? '';
}

function openCreate() {
  editing.value = null;
  resetForm();
  drawerVisible.value = true;
}

function openEdit(row: PermissionRaw) {
  editing.value = row;
  resetForm(row);
  drawerVisible.value = true;
}

function closeDrawer() {
  drawerVisible.value = false;
}

function validate(): boolean {
  if (!editing.value && !form.code.trim()) {
    message.warning($t('page.system.permissionForm.codeRequired'));
    return false;
  }
  if (!form.name.trim()) {
    message.warning($t('page.system.permissionForm.nameRequired'));
    return false;
  }
  if (!form.group.trim()) {
    message.warning($t('page.system.permissionForm.groupRequired'));
    return false;
  }
  return true;
}

async function handleSave() {
  if (!validate()) return;
  saving.value = true;
  try {
    if (editing.value) {
      const payload: UpdatePermissionPayload = {
        description: form.description.trim() || null,
        group: form.group.trim(),
        name: form.name.trim(),
      };
      await updatePermissionApi(editing.value.id, payload);
      message.success($t('page.system.permissionForm.updateSuccess'));
    } else {
      const payload: CreatePermissionPayload = {
        code: form.code.trim(),
        description: form.description.trim() || null,
        group: form.group.trim(),
        name: form.name.trim(),
      };
      await createPermissionApi(payload);
      message.success($t('page.system.permissionForm.createSuccess'));
    }
    drawerVisible.value = false;
    await load();
  } finally {
    saving.value = false;
  }
}

async function handleDelete(row: PermissionRaw) {
  await deletePermissionApi(row.id);
  message.success($t('page.system.permissionForm.deleteSuccess'));
  await load();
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
  <Page :title="$t('page.system.permissions')">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <span class="text-muted-foreground whitespace-nowrap text-sm">
          {{ $t('page.system.permissionForm.filterByGroup') }}
        </span>
        <TSelect
          :options="groupOptions"
          :value="groupFilter"
          class="w-44"
          clearable
          :placeholder="$t('page.system.permissionForm.groupFilterAll')"
          @change="handleGroupFilterChange"
        />
      </div>
      <div class="flex items-center gap-2">
        <TButton theme="primary" variant="outline" @click="load">{{
          $t('page.system.permissionForm.reload')
        }}</TButton>
        <TButton v-if="canCreate" theme="primary" @click="openCreate">
          {{ $t('page.system.permissionForm.create') }}
        </TButton>
      </div>
    </div>

    <div
      class="bg-muted/40 text-muted-foreground mb-3 rounded-md border px-3 py-2 text-xs"
    >
      {{ $t('page.system.permissionForm.bannerPrefix') }}
      <span class="font-mono">sync_rbac</span>
      {{ $t('page.system.permissionForm.bannerSuffix') }}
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
          {{ $t('page.system.permissionForm.edit') }}
        </TButton>
        <TPopconfirm
          v-if="canDelete"
          :content="$t('page.system.permissionForm.deleteConfirm', [row.code])"
          theme="danger"
          @confirm="handleDelete(row)"
        >
          <TButton size="small" theme="danger" variant="text">
            {{ $t('page.system.permissionForm.delete') }}
          </TButton>
        </TPopconfirm>
      </template>
    </TPrimaryTable>

    <TDrawer
      :close-on-overlay-click="false"
      :confirm-btn="{
        content: $t('page.system.permissionForm.save'),
        loading: saving,
        theme: 'primary',
      }"
      :header="
        editing
          ? $t('page.system.permissionForm.editHeader', [editing.code])
          : $t('page.system.permissionForm.createHeader')
      "
      :visible="drawerVisible"
      :cancel-btn="$t('page.system.permissionForm.cancel')"
      size="520px"
      @cancel="closeDrawer"
      @close="closeDrawer"
      @confirm="handleSave"
    >
      <TForm :data="form" label-align="top">
        <TFormItem name="code">
          <template #label>
            <span class="flex flex-wrap items-baseline gap-x-2">
              <span>{{ $t('page.system.permissionForm.code') }}</span>
              <span class="text-muted-foreground text-xs font-normal">
                {{ $t('page.system.permissionForm.codeHint') }}
              </span>
            </span>
          </template>
          <TInput
            v-model="form.code"
            :disabled="!!editing"
            :placeholder="$t('page.system.permissionForm.codePlaceholder')"
          />
        </TFormItem>

        <TFormItem name="name">
          <template #label>
            <span>{{ $t('page.system.permissionForm.name') }}<RequiredMark /></span>
          </template>
          <TInput
            v-model="form.name"
            :placeholder="$t('page.system.permissionForm.namePlaceholder')"
          />
        </TFormItem>

        <TFormItem name="group">
          <template #label>
            <span class="flex flex-wrap items-baseline gap-x-2">
              <span>{{ $t('page.system.permissionForm.group') }}<RequiredMark /></span>
              <span class="text-muted-foreground text-xs font-normal">
                {{ $t('page.system.permissionForm.groupHint') }}
              </span>
            </span>
          </template>
          <TInput
            v-model="form.group"
            :placeholder="$t('page.system.permissionForm.groupPlaceholder')"
          />
        </TFormItem>

        <TFormItem
          :label="$t('page.system.permissionForm.description')"
          name="description"
        >
          <TTextarea
            v-model="form.description"
            :autosize="{ minRows: 3, maxRows: 6 }"
            :placeholder="$t('page.system.permissionForm.descriptionPlaceholder')"
          />
        </TFormItem>
      </TForm>
    </TDrawer>
  </Page>
</template>
