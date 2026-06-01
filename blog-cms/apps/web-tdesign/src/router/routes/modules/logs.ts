import type { RouteRecordRaw } from 'vue-router';

const routes: RouteRecordRaw[] = [
  {
    meta: {
      accessCodes: [
        'operation_log:read',
        'exception_log:read',
        'visitor_log:read',
        'login_log:read',
      ],
      icon: 'lucide:clipboard-list',
      order: 600,
      title: '日志管理',
    },
    name: 'Logs',
    path: '/logs',
    children: [
      {
        name: 'LogOperations',
        path: '/logs/operations',
        component: () => import('#/views/logs/operations/index.vue'),
        meta: {
          accessCodes: ['operation_log:read'],
          icon: 'lucide:list-checks',
          title: '操作日志',
        },
      },
      {
        name: 'LogExceptions',
        path: '/logs/exceptions',
        component: () => import('#/views/logs/exceptions/index.vue'),
        meta: {
          accessCodes: ['exception_log:read'],
          icon: 'lucide:bug',
          title: '错误日志',
        },
      },
      {
        name: 'LogVisitors',
        path: '/logs/visitors',
        component: () => import('#/views/logs/visitors/index.vue'),
        meta: {
          accessCodes: ['visitor_log:read'],
          icon: 'lucide:monitor-dot',
          title: '访客日志',
        },
      },
      {
        name: 'LogLogins',
        path: '/logs/logins',
        component: () => import('#/views/logs/logins/index.vue'),
        meta: {
          accessCodes: ['login_log:read'],
          icon: 'lucide:log-in',
          title: '登录日志',
        },
      },
    ],
  },
];

export default routes;
