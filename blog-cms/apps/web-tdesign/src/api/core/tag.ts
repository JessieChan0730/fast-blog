import { requestClient } from '#/api/request';

/** 标签（blog-api 原始响应，对应 TagRead） */
export interface TagRaw {
  color: null | string;
  id: number;
  name: string;
  slug: string;
}

/** 标签引用计数（对应 TagUsage） */
export interface TagUsageRaw {
  blogs: number;
  photos: number;
  profiles: number;
  total: number;
}

/** 标签详情（对应 TagDetail，admin 列表/单条返回） */
export interface TagDetailRaw {
  color: null | string;
  created_at: string;
  id: number;
  name: string;
  slug: string;
  usage: TagUsageRaw;
}

export interface CreateTagPayload {
  color?: null | string;
  name: string;
  slug?: null | string;
}

export interface UpdateTagPayload {
  color?: null | string;
  name?: string;
  slug?: null | string;
}

/** 列出所有标签，按 name 升序。需登录。 */
export async function listTagsApi(): Promise<TagRaw[]> {
  return requestClient.get<TagRaw[]>('/tags');
}

/** CMS 标签列表（带引用计数）。需要 tag:read 权限。 */
export async function listTagsAdminApi(): Promise<TagDetailRaw[]> {
  return requestClient.get<TagDetailRaw[]>('/tags/admin');
}

/** 单条标签详情（带引用计数）。需要 tag:read 权限。 */
export async function getTagApi(id: number): Promise<TagDetailRaw> {
  return requestClient.get<TagDetailRaw>(`/tags/${id}`);
}

/** 新增标签。需要 tag:create 权限。 */
export async function createTagApi(
  payload: CreateTagPayload,
): Promise<TagDetailRaw> {
  return requestClient.post<TagDetailRaw>('/tags', payload);
}

/** 更新标签。需要 tag:update 权限。 */
export async function updateTagApi(
  id: number,
  payload: UpdateTagPayload,
): Promise<TagDetailRaw> {
  return requestClient.request<TagDetailRaw>(`/tags/${id}`, {
    data: payload,
    method: 'PATCH',
  });
}

/**
 * 删除标签。需要 tag:delete 权限。
 * 默认情况下若标签被引用则后端返回 409；前端二次确认后传 force=true 走级联删除。
 */
export async function deleteTagApi(id: number, force = false): Promise<void> {
  await requestClient.request<void>(`/tags/${id}`, {
    method: 'DELETE',
    params: force ? { force: true } : undefined,
  });
}
