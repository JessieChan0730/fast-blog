import type { UserInfo } from '@vben/types';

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
