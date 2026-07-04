import type { RouteRecordStringComponent } from '@vben/types';

import type { PermissionRaw } from './permission';

import { requestClient } from '#/api/request';
import { registerCmsRouteTitles } from '#/locales/cms-route-title';

export interface CmsMenuRaw {
  access_codes: string[];
  affix_tab: boolean;
  children: CmsMenuRaw[];
  component: null | string;
  created_at: string;
  enabled: boolean;
  en_title: null | string;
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
  component?: null | string;
  enabled?: boolean;
  en_title?: null | string;
  hide_in_menu?: boolean;
  icon?: null | string;
  keep_alive?: boolean;
  name?: string;
  order?: number;
  parent_id?: null | number;
  path?: string;
  title?: string;
}

export interface CreateCmsMenuPayload {
  access_codes?: string[];
  affix_tab?: boolean;
  component?: null | string;
  enabled?: boolean;
  en_title?: null | string;
  hide_in_menu?: boolean;
  icon?: null | string;
  keep_alive?: boolean;
  name: string;
  order?: number;
  parent_id?: null | number;
  path: string;
  title: string;
}

export async function fetchCmsMenuRoutesApi(): Promise<
  RouteRecordStringComponent[]
> {
  const routes = await requestClient.get<RouteRecordStringComponent[]>(
    '/cms-menus/my',
  );
  return registerCmsRouteTitles(routes);
}

export async function listCmsMenusApi(): Promise<CmsMenuRaw[]> {
  return requestClient.get<CmsMenuRaw[]>('/cms-menus');
}

export async function createCmsMenuApi(
  payload: CreateCmsMenuPayload,
): Promise<CmsMenuRaw> {
  return requestClient.post<CmsMenuRaw>('/cms-menus', payload);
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

export async function deleteCmsMenuApi(id: number): Promise<void> {
  await requestClient.request<void>(`/cms-menus/${id}`, {
    method: 'DELETE',
  });
}

/**
 * 路由 access_codes 下拉选项专用列表（轻量字段，仅供 cms-menus 页使用）。
 * 注：完整权限 CRUD 用 `#/api/core/permission` 的 `listPermissionsApi`。
 */
export async function listPermissionOptionsApi(): Promise<PermissionRaw[]> {
  return requestClient.get<PermissionRaw[]>('/cms-menus/permission-options');
}
