import { baseRequestClient, requestClient } from '#/api/request';

/** blog-api 原始登录响应 */
interface LoginResponseRaw {
  access_token: string;
  refresh_token: string;
  token_type: 'bearer';
}

interface RefreshResponseRaw {
  access_token: string;
  token_type: 'bearer';
}

export namespace AuthApi {
  /** 登录接口参数 */
  export interface LoginParams {
    password: string;
    username: string;
  }

  /** 登录接口返回值 */
  export interface LoginResult {
    accessToken: string;
    refreshToken: string;
  }

  export interface RefreshResult {
    accessToken: string;
  }
}

/**
 * 登录
 */
export async function loginApi(
  data: AuthApi.LoginParams,
): Promise<AuthApi.LoginResult> {
  const raw = await requestClient.post<LoginResponseRaw>(
    '/auth/login/json',
    data,
  );
  return { accessToken: raw.access_token, refreshToken: raw.refresh_token };
}

/**
 * 刷新 accessToken
 * 走 baseRequestClient 避免刷新调用自身命中 401 后递归
 */
export async function refreshTokenApi(
  refreshToken: string,
): Promise<AuthApi.RefreshResult> {
  const raw = await baseRequestClient.post<RefreshResponseRaw>(
    '/auth/refresh',
    { refresh_token: refreshToken },
    { responseReturn: 'body' },
  );
  return { accessToken: raw.access_token };
}

/**
 * 退出登录
 * blog-api 为无状态 JWT，没有服务端登出接口，客户端清空 token 即可
 */
export async function logoutApi() {
  return Promise.resolve();
}

export type ForgotPasswordPayload =
  | { role: 'normal'; username: string }
  | { role: 'super'; username: string };

/**
 * 申请密码重置验证码
 *
 * - role=super：填写 username，后端把验证码发到该超管绑定邮箱
 * - role=normal：填写 username，后端把通知 + 验证码下发给所有超管（邮件 + 站内通知）
 *
 * 任何情况下都返回 204，避免账号枚举。
 */
export async function requestPasswordResetApi(
  payload: ForgotPasswordPayload,
): Promise<void> {
  await requestClient.post<void>('/auth/password/forgot', payload);
}

/**
 * 提交用户名 + 6 位验证码，换取一段时间内可用的密码重置 token。
 * 任何错误（找不到用户 / 验证码错误 / 已过期）后端都统一返回 400。
 */
export async function verifyPasswordResetCodeApi(
  username: string,
  code: string,
): Promise<{ token: string }> {
  return requestClient.post<{ token: string }>('/auth/password/verify-code', {
    username,
    code,
  });
}

/**
 * 使用 /auth/password/verify-code 返回的 token + 新密码完成重置
 */
export async function resetPasswordApi(
  token: string,
  newPassword: string,
): Promise<void> {
  await requestClient.post<void>('/auth/password/reset', {
    token,
    new_password: newPassword,
  });
}
