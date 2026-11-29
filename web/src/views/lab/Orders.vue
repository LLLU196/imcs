<template>
  <div class="page">
    <div class="head">
      <h2 class="page-title">检查申请与报告录入</h2>
      <el-radio-group v-model="status" size="small" @change="load">
        <el-radio-button label="">全部</el-radio-button>
        <el-radio-button label="pending">待采样</el-radio-button>
        <el-radio-button label="sampled">待出报告</el-radio-button>
        <el-radio-button label="reported">已出报告</el-radio-button>
      </el-radio-group>
    </div>

    <el-table :data="orders" border stripe>
      <el-table-column prop="order_no" label="申请单号" width="150" />
      <el-table-column prop="patient_name" label="患者" width="100" />
      <el-table-column prop="department_name" label="科室" width="100" />
      <el-table-column prop="doctor_name" label="开单医生" width="110" />
      <el-table-column label="检查项目" min-width="200">
        <template #default="{ row }">{{ itemNames(row.items) }}</template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.status === 'reported' ? 'success' : 'info'" size="small">{{ row.status_label }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="150" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status === 'pending'" link type="primary" @click="sample(row)">确认采样</el-button>
          <el-button v-if="row.status === 'sampled'" link type="primary" @click="openReport(row)">录入报告</el-button>
          <span v-if="row.status === 'reported'" class="muted">已完成</span>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" title="录入检查结果" width="680px">
      <el-form :model="reportForm" label-width="90px">
        <el-form-item label="报告类型">
          <el-input v-model="reportForm.category" />
        </el-form-item>
        <el-form-item label="检查结论">
          <el-input v-model="reportForm.conclusion" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>

      <div class="items-head">
        <span>检查项目</span>
        <el-button link type="primary" @click="addItem">添加项目</el-button>
      </div>

      <el-table :data="reportForm.items" size="small" border>
        <el-table-column label="项目" min-width="120">
          <template #default="{ row }"><el-input v-model="row.name" size="small" /></template>
        </el-table-column>
        <el-table-column label="结果" width="110">
          <template #default="{ row }"><el-input v-model="row.value" size="small" /></template>
        </el-table-column>
        <el-table-column label="单位" width="90">
          <template #default="{ row }"><el-input v-model="row.unit" size="small" /></template>
        </el-table-column>
        <el-table-column label="参考区间" width="130">
          <template #default="{ row }"><el-input v-model="row.ref_range" size="small" /></template>
        </el-table-column>
        <el-table-column label="提示" width="100">
          <template #default="{ row }">
            <el-select v-model="row.flag" size="small">
              <el-option label="正常" value="正常" />
              <el-option label="偏高" value="偏高" />
              <el-option label="偏低" value="偏低" />
            </el-select>
          </template>
        </el-table-column>
        <el-table-column width="50">
          <template #default="{ $index }">
            <el-button link type="danger" @click="reportForm.items.splice($index, 1)">删</el-button>
          </template>
        </el-table-column>
      </el-table>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitReport">提交并生成解读</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { api, type LabOrder } from '@/api'

interface ResultItem {
  name: string
  value: string
  unit: string
  ref_range: string
  flag: string
}

const orders = ref<LabOrder[]>([])
const status = ref('pending')
const dialogVisible = ref(false)
const submitting = ref(false)
const currentOrder = ref<LabOrder | null>(null)

const reportForm = reactive({
  category: '血常规',
  conclusion: '',
  items: [] as ResultItem[]
})

async function load() {
  const { data } = await api.labOrders(status.value || undefined)
  orders.value = data
}

function itemNames(items: { name: string }[]) {
  return items.map((item) => item.name).join('、')
}

async function sample(row: LabOrder) {
  await api.sampleOrder(row.id)
  ElMessage.success('已确认采样')
  load()
}

function addItem() {
  reportForm.items.push({ name: '', value: '', unit: '', ref_range: '', flag: '正常' })
}

function openReport(row: LabOrder) {
  currentOrder.value = row
  reportForm.category = row.items[0]?.name?.includes('血') ? '血常规' : '常规检查'
  reportForm.conclusion = ''
  reportForm.items = row.items.map((item) => ({
    name: item.name,
    value: '',
    unit: '',
    ref_range: '',
    flag: '正常'
  }))
  dialogVisible.value = true
}

async function submitReport() {
  if (!currentOrder.value) return
  if (reportForm.items.some((item) => !item.name || !item.value)) {
    ElMessage.warning('请填写完整的检查项目与结果')
    return
  }
  submitting.value = true
  try {
    await api.createReport({
      order_id: currentOrder.value.id,
      category: reportForm.category,
      conclusion: reportForm.conclusion,
      items: reportForm.items
    })
    ElMessage.success('报告已提交，正在生成 AI 解读')
    dialogVisible.value = false
    load()
  } finally {
    submitting.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.items-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 14px;
  margin: 8px 0;
}
</style>
