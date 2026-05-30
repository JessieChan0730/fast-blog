import { requestClient } from '#/api/request';

export interface SiteConfigRaw {
  configKey: string;
  configValue: null | string;
  description: null | string;
  group: string;
  hasValue: boolean;
  isSecret: boolean;
  label: null | string;
  sort: number;
  updatedAt: null | string;
  valueType: string;
}

export interface UpdateSiteConfigItemPayload {
  clearSecret?: boolean;
  configKey: string;
  configValue?: null | string;
}

export interface UpdateSiteConfigPayload {
  items: UpdateSiteConfigItemPayload[];
}

export async function listSiteConfigsApi(): Promise<SiteConfigRaw[]> {
  return requestClient.get<SiteConfigRaw[]>('/site-config');
}

export async function updateSiteConfigsApi(
  payload: UpdateSiteConfigPayload,
): Promise<SiteConfigRaw[]> {
  return requestClient.request<SiteConfigRaw[]>('/site-config', {
    data: payload,
    method: 'PATCH',
  });
}
