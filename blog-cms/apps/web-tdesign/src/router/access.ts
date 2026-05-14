import type {
  ComponentRecordType,
  GenerateMenuAndRoutesOptions,
  RouteRecordRaw,
} from '@vben/types';

import { generateAccessible } from '@vben/access';
import { preferences } from '@vben/preferences';

import { BasicLayout, IFrameView } from '#/layouts';

const forbiddenComponent = () => import('#/views/_core/fallback/forbidden.vue');

/** 用户带有此合成角色 ⇒ 跳过路由 authority 过滤，看到全部路由。 */
const SUPER_ROLE = 'super';

/** 递归收集所有路由 meta.authority 中出现过的角色码并去重。 */
function collectAuthorities(routes: RouteRecordRaw[]): string[] {
  const set = new Set<string>();
  const walk = (list: RouteRecordRaw[]) => {
    for (const route of list) {
      const authority = route.meta?.authority;
      if (Array.isArray(authority)) {
        for (const code of authority) set.add(code);
      }
      if (route.children?.length) walk(route.children as RouteRecordRaw[]);
    }
  };
  walk(routes);
  return [...set];
}

async function generateAccess(options: GenerateMenuAndRoutesOptions) {
  const pageMap: ComponentRecordType = import.meta.glob('../views/**/*.vue');

  const layoutMap: ComponentRecordType = {
    BasicLayout,
    IFrameView,
  };

  // is_super 短路：合成 'super' 角色的用户视为拥有路由树中出现过的全部角色，
  // 这样无论后台分配何种角色组合，都能通过 generateRoutesByFrontend 的过滤。
  const effectiveRoles = options.roles?.includes(SUPER_ROLE)
    ? collectAuthorities(options.routes)
    : options.roles;

  return await generateAccessible(preferences.app.accessMode, {
    ...options,
    forbiddenComponent,
    layoutMap,
    pageMap,
    roles: effectiveRoles,
  });
}

export { generateAccess };
