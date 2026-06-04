import { requestClient } from '#/api/request';

export type ScheduledTaskStatus = 'disabled' | 'enabled';

export type ScheduledTaskRunStatus =
  | 'failed'
  | 'running'
  | 'skipped'
  | 'success'
  | 'timeout';

export type ScheduledTaskTriggerType = 'manual' | 'schedule';

export interface ScheduledTaskSummaryRaw {
  created_at: string;
  created_by: null | number;
  cron_expr: string;
  description: null | string;
  id: number;
  last_run_at: null | string;
  name: string;
  next_run_at: null | string;
  status: ScheduledTaskStatus | string;
  timeout_seconds: number;
  timezone: string;
  updated_at: string;
  updated_by: null | number;
}

export interface ScheduledTaskDetailRaw extends ScheduledTaskSummaryRaw {
  code: string;
  params: Record<string, unknown>;
}

export interface ScheduledTaskRunRaw {
  created_at: string;
  duration_ms: null | number;
  error: null | string;
  finished_at: null | string;
  id: number;
  locked_by: null | string;
  result: unknown;
  started_at: null | string;
  status: ScheduledTaskRunStatus | string;
  stderr: null | string;
  stdout: null | string;
  task_id: number;
  trigger_type: ScheduledTaskTriggerType | string;
}

export interface PaginatedScheduledTasks {
  items: ScheduledTaskSummaryRaw[];
  page: number;
  size: number;
  total: number;
}

export interface PaginatedScheduledTaskRuns {
  items: ScheduledTaskRunRaw[];
  page: number;
  size: number;
  total: number;
}

export interface ListScheduledTasksParams {
  keyword?: string;
  page?: number;
  size?: number;
  status?: string;
}

export interface ListScheduledTaskRunsParams {
  page?: number;
  size?: number;
  status?: string;
}

export interface ScheduledTaskPayload {
  code: string;
  cron_expr: string;
  description?: null | string;
  name: string;
  params: Record<string, unknown>;
  status: ScheduledTaskStatus | string;
  timeout_seconds: number;
  timezone: string;
}

export function listScheduledTasksApi(
  params: ListScheduledTasksParams = {},
): Promise<PaginatedScheduledTasks> {
  return requestClient.get('/scheduled-tasks', { params });
}

export function createScheduledTaskApi(
  payload: ScheduledTaskPayload,
): Promise<ScheduledTaskDetailRaw> {
  return requestClient.request('/scheduled-tasks', {
    data: payload,
    method: 'POST',
  });
}

export function getScheduledTaskApi(
  id: number,
): Promise<ScheduledTaskDetailRaw> {
  return requestClient.get(`/scheduled-tasks/${id}`);
}

export function updateScheduledTaskApi(
  id: number,
  payload: Partial<ScheduledTaskPayload>,
): Promise<ScheduledTaskDetailRaw> {
  return requestClient.request(`/scheduled-tasks/${id}`, {
    data: payload,
    method: 'PATCH',
  });
}

export function deleteScheduledTaskApi(id: number): Promise<void> {
  return requestClient.request(`/scheduled-tasks/${id}`, { method: 'DELETE' });
}

export function enableScheduledTaskApi(
  id: number,
): Promise<ScheduledTaskDetailRaw> {
  return requestClient.post(`/scheduled-tasks/${id}/enable`);
}

export function disableScheduledTaskApi(
  id: number,
): Promise<ScheduledTaskDetailRaw> {
  return requestClient.post(`/scheduled-tasks/${id}/disable`);
}

export function runScheduledTaskApi(
  id: number,
): Promise<ScheduledTaskRunRaw> {
  return requestClient.post(`/scheduled-tasks/${id}/run`);
}

export function listScheduledTaskRunsApi(
  id: number,
  params: ListScheduledTaskRunsParams = {},
): Promise<PaginatedScheduledTaskRuns> {
  return requestClient.get(`/scheduled-tasks/${id}/runs`, { params });
}
