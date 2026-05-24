import type { RouteRecordRaw } from 'vue-router';

import { filterTree, mapTree } from '@vben-core/shared/utils';

interface FrontendAccess {
  accessCodes?: string[];
  roles?: string[];
}

/**
 * Generate routes from frontend route definitions.
 */
async function generateRoutesByFrontend(
  routes: RouteRecordRaw[],
  access: FrontendAccess | string[],
  forbiddenComponent?: RouteRecordRaw['component'],
): Promise<RouteRecordRaw[]> {
  const normalizedAccess = Array.isArray(access) ? { roles: access } : access;

  const finalRoutes = filterTree(routes, (route) => {
    return hasAuthority(route, normalizedAccess);
  });

  if (!forbiddenComponent) {
    return finalRoutes;
  }

  return mapTree(finalRoutes, (route) => {
    if (menuHasVisibleWithForbidden(route)) {
      route.component = forbiddenComponent;
    }
    return route;
  });
}

/**
 * Route access check. Permission codes take precedence over role codes.
 */
function hasAuthority(route: RouteRecordRaw, access: FrontendAccess | string[]) {
  const normalizedAccess = Array.isArray(access) ? { roles: access } : access;

  const accessCodes = route.meta?.accessCodes;
  if (accessCodes) {
    const userCodes = normalizedAccess.accessCodes ?? [];
    const canAccessByCode = userCodes.some((value) =>
      accessCodes.includes(value),
    );
    return (
      canAccessByCode || (!canAccessByCode && menuHasVisibleWithForbidden(route))
    );
  }

  const authority = route.meta?.authority;
  if (!authority) {
    return true;
  }

  const roles = normalizedAccess.roles ?? [];
  const canAccessByRole = roles.some((value) => authority.includes(value));

  return (
    canAccessByRole || (!canAccessByRole && menuHasVisibleWithForbidden(route))
  );
}

function menuHasVisibleWithForbidden(route: RouteRecordRaw) {
  return (
    (!!route.meta?.authority || !!route.meta?.accessCodes) &&
    Reflect.has(route.meta || {}, 'menuVisibleWithForbidden') &&
    !!route.meta?.menuVisibleWithForbidden
  );
}

export { generateRoutesByFrontend, hasAuthority };
