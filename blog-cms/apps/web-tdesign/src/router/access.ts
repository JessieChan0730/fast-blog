import type {
  ComponentRecordType,
  GenerateMenuAndRoutesOptions,
  RouteRecordRaw,
} from '@vben/types';

import { generateAccessible } from '@vben/access';
import { preferences } from '@vben/preferences';

import { fetchCmsMenuRoutesApi } from '#/api/core/cms-menu';
import { BasicLayout, IFrameView } from '#/layouts';

const forbiddenComponent = () => import('#/views/_core/fallback/forbidden.vue');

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

  // Users with backend is_super get the synthetic `super` role from /auth/me.
  // In mixed mode this keeps local fallback routes from being filtered out.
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
    fetchMenuListAsync: fetchCmsMenuRoutesApi,
    forbiddenComponent,
    layoutMap,
    pageMap,
    roles: effectiveRoles,
  });
}

export { generateAccess };
