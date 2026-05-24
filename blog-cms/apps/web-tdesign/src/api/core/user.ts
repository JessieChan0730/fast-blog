import type { UserInfo } from '@vben/types';

import type { RoleRaw } from './role';

import { preferences } from '@vben/preferences';

import { requestClient } from '#/api/request';

/** blog-api /auth/me 原始响应 */
export interface UserReadRaw {
  avatar: null | string;
  email: null | string;
  id: number;
  is_super: boolean;
  nickname: null | string;
  roles: Array<{
    code: string;
    id: number;
    name: string;
    permissions: Array<{
      code: string;
      group?: string;
      id: number;
      name: string;
    }>;
  }>;
  status: number;
  username: string;
}

export interface UserInfoWithCodes {
  accessCodes: string[];
  userInfo: UserInfo;
}

/**
 * 拉取 /auth/me 并同时解出 UserInfo 与扁平化的权限码
 */
export async function fetchUserInfoAndCodes(): Promise<UserInfoWithCodes> {
  const raw = await requestClient.get<UserReadRaw>('/auth/me');

  // 后端 is_super=true 会绕过权限码校验。前端通过合成的 'super' 角色让
  // router/access.ts 的过滤器把这类用户视为拥有路由树中出现过的全部角色。
  const roleCodes = (raw.roles ?? []).map((r) => r.code);
  if (raw.is_super && !roleCodes.includes('super')) {
    roleCodes.push('super');
  }

  const userInfo: UserInfo = {
    avatar: raw.avatar || preferences.app.defaultAvatar,
    desc: raw.email ?? '',
    homePath: preferences.app.defaultHomePath,
    realName: raw.nickname || raw.username,
    roles: roleCodes,
    token: '',
    userId: String(raw.id),
    username: raw.username,
  };

  const accessCodes = Array.from(
    new Set(
      (raw.roles ?? []).flatMap((r) =>
        (r.permissions ?? []).map((p) => p.code),
      ),
    ),
  );

  return { accessCodes, userInfo };
}

/**
 * 获取用户信息（仅返回 UserInfo，权限码由 auth store 通过 fetchUserInfoAndCodes 取）
 */
export async function getUserInfoApi(): Promise<UserInfo> {
  const { userInfo } = await fetchUserInfoAndCodes();
  return userInfo;
}

/**
 * 拉取 /auth/me 的原始响应（个人资料页需要 email 等未映射进 UserInfo 的字段）
 */
export async function getMyProfileRawApi(): Promise<UserReadRaw> {
  return requestClient.get<UserReadRaw>('/auth/me');
}

/** PATCH /auth/me 入参 */
export interface UpdateMyProfilePayload {
  avatar?: null | string;
  email?: null | string;
  nickname?: null | string;
  username?: null | string;
}

/**
 * 更新当前用户的个人资料（仅 nickname / email / avatar）
 */
export async function updateMyProfileApi(
  payload: UpdateMyProfilePayload,
): Promise<UserReadRaw> {
  return requestClient.request<UserReadRaw>('/auth/me', {
    data: payload,
    method: 'PATCH',
  });
}

export interface ChangeMyPasswordPayload {
  new_password: string;
  old_password: string;
}

/**
 * 当前用户自助修改密码
 */
export async function changeMyPasswordApi(
  payload: ChangeMyPasswordPayload,
): Promise<void> {
  await requestClient.post('/auth/me/password', payload);
}

/** POST /media/upload 返回 */
export interface MediaUploadResult {
  filename: string;
  mime_type: null | string;
  size_bytes: number;
  url: string;
}

/**
 * 自助上传图片（目前仅头像在用）。
 * 后端把文件落到 STATIC_DIR/uploads/yyyy/mm/dd/<uuid>.<ext>，
 * 返回的 `url` 形如 `/static/uploads/...`，由 dev 下的 /static vite 代理或
 * 生产 nginx alias 直接提供，可直接用于 <img :src>。
 *
 * 走 RequestClient 内置的 upload()：它会用 multipart/form-data 替换默认的
 * application/json Content-Type，不然 FastAPI 拿不到 file 字段会 422。
 */
export async function uploadMediaApi(file: File): Promise<MediaUploadResult> {
  return requestClient.upload<MediaUploadResult>('/media/upload', { file });
}

// ---------------------------------------------------------------------------
// Admin user CRUD (blog-api /users)
// 后端 UserRead 永远不含 password / password_hash —— 不要在任何
// 类型或 UI 里引入密码字段的回显。
// ---------------------------------------------------------------------------

/** 单个用户（对齐 blog-api UserRead） */
export interface UserRaw {
  avatar: null | string;
  created_at: string;
  email: null | string;
  id: number;
  is_super: boolean;
  last_login_at: null | string;
  nickname: null | string;
  roles: RoleRaw[];
  status: string; // "normal" | "disabled"
  updated_at: string;
  username: string;
}

export interface PaginatedUsers {
  items: UserRaw[];
  page: number;
  size: number;
  total: number;
}

export interface ListUsersParams {
  keyword?: string;
  page?: number;
  size?: number;
  status?: 'disabled' | 'normal';
}

export interface CreateUserPayload {
  avatar?: null | string;
  email?: null | string;
  is_super?: boolean;
  nickname?: null | string;
  password: string;
  role_ids?: number[];
  username: string;
}

export interface UpdateUserPayload {
  avatar?: null | string;
  email?: null | string;
  is_super?: boolean;
  nickname?: null | string;
  status?: 'disabled' | 'normal';
}

export interface ResetUserPasswordPayload {
  new_password: string;
}

export interface AssignUserRolesPayload {
  role_ids: number[];
}

/** 分页 + 关键字 + 状态过滤 */
export async function listUsersApi(
  params: ListUsersParams = {},
): Promise<PaginatedUsers> {
  return requestClient.get<PaginatedUsers>('/users', { params });
}

/** 单条详情 */
export async function getUserApi(id: number): Promise<UserRaw> {
  return requestClient.get<UserRaw>(`/users/${id}`);
}

/** 新建用户（含初始密码与角色分配） */
export async function createUserApi(
  payload: CreateUserPayload,
): Promise<UserRaw> {
  return requestClient.post<UserRaw>('/users', payload);
}

/** 更新用户基础属性（不含 username / password / roles） */
export async function updateUserApi(
  id: number,
  payload: UpdateUserPayload,
): Promise<UserRaw> {
  return requestClient.request<UserRaw>(`/users/${id}`, {
    data: payload,
    method: 'PATCH',
  });
}

/** 管理员强制重置密码：仅传入新密码，后端不会回显，前端也不要展示 */
export async function resetUserPasswordApi(
  id: number,
  payload: ResetUserPasswordPayload,
): Promise<void> {
  await requestClient.request<void>(`/users/${id}/password`, {
    data: payload,
    method: 'PUT',
  });
}

/** 替换用户的角色集合（REPLACE 语义，与角色 → 权限的写法一致） */
export async function assignUserRolesApi(
  id: number,
  payload: AssignUserRolesPayload,
): Promise<UserRaw> {
  return requestClient.request<UserRaw>(`/users/${id}/roles`, {
    data: payload,
    method: 'PUT',
  });
}

/** 软删除用户（后端会同时把 status 置为 disabled） */
export async function deleteUserApi(id: number): Promise<void> {
  await requestClient.request<void>(`/users/${id}`, { method: 'DELETE' });
}
