<template>
  <div class="page">
    <div class="head">
      <h2 class="page-title">账号管理</h2>
      <div class="card-row">
        <el-select v-model="role" placeholder="全部角色" clearable style="width: 140px" @change="load">
          <el-option v-for="item in roleOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
        <el-input v-model="keyword" placeholder="姓名或用户名" style="width: 180px" clearable @keyup.enter="load" />
        <el-button @click="load">查询</el-button>
        <el-button type="primary" @click="dialogVisible = true">新增员工账号</el-button>
      </div>
    </div>

    <el-table :data="rows" border stripe>
      <el-table-column prop="username" label="用户名" width="140" />
      <el-table-column prop="full_name" label="姓名" width="120" />
      <el-table-column prop="role_label" label="角色" width="120" />
      <el-table-column prop="phone" label="手机号" width="140">
        <template #default="{ row }">{{ row.phone || '—' }}</template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'info'" size="small">{{ row.is_active ? '正常' : '已停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="110">
        <template #default="{ row }">
          <el-button v-if="row.role !== 'admin'" link type="danger" @click="toggle(row)">
            {{ row.is_active ? '停用' : '启用' }}
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" title="新增员工账号" width="460px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="姓名"><el-input v-model="form.full_name" /></el-form-item>
        <el-form-item label="用户名"><el-input v-model="form.username" /></el-form-item>
        <el-form-item label="手机号"><el-input v-model="form.phone" /></el-form-item>
        <el-form-item label="角色">
          <el-select v-model="form.role" style="width: 100%">
            <el-option v-for="item in roleOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="初始密码"><el-input v-model="form.password" placeholder="至少 6 位" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '@/api'

interface Row {
  id: number
  username: string
  full_name: string
  role: string
  role_label: string
  phone?: string
  is_active: boolean
}

const rows = ref<Row[]>([])
const roleOptions = ref<{ value: string; label: string }[]>([])
const role = ref('')
const keyword = ref('')
const dialogVisible = ref(false)
const form = reactive({ full_name: '', username: '', phone: '', role: 'doctor', password: '' })

async function load() {
  const { data } = await api.users({ role: role.value || undefined, keyword: keyword.value || undefined })
  rows.value = data
}

async function save() {
  if (!form.full_name || !form.username || !form.password) {
    ElMessage.warning('请填写完整信息')
    return
  }
  await api.createStaff({ ...form })
  ElMessage.success('账号已创建')
  dialogVisible.value = false
  load()
}

async function toggle(row: Row) {
  await ElMessageBox.confirm(`确认${row.is_active ? '停用' : '启用'}账号 ${row.username}？`, '提示', { type: 'warning' })
  await api.toggleUser(row.id)
  load()
}

onMounted(async () => {
  const { data } = await api.roles()
  roleOptions.value = data
  load()
})
</script>

<style scoped>
.head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
