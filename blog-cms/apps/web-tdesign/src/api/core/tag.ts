import { requestClient } from '#/api/request';

/** 标签（blog-api 原始响应，对应 TagRead） */
export interface TagRaw {
  color: null | string;
  id: number;
  name: string;
  slug: string;
}

/** 列出所有标签，按 name 升序。需登录。 */
export async function listTagsApi(): Promise<TagRaw[]> {
  return requestClient.get<TagRaw[]>('/tags');
}
