<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type { RoleRaw } from '#/api/core/role';
import type {
  AssignUserRolesPayload,
  CreateUserPayload,
  UpdateUserPayload,
  UserRaw,
} from '#/api/core/user';

import { computed, onMounted, reactive, ref } from 'vue';

import { Page, VbenAvatar } from '@vben/common-ui';
import { preferences } from '@vben/preferences';
import { useAccessStore, useUserStore } from '@vben/stores';

import {
  Button as TButton,
  Dialog as TDialog,
  Drawer as TDrawer,
  Form as TForm,
  FormItem as TFormItem,
  Input as TInput,
  PrimaryTable as TPrimaryTable,
  Select as TSelect,
  Switch as TSwitch,
  Tag as TTag,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import { listRolesApi } from '#/api/core/role';
import {
  assignUserRolesApi,
  createUserApi,
  deleteUserApi,
  listUsersApi,
  resetUserPasswordApi,
  updateUserApi,
  uploadMediaApi,
} from '#/api/core/user';
import RequiredMark from '#/components/required-mark/index.vue';
import { $t } from '#/locales';

defineOptions({ name: 'SystemUsers' });

const accessStore = useAccessStore();
const userStore = useUserStore();

const loading = ref(false);
const saving = ref(false);
const resetting = ref(false);
const deleting = ref(false);
const uploading = ref(false);

const users = ref<UserRaw[]>([]);
const allRoles = ref<RoleRaw[]>([]);

const page = ref(1);
const size = ref(20);
const total = ref(0);
const keyword = ref('');
const statusFilter = ref<'disabled' | 'normal' | undefined>(undefined);

const drawerVisible = ref(false);
const resetModalVisible = ref(false);
const deleteModalVisible = ref(false);
const editing = ref<null | UserRaw>(null);
const resetTarget = ref<null | UserRaw>(null);
const deleteTarget = ref<null | UserRaw>(null);
const deleteConfirmInput = ref('');
const fileInputRef = ref<HTMLInputElement | null>(null);

interface UserFormState {
  avatar: string;
  email: string;
  is_super: boolean;
  nickname: string;
  password: string;
  role_ids: number[];
  status: 'disabled' | 'normal';
  username: string;
}

const form = reactive<UserFormState>({
  avatar: '',
  email: '',
  is_super: false,
  nickname: '',
  password: '',
  role_ids: [],
  status: 'normal',
  username: '',
});

const resetForm = reactive({
  confirm_password: '',
  new_password: '',
});

const originalRoleIds = ref<number[]>([]);

const isSuper = computed(() => userStore.userRoles.includes('super'));

const canCreate = computed(
  () => accessStore.accessCodes.includes('user:create') || isSuper.value,
);
const canUpdate = computed(
  () => accessStore.accessCodes.includes('user:update') || isSuper.value,
);
const canDelete = computed(
  () => accessStore.accessCodes.includes('user:delete') || isSuper.value,
);

const canConfirmDelete = computed(
  () =>
    !!deleteTarget.value &&
    deleteConfirmInput.value.trim() === deleteTarget.value.username,
);

const currentUserId = computed(() => {
  const raw = userStore.userInfo?.userId;
  return raw ? Number(raw) : Number.NaN;
});
function isSelf(row: UserRaw): boolean {
  return row.id === currentUserId.value;
}

const statusOptions = [
  { label: '正常', value: 'normal' },
  { label: '已禁用', value: 'disabled' },
];

const statusFilterOptions = [
  { label: '全部状态', value: '' },
  ...statusOptions,
];

const roleOptions = computed(() =>
  allRoles.value.map((r) => ({
    label: `${r.name} (${r.code})`,
    value: r.id,
  })),
);

function formatDate(value: null | string): string {
  if (!value) return '—';
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? value : d.toLocaleString();
}

const columns: PrimaryTableCol[] = [
  { colKey: 'avatar', title: '头像', width: 80 },
  { colKey: 'username', minWidth: 140, title: '用户名' },
  { colKey: 'nickname', minWidth: 120, title: '昵称' },
  { colKey: 'email', minWidth: 180, title: '邮箱' },
  { colKey: 'roles', minWidth: 200, title: '角色' },
  { colKey: 'status', title: '状态', width: 100 },
  { colKey: 'is_super', title: '超管', width: 80 },
  { colKey: 'last_login_at', title: '最近登录', width: 170 },
  { colKey: 'actions', fixed: 'right', title: '操作', width: 220 },
];

function resetFormState(row?: UserRaw) {
  form.username = row?.username ?? '';
  form.password = '';
  form.email = row?.email ?? '';
  form.nickname = row?.nickname ?? '';
  form.avatar = row?.avatar ?? '';
  form.is_super = row?.is_super ?? false;
  form.status =
    (row?.status as 'disabled' | 'normal' | undefined) ?? 'normal';
  form.role_ids = row ? row.roles.map((r) => r.id) : [];
  originalRoleIds.value = [...form.role_ids];
}

async function load() {
  loading.value = true;
  try {
    const [usersRes, roleRows] = await Promise.all([
      listUsersApi({
        keyword: keyword.value.trim() || undefined,
        page: page.value,
        size: size.value,
        status: statusFilter.value,
      }),
      allRoles.value.length ? Promise.resolve(allRoles.value) : listRolesApi(),
    ]);
    users.value = usersRes.items;
    total.value = usersRes.total;
    if (!allRoles.value.length) allRoles.value = roleRows;
  } finally {
    loading.value = false;
  }
}

async function refresh() {
  // 强制重新拉取角色列表
  allRoles.value = [];
  await load();
}

function openCreate() {
  editing.value = null;
  resetFormState();
  drawerVisible.value = true;
}

function openEdit(row: UserRaw) {
  editing.value = row;
  resetFormState(row);
  drawerVisible.value = true;
}

function closeDrawer() {
  drawerVisible.value = false;
}

function validateForm(): boolean {
  if (!editing.value) {
    const username = form.username.trim();
    if (username.length < 3 || username.length > 64) {
      message.warning('用户名长度需在 3–64 字符之间');
      return false;
    }
    if (form.password.length < 6 || form.password.length > 128) {
      message.warning('密码长度需在 6–128 字符之间');
      return false;
    }
  }
  const email = form.email.trim();
  if (email && !/^.+@.+\..+$/.test(email)) {
    message.warning('邮箱格式不合法');
    return false;
  }
  return true;
}

function arraysEqual(a: number[], b: number[]): boolean {
  if (a.length !== b.length) return false;
  const sortedA = [...a].sort((x, y) => x - y);
  const sortedB = [...b].sort((x, y) => x - y);
  return sortedA.every((v, i) => v === sortedB[i]);
}

async function handleSave() {
  if (!validateForm()) return;
  saving.value = true;
  try {
    const email = form.email.trim() || null;
    const nickname = form.nickname.trim() || null;
    const avatar = form.avatar.trim() || null;

    if (editing.value) {
      const patch: UpdateUserPayload = {
        avatar,
        email,
        nickname,
        status: form.status,
      };
      // is_super 只在当前操作者本身是 super 时才能修改
      if (isSuper.value) patch.is_super = form.is_super;
      await updateUserApi(editing.value.id, patch);

      if (!arraysEqual(form.role_ids, originalRoleIds.value)) {
        const rolePayload: AssignUserRolesPayload = {
          role_ids: [...form.role_ids],
        };
        await assignUserRolesApi(editing.value.id, rolePayload);
      }
      message.success('用户已更新');
    } else {
      const payload: CreateUserPayload = {
        avatar,
        email,
        is_super: isSuper.value ? form.is_super : false,
        nickname,
        password: form.password,
        role_ids: [...form.role_ids],
        username: form.username.trim(),
      };
      await createUserApi(payload);
      message.success('用户已创建');
    }
    drawerVisible.value = false;
    // 清掉密码字段，避免组件复用导致残留
    form.password = '';
    await load();
  } finally {
    saving.value = false;
  }
}

function openReset(row: UserRaw) {
  resetTarget.value = row;
  resetForm.new_password = '';
  resetForm.confirm_password = '';
  resetModalVisible.value = true;
}

function closeReset() {
  resetModalVisible.value = false;
  resetTarget.value = null;
  resetForm.new_password = '';
  resetForm.confirm_password = '';
}

async function handleReset() {
  if (!resetTarget.value) return;
  if (
    resetForm.new_password.length < 6 ||
    resetForm.new_password.length > 128
  ) {
    message.warning('新密码长度需在 6–128 字符之间');
    return;
  }
  if (resetForm.new_password !== resetForm.confirm_password) {
    message.warning('两次输入的密码不一致');
    return;
  }
  resetting.value = true;
  try {
    await resetUserPasswordApi(resetTarget.value.id, {
      new_password: resetForm.new_password,
    });
    message.success('密码已重置，请通过线下渠道告知该用户');
    closeReset();
  } finally {
    resetting.value = false;
  }
}

async function handleDelete() {
  if (!deleteTarget.value) return;
  if (!canConfirmDelete.value) {
    message.warning('请输入正确的用户名以确认删除');
    return;
  }
  deleting.value = true;
  try {
    await deleteUserApi(deleteTarget.value.id);
    message.success('用户已删除');
    deleteModalVisible.value = false;
    deleteTarget.value = null;
    deleteConfirmInput.value = '';
    if (users.value.length === 1 && page.value > 1) {
      page.value -= 1;
    }
    await load();
  } finally {
    deleting.value = false;
  }
}

function openDelete(row: UserRaw) {
  deleteTarget.value = row;
  deleteConfirmInput.value = '';
  deleteModalVisible.value = true;
}

function closeDelete() {
  if (deleting.value) return;
  deleteModalVisible.value = false;
  deleteTarget.value = null;
  deleteConfirmInput.value = '';
}

function handlePageChange(info: { current: number; pageSize: number }) {
  page.value = info.current;
  size.value = info.pageSize;
  load();
}

function handleSearch() {
  page.value = 1;
  load();
}

function handleStatusFilterChange(value: unknown) {
  const v = (value as string) || '';
  statusFilter.value =
    v === 'normal' || v === 'disabled' ? (v as 'disabled' | 'normal') : undefined;
  page.value = 1;
  load();
}

function pickAvatar() {
  if (uploading.value) return;
  fileInputRef.value?.click();
}

async function onAvatarChosen(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = '';
  if (!file) return;

  if (!/^image\/(png|jpe?g|webp|gif)$/i.test(file.type)) {
    message.error('仅支持 PNG / JPEG / WebP / GIF');
    return;
  }
  if (file.size > 5 * 1024 * 1024) {
    message.error('图片不能超过 5MB');
    return;
  }

  uploading.value = true;
  try {
    const { url } = await uploadMediaApi(file);
    form.avatar = url;
    message.success('头像已上传');
  } catch (error: any) {
    const detail =
      error?.response?.data?.err ??
      error?.response?.data?.msg ??
      error?.response?.data?.detail ??
      error?.err ??
      error?.msg ??
      error?.detail ??
      error?.message ??
      '头像上传失败';
    message.error(String(detail));
  } finally {
    uploading.value = false;
  }
}

onMounted(load);
</script>

<template>
  <Page :title="$t('page.system.users')" description="">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <TInput
          v-model="keyword"
          class="w-52"
          clearable
          placeholder="搜索用户名 / 昵称 / 邮箱"
          @clear="handleSearch"
          @enter="handleSearch"
        />
        <TSelect
          :options="statusFilterOptions"
          :value="statusFilter ?? ''"
          class="w-28"
          @change="handleStatusFilterChange"
        />
        <TButton theme="primary" variant="outline" @click="handleSearch">
          搜索
        </TButton>
      </div>
      <div class="flex items-center gap-2">
        <TButton theme="primary" variant="outline" @click="refresh">
          刷新
        </TButton>
        <TButton v-if="canCreate" theme="primary" @click="openCreate">
          新建用户
        </TButton>
      </div>
    </div>

    <TPrimaryTable
      :columns="columns"
      :data="users"
      :loading="loading"
      :pagination="{
        current: page,
        pageSize: size,
        showJumper: true,
        showPageSize: true,
        total,
      }"
      row-key="id"
      @page-change="handlePageChange"
    >
      <template #avatar="{ row }">
        <VbenAvatar
          :src="row.avatar || preferences.app.defaultAvatar"
          class="size-9"
        />
      </template>

      <template #username="{ row }">
        <span class="font-mono text-sm">{{ row.username }}</span>
      </template>

      <template #nickname="{ row }">
        <span v-if="row.nickname">{{ row.nickname }}</span>
        <span v-else class="text-muted-foreground text-xs">—</span>
      </template>

      <template #email="{ row }">
        <span v-if="row.email" class="text-sm">{{ row.email }}</span>
        <span v-else class="text-muted-foreground text-xs">—</span>
      </template>

      <template #roles="{ row }">
        <div
          v-if="row.roles.length"
          class="flex min-w-0 items-center gap-1 overflow-hidden whitespace-nowrap"
        >
          <TTag
            v-for="r in row.roles.slice(0, 3)"
            :key="r.id"
            class="shrink-0"
            size="small"
            theme="primary"
            variant="light"
          >
            {{ r.name }}
          </TTag>
          <TTag
            v-if="row.roles.length > 3"
            class="shrink-0"
            size="small"
            theme="default"
            variant="outline"
          >
            +{{ row.roles.length - 3 }}
          </TTag>
        </div>
        <span v-else class="text-muted-foreground text-xs">无角色</span>
      </template>

      <template #status="{ row }">
        <TTag
          :theme="row.status === 'normal' ? 'success' : 'danger'"
          variant="light"
        >
          {{ row.status === 'normal' ? '正常' : '已禁用' }}
        </TTag>
      </template>

      <template #is_super="{ row }">
        <TTag v-if="row.is_super" size="small" theme="primary" variant="dark">
          超管
        </TTag>
        <span v-else class="text-muted-foreground text-xs">—</span>
      </template>

      <template #last_login_at="{ row }">
        <span class="text-sm">{{ formatDate(row.last_login_at) }}</span>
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
            编辑
          </TButton>
          <TButton
            v-if="canUpdate && !isSelf(row)"
            size="small"
            theme="warning"
            variant="text"
            @click="openReset(row)"
          >
            重置密码
          </TButton>
          <TButton
            v-if="canDelete && !isSelf(row)"
            size="small"
            theme="danger"
            variant="text"
            @click="openDelete(row)"
          >
            删除
          </TButton>
        </div>
      </template>
    </TPrimaryTable>

    <TDrawer
      :close-on-overlay-click="false"
      :confirm-btn="{ content: '保存', loading: saving, theme: 'primary' }"
      :header="editing ? `编辑用户：${editing.username}` : '新建用户'"
      :visible="drawerVisible"
      cancel-btn="取消"
      size="640px"
      @cancel="closeDrawer"
      @close="closeDrawer"
      @confirm="handleSave"
    >
      <TForm :data="form" label-align="top">
        <TFormItem label="头像" name="avatar">
          <div class="flex items-center gap-4">
            <div
              :class="{ 'pointer-events-none opacity-60': uploading }"
              class="group relative cursor-pointer"
              @click="pickAvatar"
            >
              <VbenAvatar
                :src="form.avatar || preferences.app.defaultAvatar"
                class="size-16"
              />
              <div
                class="absolute inset-0 flex items-center justify-center rounded-full bg-black/45 text-xs text-white opacity-0 transition-opacity group-hover:opacity-100"
              >
                {{ uploading ? '上传中…' : '更换' }}
              </div>
            </div>
            <div class="text-muted-foreground text-xs">
              <div>支持 PNG / JPEG / WebP / GIF，5MB 以内</div>
              <div>点击头像选择新图片，上传后立即生效在表单中</div>
            </div>
            <input
              ref="fileInputRef"
              accept="image/png,image/jpeg,image/webp,image/gif"
              class="hidden"
              type="file"
              @change="onAvatarChosen"
            />
          </div>
        </TFormItem>

        <TFormItem name="username">
          <template #label>
            <span class="flex flex-wrap items-baseline gap-x-2">
              <span>
                用户名<RequiredMark v-if="!editing" />
              </span>
              <span class="text-muted-foreground text-xs font-normal">
                3–64 字符，新建后不可在此页修改。
              </span>
            </span>
          </template>
          <TInput
            v-model="form.username"
            :disabled="!!editing"
            placeholder="登录名"
          />
        </TFormItem>

        <TFormItem v-if="!editing" name="password">
          <template #label>
            <span class="flex flex-wrap items-baseline gap-x-2">
              <span>
                初始密码<RequiredMark />
              </span>
              <span class="text-muted-foreground text-xs font-normal">
                6–128 字符。仅在创建时设置，后续请通过「重置密码」修改。
              </span>
            </span>
          </template>
          <TInput
            v-model="form.password"
            autocomplete="new-password"
            placeholder="请输入初始密码"
            type="password"
          />
        </TFormItem>

        <TFormItem label="昵称" name="nickname">
          <TInput v-model="form.nickname" placeholder="可留空" />
        </TFormItem>

        <TFormItem label="邮箱" name="email">
          <TInput v-model="form.email" placeholder="可留空" />
        </TFormItem>

        <TFormItem label="角色" name="role_ids">
          <TSelect
            v-model="form.role_ids"
            :options="roleOptions"
            clearable
            filterable
            multiple
            placeholder="可分配多个角色"
          />
        </TFormItem>

        <TFormItem v-if="editing" label="状态" name="status">
          <TSelect v-model="form.status" :options="statusOptions" />
        </TFormItem>

        <TFormItem v-if="isSuper" name="is_super">
          <template #label>
            <span class="flex flex-wrap items-baseline gap-x-2">
              <span>超级管理员</span>
              <span class="text-muted-foreground text-xs font-normal">
                超管绕过权限码校验，请谨慎授予。
              </span>
            </span>
          </template>
          <TSwitch v-model="form.is_super" />
        </TFormItem>
      </TForm>
    </TDrawer>

    <TDialog
      :close-on-overlay-click="false"
      :confirm-btn="{ content: '确认重置', loading: resetting, theme: 'danger' }"
      :header="resetTarget ? `重置密码：${resetTarget.username}` : '重置密码'"
      :visible="resetModalVisible"
      cancel-btn="取消"
      width="420px"
      @cancel="closeReset"
      @close="closeReset"
      @confirm="handleReset"
    >
      <div
        class="bg-muted/40 text-muted-foreground mb-4 rounded-md border px-3 py-2 text-xs"
      >
        新密码不会回显或保存在浏览器；请通过线下渠道告知该用户。
      </div>
      <TForm :data="resetForm" label-align="top">
        <TFormItem name="new_password">
          <template #label>
            <span>新密码<RequiredMark /></span>
          </template>
          <TInput
            v-model="resetForm.new_password"
            autocomplete="new-password"
            placeholder="6–128 字符"
            type="password"
          />
        </TFormItem>
        <TFormItem name="confirm_password">
          <template #label>
            <span>确认新密码<RequiredMark /></span>
          </template>
          <TInput
            v-model="resetForm.confirm_password"
            autocomplete="new-password"
            placeholder="再次输入新密码"
            type="password"
          />
        </TFormItem>
      </TForm>
    </TDialog>

    <TDialog
      :close-on-overlay-click="false"
      :confirm-btn="{
        content: '确认删除',
        disabled: !canConfirmDelete,
        loading: deleting,
        theme: 'danger',
      }"
      :header="
        deleteTarget ? `删除用户：${deleteTarget.username}` : '删除用户'
      "
      :visible="deleteModalVisible"
      cancel-btn="取消"
      width="460px"
      @cancel="closeDelete"
      @close="closeDelete"
      @confirm="handleDelete"
    >
      <div
        class="bg-destructive/10 text-destructive mb-4 rounded-md border border-destructive/40 px-3 py-2 text-xs"
      >
        软删除会把账号停用并隐藏，但数据不会立即从数据库移除。
        请在下方输入待删除用户名以确认。
      </div>
      <TForm :data="{}" label-align="top">
        <TFormItem name="confirm_username">
          <template #label>
            <span>
              请输入用户名
              <span class="font-mono font-semibold">
                {{ deleteTarget?.username ?? '' }}
              </span>
              以确认<RequiredMark />
            </span>
          </template>
          <TInput
            v-model="deleteConfirmInput"
            autocomplete="off"
            placeholder="输入用户名以确认"
          />
        </TFormItem>
      </TForm>
    </TDialog>
  </Page>
</template>
