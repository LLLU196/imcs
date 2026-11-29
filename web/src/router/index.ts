import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes: RouteRecordRaw[] = [
  { path: '/login', name: 'login', component: () => import('@/views/Login.vue') },
  {
    path: '/',
    component: () => import('@/layout/AppLayout.vue'),
    redirect: '/portal',
    children: [
      {
        path: 'portal',
        name: 'portal',
        component: () => import('@/views/Portal.vue'),
        meta: { title: '工作台' }
      },
      {
        path: 'patient/book',
        name: 'patient-book',
        component: () => import('@/views/patient/Book.vue'),
        meta: { title: '预约挂号', roles: ['patient'] }
      },
      {
        path: 'patient/assistant',
        name: 'patient-assistant',
        component: () => import('@/views/patient/Assistant.vue'),
        meta: { title: '智能分诊', roles: ['patient'] }
      },
      {
        path: 'patient/appointments',
        name: 'patient-appointments',
        component: () => import('@/views/patient/Appointments.vue'),
        meta: { title: '我的预约', roles: ['patient'] }
      },
      {
        path: 'patient/reports',
        name: 'patient-reports',
        component: () => import('@/views/patient/Reports.vue'),
        meta: { title: '我的报告', roles: ['patient'] }
      },
      {
        path: 'patient/bills',
        name: 'patient-bills',
        component: () => import('@/views/patient/Bills.vue'),
        meta: { title: '缴费与取药', roles: ['patient'] }
      },
      {
        path: 'doctor/queue',
        name: 'doctor-queue',
        component: () => import('@/views/doctor/Queue.vue'),
        meta: { title: '待诊队列', roles: ['doctor'] }
      },
      {
        path: 'doctor/consult/:id',
        name: 'doctor-consult',
        component: () => import('@/views/doctor/Consult.vue'),
        meta: { title: '接诊工作台', roles: ['doctor'], hidden: true }
      },
      {
        path: 'lab/orders',
        name: 'lab-orders',
        component: () => import('@/views/lab/Orders.vue'),
        meta: { title: '检查申请', roles: ['lab'] }
      },
      {
        path: 'cashier',
        name: 'cashier',
        component: () => import('@/views/cashier/Bills.vue'),
        meta: { title: '收费窗口', roles: ['cashier'] }
      },
      {
        path: 'pharmacy',
        name: 'pharmacy',
        component: () => import('@/views/pharmacy/Dispense.vue'),
        meta: { title: '发药窗口', roles: ['pharmacist'] }
      },
      {
        path: 'admin/catalog',
        name: 'admin-catalog',
        component: () => import('@/views/admin/Catalog.vue'),
        meta: { title: '科室与排班', roles: ['admin'] }
      },
      {
        path: 'admin/knowledge',
        name: 'admin-knowledge',
        component: () => import('@/views/admin/Knowledge.vue'),
        meta: { title: '知识库', roles: ['admin'] }
      },
      {
        path: 'admin/monitor',
        name: 'admin-monitor',
        component: () => import('@/views/admin/Monitor.vue'),
        meta: { title: 'AI 监控', roles: ['admin'] }
      },
      {
        path: 'admin/users',
        name: 'admin-users',
        component: () => import('@/views/admin/Users.vue'),
        meta: { title: '账号管理', roles: ['admin'] }
      }
    ]
  },
  { path: '/:pathMatch(.*)*', redirect: '/portal' }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.name === 'login') {
    return true
  }
  if (!auth.isLogin) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  const roles = to.meta.roles as string[] | undefined
  if (roles && !roles.includes(auth.role)) {
    return { name: 'portal' }
  }
  return true
})

export default router
