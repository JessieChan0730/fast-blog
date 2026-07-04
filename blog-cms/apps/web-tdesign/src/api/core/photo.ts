import { requestClient } from '#/api/request';

/** 照片关联的分类（admin 视图回显，无引用计数） */
export interface PhotoCategoryRefRaw {
  id: number;
  name: string;
  slug: string;
}

/** 照片关联的标签 */
export interface PhotoTagRefRaw {
  color: null | string;
  id: number;
  name: string;
  slug: string;
}

/** 单条照片详情（对应 blog-api PhotoAdminItem） */
export interface PhotoAdminRaw {
  category: PhotoCategoryRefRaw | null;
  category_id: null | number;
  created_at: string;
  description: null | string;
  height: null | number;
  id: number;
  image_url: string;
  images: PhotoImageRaw[];
  is_visible: boolean;
  location: null | string;
  mime_type: null | string;
  size_bytes: null | number;
  sort: number;
  tags: PhotoTagRefRaw[];
  taken_at: null | string;
  thumbnail_url: null | string;
  title: string;
  updated_at: string;
  width: null | number;
}

export interface PhotoImageRaw {
  height: null | number;
  id: number;
  image_url: string;
  mime_type: null | string;
  size_bytes: null | number;
  sort: number;
  thumbnail_url: null | string;
  width: null | number;
}

/** 分页响应（对应 PaginatedPhotosAdmin） */
export interface PaginatedPhotosAdminRaw {
  has_more: boolean;
  list: PhotoAdminRaw[];
  page: number;
  page_size: number;
  total: number;
}

/** 列表查询参数 */
export interface ListPhotosAdminParams {
  categoryId?: null | number;
  isVisible?: boolean | null;
  page?: number;
  pageSize?: number;
  q?: null | string;
}

export interface CreatePhotoPayload {
  category_id?: null | number;
  description?: null | string;
  height?: null | number;
  image_url: string;
  images?: PhotoImagePayload[];
  is_visible?: boolean;
  location?: null | string;
  mime_type?: null | string;
  size_bytes?: null | number;
  sort?: number;
  tag_ids?: number[];
  taken_at?: null | string;
  thumbnail_url?: null | string;
  title: string;
  width?: null | number;
}

export interface PhotoImagePayload {
  height?: null | number;
  image_url: string;
  mime_type?: null | string;
  size_bytes?: null | number;
  sort?: number;
  thumbnail_url?: null | string;
  width?: null | number;
}

export interface UpdatePhotoPayload {
  category_id?: null | number;
  description?: null | string;
  height?: null | number;
  image_url?: string;
  images?: PhotoImagePayload[];
  is_visible?: boolean;
  location?: null | string;
  mime_type?: null | string;
  size_bytes?: null | number;
  sort?: number;
  // null/omitted = 保持原样；[] = 清空标签
  tag_ids?: null | number[];
  taken_at?: null | string;
  thumbnail_url?: null | string;
  title?: string;
  width?: null | number;
}

/** 后台分页列表。需要 photo:read 权限。 */
export async function listPhotosAdminApi(
  params: ListPhotosAdminParams = {},
): Promise<PaginatedPhotosAdminRaw> {
  const query: Record<string, any> = {};
  if (params.page !== undefined) query.page = params.page;
  if (params.pageSize !== undefined) query.pageSize = params.pageSize;
  if (params.categoryId !== undefined && params.categoryId !== null) {
    query.categoryId = params.categoryId;
  }
  if (params.q !== undefined && params.q !== null && params.q !== '') {
    query.q = params.q;
  }
  if (params.isVisible !== undefined && params.isVisible !== null) {
    query.isVisible = params.isVisible;
  }
  return requestClient.get<PaginatedPhotosAdminRaw>('/photos/admin', {
    params: query,
  });
}

/** 单条照片详情。需要 photo:read 权限。 */
export async function getPhotoAdminApi(id: number): Promise<PhotoAdminRaw> {
  return requestClient.get<PhotoAdminRaw>(`/photos/${id}`);
}

/** 新增照片。需要 photo:create 权限。 */
export async function createPhotoApi(
  payload: CreatePhotoPayload,
): Promise<PhotoAdminRaw> {
  return requestClient.post<PhotoAdminRaw>('/photos', payload);
}

/** 更新照片。需要 photo:update 权限。 */
export async function updatePhotoApi(
  id: number,
  payload: UpdatePhotoPayload,
): Promise<PhotoAdminRaw> {
  return requestClient.request<PhotoAdminRaw>(`/photos/${id}`, {
    data: payload,
    method: 'PATCH',
  });
}

/** 软删除照片。需要 photo:delete 权限。 */
export async function deletePhotoApi(id: number): Promise<void> {
  await requestClient.request<void>(`/photos/${id}`, {
    method: 'DELETE',
  });
}
