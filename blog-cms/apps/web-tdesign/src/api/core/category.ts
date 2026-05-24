import { requestClient } from '#/api/request';

/** 分类公共字段（对应后端 CategoryRead） */
export interface CategoryRaw {
  count: null | number;
  description: null | string;
  id: number;
  name: string;
  slug: string;
  type: string;
}

/** 分类引用计数（对应 CategoryUsage） */
export interface CategoryUsageRaw {
  blogs: number;
  photos: number;
  total: number;
}

/** 分类详情（对应 CategoryDetail，admin 列表/单条返回） */
export interface CategoryDetailRaw {
  created_at: string;
  id: number;
  name: string;
  slug: string;
  sort: number;
  type: string;
  updated_at: string;
  usage: CategoryUsageRaw;
}

export interface CreateCategoryPayload {
  name: string;
  slug?: null | string;
  sort?: number;
  type: string;
}

/** type 不可变，更新时仅允许改 name / slug / sort。 */
export interface UpdateCategoryPayload {
  name?: string;
  slug?: null | string;
  sort?: number;
}

/** 公共分类列表（带前台可见计数）。无需鉴权。 */
export async function listCategoriesApi(type?: string): Promise<CategoryRaw[]> {
  return requestClient.get<CategoryRaw[]>('/categories', {
    params: type ? { type } : undefined,
  });
}

/** CMS 分类列表（带引用计数）。需要 category:read 权限。 */
export async function listCategoriesAdminApi(
  type?: string,
): Promise<CategoryDetailRaw[]> {
  return requestClient.get<CategoryDetailRaw[]>('/categories/admin', {
    params: type ? { type } : undefined,
  });
}

/** 单条分类详情（带引用计数）。需要 category:read 权限。 */
export async function getCategoryApi(id: number): Promise<CategoryDetailRaw> {
  return requestClient.get<CategoryDetailRaw>(`/categories/${id}`);
}

/** 新增分类。需要 category:create 权限。 */
export async function createCategoryApi(
  payload: CreateCategoryPayload,
): Promise<CategoryDetailRaw> {
  return requestClient.post<CategoryDetailRaw>('/categories', payload);
}

/** 更新分类（type 不可修改）。需要 category:update 权限。 */
export async function updateCategoryApi(
  id: number,
  payload: UpdateCategoryPayload,
): Promise<CategoryDetailRaw> {
  return requestClient.request<CategoryDetailRaw>(`/categories/${id}`, {
    data: payload,
    method: 'PATCH',
  });
}

/**
 * 删除分类。需要 category:delete 权限。
 * 若分类被博客或照片引用，后端固定返回 409；前端不传 force 参数。
 */
export async function deleteCategoryApi(id: number): Promise<void> {
  await requestClient.request<void>(`/categories/${id}`, {
    method: 'DELETE',
  });
}
