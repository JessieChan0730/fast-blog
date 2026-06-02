import { requestClient } from '#/api/request';

export interface RedisCacheKeySummaryRaw {
  key: string;
  length: null | number;
  ttl: number;
  truncated: boolean;
  type: string;
  value: RedisCacheValueRaw;
}

export interface RedisCacheKeyPageRaw {
  count: number;
  cursor: number;
  items: RedisCacheKeySummaryRaw[];
  pattern: string;
}

export interface RedisSortedSetItemRaw {
  score: number;
  value: string;
}

export type RedisCacheValueRaw =
  | null
  | RedisSortedSetItemRaw[]
  | Record<string, string>
  | string
  | string[];

export interface RedisCacheKeyDetailRaw {
  key: string;
  length: null | number;
  truncated: boolean;
  ttl: number;
  type: string;
  value: RedisCacheValueRaw;
}

export interface ListRedisCacheKeysParams {
  count?: number;
  cursor?: number;
  pattern?: string;
}

function redisKeyPath(key: string): string {
  return encodeURIComponent(key);
}

export function listRedisCacheKeysApi(
  params: ListRedisCacheKeysParams = {},
): Promise<RedisCacheKeyPageRaw> {
  return requestClient.get('/redis-cache/keys', { params });
}

export function getRedisCacheKeyApi(
  key: string,
): Promise<RedisCacheKeyDetailRaw> {
  return requestClient.get(`/redis-cache/keys/${redisKeyPath(key)}`);
}

export function deleteRedisCacheKeyApi(key: string): Promise<void> {
  return requestClient.request(`/redis-cache/keys/${redisKeyPath(key)}`, {
    method: 'DELETE',
  });
}
