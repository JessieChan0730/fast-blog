import { requestClient } from '#/api/request';

export interface OperationLogRaw {
  action: null | string;
  created_at: string;
  detail: null | Record<string, any>;
  id: number;
  ip: null | string;
  module: null | string;
  target_id: null | string;
  target_type: null | string;
  user_id: null | number;
}

export interface ExceptionLogRaw {
  created_at: string;
  exception_type: string;
  id: number;
  ip: null | string;
  message: null | string;
  method: null | string;
  path: null | string;
  query_string: null | string;
  status_code: null | number;
  traceback: null | string;
  user_agent: null | string;
}

export interface VisitorLogRaw {
  browser: null | string;
  created_at: string;
  id: number;
  ip: null | string;
  method: null | string;
  os: null | string;
  path: string;
  referer: null | string;
  title: null | string;
  user_agent: null | string;
}

export interface LoginLogRaw {
  created_at: string;
  id: number;
  ip: null | string;
  reason: null | string;
  success: boolean;
  user_agent: null | string;
  user_id: null | number;
  username: null | string;
}

export interface PaginatedLogs<T> {
  items: T[];
  page: number;
  size: number;
  total: number;
}

export interface ListOperationLogsParams {
  action?: null | string;
  module?: null | string;
  page?: number;
  size?: number;
  target_type?: null | string;
  user_id?: null | number;
}

export interface ListExceptionLogsParams {
  exception_type?: null | string;
  page?: number;
  path?: null | string;
  size?: number;
}

export interface ListVisitorLogsParams {
  ip?: null | string;
  page?: number;
  path?: null | string;
  size?: number;
}

export interface ListLoginLogsParams {
  page?: number;
  size?: number;
  success?: boolean | null;
  username?: null | string;
}

export function listOperationLogsApi(
  params: ListOperationLogsParams = {},
): Promise<PaginatedLogs<OperationLogRaw>> {
  return requestClient.get('/logs/operations', { params });
}

export function deleteOperationLogApi(id: number): Promise<void> {
  return requestClient.request(`/logs/operations/${id}`, { method: 'DELETE' });
}

export function listExceptionLogsApi(
  params: ListExceptionLogsParams = {},
): Promise<PaginatedLogs<ExceptionLogRaw>> {
  return requestClient.get('/logs/exceptions', { params });
}

export function deleteExceptionLogApi(id: number): Promise<void> {
  return requestClient.request(`/logs/exceptions/${id}`, { method: 'DELETE' });
}

export function listVisitorLogsApi(
  params: ListVisitorLogsParams = {},
): Promise<PaginatedLogs<VisitorLogRaw>> {
  return requestClient.get('/logs/visitors', { params });
}

export function deleteVisitorLogApi(id: number): Promise<void> {
  return requestClient.request(`/logs/visitors/${id}`, { method: 'DELETE' });
}

export function listLoginLogsApi(
  params: ListLoginLogsParams = {},
): Promise<PaginatedLogs<LoginLogRaw>> {
  return requestClient.get('/logs/logins', { params });
}

export function deleteLoginLogApi(id: number): Promise<void> {
  return requestClient.request(`/logs/logins/${id}`, { method: 'DELETE' });
}
