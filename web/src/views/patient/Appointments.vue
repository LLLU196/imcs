<template>
  <div class="page">
    <h2 class="page-title">我的预约</h2>
    <el-table :data="rows" border stripe>
      <el-table-column prop="appointment_no" label="预约号" width="150" />
      <el-table-column prop="department_name" label="科室" width="100" />
      <el-table-column label="医生" width="140">
        <template #default="{ row }">{{ row.doctor_name }} {{ row.doctor_title }}</template>
      </el-table-column>
      <el-table-column label="就诊时间" width="150">
        <template #default="{ row }">{{ row.visit_date }} {{ row.period === 'am' ? '上午' : '下午' }}</template>
      </el-table-column>
      <el-table-column prop="queue_no" label="排队号" width="80" />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ row.status_label }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="挂号费" width="100">
        <template #default="{ row }">
          <span>¥{{ row.reg_fee }}</span>
          <el-tag v-if="row.bill_status === 'unpaid'" type="danger" size="small" class="tag-gap">待缴费</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="symptom" label="症状描述" min-width="160" show-overflow-tooltip />
      <el-table-column label="操作" width="110" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status === 'waiting'" link type="danger" @click="cancel(row)">取消预约</el-button>
          <span v-else class="muted">—</span>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '@/api'

interface Row {
  id: number
  appointment_no: string
  department_name: string
  doctor_name: string
  doctor_title: string
  visit_date: string
  period: string
  queue_no: number
  status: string
  status_label: string
  reg_fee: number
  bill_status?: string
  symptom?: string
}

const rows = ref<Row[]>([])

function statusType(status: string) {
  if (status === 'waiting') return 'warning'
  if (status === 'consulting') return 'primary'
  if (status === 'finished') return 'success'
  return 'info'
}

async function load() {
  const { data } = await api.myAppointments()
  rows.value = data
}

async function cancel(row: Row) {
  await ElMessageBox.confirm(`确认取消 ${row.visit_date} 的预约？`, '取消预约', { type: 'warning' })
  await api.cancelAppointment(row.id)
  ElMessage.success('预约已取消')
  load()
}

onMounted(load)
</script>

<style scoped>
.tag-gap {
  margin-left: 6px;
}
</style>
