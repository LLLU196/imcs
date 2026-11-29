<template>
  <div class="page">
    <h2 class="page-title">科室与排班</h2>
    <el-tabs v-model="tab">
      <el-tab-pane label="科室" name="departments">
        <div class="toolbar">
          <el-button type="primary" @click="openDepartment()">新增科室</el-button>
        </div>
        <el-table :data="departments" border stripe>
          <el-table-column prop="name" label="科室" width="120" />
          <el-table-column prop="code" label="编码" width="100" />
          <el-table-column prop="location" label="位置" width="160" />
          <el-table-column prop="description" label="简介" min-width="240" show-overflow-tooltip />
          <el-table-column label="状态" width="90">
            <template #default="{ row }">
              <el-tag :type="row.is_active ? 'success' : 'info'" size="small">{{ row.is_active ? '启用' : '停用' }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="90">
            <template #default="{ row }">
              <el-button link type="primary" @click="openDepartment(row)">编辑</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="医生" name="doctors">
        <div class="toolbar">
          <el-button type="primary" @click="openDoctor">新增医生档案</el-button>
        </div>
        <el-table :data="doctors" border stripe>
          <el-table-column prop="name" label="姓名" width="110" />
          <el-table-column prop="department_name" label="科室" width="110" />
          <el-table-column prop="title" label="职称" width="120" />
          <el-table-column prop="specialty" label="擅长" min-width="220" show-overflow-tooltip />
          <el-table-column label="挂号费" width="100">
            <template #default="{ row }">¥{{ row.reg_fee }}</template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="排班" name="schedules">
        <div class="toolbar">
          <el-select v-model="filterDoctor" placeholder="选择医生" clearable style="width: 200px" @change="loadSchedules">
            <el-option v-for="item in doctors" :key="item.id" :label="item.name" :value="item.id" />
          </el-select>
          <el-button @click="loadSchedules">查询</el-button>
          <el-button type="primary" @click="openSchedule">批量生成号源</el-button>
        </div>
        <el-table :data="schedules" border stripe max-height="480">
          <el-table-column prop="work_date" label="日期" width="120" />
          <el-table-column label="时段" width="80">
            <template #default="{ row }">{{ row.period === 'am' ? '上午' : '下午' }}</template>
          </el-table-column>
          <el-table-column prop="doctor_name" label="医生" width="100" />
          <el-table-column prop="department_name" label="科室" width="100" />
          <el-table-column label="号源" width="120">
            <template #default="{ row }">{{ row.booked_slots }} / {{ row.total_slots }}</template>
          </el-table-column>
          <el-table-column label="状态" width="90">
            <template #default="{ row }">
              <el-tag :type="row.status === 'open' ? 'success' : 'info'" size="small">
                {{ row.status === 'open' ? '可预约' : row.status === 'full' ? '已约满' : '停诊' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100">
            <template #default="{ row }">
              <el-button link type="primary" @click="toggleSchedule(row)">
                {{ row.status === 'closed' ? '恢复' : '停诊' }}
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>

    <el-dialog v-model="departmentVisible" :title="departmentForm.id ? '编辑科室' : '新增科室'" width="460px">
      <el-form :model="departmentForm" label-width="80px">
        <el-form-item label="科室名称"><el-input v-model="departmentForm.name" /></el-form-item>
        <el-form-item label="科室编码"><el-input v-model="departmentForm.code" :disabled="Boolean(departmentForm.id)" /></el-form-item>
        <el-form-item label="位置"><el-input v-model="departmentForm.location" /></el-form-item>
        <el-form-item label="简介"><el-input v-model="departmentForm.description" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="启用"><el-switch v-model="departmentForm.is_active" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="departmentVisible = false">取消</el-button>
        <el-button type="primary" @click="saveDepartment">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="doctorVisible" title="新增医生档案" width="460px">
      <el-form :model="doctorForm" label-width="88px">
        <el-form-item label="医生账号">
          <el-select v-model="doctorForm.user_id" filterable placeholder="选择医生角色账号" style="width: 100%">
            <el-option v-for="item in doctorAccounts" :key="item.id" :label="`${item.full_name}（${item.username}）`" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="所属科室">
          <el-select v-model="doctorForm.department_id" style="width: 100%">
            <el-option v-for="item in departments" :key="item.id" :label="item.name" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="职称"><el-input v-model="doctorForm.title" /></el-form-item>
        <el-form-item label="擅长"><el-input v-model="doctorForm.specialty" /></el-form-item>
        <el-form-item label="挂号费"><el-input-number v-model="doctorForm.reg_fee" :min="0" :precision="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="doctorVisible = false">取消</el-button>
        <el-button type="primary" @click="saveDoctor">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="scheduleVisible" title="批量生成号源" width="440px">
      <el-form :model="scheduleForm" label-width="90px">
        <el-form-item label="医生">
          <el-select v-model="scheduleForm.doctor_id" style="width: 100%">
            <el-option v-for="item in doctors" :key="item.id" :label="item.name" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="日期范围">
          <el-date-picker
            v-model="scheduleRange"
            type="daterange"
            value-format="YYYY-MM-DD"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
          />
        </el-form-item>
        <el-form-item label="每时段号数">
          <el-input-number v-model="scheduleForm.total_slots" :min="1" :max="60" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="scheduleVisible = false">取消</el-button>
        <el-button type="primary" @click="saveSchedule">生成</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { api, type Department, type Doctor, type Schedule } from '@/api'

const tab = ref('departments')
const departments = ref<Department[]>([])
const doctors = ref<Doctor[]>([])
const schedules = ref<Schedule[]>([])
const doctorAccounts = ref<{ id: number; full_name: string; username: string }[]>([])
const filterDoctor = ref<number | null>(null)

const departmentVisible = ref(false)
const doctorVisible = ref(false)
const scheduleVisible = ref(false)
const scheduleRange = ref<string[]>([])

const departmentForm = reactive({ id: 0, name: '', code: '', description: '', location: '', is_active: true })
const doctorForm = reactive({ user_id: null as number | null, department_id: null as number | null, title: '主治医师', specialty: '', reg_fee: 20, is_active: true })
const scheduleForm = reactive({ doctor_id: null as number | null, total_slots: 20 })

async function loadBase() {
  const [deptRes, doctorRes] = await Promise.all([api.departments(), api.doctors()])
  departments.value = deptRes.data
  doctors.value = doctorRes.data
  const accountRes = await api.users({ role: 'doctor' })
  doctorAccounts.value = accountRes.data
}

async function loadSchedules() {
  const today = new Date().toISOString().slice(0, 10)
  const { data } = await api.schedules({ doctor_id: filterDoctor.value || undefined, date_from: today })
  schedules.value = data
}

function openDepartment(row?: Department) {
  Object.assign(departmentForm, {
    id: row?.id || 0,
    name: row?.name || '',
    code: row?.code || '',
    description: row?.description || '',
    location: row?.location || '',
    is_active: row?.is_active ?? true
  })
  departmentVisible.value = true
}

async function saveDepartment() {
  const payload = { ...departmentForm }
  if (departmentForm.id) {
    await api.updateDepartment(departmentForm.id, payload)
  } else {
    await api.createDepartment(payload)
  }
  ElMessage.success('已保存')
  departmentVisible.value = false
  loadBase()
}

function openDoctor() {
  Object.assign(doctorForm, { user_id: null, department_id: null, title: '主治医师', specialty: '', reg_fee: 20, is_active: true })
  doctorVisible.value = true
}

async function saveDoctor() {
  if (!doctorForm.user_id || !doctorForm.department_id) {
    ElMessage.warning('请选择账号与科室')
    return
  }
  await api.createDoctor({ ...doctorForm })
  ElMessage.success('医生档案已创建')
  doctorVisible.value = false
  loadBase()
}

function openSchedule() {
  Object.assign(scheduleForm, { doctor_id: filterDoctor.value, total_slots: 20 })
  scheduleRange.value = []
  scheduleVisible.value = true
}

async function saveSchedule() {
  if (!scheduleForm.doctor_id || scheduleRange.value.length !== 2) {
    ElMessage.warning('请选择医生和日期范围')
    return
  }
  const { data } = await api.generateSchedules({
    doctor_id: scheduleForm.doctor_id,
    start_date: scheduleRange.value[0],
    end_date: scheduleRange.value[1],
    periods: ['am', 'pm'],
    total_slots: scheduleForm.total_slots
  })
  ElMessage.success(data.message)
  scheduleVisible.value = false
  loadSchedules()
}

async function toggleSchedule(row: Schedule) {
  await api.setScheduleStatus(row.id, row.status === 'closed' ? 'open' : 'closed')
  loadSchedules()
}

onMounted(async () => {
  await loadBase()
  await loadSchedules()
})
</script>

<style scoped>
.toolbar {
  display: flex;
  gap: 10px;
  margin-bottom: 12px;
}
</style>
