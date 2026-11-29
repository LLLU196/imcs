<template>
  <div class="page" v-if="encounter">
    <div class="head">
      <div>
        <h2 class="page-title">接诊工作台</h2>
        <div class="muted">
          {{ encounter.patient_name }} · {{ encounter.patient_gender || '未知' }} ·
          {{ encounter.patient_age ?? '—' }} 岁 · {{ encounter.department_name }} ·
          {{ encounter.visit_date?.slice(0, 10) }}
        </div>
      </div>
      <el-tag :type="encounter.status === 'submitted' ? 'success' : 'warning'" effect="plain">
        {{ encounter.status === 'submitted' ? '已提交' : '草稿' }}
      </el-tag>
    </div>

    <el-row :gutter="14">
      <el-col :span="15">
        <el-card shadow="never">
          <el-form :model="form" label-width="86px" :disabled="readonly">
            <el-form-item label="主诉">
              <el-input v-model="form.chief_complaint" placeholder="如：咳嗽 3 天，伴低热" />
            </el-form-item>
            <el-form-item label="现病史">
              <el-input v-model="form.present_illness" type="textarea" :rows="3" placeholder="起病时间、症状演变、用药情况" />
            </el-form-item>
            <el-form-item label="既往史">
              <el-input v-model="form.past_history" type="textarea" :rows="2" placeholder="慢性病、手术史、过敏史" />
            </el-form-item>
            <el-form-item label="体格检查">
              <el-input v-model="form.examination" type="textarea" :rows="2" placeholder="体温、咽部、肺部听诊等" />
            </el-form-item>
            <el-form-item label="诊断">
              <el-input v-model="form.diagnosis" placeholder="如：急性上呼吸道感染" />
            </el-form-item>
            <el-form-item label="医嘱">
              <el-input v-model="form.treatment_advice" type="textarea" :rows="3" placeholder="休息、饮水、复诊时间等" />
            </el-form-item>
            <el-form-item label="诊疗费">
              <el-input-number v-model="form.treatment_fee" :min="0" :precision="2" :step="10" />
              <span class="muted fee-tip">提交后自动生成收费账单</span>
            </el-form-item>
          </el-form>

          <div class="actions" v-if="!readonly">
            <el-button @click="saveDraft" :loading="saving">保存草稿</el-button>
            <el-button type="primary" @click="submitEncounter" :loading="saving">提交病历</el-button>
          </div>
        </el-card>
      </el-col>

      <el-col :span="9">
        <el-card shadow="never" class="side-card">
          <template #header>
            <div class="card-header">
              <span>检查申请</span>
              <el-button v-if="!readonly" link type="primary" :loading="ordering" @click="createLabOrder">开具检查</el-button>
            </div>
          </template>
          <el-select v-model="labSelection" multiple placeholder="选择检查项目" :disabled="readonly" class="full">
            <el-option v-for="item in labPresets" :key="item" :label="item" :value="item" />
          </el-select>
          <div class="list">
            <div v-for="order in labOrders" :key="order.id" class="list-item">
              <div>
                <div>{{ order.items.map((i) => i.name).join('、') }}</div>
                <div class="muted">{{ order.order_no }}</div>
              </div>
              <el-tag size="small" :type="order.status === 'reported' ? 'success' : 'info'">{{ order.status_label }}</el-tag>
            </div>
            <div v-if="!labOrders.length" class="empty-hint">暂无检查</div>
          </div>
        </el-card>

        <el-card shadow="never" class="side-card">
          <template #header>
            <div class="card-header">
              <span>处方</span>
              <el-button v-if="!readonly" link type="primary" :loading="prescribing" @click="createPrescription">提交处方</el-button>
            </div>
          </template>

          <div v-if="!readonly" class="drug-picker">
            <el-select v-model="newDrugId" filterable placeholder="选择药品" class="full" @change="addDrug">
              <el-option
                v-for="drug in drugs"
                :key="drug.id"
                :label="`${drug.name} ${drug.spec} ¥${drug.price}`"
                :value="drug.id"
              />
            </el-select>
          </div>

          <el-table :data="prescriptionItems" size="small" border>
            <el-table-column prop="drug_name" label="药品" min-width="110" />
            <el-table-column label="数量" width="92">
              <template #default="{ row }">
                <el-input-number v-model="row.quantity" :min="1" :max="20" size="small" controls-position="right" />
              </template>
            </el-table-column>
            <el-table-column label="用法" width="100">
              <template #default="{ row }">
                <el-input v-model="row.dosage" size="small" placeholder="一次1粒" />
              </template>
            </el-table-column>
            <el-table-column label="" width="46">
              <template #default="{ $index }">
                <el-button link type="danger" @click="prescriptionItems.splice($index, 1)">删</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api, type LabOrder } from '@/api'

interface Drug {
  id: number
  name: string
  spec: string
  price: number
  stock: number
}

interface PrescriptionItem {
  drug_id: number
  drug_name: string
  quantity: number
  dosage: string
}

const route = useRoute()
const encounterId = Number(route.params.id)

const encounter = ref<Record<string, any> | null>(null)
const labOrders = ref<LabOrder[]>([])
const drugs = ref<Drug[]>([])
const labSelection = ref<string[]>([])
const newDrugId = ref<number | null>(null)
const prescriptionItems = ref<PrescriptionItem[]>([])
const saving = ref(false)
const ordering = ref(false)
const prescribing = ref(false)

const labPresets = ['血常规', '尿常规', '肝功能', '肾功能', 'C 反应蛋白', '胸部正位片', '心电图']

const form = reactive({
  chief_complaint: '',
  present_illness: '',
  past_history: '',
  examination: '',
  diagnosis: '',
  treatment_advice: '',
  treatment_fee: 20
})

const readonly = computed(() => encounter.value?.status === 'submitted')

async function load() {
  const { data } = await api.encounter(encounterId)
  encounter.value = data
  Object.assign(form, {
    chief_complaint: data.chief_complaint || '',
    present_illness: data.present_illness || '',
    past_history: data.past_history || '',
    examination: data.examination || '',
    diagnosis: data.diagnosis || '',
    treatment_advice: data.treatment_advice || '',
    treatment_fee: 20
  })
  const orders = await api.ordersOfEncounter(encounterId)
  labOrders.value = orders.data
}

async function saveDraft() {
  saving.value = true
  try {
    await api.saveEncounter(encounterId, { ...form })
    ElMessage.success('草稿已保存')
    load()
  } finally {
    saving.value = false
  }
}

async function submitEncounter() {
  if (!form.diagnosis) {
    ElMessage.warning('提交前请填写诊断')
    return
  }
  saving.value = true
  try {
    await api.submitEncounter(encounterId, { ...form })
    ElMessage.success('病历已提交')
    load()
  } finally {
    saving.value = false
  }
}

async function createLabOrder() {
  if (!labSelection.value.length) {
    ElMessage.warning('请先选择检查项目')
    return
  }
  ordering.value = true
  try {
    await api.createLabOrder({
      encounter_id: encounterId,
      items: labSelection.value.map((name) => ({ name }))
    })
    ElMessage.success('检查已开具')
    labSelection.value = []
    load()
  } finally {
    ordering.value = false
  }
}

function addDrug(id: number) {
  const drug = drugs.value.find((item) => item.id === id)
  if (!drug) return
  prescriptionItems.value.push({
    drug_id: drug.id,
    drug_name: drug.name,
    quantity: 1,
    dosage: '一次1片，一日3次'
  })
  newDrugId.value = null
}

async function createPrescription() {
  if (!prescriptionItems.value.length) {
    ElMessage.warning('请先添加药品')
    return
  }
  prescribing.value = true
  try {
    await api.createPrescription({
      encounter_id: encounterId,
      items: prescriptionItems.value.map((item) => ({
        drug_id: item.drug_id,
        quantity: item.quantity,
        dosage: item.dosage,
        frequency: '一日3次',
        days: 3
      }))
    })
    ElMessage.success('处方已提交，患者缴费后可取药')
    prescriptionItems.value = []
  } finally {
    prescribing.value = false
  }
}

onMounted(async () => {
  await load()
  const { data } = await api.drugs()
  drugs.value = data
})
</script>

<style scoped>
.head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.head .page-title {
  margin-bottom: 4px;
}

.actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  border-top: 1px solid #f0f2f5;
  padding-top: 14px;
}

.side-card {
  margin-bottom: 14px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 14px;
}

.full {
  width: 100%;
}

.list {
  margin-top: 10px;
}

.list-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px dashed #eef1f5;
  font-size: 13px;
}

.drug-picker {
  margin-bottom: 10px;
}

.fee-tip {
  margin-left: 10px;
}
</style>
