import type { UserInfo } from '@vben/types';

import { preferences } from '@vben/preferences';

import { requestClient } from '#/api/request';

/** blog-api /auth/me 原始响应 */
interface UserReadRaw {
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
    desc: '',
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
