import { requestClient } from '#/api/request';

export type FriendLinkStatus = 'approved' | 'pending' | 'rejected';

/** 友链审核详情（对应后端 FriendLinkAdminItem） */
export interface FriendLinkAdminItemRaw {
  avatar: null | string;
  created_at: string;
  description: null | string;
  email: null | string;
  id: number;
  name: string;
  reject_reason: null | string;
  reviewed_at: null | string;
  sort: number;
  status: FriendLinkStatus;
  updated_at: string;
  url: string;
}

export interface ListFriendLinksAdminParams {
  q?: string;
  status?: FriendLinkStatus;
}

export interface ReviewFriendLinkPayload {
  reject_reason?: null | string;
  status: 'approved' | 'rejected';
}

/** CMS 友链列表（含全部状态）。需要 friend_link:read 权限。 */
export async function listFriendLinksAdminApi(
  params?: ListFriendLinksAdminParams,
): Promise<FriendLinkAdminItemRaw[]> {
  const query: Record<string, string> = {};
  if (params?.status) query.status = params.status;
  if (params?.q) query.q = params.q;
  return requestClient.get<FriendLinkAdminItemRaw[]>('/friend-links/admin', {
    params: Object.keys(query).length > 0 ? query : undefined,
  });
}

/** 单条友链详情。需要 friend_link:read 权限。 */
export async function getFriendLinkApi(
  id: number,
): Promise<FriendLinkAdminItemRaw> {
  return requestClient.get<FriendLinkAdminItemRaw>(`/friend-links/${id}`);
}

/** 审核（通过 / 拒绝）。需要 friend_link:update 权限。 */
export async function reviewFriendLinkApi(
  id: number,
  payload: ReviewFriendLinkPayload,
): Promise<FriendLinkAdminItemRaw> {
  return requestClient.request<FriendLinkAdminItemRaw>(
    `/friend-links/${id}/review`,
    {
      data: payload,
      method: 'PATCH',
    },
  );
}

/** 删除友链。需要 friend_link:delete 权限。 */
export async function deleteFriendLinkApi(id: number): Promise<void> {
  await requestClient.request<void>(`/friend-links/${id}`, {
    method: 'DELETE',
  });
}
