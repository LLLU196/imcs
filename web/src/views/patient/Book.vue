<template>
  <div class="page">
    <el-steps :active="step" align-center class="steps">
      <el-step title="选择科室" />
      <el-step title="选择医生" />
      <el-step title="选择号源" />
    </el-steps>

    <div v-if="step === 0" class="grid">
      <div v-for="item in departments" :key="item.id" class="card" @click="pickDepartment(item)">
        <div class="card-title">{{ item.name }}</div>
        <div class="muted">{{ item.location }}</div>
        <div class="desc">{{ item.description }}</div>
      </div>
    </div>

    <div v-else-if="step === 1">
      <el-button link @click="back">返回科室</el-button>
      <div class="grid">
        <div v-for="item in doctors" :key="item.id" class="card" @click="pickDoctor(item)">
          <div class="card-title">
            {{ item.name }}
            <el-tag size="small" effect="plain">{{ item.title }}</el-tag>
          </div>
          <div class="desc">擅长：{{ item.specialty || '常见病诊治' }}</div>
          <div class="muted">挂号费 ¥{{ item.reg_fee }}</div>
        </div>
        <div v-if="!doctors.length" class="empty-hint">该科室暂无可预约医生</div>
      </div>
    </div>

    <div v-else>
      <el-button link @click="step = 1">返回医生</el-button>
      <div class="doctor-bar">
        <strong>{{ selectedDoctor?.name }}</strong>
        <span class="muted">{{ selectedDoctor?.title }} · {{ selectedDepartment?.name }}</span>
      </div>
      <div v-for="group in groupedSchedules" :key="group.date" class="day-group">
        <div class="day-label">{{ group.date }} {{ weekday(group.date) }}</div>
        <div class="slots">
          <div
            v-for="slot in group.slots"
            :key="slot.id"
            class="slot"
            :class="{ disabled: slot.remaining === 0 }"
            @click="openConfirm(slot)"
          >
            <div class="slot-period">{{ slot.period === 'am' ? '上午' : '下午' }}</div>
            <div class="muted">剩余 {{ slot.remaining }} 号</div>
          </div>
        </div>
      </div>
      <div v-if="!schedules.length" class="empty-hint">近 7 天没有可预约号源</div>
    </div>

    <el-dialog v-model="confirmVisible" title="确认预约" width="420px">
      <div v-if="selectedSlot" class="confirm-info">
        <p><span class="muted">就诊时间</span>{{ selectedSlot.work_date }} {{ selectedSlot.period === 'am' ? '上午' : '下午' }}</p>
        <p><span class="muted">医生</span>{{ selectedSlot.doctor_name }} {{ selectedSlot.title }}</p>
        <p><span class="muted">挂号费</span>¥{{ selectedSlot.reg_fee }}</p>
      </div>
      <el-input v-model="symptom" type="textarea" :rows="3" maxlength="200" show-word-limit placeholder="简单描述症状，便于医生提前了解（选填）" />
      <template #footer>
        <el-button @click="confirmVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submit">确认挂号</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api, type Department, type Doctor, type Schedule } from '@/api'

const router = useRouter()
const step = ref(0)
const departments = ref<Department[]>([])
const doctors = ref<Doctor[]>([])
const schedules = ref<Schedule[]>([])
const selectedDepartment = ref<Department | null>(null)
const selectedDoctor = ref<Doctor | null>(null)
const selectedSlot = ref<Schedule | null>(null)
const confirmVisible = ref(false)
const submitting = ref(false)
const symptom = ref('')

const groupedSchedules = computed(() => {
  const map = new Map<string, Schedule[]>()
  for (const item of schedules.value) {
    if (!map.has(item.work_date)) map.set(item.work_date, [])
    map.get(item.work_date)!.push(item)
  }
  return Array.from(map.entries()).map(([date, slots]) => ({ date, slots }))
})

function weekday(value: string) {
  return ['周日', '周一', '周二', '周三', '周四', '周五', '周六'][new Date(value).getDay()]
}

async function loadDepartments() {
  const { data } = await api.departments()
  departments.value = data
}

async function pickDepartment(item: Department) {
  selectedDepartment.value = item
  const { data } = await api.doctors({ department_id: item.id })
  doctors.value = data
  step.value = 1
}

async function pickDoctor(item: Doctor) {
  selectedDoctor.value = item
  const today = new Date().toISOString().slice(0, 10)
  const { data } = await api.schedules({
    doctor_id: item.id,
    date_from: today,
    only_available: true
  })
  schedules.value = data
  step.value = 2
}

function back() {
  step.value = 0
}

function openConfirm(slot: Schedule) {
  if (slot.remaining === 0) return
  selectedSlot.value = slot
  symptom.value = ''
  confirmVisible.value = true
}

async function submit() {
  if (!selectedSlot.value) return
  submitting.value = true
  try {
    await api.book({ schedule_id: selectedSlot.value.id, symptom: symptom.value })
    ElMessage.success('挂号成功，请在「我的预约」中查看')
    confirmVisible.value = false
    router.push('/patient/appointments')
  } finally {
    submitting.value = false
  }
}

onMounted(loadDepartments)
</script>

<style scoped>
.steps {
  background: #fff;
  padding: 20px 16px;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  margin-bottom: 16px;
}

.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 12px;
}

.card {
  padding: 16px;
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  cursor: pointer;
  transition: border-color 0.2s;
}

.card:hover {
  border-color: #a8c4f5;
}

.card-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 500;
  margin-bottom: 6px;
}

.desc {
  font-size: 13px;
  color: #5f6875;
  margin: 6px 0;
  line-height: 1.6;
}

.doctor-bar {
  display: flex;
  gap: 10px;
  align-items: baseline;
  margin: 10px 0 14px;
}

.day-group {
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 14px 16px;
  margin-bottom: 10px;
}

.day-label {
  font-size: 14px;
  font-weight: 500;
  margin-bottom: 10px;
}

.slots {
  display: flex;
  gap: 10px;
}

.slot {
  width: 120px;
  padding: 10px 12px;
  border: 1px solid #dcdfe6;
  border-radius: 6px;
  text-align: center;
  cursor: pointer;
}

.slot:hover {
  border-color: #2f6fed;
}

.slot.disabled {
  background: #f5f7fa;
  color: #b6bcc6;
  cursor: not-allowed;
}

.slot-period {
  font-size: 14px;
  margin-bottom: 4px;
}

.confirm-info p {
  margin: 0 0 8px;
  font-size: 14px;
}

.confirm-info .muted {
  display: inline-block;
  width: 70px;
}
</style>
