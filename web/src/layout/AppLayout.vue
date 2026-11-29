<template>
  <el-container class="layout">
    <el-aside width="208px" class="aside">
      <div class="logo">
        <span class="logo-mark">IM</span>
        <span class="logo-text">智能医疗系统</span>
      </div>
      <el-menu :default-active="activePath" router class="menu">
        <el-menu-item v-for="item in menus" :key="item.path" :index="item.path">
          <el-icon><component :is="item.icon" /></el-icon>
          <span>{{ item.title }}</span>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header">
        <div class="header-title">{{ pageTitle }}</div>
        <div class="header-right">
          <el-tag size="small" type="info">{{ auth.user?.role_label }}</el-tag>
          <span class="user">{{ auth.displayName }}</span>
          <el-button link @click="handleLogout">退出</el-button>
        </div>
      </el-header>
      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const menuMap: Record<string, { path: string; title: string; icon: string }[]> = {
  patient: [
    { path: '/portal', title: '工作台', icon: 'HomeFilled' },
    { path: '/patient/book', title: '预约挂号', icon: 'Calendar' },
    { path: '/patient/assistant', title: '智能分诊', icon: 'ChatDotRound' },
    { path: '/patient/appointments', title: '我的预约', icon: 'Tickets' },
    { path: '/patient/reports', title: '我的报告', icon: 'Document' },
    { path: '/patient/bills', title: '缴费与取药', icon: 'Wallet' }
  ],
  doctor: [
    { path: '/portal', title: '工作台', icon: 'HomeFilled' },
    { path: '/doctor/queue', title: '待诊队列', icon: 'List' }
  ],
  lab: [
    { path: '/portal', title: '工作台', icon: 'HomeFilled' },
    { path: '/lab/orders', title: '检查申请', icon: 'Microscope' }
  ],
  cashier: [
    { path: '/portal', title: '工作台', icon: 'HomeFilled' },
    { path: '/cashier', title: '收费窗口', icon: 'Money' }
  ],
  pharmacist: [
    { path: '/portal', title: '工作台', icon: 'HomeFilled' },
    { path: '/pharmacy', title: '发药窗口', icon: 'FirstAidKit' }
  ],
  admin: [
    { path: '/portal', title: '工作台', icon: 'HomeFilled' },
    { path: '/admin/catalog', title: '科室与排班', icon: 'OfficeBuilding' },
    { path: '/admin/knowledge', title: '知识库', icon: 'Collection' },
    { path: '/admin/monitor', title: 'AI 监控', icon: 'DataLine' },
    { path: '/admin/users', title: '账号管理', icon: 'User' }
  ]
}

const menus = computed(() => menuMap[auth.role] || menuMap.patient)
const activePath = computed(() => route.path)
const pageTitle = computed(() => (route.meta.title as string) || '智能医疗预约诊疗系统')

function handleLogout() {
  auth.logout()
  router.push('/login')
}
</script>

<style scoped>
.layout {
  height: 100%;
}

.aside {
  background: #fff;
  border-right: 1px solid #ebeef5;
}

.logo {
  height: 56px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 18px;
  border-bottom: 1px solid #f0f2f5;
}

.logo-mark {
  width: 26px;
  height: 26px;
  border-radius: 6px;
  background: #2f6fed;
  color: #fff;
  font-size: 13px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.logo-text {
  font-size: 15px;
  font-weight: 500;
}

.menu {
  border-right: none;
}

.header {
  height: 56px;
  background: #fff;
  border-bottom: 1px solid #ebeef5;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.header-title {
  font-size: 16px;
  font-weight: 500;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.user {
  font-size: 14px;
  color: #4b5563;
}

.main {
  padding: 0;
  background: #f5f7fa;
  overflow-y: auto;
}
</style>
