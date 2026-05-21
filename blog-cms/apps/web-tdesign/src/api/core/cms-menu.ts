import type { RouteRecordStringComponent } from '@vben/types';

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

export interface PermissionRaw {
  code: string;
  created_at: string;
  description?: null | string;
  group: string;
  id: number;
  name: string;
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

export async function listPermissionsApi(): Promise<PermissionRaw[]> {
  return requestClient.get<PermissionRaw[]>('/cms-menus/permission-options');
}
