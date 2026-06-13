import { requestClient } from '#/api/request';

/** 站点资料联系方式（blog-api 原始响应，camelCase 已由后端 alias 处理） */
export interface ProfileContactRaw {
  icon: null | string;
  id: number;
  label: null | string;
  platformKey: string;
  sort: number;
  url: string;
}

/** 站点资料关联标签（带 sort 信息） */
export interface ProfileTagRaw {
  color: null | string;
  id: number;
  name: string;
  slug: string;
  sort: number;
}

/** 完整的站点资料读模型（对应 ProfileRead，单例 id=1） */
export interface ProfileRaw {
  avatar: null | string;
  bio: null | string;
  contacts: ProfileContactRaw[];
  id: number;
  job: null | string;
  location: null | string;
  mbti: null | string;
  nickname: string;
  signature: null | string;
  tags: ProfileTagRaw[];
}

/**
 * 联系方式入参。没有 id 字段——后端会清空整张子表并按数组顺序重建，
 * 所以前端不需要、也不应该传 id。
 */
export interface UpdateProfileContactPayload {
  icon?: null | string;
  label?: null | string;
  platformKey: string;
  sort?: number;
  url: string;
}

/**
 * Profile PATCH 入参。
 *
 * - 标量字段：partial update，未传的字段不动
 * - contacts / tagIds：当字段被显式传入（即使是 []）后端就整体替换；
 *   不传则保持原样
 */
export interface UpdateProfilePayload {
  avatar?: null | string;
  bio?: null | string;
  contacts?: UpdateProfileContactPayload[];
  job?: null | string;
  location?: null | string;
  mbti?: null | string;
  nickname?: string;
  signature?: null | string;
  tagIds?: number[];
}

/** 拉取当前 Profile（公开接口，无需 token；缺数据返回 404）。 */
export async function fetchProfileApi(): Promise<ProfileRaw> {
  return requestClient.get<ProfileRaw>('/profile');
}

/** 保存 Profile（需 site_profile:update 权限；不存在时由后端创建单例）。 */
export async function updateProfileApi(
  payload: UpdateProfilePayload,
): Promise<ProfileRaw> {
  return requestClient.request<ProfileRaw>('/profile', {
    data: payload,
    method: 'PATCH',
  });
}
