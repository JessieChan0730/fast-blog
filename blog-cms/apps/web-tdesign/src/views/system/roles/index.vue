<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type { PermissionRaw } from '#/api/core/permission';
import type {
  CreateRolePayload,
  RoleRaw,
  UpdateRolePayload,
} from '#/api/core/role';

import { computed, onMounted, reactive, ref } from 'vue';

import { Page } from '@vben/common-ui';
import { useAccessStore, useUserStore } from '@vben/stores';

import {
  Button as TButton,
  CheckboxGroup as TCheckboxGroup,
  Drawer as TDrawer,
  Form as TForm,
  FormItem as TFormItem,
  Input as TInput,
  Popconfirm as TPopconfirm,
  PrimaryTable as TPrimaryTable,
  Tag as TTag,
  Textarea as TTextarea,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import { listPermissionsApi } from '#/api/core/permission';
import {
  createRoleApi,
  deleteRoleApi,
  listRolesApi,
  setRolePermissionsApi,
  updateRoleApi,
} from '#/api/core/role';
import RequiredMark from '#/components/required-mark/index.vue';
import { $t } from '#/locales';

defineOptions({ name: 'SystemRoles' });

const accessStore = useAccessStore();
const userStore = useUserStore();

const loading = ref(false);
const saving = ref(false);
const drawerVisible = ref(false);
const roles = ref<RoleRaw[]>([]);
const allPermissions = ref<PermissionRaw[]>([]);
const editing = ref<null | RoleRaw>(null);

const BUILT_IN_ROLE_CODES = new Set(['admin', 'normal_user']);
const codePattern = /^[a-z][a-z0-9_]*$/;

interface RoleFormState {
  code: string;
  description: string;
  name: string;
  permission_ids: number[];
}

const form = reactive<RoleFormState>({
  code: '',
  description: '',
  name: '',
  permission_ids: [],
});

const isSuper = computed(() => userStore.userRoles.includes('super'));

const canCreate = computed(
  () => accessStore.accessCodes.includes('role:create') || isSuper.value,
);
const canUpdate = computed(
  () => accessStore.accessCodes.includes('role:update') || isSuper.value,
);
const canDelete = computed(
  () => accessStore.accessCodes.includes('role:delete') || isSuper.value,
);
const canReadPermissions = computed(
  () => accessStore.accessCodes.includes('permission:read') || isSuper.value,
);

interface PermissionGroup {
  group: string;
  items: PermissionRaw[];
}

const groupedPermissions = computed<PermissionGroup[]>(() => {
  const map = new Map<string, PermissionRaw[]>();
  for (const p of allPermissions.value) {
    if (!map.has(p.group)) map.set(p.group, []);
    map.get(p.group)!.push(p);
  }
  return [...map.entries()]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([group, items]) => ({ group, items }));
});

const selectedIdSet = computed(() => new Set(form.permission_ids));

function isGroupFullySelected(group: PermissionGroup): boolean {
  return group.items.every((p) => selectedIdSet.value.has(p.id));
}

function toggleGroup(group: PermissionGroup) {
  const ids = group.items.map((p) => p.id);
  const isFull = isGroupFullySelected(group);
  if (isFull) {
    const remove = new Set(ids);
    form.permission_ids = form.permission_ids.filter((id) => !remove.has(id));
  } else {
    const existing = new Set(form.permission_ids);
    for (const id of ids) existing.add(id);
    form.permission_ids = [...existing];
  }
}

function formatDate(value: string): string {
  if (!value) return '';
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? value : d.toLocaleString();
}

function deleteConfirmContent(row: RoleRaw): string {
  if (BUILT_IN_ROLE_CODES.has(row.code)) {
    return $t('page.system.roleForm.deleteConfirmBuiltIn', [row.name]);
  }
  return $t('page.system.roleForm.deleteConfirm', [row.name]);
}

const columns: PrimaryTableCol[] = [
  { colKey: 'code', minWidth: 160, title: $t('page.system.roleForm.code') },
  { colKey: 'name', minWidth: 140, title: $t('page.system.roleForm.name') },
  {
    colKey: 'description',
    minWidth: 220,
    title: $t('page.system.roleForm.description'),
  },
  {
    colKey: 'permissions',
    minWidth: 320,
    title: $t('page.system.roleForm.columnPermissions'),
  },
  {
    colKey: 'updated_at',
    title: $t('page.system.roleForm.columnUpdatedAt'),
    width: 180,
  },
  {
    colKey: 'actions',
    fixed: 'right',
    title: $t('page.system.roleForm.columnActions'),
    width: 150,
  },
];

function resetForm(row?: RoleRaw) {
  form.code = row?.code ?? '';
  form.name = row?.name ?? '';
  form.description = row?.description ?? '';
  form.permission_ids = row ? row.permissions.map((p) => p.id) : [];
}

async function load() {
  loading.value = true;
  try {
    const [roleRows, permissionRows] = await Promise.all([
      listRolesApi(),
      canReadPermissions.value
        ? listPermissionsApi()
        : Promise.resolve<PermissionRaw[]>([]),
    ]);
    roles.value = roleRows;
    allPermissions.value = permissionRows;
  } finally {
    loading.value = false;
  }
}

function openCreate() {
  editing.value = null;
  resetForm();
  drawerVisible.value = true;
}

function openEdit(row: RoleRaw) {
  editing.value = row;
  resetForm(row);
  drawerVisible.value = true;
}

function closeDrawer() {
  drawerVisible.value = false;
}

function validate(): boolean {
  if (!editing.value) {
    const code = form.code.trim();
    if (!code) {
      message.warning($t('page.system.roleForm.codeRequired'));
      return false;
    }
    if (!codePattern.test(code)) {
      message.warning($t('page.system.roleForm.codeInvalid'));
      return false;
    }
  }
  if (!form.name.trim()) {
    message.warning($t('page.system.roleForm.nameRequired'));
    return false;
  }
  return true;
}

async function handleSave() {
  if (!validate()) return;
  saving.value = true;
  try {
    const description = form.description.trim() || null;
    if (editing.value) {
      const patchPayload: UpdateRolePayload = {
        description,
        name: form.name.trim(),
      };
      await updateRoleApi(editing.value.id, patchPayload);
      await setRolePermissionsApi(editing.value.id, {
        permission_ids: [...form.permission_ids],
      });
      message.success($t('page.system.roleForm.updateSuccess'));
    } else {
      const payload: CreateRolePayload = {
        code: form.code.trim(),
        description,
        name: form.name.trim(),
        permission_ids: [...form.permission_ids],
      };
      await createRoleApi(payload);
      message.success($t('page.system.roleForm.createSuccess'));
    }
    drawerVisible.value = false;
    await load();
  } finally {
    saving.value = false;
  }
}

async function handleDelete(row: RoleRaw) {
  await deleteRoleApi(row.id);
  message.success($t('page.system.roleForm.deleteSuccess'));
  await load();
}

onMounted(load);
</script>

<template>
  <Page :title="$t('page.system.roles')">
    <div class="mb-3 flex items-center justify-end gap-2">
      <TButton theme="primary" variant="outline" @click="load">{{
        $t('page.system.roleForm.reload')
      }}</TButton>
      <TButton v-if="canCreate" theme="primary" @click="openCreate">
        {{ $t('page.system.roleForm.create') }}
      </TButton>
    </div>

    <TPrimaryTable
      :columns="columns"
      :data="roles"
      :loading="loading"
      row-key="id"
    >
      <template #code="{ row }">
        <span class="font-mono text-sm">{{ row.code }}</span>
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

      <template #permissions="{ row }">
        <span v-if="!canReadPermissions" class="text-muted-foreground text-xs">
          {{ $t('page.system.roleForm.noPermissionView') }}
        </span>
        <div
          v-else-if="row.permissions.length"
          class="flex min-w-0 items-center gap-1 overflow-hidden whitespace-nowrap"
        >
          <TTag size="small" theme="primary" variant="light" class="shrink-0">
            {{
              $t('page.system.roleForm.permissionsCount', [
                row.permissions.length,
              ])
            }}
          </TTag>
          <TTag
            v-for="p in row.permissions.slice(0, 3)"
            :key="p.id"
            class="shrink-0 font-mono"
            size="small"
            theme="default"
            variant="light"
          >
            {{ p.code }}
          </TTag>
          <TTag
            v-if="row.permissions.length > 3"
            class="shrink-0"
            size="small"
            theme="default"
            variant="outline"
          >
            +{{ row.permissions.length - 3 }}
          </TTag>
        </div>
        <span v-else class="text-muted-foreground text-xs">{{
          $t('page.system.roleForm.noPermissions')
        }}</span>
      </template>

      <template #updated_at="{ row }">
        {{ formatDate(row.updated_at) }}
      </template>

      <template #actions="{ row }">
        <div class="flex items-center gap-2">
          <TButton
            v-if="canUpdate"
            size="small"
            theme="primary"
            variant="text"
            @click="openEdit(row)"
          >
            {{ $t('page.system.roleForm.edit') }}
          </TButton>
          <TPopconfirm
            v-if="canDelete"
            :content="deleteConfirmContent(row)"
            theme="danger"
            @confirm="handleDelete(row)"
          >
            <TButton size="small" theme="danger" variant="text">
              {{ $t('page.system.roleForm.delete') }}
            </TButton>
          </TPopconfirm>
        </div>
      </template>
    </TPrimaryTable>

    <TDrawer
      :close-on-overlay-click="false"
      :confirm-btn="{
        content: $t('page.system.roleForm.save'),
        loading: saving,
        theme: 'primary',
      }"
      :header="
        editing
          ? $t('page.system.roleForm.editHeader', [editing.code])
          : $t('page.system.roleForm.createHeader')
      "
      :visible="drawerVisible"
      :cancel-btn="$t('page.system.roleForm.cancel')"
      size="640px"
      @cancel="closeDrawer"
      @close="closeDrawer"
      @confirm="handleSave"
    >
      <TForm :data="form" label-align="top">
        <TFormItem name="code">
          <template #label>
            <span class="flex flex-wrap items-baseline gap-x-2">
              <span>
                {{ $t('page.system.roleForm.code')
                }}<RequiredMark v-if="!editing" />
              </span>
              <span class="text-muted-foreground text-xs font-normal">
                {{ $t('page.system.roleForm.codeHint') }}
              </span>
            </span>
          </template>
          <TInput
            v-model="form.code"
            :disabled="!!editing"
            :placeholder="$t('page.system.roleForm.codePlaceholder')"
          />
        </TFormItem>

        <TFormItem name="name">
          <template #label>
            <span>{{ $t('page.system.roleForm.name') }}<RequiredMark /></span>
          </template>
          <TInput
            v-model="form.name"
            :placeholder="$t('page.system.roleForm.namePlaceholder')"
          />
        </TFormItem>

        <TFormItem
          :label="$t('page.system.roleForm.description')"
          name="description"
        >
          <TTextarea
            v-model="form.description"
            :autosize="{ minRows: 2, maxRows: 5 }"
            :placeholder="$t('page.system.roleForm.descriptionPlaceholder')"
          />
        </TFormItem>

        <TFormItem
          :label="$t('page.system.roleForm.fieldPermissions')"
          name="permission_ids"
        >
          <div class="w-full space-y-3">
            <div class="text-muted-foreground flex items-center justify-between text-xs">
              <span>
                {{
                  $t('page.system.roleForm.selectedCount', [
                    form.permission_ids.length,
                    allPermissions.length,
                  ])
                }}
              </span>
              <TButton
                v-if="form.permission_ids.length"
                size="small"
                theme="default"
                variant="text"
                @click="form.permission_ids = []"
              >
                {{ $t('page.system.roleForm.clear') }}
              </TButton>
            </div>

            <div
              v-for="group in groupedPermissions"
              :key="group.group"
              class="bg-muted/30 rounded-md border px-3 py-2"
            >
              <div class="mb-2 flex items-center justify-between">
                <div class="flex items-center gap-2">
                  <TTag size="small" theme="primary" variant="light">
                    {{ group.group }}
                  </TTag>
                  <span class="text-muted-foreground text-xs">
                    {{
                      $t('page.system.roleForm.groupCount', [group.items.length])
                    }}
                  </span>
                </div>
                <TButton
                  size="small"
                  theme="primary"
                  variant="text"
                  @click="toggleGroup(group)"
                >
                  {{
                    isGroupFullySelected(group)
                      ? $t('page.system.roleForm.deselectAll')
                      : $t('page.system.roleForm.selectAll')
                  }}
                </TButton>
              </div>
              <TCheckboxGroup
                v-model="form.permission_ids"
                :options="
                  group.items.map((p) => ({
                    label: `${p.name} (${p.code})`,
                    value: p.id,
                  }))
                "
              />
            </div>

            <div
              v-if="!groupedPermissions.length"
              class="text-muted-foreground rounded-md border border-dashed py-6 text-center text-xs"
            >
              {{ $t('page.system.roleForm.noPermissionsAvailable') }}
            </div>
          </div>
        </TFormItem>
      </TForm>
    </TDrawer>
  </Page>
</template>
