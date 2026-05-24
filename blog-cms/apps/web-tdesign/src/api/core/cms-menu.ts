import type { RouteRecordStringComponent } from '@vben/types';

import type { PermissionRaw } from './permission';

import { requestClient } from '#/api/request';

export interface CmsMenuRaw {
  access_codes: string[];
  affix_tab: boolean;
  children: CmsMenuRaw[];
  component: null | string;
  created_at: string;
  enabled: boolean;
  hide_in_menu: boolean;
  icon: null | string;
  id: number;
  keep_alive: boolean;
  name: string;
  order: number;
  parent_id: null | number;
  path: string;
  title: string;
  updated_at: string;
}

export interface UpdateCmsMenuPayload {
  access_codes?: string[];
  affix_tab?: boolean;
  enabled?: boolean;
  hide_in_menu?: boolean;
  icon?: null | string;
  keep_alive?: boolean;
  order?: number;
  title?: string;
}

export async function fetchCmsMenuRoutesApi(): Promise<
  RouteRecordStringComponent[]
> {
  return requestClient.get<RouteRecordStringComponent[]>('/cms-menus/my');
}

export async function listCmsMenusApi(): Promise<CmsMenuRaw[]> {
  return requestClient.get<CmsMenuRaw[]>('/cms-menus');
}

export async function updateCmsMenuApi(
  id: number,
  payload: UpdateCmsMenuPayload,
): Promise<CmsMenuRaw> {
  return requestClient.request<CmsMenuRaw>(`/cms-menus/${id}`, {
    data: payload,
    method: 'PATCH',
  });
}

/**
 * 路由 access_codes 下拉选项专用列表（轻量字段，仅供 cms-menus 页使用）。
 * 注：完整权限 CRUD 用 `#/api/core/permission` 的 `listPermissionsApi`。
 */
export async function listPermissionOptionsApi(): Promise<PermissionRaw[]> {
  return requestClient.get<PermissionRaw[]>('/cms-menus/permission-options');
}
