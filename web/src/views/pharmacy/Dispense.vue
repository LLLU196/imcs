<template>
  <div class="page">
    <div class="head">
      <h2 class="page-title">发药窗口</h2>
      <el-radio-group v-model="status" size="small" @change="load">
        <el-radio-button label="paid">待发药</el-radio-button>
        <el-radio-button label="dispensed">已发药</el-radio-button>
      </el-radio-group>
    </div>

    <el-table :data="rows" border stripe>
      <el-table-column prop="prescription_no" label="处方号" width="150" />
      <el-table-column prop="patient_name" label="患者" width="100" />
      <el-table-column prop="doctor_name" label="开方医生" width="110" />
      <el-table-column label="药品" min-width="260">
        <template #default="{ row }">
          <div v-for="item in row.items" :key="item.drug_name" class="drug-line">
            {{ item.drug_name }} {{ item.spec }} × {{ item.quantity }}
          </div>
        </template>
      </el-table-column>
      <el-table-column label="金额" width="100">
        <template #default="{ row }">¥{{ row.total_amount }}</template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.status === 'dispensed' ? 'success' : 'warning'" size="small">{{ row.status_label }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status === 'paid'" link type="primary" @click="dispense(row)">核对发药</el-button>
          <span v-else class="muted">已发放</span>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="visible" title="处方明细" width="520px">
      <div v-if="current">
        <p class="line"><span class="muted">患者</span>{{ current.patient_name }}</p>
        <p class="line"><span class="muted">医生</span>{{ current.doctor_name }}</p>
        <el-table :data="current.items" size="small" border>
          <el-table-column prop="drug_name" label="药品" min-width="130" />
          <el-table-column prop="spec" label="规格" width="110" />
          <el-table-column prop="quantity" label="数量" width="70" />
          <el-table-column prop="dosage" label="用法" min-width="130" />
        </el-table>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api, type Prescription } from '@/api'

const rows = ref<Prescription[]>([])
const status = ref('paid')
const visible = ref(false)
const current = ref<Prescription | null>(null)

async function load() {
  const { data } = await api.prescriptions({ status: status.value })
  rows.value = data
}

async function dispense(row: Prescription) {
  current.value = row
  visible.value = true
  await ElMessageBox.confirm('核对药品与处方一致后确认发药，库存将同步扣减。', '发药确认', {
    type: 'warning',
    confirmButtonText: '确认发药'
  })
  await api.dispense(row.id)
  ElMessage.success('发药完成')
  visible.value = false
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

.drug-line {
  font-size: 13px;
  line-height: 1.8;
}

.line {
  margin: 0 0 8px;
  font-size: 14px;
}

.line .muted {
  display: inline-block;
  width: 60px;
}
</style>
