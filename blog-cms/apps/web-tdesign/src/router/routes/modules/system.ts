import type { RouteRecordRaw } from 'vue-router';

import { $t } from '#/locales';

const routes: RouteRecordRaw[] = [
  {
    meta: {
      accessCodes: [
        'user:read',
        'role:read',
        'permission:read',
        'notification:read',
      ],
      icon: 'lucide:shield-check',
      order: 500,
      title: $t('page.system.title'),
    },
    name: 'System',
    path: '/system',
    children: [
      {
        name: 'SystemUsers',
        path: '/system/users',
        component: () => import('#/views/system/users/index.vue'),
        meta: {
          accessCodes: ['user:read'],
          icon: 'lucide:users',
          title: $t('page.system.users'),
        },
      },
      {
        name: 'SystemRoles',
        path: '/system/roles',
        component: () => import('#/views/system/roles/index.vue'),
        meta: {
          accessCodes: ['role:read'],
          icon: 'lucide:user-cog',
          title: $t('page.system.roles'),
        },
      },
      {
        name: 'SystemPermissions',
        path: '/system/permissions',
        component: () => import('#/views/system/permissions/index.vue'),
        meta: {
          accessCodes: ['permission:read'],
          icon: 'lucide:key-round',
          title: $t('page.system.permissions'),
        },
      },
      {
        name: 'SystemNotifications',
        path: '/system/notifications',
        component: () => import('#/views/system/notifications/index.vue'),
        meta: {
          accessCodes: ['notification:read'],
          icon: 'lucide:bell',
          title: $t('page.system.notifications'),
        },
      },
    ],
  },
];

export default routes;
