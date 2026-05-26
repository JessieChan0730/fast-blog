import { requestClient } from '#/api/request';

/** 博客关联的分类（admin 视图回显） */
export interface BlogAdminCategoryRefRaw {
  id: number;
  name: string;
  slug: string;
}

/** 博客关联的标签 */
export interface BlogAdminTagRefRaw {
  color: null | string;
  id: number;
  name: string;
  slug: string;
}

/** 博客作者（admin 视图回显） */
export interface BlogAdminAuthorRefRaw {
  avatar: null | string;
  id: number;
  nickname: null | string;
  username: string;
}

/** 单条博客详情（对应 blog-api BlogAdminItem） */
export interface BlogAdminRaw {
  allow_comment: boolean;
  author: BlogAdminAuthorRefRaw | null;
  category: BlogAdminCategoryRefRaw | null;
  category_id: number;
  content: string;
  created_at: string;
  id: number;
  is_featured: boolean;
  is_pinned: boolean;
  likes: number;
  published_at: null | string;
  reading_minutes: number;
  slug: string;
  status: string;
  summary: null | string;
  tags: BlogAdminTagRefRaw[];
  title: string;
  updated_at: string;
  views: number;
  word_count: number;
}

/** 分页响应（对应 PaginatedBlogsAdmin） */
export interface PaginatedBlogsAdminRaw {
  has_more: boolean;
  list: BlogAdminRaw[];
  page: number;
  page_size: number;
  total: number;
}

/** 列表查询参数 */
export interface ListBlogsAdminParams {
  categoryId?: null | number;
  page?: number;
  pageSize?: number;
  q?: null | string;
  status?: null | string;
}

export interface CreateBlogPayload {
  allow_comment?: boolean;
  category_id: number;
  content: string;
  is_featured?: boolean;
  is_pinned?: boolean;
  published_at?: null | string;
  slug?: null | string;
  status?: string;
  summary?: null | string;
  tag_ids?: number[];
  title: string;
}

export interface UpdateBlogPayload {
  allow_comment?: boolean;
  category_id?: number;
  content?: string;
  is_featured?: boolean;
  is_pinned?: boolean;
  published_at?: null | string;
  slug?: null | string;
  status?: string;
  summary?: null | string;
  // null/omitted = 保持原样；[] = 清空标签
  tag_ids?: null | number[];
  title?: string;
}

/** 后台分页列表。需要 article:read 权限。 */
export async function listBlogsAdminApi(
  params: ListBlogsAdminParams = {},
): Promise<PaginatedBlogsAdminRaw> {
  const query: Record<string, any> = {};
  if (params.page !== undefined) query.page = params.page;
  if (params.pageSize !== undefined) query.pageSize = params.pageSize;
  if (params.categoryId !== undefined && params.categoryId !== null) {
    query.categoryId = params.categoryId;
  }
  if (params.q !== undefined && params.q !== null && params.q !== '') {
    query.q = params.q;
  }
  if (
    params.status !== undefined &&
    params.status !== null &&
    params.status !== ''
  ) {
    query.status = params.status;
  }
  return requestClient.get<PaginatedBlogsAdminRaw>('/blogs/admin', {
    params: query,
  });
}

/** 单条博客详情（含草稿/已归档）。需要 article:read 权限。 */
export async function getBlogAdminApi(id: number): Promise<BlogAdminRaw> {
  return requestClient.get<BlogAdminRaw>(`/blogs/admin/${id}`);
}

/** 新增博客。需要 article:create 权限。 */
export async function createBlogApi(
  payload: CreateBlogPayload,
): Promise<BlogAdminRaw> {
  return requestClient.post<BlogAdminRaw>('/blogs', payload);
}

/** 更新博客。需要 article:update 权限。 */
export async function updateBlogApi(
  id: number,
  payload: UpdateBlogPayload,
): Promise<BlogAdminRaw> {
  return requestClient.request<BlogAdminRaw>(`/blogs/${id}`, {
    data: payload,
    method: 'PATCH',
  });
}

/** 软删除博客。需要 article:delete 权限。 */
export async function deleteBlogApi(id: number): Promise<void> {
  await requestClient.request<void>(`/blogs/${id}`, {
    method: 'DELETE',
  });
}
