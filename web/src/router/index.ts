import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'Chat',
    component: () => import('@/views/ChatView.vue'),
    meta: { title: 'AI 对话', requiresAuth: true },
  },
  {
    path: '/trips',
    name: 'Trips',
    component: () => import('@/views/TripsView.vue'),
    meta: { title: '我的行程', requiresAuth: true },
  },
  {
    path: '/trip/:id',
    name: 'TripDetail',
    component: () => import('@/views/TripDetailView.vue'),
    meta: { title: '行程详情', requiresAuth: true },
  },
  {
    path: '/trip/:id/roadbook',
    name: 'Roadbook',
    component: () => import('@/views/RoadbookView.vue'),
    meta: { title: '路书', requiresAuth: true },
  },
  {
    path: '/discover/poi',
    name: 'PoiSearch',
    component: () => import('@/views/PoiSearchView.vue'),
    meta: { title: '景点搜索', requiresAuth: true },
  },
  {
    path: '/discover/routes',
    name: 'DiscoverRoutes',
    component: () => import('@/views/DiscoverRoutesView.vue'),
    meta: { title: '热门路线', requiresAuth: true },
  },
  {
    path: '/discover/content',
    name: 'ContentSources',
    component: () => import('@/views/ContentSourcesView.vue'),
    meta: { title: '攻略来源', requiresAuth: true },
  },
  {
    path: '/discover/crawl',
    name: 'CrawlManager',
    component: () => import('@/views/CollectionAdminView.vue'),
    meta: { title: '采集管理', requiresAuth: true },
  },
  {
    path: '/profile',
    name: 'Profile',
    component: () => import('@/views/ProfileView.vue'),
    meta: { title: '个人中心', requiresAuth: true },
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/LoginView.vue'),
    meta: { title: '登录' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 简易路由守卫
router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem('access_token')
  if (to.meta.requiresAuth && !token) {
    next({ name: 'Login', query: { redirect: to.fullPath } })
  } else {
    next()
  }
})

export default router
