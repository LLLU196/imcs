<template>
  <div class="page">
    <div class="head">
      <h2 class="page-title">我的检查报告</h2>
      <el-button link @click="load">刷新</el-button>
    </div>

    <el-table :data="rows" border stripe @row-click="openDetail">
      <el-table-column prop="report_no" label="报告号" width="150" />
      <el-table-column prop="category" label="类型" width="110" />
      <el-table-column prop="doctor_name" label="开单医生" width="120" />
      <el-table-column prop="conclusion" label="检查结论" min-width="200" show-overflow-tooltip />
      <el-table-column label="状态" width="110">
        <template #default="{ row }">
          <el-tag :type="row.status === 'interpreted' ? 'success' : row.status === 'failed' ? 'danger' : 'info'" size="small">
            {{ row.status_label }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="出具时间" width="180">
        <template #default="{ row }">{{ row.created_at?.slice(0, 16).replace('T', ' ') }}</template>
      </el-table-column>
    </el-table>

    <el-drawer v-model="visible" title="报告详情" size="560px">
      <div v-if="current">
        <h4 class="block-title">检查项目</h4>
        <el-table :data="current.items" border size="small">
          <el-table-column prop="name" label="项目" />
          <el-table-column prop="value" label="结果" width="90" />
          <el-table-column prop="unit" label="单位" width="80" />
          <el-table-column prop="ref_range" label="参考区间" width="120" />
          <el-table-column label="提示" width="70">
            <template #default="{ row }">
              <span :class="row.flag === '偏高' || row.flag === '偏低' ? 'abnormal' : ''">{{ row.flag || '-' }}</span>
            </template>
          </el-table-column>
        </el-table>

        <h4 class="block-title">医生结论</h4>
        <p class="paragraph">{{ current.conclusion || '未见明显异常' }}</p>

        <h4 class="block-title">AI 解读</h4>
        <div v-if="current.ai_interpretation" class="interpret">{{ current.ai_interpretation }}</div>
        <div v-else class="muted">
          {{ current.status === 'failed' ? '解读失败，请稍后重试' : '解读生成中，请稍后刷新' }}
          <el-button link type="primary" @click="refreshCurrent">刷新</el-button>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api, type LabReport } from '@/api'

const rows = ref<LabReport[]>([])
const visible = ref(false)
const current = ref<LabReport | null>(null)

async function load() {
  const { data } = await api.myReports()
  rows.value = data
}

async function openDetail(row: LabReport) {
  current.value = row
  visible.value = true
  if (!row.ai_interpretation) {
    const { data } = await api.reportDetail(row.id)
    current.value = data
  }
}

async function refreshCurrent() {
  if (!current.value) return
  const { data } = await api.reportDetail(current.value.id)
  current.value = data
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

.block-title {
  font-size: 14px;
  font-weight: 500;
  margin: 18px 0 10px;
}

.paragraph {
  font-size: 14px;
  line-height: 1.8;
  margin: 0;
}

.interpret {
  font-size: 14px;
  line-height: 1.9;
  white-space: pre-wrap;
  background: #f7f9fc;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  padding: 14px 16px;
}

.abnormal {
  color: #d03050;
  font-weight: 500;
}
</style>
