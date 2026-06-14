import type { RouteRecordRaw } from 'vue-router';

import { traverseTreeValues } from '@vben/utils';

import { coreRoutes, fallbackNotFoundRoute } from './core';
import accountRoutes from './modules/account';

const staticRoutes: RouteRecordRaw[] = [...accountRoutes];
const externalRoutes: RouteRecordRaw[] = [];

const routes: RouteRecordRaw[] = [
  ...coreRoutes,
  ...externalRoutes,
  fallbackNotFoundRoute,
];

const coreRouteNames = traverseTreeValues(coreRoutes, (route) => route.name);

// Business CMS routes are supplied by blog-api through /cms-menus/my.
// Keep this list for local access-controlled static routes only.
const accessRoutes = [...staticRoutes];

export { accessRoutes, coreRouteNames, routes };
