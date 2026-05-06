import type { RouteRecordRaw } from 'vue-router'

export const routes: RouteRecordRaw[] = [
  {
    path: '/',
    redirect: '/readme',
  },
  {
    path: '/readme',
    name: 'readme',
    component: () => import('@/pages/readme/ReadmePage.vue'),
    meta: { titleKey: 'nav.readme', tab: 'readme' },
  },
  {
    path: '/blog',
    name: 'blog-list',
    component: () => import('@/pages/blog/BlogListPage.vue'),
    meta: { titleKey: 'nav.blog', tab: 'blog' },
  },
  {
    path: '/blog/:id',
    name: 'blog-detail',
    component: () => import('@/pages/blog/BlogDetailPage.vue'),
    meta: { titleKey: 'nav.blog', tab: 'blog' },
  },
  {
    path: '/photos',
    name: 'photos',
    component: () => import('@/pages/photo/PhotoWallPage.vue'),
    meta: { titleKey: 'nav.photos', tab: 'photos' },
  },
  {
    path: '/friends',
    name: 'friends',
    component: () => import('@/pages/friend-link/FriendLinkPage.vue'),
    meta: { titleKey: 'nav.friends', tab: 'friends' },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/pages/error/NotFoundPage.vue'),
    meta: { titleKey: 'nav.notFound' },
  },
]
