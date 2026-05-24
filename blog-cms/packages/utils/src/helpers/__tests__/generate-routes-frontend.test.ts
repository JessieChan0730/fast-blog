import type { RouteRecordRaw } from 'vue-router';

import { describe, expect, it } from 'vitest';

import {
  generateRoutesByFrontend,
  hasAuthority,
} from '../generate-routes-frontend';

// Mock 路由数据
const mockRoutes = [
  {
    meta: {
      authority: ['admin', 'user'],
      hideInMenu: false,
    },
    path: '/dashboard',
    children: [
      {
        path: '/dashboard/overview',
        meta: { authority: ['admin'], hideInMenu: false },
      },
      {
        path: '/dashboard/stats',
        meta: { authority: ['user'], hideInMenu: true },
      },
    ],
  },
  {
    meta: { authority: ['admin'], hideInMenu: false },
    path: '/settings',
  },
  {
    meta: { hideInMenu: false },
    path: '/profile',
  },
] as RouteRecordRaw[];

describe('hasAuthority', () => {
  it('should return true if there is no authority defined', () => {
    expect(hasAuthority(mockRoutes[2], ['admin'])).toBe(true);
  });

  it('should return true if the user has the required authority', () => {
    expect(hasAuthority(mockRoutes[0], ['admin'])).toBe(true);
  });

  it('should return false if the user does not have the required authority', () => {
    expect(hasAuthority(mockRoutes[1], ['user'])).toBe(false);
  });

  it('should prefer access codes over role authority', () => {
    const route = {
      meta: {
        accessCodes: ['site_config:read'],
        authority: ['admin'],
      },
      path: '/site/config',
    } as RouteRecordRaw;

    expect(
      hasAuthority(route, {
        accessCodes: ['site_config:read'],
        roles: ['custom_role'],
      }),
    ).toBe(true);
    expect(
      hasAuthority(route, {
        accessCodes: [],
        roles: ['admin'],
      }),
    ).toBe(false);
  });
});

describe('generateRoutesByFrontend', () => {
  it('should handle routes without children', async () => {
    const generatedRoutes = await generateRoutesByFrontend(mockRoutes, [
      'user',
    ]);
    expect(generatedRoutes).toEqual(
      expect.arrayContaining([
        expect.objectContaining({
          path: '/profile', // This route has no children and should be included
        }),
      ]),
    );
  });

  it('should handle empty roles array', async () => {
    const generatedRoutes = await generateRoutesByFrontend(mockRoutes, []);
    expect(generatedRoutes).toEqual(
      expect.arrayContaining([
        // Only routes without authority should be included
        expect.objectContaining({
          path: '/profile',
        }),
      ]),
    );
    expect(generatedRoutes).not.toEqual(
      expect.arrayContaining([
        expect.objectContaining({
          path: '/dashboard',
        }),
        expect.objectContaining({
          path: '/settings',
        }),
      ]),
    );
  });

  it('should handle missing meta fields', async () => {
    const routesWithMissingMeta = [
      { path: '/path1' }, // No meta
      { meta: {}, path: '/path2' }, // Empty meta
      { meta: { authority: ['admin'] }, path: '/path3' }, // Only authority
    ];
    const generatedRoutes = await generateRoutesByFrontend(
      routesWithMissingMeta as RouteRecordRaw[],
      ['admin'],
    );
    expect(generatedRoutes).toEqual([
      { path: '/path1' },
      { meta: {}, path: '/path2' },
      { meta: { authority: ['admin'] }, path: '/path3' },
    ]);
  });

  it('should filter routes by access codes', async () => {
    const routes = [
      {
        meta: { accessCodes: ['site_profile:read', 'site_config:read'] },
        path: '/site',
        children: [
          {
            meta: { accessCodes: ['site_profile:read'] },
            path: '/site/profile',
          },
          {
            meta: { accessCodes: ['site_config:read'] },
            path: '/site/config',
          },
        ],
      },
      {
        meta: { accessCodes: ['user:read'] },
        path: '/system/users',
      },
      {
        meta: { hideInMenu: false },
        path: '/dashboard',
      },
    ] as RouteRecordRaw[];

    const generatedRoutes = await generateRoutesByFrontend(routes, {
      accessCodes: ['site_config:read'],
      roles: ['custom_role'],
    });

    expect(generatedRoutes).toEqual([
      {
        meta: { accessCodes: ['site_profile:read', 'site_config:read'] },
        path: '/site',
        children: [
          {
            meta: { accessCodes: ['site_config:read'] },
            path: '/site/config',
          },
        ],
      },
      {
        meta: { hideInMenu: false },
        path: '/dashboard',
      },
    ]);
  });
});
