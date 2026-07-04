<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type {
  CmsMenuRaw,
  CreateCmsMenuPayload,
  UpdateCmsMenuPayload,
} from '#/api/core/cms-menu';
import type { PermissionRaw } from '#/api/core/permission';

import { computed, onMounted, reactive, ref } from 'vue';

import { Page } from '@vben/common-ui';
import { ChevronRight } from '@vben/icons';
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
  Switch as TSwitch,
  Tag as TTag,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import {
  createCmsMenuApi,
  deleteCmsMenuApi,
  listCmsMenusApi,
  listPermissionOptionsApi,
  updateCmsMenuApi,
} from '#/api/core/cms-menu';
import RequiredMark from '#/components/required-mark/index.vue';
import { $t } from '#/locales';

defineOptions({ name: 'SystemCmsMenus' });

const loading = ref(false);
const saving = ref(false);
const drawerVisible = ref(false);
const menus = ref<CmsMenuRaw[]>([]);
const permissions = ref<PermissionRaw[]>([]);
const editingMenu = ref<CmsMenuRaw | null>(null);
const expandedIds = ref<Set<number>>(new Set());
const accessStore = useAccessStore();
const userStore = useUserStore();

interface VisibleCmsMenu extends CmsMenuRaw {
  depth: number;
}

interface CmsMenuFormState {
  access_codes: string[];
  affix_tab: boolean;
  component: string;
  enabled: boolean;
  en_title: string;
  hide_in_menu: boolean;
  icon: string;
  keep_alive: boolean;
  name: string;
  order: number;
  parent_id: number | undefined;
  path: string;
  title: string;
}

const form = reactive<CmsMenuFormState>({
  access_codes: [],
  affix_tab: false,
  component: '',
  enabled: true,
  en_title: '',
  hide_in_menu: false,
  icon: '',
  keep_alive: false,
  name: '',
  order: 0,
  parent_id: undefined,
  path: '',
  title: '',
});

const columns: PrimaryTableCol[] = [
  {
    colKey: 'title',
    minWidth: 220,
    title: $t('page.system.cmsMenuForm.columnTitle'),
  },
  {
    colKey: 'path',
    minWidth: 210,
    title: $t('page.system.cmsMenuForm.columnPath'),
  },
  {
    colKey: 'component',
    minWidth: 260,
    title: $t('page.system.cmsMenuForm.columnComponent'),
  },
  {
    colKey: 'access_codes',
    minWidth: 220,
    title: $t('page.system.cmsMenuForm.columnAccessCodes'),
  },
  {
    colKey: 'order',
    title: $t('page.system.cmsMenuForm.columnOrder'),
    width: 80,
  },
  {
    colKey: 'enabled',
    title: $t('page.system.cmsMenuForm.columnStatus'),
    width: 90,
  },
  {
    colKey: 'hide_in_menu',
    title: $t('page.system.cmsMenuForm.columnMenu'),
    width: 90,
  },
  {
    colKey: 'actions',
    title: $t('page.system.cmsMenuForm.columnActions'),
    width: 100,
  },
];

const permissionOptions = computed(() =>
  permissions.value.map((item) => ({
    label: `${item.name} (${item.code})`,
    value: item.code,
  })),
);

const canUpdate = computed(
  () =>
    accessStore.accessCodes.includes('cms_menu:update') ||
    userStore.userRoles.includes('super'),
);
const canCreate = computed(
  () =>
    accessStore.accessCodes.includes('cms_menu:create') ||
    userStore.userRoles.includes('super'),
);
const canDelete = computed(
  () =>
    accessStore.accessCodes.includes('cms_menu:delete') ||
    userStore.userRoles.includes('super'),
);

const parentOptions = computed(() => {
  const rows: { label: string; value: number }[] = [];

  function walk(list: CmsMenuRaw[], depth: number) {
    for (const item of list) {
      if (item.id !== editingMenu.value?.id) {
        rows.push({
          label: `${'  '.repeat(depth)}${item.title} (${item.name})`,
          value: item.id,
        });
      }
      if (item.children.length > 0) walk(item.children, depth + 1);
    }
  }

  walk(menus.value, 0);
  return rows;
});

const visibleMenus = computed(() => {
  const rows: VisibleCmsMenu[] = [];

  function walk(list: CmsMenuRaw[], depth: number) {
    for (const item of list) {
      rows.push({ ...item, depth });
      if (expandedIds.value.has(item.id) && item.children.length > 0) {
        walk(item.children, depth + 1);
      }
    }
  }

  walk(menus.value, 0);
  return rows;
});

function hasChildren(row: CmsMenuRaw) {
  return row.children.length > 0;
}

function isExpanded(row: CmsMenuRaw) {
  return expandedIds.value.has(row.id);
}

function toggleExpand(row: CmsMenuRaw) {
  if (!hasChildren(row)) return;
  const next = new Set(expandedIds.value);
  if (next.has(row.id)) {
    next.delete(row.id);
  } else {
    next.add(row.id);
  }
  expandedIds.value = next;
}

function resetForm(row?: CmsMenuRaw) {
  form.access_codes = row ? [...row.access_codes] : [];
  form.affix_tab = row?.affix_tab ?? false;
  form.component = row?.component ?? '';
  form.enabled = row?.enabled ?? true;
  form.en_title = row?.en_title ?? '';
  form.hide_in_menu = row?.hide_in_menu ?? false;
  form.icon = row?.icon ?? '';
  form.keep_alive = row?.keep_alive ?? false;
  form.name = row?.name ?? '';
  form.order = row?.order ?? 0;
  form.parent_id = row?.parent_id ?? undefined;
  form.path = row?.path ?? '';
  form.title = row?.title ?? '';
}

async function load() {
  loading.value = true;
  try {
    const [menuRows, permissionRows] = await Promise.all([
      listCmsMenusApi(),
      listPermissionOptionsApi(),
    ]);
    menus.value = menuRows;
    permissions.value = permissionRows;
    expandedIds.value = new Set(menuRows.map((item) => item.id));
  } finally {
    loading.value = false;
  }
}

function openEdit(row: CmsMenuRaw) {
  editingMenu.value = row;
  resetForm(row);
  drawerVisible.value = true;
}

function openCreate() {
  editingMenu.value = null;
  resetForm();
  drawerVisible.value = true;
}

function closeDrawer() {
  drawerVisible.value = false;
}

async function handleSave() {
  if (!form.name?.trim()) {
    message.warning($t('page.system.cmsMenuForm.nameRequired'));
    return;
  }
  if (!form.path?.trim()) {
    message.warning($t('page.system.cmsMenuForm.pathRequired'));
    return;
  }
  if (!form.title?.trim()) {
    message.warning($t('page.system.cmsMenuForm.titleRequired'));
    return;
  }

  saving.value = true;
  try {
    const basePayload = {
      access_codes: form.access_codes ?? [],
      affix_tab: !!form.affix_tab,
      component: form.component?.trim() || null,
      enabled: !!form.enabled,
      en_title: form.en_title?.trim() || null,
      hide_in_menu: !!form.hide_in_menu,
      icon: form.icon?.trim() || null,
      keep_alive: !!form.keep_alive,
      name: form.name.trim(),
      order: Number(form.order ?? 0),
      parent_id: form.parent_id ?? null,
      path: form.path.trim(),
      title: form.title.trim(),
    };
    if (editingMenu.value) {
      await updateCmsMenuApi(editingMenu.value.id, basePayload as UpdateCmsMenuPayload);
      message.success($t('page.system.cmsMenuForm.saveSuccess'));
    } else {
      await createCmsMenuApi(basePayload as CreateCmsMenuPayload);
      message.success($t('page.system.cmsMenuForm.createSuccess'));
    }
    drawerVisible.value = false;
    await load();
  } finally {
    saving.value = false;
  }
}

async function handleDelete(row: CmsMenuRaw) {
  await deleteCmsMenuApi(row.id);
  message.success($t('page.system.cmsMenuForm.deleteSuccess'));
  await load();
}

onMounted(load);
</script>

<template>
  <Page :title="$t('page.system.cmsMenus')">
    <div class="mb-3 flex items-center justify-end gap-3">
      <TButton theme="primary" variant="outline" @click="load">{{
        $t('page.system.cmsMenuForm.reload')
      }}</TButton>
      <TButton v-if="canCreate" theme="primary" @click="openCreate">
        {{ $t('page.system.cmsMenuForm.create') }}
      </TButton>
    </div>

    <TPrimaryTable
      :columns="columns"
      :data="visibleMenus"
      :loading="loading"
      row-key="id"
    >
      <template #title="{ row }">
        <div class="flex min-w-0 items-center gap-2">
          <span
            class="inline-block shrink-0"
            :style="{ width: `${row.depth * 20}px` }"
          />
          <button
            v-if="hasChildren(row)"
            :class="{ 'rotate-90': isExpanded(row) }"
            class="hover:bg-muted inline-flex size-7 shrink-0 items-center justify-center rounded transition-colors"
            type="button"
            @click.stop="toggleExpand(row)"
          >
            <ChevronRight class="size-4 transition-transform" />
          </button>
          <span v-else class="inline-block size-7 shrink-0" />
          <div class="flex min-w-0 flex-col gap-1">
            <span class="truncate font-medium">{{ row.title }}</span>
            <span class="text-muted-foreground truncate text-xs">
              {{ row.en_title ? `${row.name} · ${row.en_title}` : row.name }}
            </span>
          </div>
        </div>
      </template>

      <template #component="{ row }">
        <span v-if="row.component" class="font-mono text-xs">
          {{ row.component }}
        </span>
        <span v-else class="text-muted-foreground text-xs">{{
          $t('page.system.cmsMenuForm.directory')
        }}</span>
      </template>

      <template #access_codes="{ row }">
        <div v-if="row.access_codes.length" class="flex flex-wrap gap-1">
          <TTag
            v-for="code in row.access_codes"
            :key="code"
            size="small"
            theme="primary"
            variant="light"
          >
            {{ code }}
          </TTag>
        </div>
        <span v-else class="text-muted-foreground text-xs">{{
          $t('page.system.cmsMenuForm.public')
        }}</span>
      </template>

      <template #enabled="{ row }">
        <TTag v-if="row.enabled" theme="success" variant="light">{{
          $t('page.system.cmsMenuForm.enabled')
        }}</TTag>
        <TTag v-else theme="danger" variant="light">{{
          $t('page.system.cmsMenuForm.disabled')
        }}</TTag>
      </template>

      <template #hide_in_menu="{ row }">
        <TTag v-if="row.hide_in_menu" theme="warning" variant="light">
          {{ $t('page.system.cmsMenuForm.hidden') }}
        </TTag>
        <TTag v-else theme="default" variant="light">{{
          $t('page.system.cmsMenuForm.shown')
        }}</TTag>
      </template>

      <template #actions="{ row }">
        <TButton
          :disabled="!canUpdate"
          size="small"
          theme="primary"
          variant="text"
          @click="openEdit(row)"
        >
          {{ $t('page.system.cmsMenuForm.edit') }}
        </TButton>
        <TPopconfirm
          v-if="canDelete"
          :content="$t('page.system.cmsMenuForm.deleteConfirm', [row.title])"
          theme="danger"
          @confirm="handleDelete(row)"
        >
          <TButton size="small" theme="danger" variant="text">
            {{ $t('page.system.cmsMenuForm.delete') }}
          </TButton>
        </TPopconfirm>
      </template>
    </TPrimaryTable>

    <TDrawer
      :close-on-overlay-click="false"
      :confirm-btn="{
        content: $t('page.system.cmsMenuForm.save'),
        loading: saving,
        theme: 'primary',
      }"
      :header="
        editingMenu
          ? $t('page.system.cmsMenuForm.editHeader', [editingMenu.title])
          : $t('page.system.cmsMenuForm.createHeader')
      "
      :visible="drawerVisible"
      :cancel-btn="$t('page.system.cmsMenuForm.cancel')"
      size="520px"
      @cancel="closeDrawer"
      @close="closeDrawer"
      @confirm="handleSave"
    >
      <TForm :data="form" label-align="top">
        <TFormItem :label="$t('page.system.cmsMenuForm.fieldParent')" name="parent_id">
          <TSelect
            v-model="form.parent_id"
            :options="parentOptions"
            clearable
            filterable
            :placeholder="$t('page.system.cmsMenuForm.parentPlaceholder')"
          />
        </TFormItem>

        <TFormItem name="name">
          <template #label>
            <span>{{ $t('page.system.cmsMenuForm.fieldName') }}<RequiredMark /></span>
          </template>
          <TInput
            v-model="form.name"
            :placeholder="$t('page.system.cmsMenuForm.namePlaceholder')"
          />
        </TFormItem>

        <TFormItem name="path">
          <template #label>
            <span>{{ $t('page.system.cmsMenuForm.fieldPath') }}<RequiredMark /></span>
          </template>
          <TInput
            v-model="form.path"
            :placeholder="$t('page.system.cmsMenuForm.pathPlaceholder')"
          />
        </TFormItem>

        <TFormItem
          :label="$t('page.system.cmsMenuForm.fieldComponent')"
          name="component"
        >
          <TInput
            v-model="form.component"
            :placeholder="$t('page.system.cmsMenuForm.componentPlaceholder')"
          />
        </TFormItem>

        <TFormItem name="title">
          <template #label>
            <span>{{ $t('page.system.cmsMenuForm.fieldTitle')
            }}<RequiredMark /></span>
          </template>
          <TInput
            v-model="form.title"
            :placeholder="$t('page.system.cmsMenuForm.titlePlaceholder')"
          />
        </TFormItem>

        <TFormItem
          :label="$t('page.system.cmsMenuForm.fieldEnTitle')"
          name="en_title"
        >
          <TInput
            v-model="form.en_title"
            :placeholder="$t('page.system.cmsMenuForm.enTitlePlaceholder')"
          />
        </TFormItem>

        <TFormItem :label="$t('page.system.cmsMenuForm.fieldIcon')" name="icon">
          <TInput
            v-model="form.icon"
            :placeholder="$t('page.system.cmsMenuForm.iconPlaceholder')"
          />
        </TFormItem>

        <TFormItem
          :label="$t('page.system.cmsMenuForm.fieldOrder')"
          name="order"
        >
          <TInputNumber v-model="form.order" class="w-full" />
        </TFormItem>

        <TFormItem
          :label="$t('page.system.cmsMenuForm.fieldAccessCodes')"
          name="access_codes"
        >
          <TSelect
            v-model="form.access_codes"
            :options="permissionOptions"
            clearable
            filterable
            multiple
            :placeholder="$t('page.system.cmsMenuForm.accessCodesPlaceholder')"
          />
        </TFormItem>

        <div class="grid grid-cols-2 gap-4">
          <TFormItem
            :label="$t('page.system.cmsMenuForm.fieldEnabled')"
            name="enabled"
          >
            <TSwitch v-model="form.enabled" />
          </TFormItem>
          <TFormItem
            :label="$t('page.system.cmsMenuForm.fieldHideInMenu')"
            name="hide_in_menu"
          >
            <TSwitch v-model="form.hide_in_menu" />
          </TFormItem>
          <TFormItem
            :label="$t('page.system.cmsMenuForm.fieldAffixTab')"
            name="affix_tab"
          >
            <TSwitch v-model="form.affix_tab" />
          </TFormItem>
          <TFormItem
            :label="$t('page.system.cmsMenuForm.fieldKeepAlive')"
            name="keep_alive"
          >
            <TSwitch v-model="form.keep_alive" />
          </TFormItem>
        </div>

        <div
          v-if="editingMenu"
          class="bg-muted mt-2 space-y-2 rounded-md px-3 py-2 text-xs"
        >
          <div>
            <span class="text-muted-foreground">{{
              $t('page.system.cmsMenuForm.infoName')
            }}：</span>
            <span class="font-mono">{{ editingMenu.name }}</span>
          </div>
          <div>
            <span class="text-muted-foreground">{{
              $t('page.system.cmsMenuForm.infoPath')
            }}：</span>
            <span class="font-mono">{{ editingMenu.path }}</span>
          </div>
          <div>
            <span class="text-muted-foreground">{{
              $t('page.system.cmsMenuForm.infoComponent')
            }}：</span>
            <span class="font-mono">{{
              editingMenu.component || $t('page.system.cmsMenuForm.directory')
            }}</span>
          </div>
        </div>
      </TForm>
    </TDrawer>
  </Page>
</template>
