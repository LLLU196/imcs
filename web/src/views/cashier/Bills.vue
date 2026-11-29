<template>
  <div class="page">
    <div class="head">
      <h2 class="page-title">收费窗口</h2>
      <div class="card-row">
        <el-select v-model="status" placeholder="账单状态" clearable style="width: 130px" @change="load">
          <el-option label="待缴费" value="unpaid" />
          <el-option label="已缴费" value="paid" />
          <el-option label="已退费" value="refunded" />
        </el-select>
        <el-input v-model="keyword" placeholder="账单号" style="width: 170px" clearable @keyup.enter="load" />
        <el-button @click="load">查询</el-button>
      </div>
    </div>

    <div class="card-row stats">
      <div class="stat-card">
        <div class="label">今日实收（元）</div>
        <div class="value">{{ Number(summary.paid_amount || 0).toFixed(2) }}</div>
      </div>
      <div class="stat-card">
        <div class="label">今日收费笔数</div>
        <div class="value">{{ summary.paid_count || 0 }}</div>
      </div>
      <div class="stat-card">
        <div class="label">今日待收（元）</div>
        <div class="value">{{ Number(summary.unpaid_amount || 0).toFixed(2) }}</div>
      </div>
    </div>

    <el-table :data="rows" border stripe>
      <el-table-column prop="bill_no" label="账单号" width="150" />
      <el-table-column prop="patient_name" label="患者" width="100" />
      <el-table-column prop="title" label="项目" width="130" />
      <el-table-column label="金额" width="110">
        <template #default="{ row }">¥{{ row.amount }}</template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="tagType(row.status)" size="small">{{ row.status_label }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="生成时间" width="170">
        <template #default="{ row }">{{ row.created_at?.slice(0, 16).replace('T', ' ') }}</template>
      </el-table-column>
      <el-table-column label="缴费时间" width="170">
        <template #default="{ row }">{{ row.paid_at ? row.paid_at.slice(0, 16).replace('T', ' ') : '—' }}</template>
      </el-table-column>
      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status === 'unpaid'" link type="primary" @click="pay(row)">确认收费</el-button>
          <el-button v-else-if="row.status === 'paid'" link type="danger" @click="refund(row)">退费</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api, type Bill } from '@/api'

const rows = ref<Bill[]>([])
const status = ref('unpaid')
const keyword = ref('')
const summary = reactive<{ paid_amount: number; paid_count: number; unpaid_amount: number }>({
  paid_amount: 0,
  paid_count: 0,
  unpaid_amount: 0
})

function tagType(value: string) {
  if (value === 'paid') return 'success'
  if (value === 'unpaid') return 'warning'
  return 'info'
}

async function load() {
  const [bills, summaryRes] = await Promise.all([
    api.bills({ status: status.value || undefined, keyword: keyword.value || undefined }),
    api.billSummary()
  ])
  rows.value = bills.data
  Object.assign(summary, summaryRes.data)
}

async function pay(row: Bill) {
  await ElMessageBox.confirm(`确认收取「${row.title}」费用 ¥${row.amount}？`, '收费确认', { type: 'warning' })
  await api.payBill(row.id)
  ElMessage.success('收费成功')
  load()
}

async function refund(row: Bill) {
  await ElMessageBox.confirm(`确认退费 ¥${row.amount}？`, '退费确认', { type: 'warning' })
  await api.refundBill(row.id)
  ElMessage.success('退费完成')
  load()
}

onMounted(load)
</script>

<style scoped>
.head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.stats {
  margin-bottom: 14px;
}
</style>
