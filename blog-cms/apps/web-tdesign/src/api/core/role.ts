import type { PermissionRaw } from './permission';

import { requestClient } from '#/api/request';

/** 角色（blog-api 原始响应，对应 RoleRead） */
export interface RoleRaw {
  code: string;
  created_at: string;
  description: null | string;
  id: number;
  name: string;
  permissions: PermissionRaw[];
  updated_at: string;
}

export interface CreateRolePayload {
  code: string;
  description?: null | string;
  name: string;
  permission_ids: number[];
}

export interface UpdateRolePayload {
  description?: null | string;
  name?: string;
}

export interface SetRolePermissionsPayload {
  permission_ids: number[];
}

/** 列表 */
export async function listRolesApi(): Promise<RoleRaw[]> {
  return requestClient.get<RoleRaw[]>('/roles');
}

/** 单条详情 */
export async function getRoleApi(id: number): Promise<RoleRaw> {
  return requestClient.get<RoleRaw>(`/roles/${id}`);
}

/** 新建角色（含权限分配） */
export async function createRoleApi(
  payload: CreateRolePayload,
): Promise<RoleRaw> {
  return requestClient.post<RoleRaw>('/roles', payload);
}

/** 更新角色名称/描述（不允许改 code） */
export async function updateRoleApi(
  id: number,
  payload: UpdateRolePayload,
): Promise<RoleRaw> {
  return requestClient.request<RoleRaw>(`/roles/${id}`, {
    data: payload,
    method: 'PATCH',
  });
}

/** 替换角色权限集合（REPLACE 语义，每次发送完整 permission_ids） */
export async function setRolePermissionsApi(
  id: number,
  payload: SetRolePermissionsPayload,
): Promise<RoleRaw> {
  return requestClient.request<RoleRaw>(`/roles/${id}/permissions`, {
    data: payload,
    method: 'PUT',
  });
}

/** 删除角色 */
export async function deleteRoleApi(id: number): Promise<void> {
  await requestClient.request<void>(`/roles/${id}`, {
    method: 'DELETE',
  });
}
