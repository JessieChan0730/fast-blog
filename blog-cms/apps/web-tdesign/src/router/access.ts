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

function collectRouteMetaValues(
  routes: RouteRecordRaw[],
  key: 'accessCodes' | 'authority',
): string[] {
  const set = new Set<string>();
  const walk = (list: RouteRecordRaw[]) => {
    for (const route of list) {
      const values = route.meta?.[key];
      if (Array.isArray(values)) {
        for (const code of values) set.add(code);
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
  const isSuper = options.roles?.includes(SUPER_ROLE);
  const effectiveAccessCodes = isSuper
    ? collectRouteMetaValues(options.routes, 'accessCodes')
    : options.accessCodes;
  const effectiveRoles = isSuper
    ? collectRouteMetaValues(options.routes, 'authority')
    : options.roles;

  return await generateAccessible(preferences.app.accessMode, {
    ...options,
    accessCodes: effectiveAccessCodes,
    forbiddenComponent,
    layoutMap,
    pageMap,
    roles: effectiveRoles,
  });
}

export { generateAccess };
