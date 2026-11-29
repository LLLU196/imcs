<template>
  <div class="page">
    <div class="head">
      <h2 class="page-title">知识库</h2>
      <div class="card-row">
        <el-button @click="dialogVisible = true">新增文档</el-button>
        <el-button @click="load">刷新</el-button>
      </div>
    </div>

    <el-table :data="rows" border stripe>
      <el-table-column prop="title" label="标题" min-width="220" />
      <el-table-column prop="category" label="分类" width="120" />
      <el-table-column prop="department_name" label="所属科室" width="120">
        <template #default="{ row }">{{ row.department_name || '通用' }}</template>
      </el-table-column>
      <el-table-column label="状态" width="110">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ row.status_label }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="chunk_count" label="子块数" width="90" />
      <el-table-column label="操作" width="150">
        <template #default="{ row }">
          <el-button link type="primary" @click="reindex(row)">重新入库</el-button>
          <el-button link type="danger" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-card shadow="never" class="search-card">
      <template #header>检索测试</template>
      <div class="card-row">
        <el-input v-model="query" placeholder="输入问题，查看命中的父块" style="width: 420px" @keyup.enter="search" />
        <el-select v-model="category" clearable placeholder="全部分类" style="width: 140px">
          <el-option label="诊疗指南" value="诊疗指南" />
          <el-option label="检验参考" value="检验参考" />
        </el-select>
        <el-button type="primary" :loading="searching" @click="search">检索</el-button>
      </div>
      <div v-if="hits.length" class="hits">
        <div v-for="(hit, index) in hits" :key="index" class="hit">
          <div class="hit-title">{{ hit.title }} · {{ hit.section_path.join(' > ') }}</div>
          <div class="hit-content">{{ hit.content.slice(0, 300) }}</div>
        </div>
      </div>
      <div v-else-if="searched" class="empty-hint">没有命中内容</div>
    </el-card>

    <el-dialog v-model="dialogVisible" title="新增知识文档" width="700px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="标题"><el-input v-model="form.title" placeholder="如：血脂异常诊疗指南" /></el-form-item>
        <el-form-item label="分类">
          <el-select v-model="form.category" style="width: 200px">
            <el-option label="诊疗指南" value="诊疗指南" />
            <el-option label="检验参考" value="检验参考" />
            <el-option label="药品说明" value="药品说明" />
          </el-select>
        </el-form-item>
        <el-form-item label="所属科室">
          <el-select v-model="form.department_id" clearable placeholder="通用" style="width: 200px">
            <el-option v-for="item in departments" :key="item.id" :label="item.name" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="正文">
          <el-input
            v-model="form.content"
            type="textarea"
            :rows="16"
            placeholder="支持 Markdown，用 ## 标题划分章节，章节会作为父块保留上下文"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存并入库</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api, type Department } from '@/api'

interface DocRow {
  id: number
  title: string
  category: string
  department_name?: string
  status: string
  status_label: string
  chunk_count: number
  error_msg?: string
}

interface Hit {
  title: string
  section_path: string[]
  content: string
}

const rows = ref<DocRow[]>([])
const departments = ref<Department[]>([])
const dialogVisible = ref(false)
const saving = ref(false)
const searching = ref(false)
const searched = ref(false)
const query = ref('')
const category = ref('')
const hits = ref<Hit[]>([])

const form = reactive({ title: '', category: '诊疗指南', department_id: null as number | null, content: '' })

function statusType(status: string) {
  if (status === 'ready') return 'success'
  if (status === 'failed') return 'danger'
  if (status === 'processing') return 'warning'
  return 'info'
}

async function load() {
  const { data } = await api.knowledgeDocs()
  rows.value = data
}

async function save() {
  if (!form.title || !form.content) {
    ElMessage.warning('请填写标题与正文')
    return
  }
  saving.value = true
  try {
    await api.createKnowledge({ ...form })
    ElMessage.success('已提交，后台正在向量化')
    dialogVisible.value = false
    Object.assign(form, { title: '', category: '诊疗指南', department_id: null, content: '' })
    setTimeout(load, 1500)
  } finally {
    saving.value = false
  }
}

async function reindex(row: DocRow) {
  await api.reindexKnowledge(row.id)
  ElMessage.success('已提交重新入库')
  setTimeout(load, 1500)
}

async function remove(row: DocRow) {
  await ElMessageBox.confirm(`删除「${row.title}」后向量数据一并清除，确认？`, '提示', { type: 'warning' })
  await api.deleteKnowledge(row.id)
  ElMessage.success('已删除')
  load()
}

async function search() {
  if (!query.value) return
  searching.value = true
  searched.value = true
  try {
    const { data } = await api.searchKnowledge({ query: query.value, category: category.value || undefined, top_k: 3 })
    hits.value = data
  } finally {
    searching.value = false
  }
}

onMounted(async () => {
  await load()
  const { data } = await api.departments()
  departments.value = data
})
</script>

<style scoped>
.head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.search-card {
  margin-top: 16px;
}

.hits {
  margin-top: 14px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.hit {
  border: 1px solid #ebeef5;
  border-radius: 6px;
  padding: 10px 14px;
}

.hit-title {
  font-size: 13px;
  color: #2f6fed;
  margin-bottom: 6px;
}

.hit-content {
  font-size: 13px;
  line-height: 1.8;
  color: #4b5563;
}
</style>
