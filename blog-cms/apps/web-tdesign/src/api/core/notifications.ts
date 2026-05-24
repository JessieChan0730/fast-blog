import { requestClient } from '#/api/request';

/** 站内通知（blog-api 原始响应） */
export interface NotificationRaw {
  content: null | string;
  created_at: string;
  id: number;
  read: boolean;
  title: string;
  type: string;
}

export interface PaginatedNotifications {
  items: NotificationRaw[];
  page: number;
  size: number;
  total: number;
}

export interface ListNotificationsParams {
  page?: number;
  size?: number;
  unread_only?: boolean;
}

/** 分页查询当前用户的通知 */
export async function listNotificationsApi(
  params: ListNotificationsParams = {},
): Promise<PaginatedNotifications> {
  return requestClient.get<PaginatedNotifications>('/notifications', {
    params,
  });
}

/** 当前用户未读通知数 */
export async function getUnreadNotificationCountApi(): Promise<number> {
  const res = await requestClient.get<{ unread: number }>(
    '/notifications/unread-count',
  );
  return res.unread;
}

/** 单条标记已读 */
export async function markNotificationReadApi(
  id: number,
): Promise<NotificationRaw> {
  return requestClient.request<NotificationRaw>(`/notifications/${id}/read`, {
    method: 'PATCH',
  });
}

/** 全部标记已读 */
export async function markAllNotificationsReadApi(): Promise<void> {
  await requestClient.post('/notifications/read-all');
}

/** 删除单条通知 */
export async function deleteNotificationApi(id: number): Promise<void> {
  await requestClient.request<void>(`/notifications/${id}`, {
    method: 'DELETE',
  });
}
