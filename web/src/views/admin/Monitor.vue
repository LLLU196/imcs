<template>
  <div class="page">
    <div class="head">
      <h2 class="page-title">AI 运行监控</h2>
      <div class="card-row">
        <el-date-picker v-model="statDate" type="date" value-format="YYYY-MM-DD" placeholder="日期" @change="load" />
        <el-button @click="load">刷新</el-button>
      </div>
    </div>

    <div class="card-row stats">
      <div class="stat-card">
        <div class="label">调用次数</div>
        <div class="value">{{ overview.total_calls }}</div>
      </div>
      <div class="stat-card">
        <div class="label">成功率</div>
        <div class="value">{{ successRate }}%</div>
      </div>
      <div class="stat-card">
        <div class="label">Token 消耗</div>
        <div class="value">{{ overview.total_tokens }}</div>
      </div>
      <div class="stat-card">
        <div class="label">平均耗时</div>
        <div class="value">{{ overview.avg_latency_ms }} ms</div>
      </div>
      <div class="stat-card">
        <div class="label">检索次数</div>
        <div class="value">{{ overview.rag_queries }}</div>
      </div>
    </div>

    <el-tabs v-model="tab" class="tabs">
      <el-tab-pane label="模型调用日志" name="ai">
        <el-table :data="aiLogs" border stripe size="small">
          <el-table-column prop="created_at" label="时间" width="170">
            <template #default="{ row }">{{ row.created_at?.slice(0, 19).replace('T', ' ') }}</template>
          </el-table-column>
          <el-table-column prop="scene" label="场景" width="130" />
          <el-table-column prop="model" label="模型" width="150" />
          <el-table-column prop="total_tokens" label="Token" width="90" />
          <el-table-column prop="latency_ms" label="耗时(ms)" width="100" />
          <el-table-column label="状态" width="90">
            <template #default="{ row }">
              <el-tag :type="row.status === 'success' ? 'success' : 'danger'" size="small">{{ row.status }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="error" label="错误信息" min-width="200" show-overflow-tooltip />
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="检索日志" name="rag">
        <el-table :data="ragLogs" border stripe size="small">
          <el-table-column prop="created_at" label="时间" width="170">
            <template #default="{ row }">{{ row.created_at?.slice(0, 19).replace('T', ' ') }}</template>
          </el-table-column>
          <el-table-column prop="query" label="查询" min-width="240" show-overflow-tooltip />
          <el-table-column prop="hit_count" label="命中" width="80" />
          <el-table-column prop="latency_ms" label="耗时(ms)" width="100" />
          <el-table-column label="状态" width="90">
            <template #default="{ row }">
              <el-tag :type="row.status === 'success' ? 'success' : 'danger'" size="small">{{ row.status }}</el-tag>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="场景分布" name="scenes">
        <el-table :data="overview.scenes" border stripe size="small">
          <el-table-column prop="scene" label="场景" />
          <el-table-column prop="calls" label="调用次数" width="140" />
          <el-table-column prop="tokens" label="Token" width="140" />
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api } from '@/api'

interface Overview {
  total_calls: number
  success_calls: number
  failed_calls: number
  total_tokens: number
  avg_latency_ms: number
  rag_queries: number
  rag_avg_latency_ms: number
  scenes: { scene: string; calls: number; tokens: number }[]
}

const statDate = ref(new Date().toISOString().slice(0, 10))
const tab = ref('ai')
const aiLogs = ref<Record<string, unknown>[]>([])
const ragLogs = ref<Record<string, unknown>[]>([])
const overview = ref<Overview>({
  total_calls: 0,
  success_calls: 0,
  failed_calls: 0,
  total_tokens: 0,
  avg_latency_ms: 0,
  rag_queries: 0,
  rag_avg_latency_ms: 0,
  scenes: []
})

const successRate = computed(() => {
  if (!overview.value.total_calls) return '—'
  return ((overview.value.success_calls / overview.value.total_calls) * 100).toFixed(1)
})

async function load() {
  const [overviewRes, aiRes, ragRes] = await Promise.all([
    api.monitorOverview(statDate.value),
    api.aiLogs(40),
    api.ragLogs(40)
  ])
  overview.value = overviewRes.data
  aiLogs.value = aiRes.data
  ragLogs.value = ragRes.data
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

.tabs {
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 4px 14px 14px;
}
</style>
