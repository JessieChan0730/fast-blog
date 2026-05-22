import { requestClient } from '#/api/request';

/** 权限（blog-api 原始响应，对应 PermissionRead） */
export interface PermissionRaw {
  code: string;
  created_at: string;
  description: null | string;
  group: string;
  id: number;
  name: string;
}

export interface CreatePermissionPayload {
  code: string;
  description?: null | string;
  group: string;
  name: string;
}

export interface UpdatePermissionPayload {
  description?: null | string;
  group?: string;
  name?: string;
}

export interface ListPermissionsParams {
  group?: string;
}

/** 列表（可选按 group 过滤） */
export async function listPermissionsApi(
  params: ListPermissionsParams = {},
): Promise<PermissionRaw[]> {
  return requestClient.get<PermissionRaw[]>('/permissions', { params });
}

/** 单条详情 */
export async function getPermissionApi(id: number): Promise<PermissionRaw> {
  return requestClient.get<PermissionRaw>(`/permissions/${id}`);
}

/** 新建权限 */
export async function createPermissionApi(
  payload: CreatePermissionPayload,
): Promise<PermissionRaw> {
  return requestClient.post<PermissionRaw>('/permissions', payload);
}

/** 更新权限（不允许改 code） */
export async function updatePermissionApi(
  id: number,
  payload: UpdatePermissionPayload,
): Promise<PermissionRaw> {
  return requestClient.request<PermissionRaw>(`/permissions/${id}`, {
    data: payload,
    method: 'PATCH',
  });
}

/** 删除权限（后端 role_permission 表 FK ondelete=CASCADE） */
export async function deletePermissionApi(id: number): Promise<void> {
  await requestClient.request<void>(`/permissions/${id}`, {
    method: 'DELETE',
  });
}
