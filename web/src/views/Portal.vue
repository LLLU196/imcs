<template>
  <div class="page">
    <div class="welcome">
      <div>
        <h2>您好，{{ auth.displayName }}</h2>
        <p class="muted">{{ greeting }}</p>
      </div>
      <el-tag type="success" effect="plain">{{ auth.user?.role_label }}</el-tag>
    </div>

    <div class="card-row stats">
      <div v-for="item in stats" :key="item.label" class="stat-card">
        <div class="label">{{ item.label }}</div>
        <div class="value">{{ item.value }}</div>
      </div>
    </div>

    <h3 class="section">常用功能</h3>
    <div class="entries">
      <div v-for="item in entries" :key="item.path" class="entry" @click="router.push(item.path)">
        <el-icon :size="20"><component :is="item.icon" /></el-icon>
        <div>
          <div class="entry-title">{{ item.title }}</div>
          <div class="muted">{{ item.desc }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const stats = ref<{ label: string; value: string | number }[]>([])

const entryMap: Record<string, { title: string; desc: string; path: string; icon: string }[]> = {
  patient: [
    { title: '预约挂号', desc: '按科室选择医生与号源', path: '/patient/book', icon: 'Calendar' },
    { title: '智能分诊', desc: '描述症状，推荐就诊科室', path: '/patient/assistant', icon: 'ChatDotRound' },
    { title: '我的报告', desc: '查看检查结果与 AI 解读', path: '/patient/reports', icon: 'Document' },
    { title: '缴费与取药', desc: '待缴账单与处方状态', path: '/patient/bills', icon: 'Wallet' }
  ],
  doctor: [{ title: '待诊队列', desc: '查看今日号源并接诊', path: '/doctor/queue', icon: 'List' }],
  lab: [{ title: '检查申请', desc: '采样确认与报告录入', path: '/lab/orders', icon: 'Microscope' }],
  cashier: [{ title: '收费窗口', desc: '账单核收与退费', path: '/cashier', icon: 'Money' }],
  pharmacist: [{ title: '发药窗口', desc: '核对处方并发放药品', path: '/pharmacy', icon: 'FirstAidKit' }],
  admin: [
    { title: '科室与排班', desc: '维护科室、医生和号源', path: '/admin/catalog', icon: 'OfficeBuilding' },
    { title: '知识库', desc: '上传诊疗指南与参考区间', path: '/admin/knowledge', icon: 'Collection' },
    { title: 'AI 监控', desc: '调用量、耗时与检索日志', path: '/admin/monitor', icon: 'DataLine' },
    { title: '账号管理', desc: '员工账号与启用状态', path: '/admin/users', icon: 'User' }
  ]
}

const entries = computed(() => entryMap[auth.role] || entryMap.patient)

const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 9) return '早上好，今天也要注意休息'
  if (hour < 12) return '上午好，有需要随时告诉我'
  if (hour < 18) return '下午好，门诊运行正常'
  return '晚上好，夜间如有急症请前往急诊'
})

async function loadStats() {
  try {
    if (auth.role === 'patient') {
      const [appointments, reports] = await Promise.all([api.myAppointments(), api.myReports()])
      const waiting = appointments.data.filter((item: { status: string }) => item.status === 'waiting').length
      stats.value = [
        { label: '待就诊预约', value: waiting },
        { label: '检查报告', value: reports.data.length },
        { label: '账户状态', value: '正常' }
      ]
    } else if (auth.role === 'doctor') {
      const { data } = await api.doctorQueue()
      const waiting = data.filter((item: { status: string }) => item.status === 'waiting').length
      stats.value = [
        { label: '今日号源', value: data.length },
        { label: '待接诊', value: waiting },
        { label: '已完成', value: data.filter((i: { status: string }) => i.status === 'finished').length }
      ]
    } else if (auth.role === 'lab') {
      const [pending, sampled] = await Promise.all([api.labOrders('pending'), api.labOrders('sampled')])
      stats.value = [
        { label: '待采样', value: pending.data.length },
        { label: '已采样待出报告', value: sampled.data.length }
      ]
    } else if (auth.role === 'cashier') {
      const [summary, bills] = await Promise.all([api.billSummary(), api.bills({ status: 'unpaid' })])
      stats.value = [
        { label: '今日已收（元）', value: Number(summary.data.paid_amount).toFixed(2) },
        { label: '今日收费笔数', value: summary.data.paid_count },
        { label: '待缴费笔数', value: bills.data.length }
      ]
    } else if (auth.role === 'pharmacist') {
      const { data } = await api.prescriptions({ status: 'paid' })
      stats.value = [{ label: '待发药处方', value: data.length }]
    } else if (auth.role === 'admin') {
      const [overview, docs] = await Promise.all([api.monitorOverview(), api.knowledgeDocs()])
      stats.value = [
        { label: '今日 AI 调用', value: overview.data.total_calls },
        { label: '今日 Token', value: overview.data.total_tokens },
        { label: '知识文档', value: docs.data.length }
      ]
    }
  } catch {
    stats.value = []
  }
}

onMounted(loadStats)
</script>

<style scoped>
.welcome {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #fff;
  padding: 20px 22px;
  border-radius: 8px;
  border: 1px solid #ebeef5;
}

.welcome h2 {
  margin: 0 0 6px;
  font-size: 18px;
  font-weight: 500;
}

.welcome p {
  margin: 0;
}

.stats {
  margin-top: 16px;
}

.section {
  font-size: 15px;
  font-weight: 500;
  margin: 24px 0 12px;
}

.entries {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 12px;
}

.entry {
  display: flex;
  gap: 12px;
  align-items: center;
  padding: 16px;
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  cursor: pointer;
  transition: border-color 0.2s;
}

.entry:hover {
  border-color: #a8c4f5;
}

.entry-title {
  font-size: 14px;
  font-weight: 500;
  margin-bottom: 2px;
}
</style>
