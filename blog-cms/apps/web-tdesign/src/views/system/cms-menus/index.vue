<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type {
  CmsMenuRaw,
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
  PrimaryTable as TPrimaryTable,
  Select as TSelect,
  Switch as TSwitch,
  Tag as TTag,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import {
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
  enabled: boolean;
  hide_in_menu: boolean;
  icon: string;
  keep_alive: boolean;
  order: number;
  title: string;
}

const form = reactive<CmsMenuFormState>({
  access_codes: [],
  affix_tab: false,
  enabled: true,
  hide_in_menu: false,
  icon: '',
  keep_alive: false,
  order: 0,
  title: '',
});

const columns: PrimaryTableCol[] = [
  { colKey: 'title', minWidth: 220, title: '菜单标题' },
  { colKey: 'path', minWidth: 210, title: '路由路径' },
  { colKey: 'component', minWidth: 260, title: '组件' },
  { colKey: 'access_codes', minWidth: 220, title: '访问权限' },
  { colKey: 'order', title: '排序', width: 80 },
  { colKey: 'enabled', title: '状态', width: 90 },
  { colKey: 'hide_in_menu', title: '菜单', width: 90 },
  { colKey: 'actions', title: '操作', width: 100 },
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

function resetForm(row: CmsMenuRaw) {
  form.access_codes = [...row.access_codes];
  form.affix_tab = row.affix_tab;
  form.enabled = row.enabled;
  form.hide_in_menu = row.hide_in_menu;
  form.icon = row.icon ?? '';
  form.keep_alive = row.keep_alive;
  form.order = row.order;
  form.title = row.title;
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

function closeDrawer() {
  drawerVisible.value = false;
}

async function handleSave() {
  if (!editingMenu.value) return;
  if (!form.title?.trim()) {
    message.warning('请输入菜单标题');
    return;
  }

  saving.value = true;
  try {
    const payload: UpdateCmsMenuPayload = {
      access_codes: form.access_codes ?? [],
      affix_tab: !!form.affix_tab,
      enabled: !!form.enabled,
      hide_in_menu: !!form.hide_in_menu,
      icon: form.icon?.trim() || null,
      keep_alive: !!form.keep_alive,
      order: Number(form.order ?? 0),
      title: form.title.trim(),
    };
    await updateCmsMenuApi(editingMenu.value.id, payload);
    message.success('路由配置已保存');
    drawerVisible.value = false;
    await load();
  } finally {
    saving.value = false;
  }
}

onMounted(load);
</script>

<template>
  <Page :title="$t('page.system.cmsMenus')" description="">
    <div class="mb-3 flex items-center justify-end gap-3">
      <TButton theme="primary" variant="outline" @click="load">刷新</TButton>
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
              {{ row.name }}
            </span>
          </div>
        </div>
      </template>

      <template #component="{ row }">
        <span v-if="row.component" class="font-mono text-xs">
          {{ row.component }}
        </span>
        <span v-else class="text-muted-foreground text-xs">目录</span>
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
        <span v-else class="text-muted-foreground text-xs">公开</span>
      </template>

      <template #enabled="{ row }">
        <TTag v-if="row.enabled" theme="success" variant="light">启用</TTag>
        <TTag v-else theme="danger" variant="light">停用</TTag>
      </template>

      <template #hide_in_menu="{ row }">
        <TTag v-if="row.hide_in_menu" theme="warning" variant="light">
          隐藏
        </TTag>
        <TTag v-else theme="default" variant="light">显示</TTag>
      </template>

      <template #actions="{ row }">
        <TButton
          :disabled="!canUpdate"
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
      :header="editingMenu ? `编辑路由：${editingMenu.title}` : '编辑路由'"
      :visible="drawerVisible"
      cancel-btn="取消"
      size="520px"
      @cancel="closeDrawer"
      @close="closeDrawer"
      @confirm="handleSave"
    >
      <TForm :data="form" label-align="top">
        <TFormItem name="title">
          <template #label>
            <span>菜单标题<RequiredMark /></span>
          </template>
          <TInput v-model="form.title" placeholder="请输入菜单标题" />
        </TFormItem>

        <TFormItem label="图标" name="icon">
          <TInput
            v-model="form.icon"
            placeholder="例如 lucide:route，可留空"
          />
        </TFormItem>

        <TFormItem label="排序" name="order">
          <TInputNumber v-model="form.order" class="w-full" />
        </TFormItem>

        <TFormItem label="访问权限" name="access_codes">
          <TSelect
            v-model="form.access_codes"
            :options="permissionOptions"
            clearable
            filterable
            multiple
            placeholder="不选择表示公开路由"
          />
        </TFormItem>

        <div class="grid grid-cols-2 gap-4">
          <TFormItem label="启用路由" name="enabled">
            <TSwitch v-model="form.enabled" />
          </TFormItem>
          <TFormItem label="菜单中隐藏" name="hide_in_menu">
            <TSwitch v-model="form.hide_in_menu" />
          </TFormItem>
          <TFormItem label="固定标签页" name="affix_tab">
            <TSwitch v-model="form.affix_tab" />
          </TFormItem>
          <TFormItem label="页面缓存" name="keep_alive">
            <TSwitch v-model="form.keep_alive" />
          </TFormItem>
        </div>

        <div
          v-if="editingMenu"
          class="bg-muted mt-2 space-y-2 rounded-md px-3 py-2 text-xs"
        >
          <div>
            <span class="text-muted-foreground">路由名：</span>
            <span class="font-mono">{{ editingMenu.name }}</span>
          </div>
          <div>
            <span class="text-muted-foreground">路径：</span>
            <span class="font-mono">{{ editingMenu.path }}</span>
          </div>
          <div>
            <span class="text-muted-foreground">组件：</span>
            <span class="font-mono">{{ editingMenu.component || '目录' }}</span>
          </div>
        </div>
      </TForm>
    </TDrawer>
  </Page>
</template>
