<template>
  <div class="page">
    <h2 class="page-title">缴费与取药</h2>
    <el-tabs v-model="tab">
      <el-tab-pane label="待缴账单" name="bills">
        <div class="tip">线上仅展示账单信息，请到一楼收费窗口完成缴费。</div>
        <el-table :data="bills" border stripe>
          <el-table-column prop="bill_no" label="账单号" width="150" />
          <el-table-column prop="title" label="收费项目" width="140" />
          <el-table-column label="金额" width="110">
            <template #default="{ row }">¥{{ row.amount }}</template>
          </el-table-column>
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="row.status === 'paid' ? 'success' : 'danger'" size="small">{{ row.status_label }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="created_at" label="生成时间" min-width="160">
            <template #default="{ row }">{{ row.created_at?.slice(0, 16).replace('T', ' ') }}</template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="我的处方" name="prescriptions">
        <el-table :data="prescriptions" border stripe>
          <el-table-column prop="prescription_no" label="处方号" width="150" />
          <el-table-column prop="doctor_name" label="开方医生" width="120" />
          <el-table-column label="药品" min-width="240">
            <template #default="{ row }">
              <div v-for="item in row.items" :key="item.drug_name" class="drug-line">
                {{ item.drug_name }} {{ item.spec }} × {{ item.quantity }}
                <span class="muted">{{ item.dosage }} {{ item.frequency }}</span>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="金额" width="100">
            <template #default="{ row }">¥{{ row.total_amount }}</template>
          </el-table-column>
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="prescriptionType(row.status)" size="small">{{ row.status_label }}</el-tag>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api, type Bill, type Prescription } from '@/api'

const tab = ref('bills')
const bills = ref<Bill[]>([])
const prescriptions = ref<Prescription[]>([])

function prescriptionType(status: string) {
  if (status === 'dispensed') return 'success'
  if (status === 'pending_payment') return 'warning'
  if (status === 'cancelled') return 'info'
  return 'primary'
}

async function load() {
  const [billRes, prescriptionRes] = await Promise.all([api.myBills(), api.myPrescriptions()])
  bills.value = billRes.data
  prescriptions.value = prescriptionRes.data
}

onMounted(load)
</script>

<style scoped>
.tip {
  font-size: 13px;
  color: #8a919f;
  margin-bottom: 10px;
}

.drug-line {
  font-size: 13px;
  line-height: 1.8;
}

.drug-line .muted {
  margin-left: 8px;
}
</style>
