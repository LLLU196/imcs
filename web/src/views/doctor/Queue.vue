<template>
  <div class="page">
    <div class="head">
      <h2 class="page-title">待诊队列</h2>
      <div class="card-row">
        <el-date-picker v-model="visitDate" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" @change="load" />
        <el-button @click="load">刷新</el-button>
      </div>
    </div>

    <div class="card-row stats">
      <div class="stat-card">
        <div class="label">今日号源</div>
        <div class="value">{{ rows.length }}</div>
      </div>
      <div class="stat-card">
        <div class="label">待接诊</div>
        <div class="value">{{ rows.filter((r) => r.status === 'waiting').length }}</div>
      </div>
      <div class="stat-card">
        <div class="label">就诊中</div>
        <div class="value">{{ rows.filter((r) => r.status === 'consulting').length }}</div>
      </div>
      <div class="stat-card">
        <div class="label">已完成</div>
        <div class="value">{{ rows.filter((r) => r.status === 'finished').length }}</div>
      </div>
    </div>

    <el-table :data="rows" border stripe>
      <el-table-column prop="queue_no" label="排队号" width="80" />
      <el-table-column prop="patient_name" label="患者" width="110" />
      <el-table-column prop="appointment_no" label="预约号" width="150" />
      <el-table-column prop="symptom" label="主诉" min-width="180" show-overflow-tooltip />
      <el-table-column label="时段" width="90">
        <template #default="{ row }">{{ row.period === 'am' ? '上午' : '下午' }}</template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ row.status_label }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status !== 'finished' && row.status !== 'cancelled'" link type="primary" @click="start(row)">
            {{ row.status === 'consulting' ? '继续接诊' : '开始接诊' }}
          </el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api } from '@/api'

interface Row {
  id: number
  queue_no: number
  patient_name: string
  appointment_no: string
  symptom?: string
  period: string
  status: string
  status_label: string
}

const router = useRouter()
const rows = ref<Row[]>([])
const visitDate = ref(new Date().toISOString().slice(0, 10))

function statusType(status: string) {
  if (status === 'waiting') return 'warning'
  if (status === 'consulting') return 'primary'
  if (status === 'finished') return 'success'
  return 'info'
}

async function load() {
  const { data } = await api.doctorQueue(visitDate.value)
  rows.value = data
}

async function start(row: Row) {
  const { data } = await api.startConsult(row.id)
  ElMessage.success('已进入接诊')
  router.push(`/doctor/consult/${data.encounter_id}`)
}

onMounted(load)
</script>

<style scoped>
.head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.stats {
  margin-bottom: 14px;
}
</style>
