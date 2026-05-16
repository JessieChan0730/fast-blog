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

/**
 * 请求发送密码重置邮件
 * 后端无论邮箱是否存在都返回 204，以避免账号探测
 */
export async function requestPasswordResetApi(email: string): Promise<void> {
  await requestClient.post<void>('/auth/password/forgot', { email });
}

/**
 * 使用邮件中的 token + 新密码完成重置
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
