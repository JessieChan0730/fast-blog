import { requestClient } from '#/api/request';

export type CommentStatus = 'approved' | 'pending' | 'rejected' | 'spam';

/** 后台评论树节点（对应后端 CommentAdminItem） */
export interface CommentAdminItemRaw {
  avatar: null | string;
  blog_id: number;
  children: CommentAdminItemRaw[];
  content: string;
  created_at: string;
  email: string;
  id: number;
  ip: null | string;
  is_admin: boolean;
  nickname: string;
  parent_id: null | number;
  root_id: null | number;
  status: CommentStatus;
  subscribe_reply: boolean;
  updated_at: string;
  user_agent: null | string;
}

/** 分页评论列表响应（对应后端 PaginatedCommentsAdmin） */
export interface PaginatedCommentsAdminRaw {
  hasMore: boolean;
  list: CommentAdminItemRaw[];
  page: number;
  pageSize: number;
  total: number;
}

export interface ListCommentsAdminParams {
  blogId?: number;
  page?: number;
  pageSize?: number;
  q?: string;
  status?: CommentStatus;
}

export interface AdminReplyPayload {
  content: string;
  subscribeReply?: boolean;
}

export interface UpdateCommentStatusPayload {
  status: CommentStatus;
}

/** CMS 评论列表（顶层评论 + 嵌套子回复）。需要 comment:read 权限。 */
export async function listCommentsAdminApi(
  params?: ListCommentsAdminParams,
): Promise<PaginatedCommentsAdminRaw> {
  const query: Record<string, number | string> = {};
  if (params?.page) query.page = params.page;
  if (params?.pageSize) query.pageSize = params.pageSize;
  if (params?.status) query.status = params.status;
  if (params?.blogId !== undefined) query.blogId = params.blogId;
  if (params?.q) query.q = params.q;
  return requestClient.get<PaginatedCommentsAdminRaw>('/comments/admin', {
    params: Object.keys(query).length > 0 ? query : undefined,
  });
}

/** 单条评论详情（含子树）。需要 comment:read 权限。 */
export async function getCommentAdminApi(
  id: number,
): Promise<CommentAdminItemRaw> {
  return requestClient.get<CommentAdminItemRaw>(`/comments/admin/${id}`);
}

/** 管理员回复评论。需要 comment:create 权限。 */
export async function replyCommentAdminApi(
  id: number,
  payload: AdminReplyPayload,
): Promise<CommentAdminItemRaw> {
  return requestClient.post<CommentAdminItemRaw>(
    `/comments/admin/${id}/reply`,
    payload,
  );
}

/** 更新单条评论审核状态。需要 comment:update 权限。 */
export async function updateCommentStatusAdminApi(
  id: number,
  payload: UpdateCommentStatusPayload,
): Promise<CommentAdminItemRaw> {
  return requestClient.request<CommentAdminItemRaw>(
    `/comments/admin/${id}/status`,
    {
      data: payload,
      method: 'PATCH',
    },
  );
}

/** 删除评论（级联删除子回复）。需要 comment:delete 权限。 */
export async function deleteCommentAdminApi(id: number): Promise<void> {
  await requestClient.request<void>(`/comments/admin/${id}`, {
    method: 'DELETE',
  });
}
