<template>
  <div class="page assistant">
    <div class="threads">
      <el-button type="primary" plain class="new-btn" @click="newThread">新建咨询</el-button>
      <div class="thread-list">
        <div
          v-for="item in threads"
          :key="item.thread_id"
          class="thread"
          :class="{ active: item.thread_id === currentThread }"
          @click="switchThread(item.thread_id)"
        >
          <span class="thread-title">{{ item.title }}</span>
          <el-icon class="thread-del" @click.stop="removeThread(item.thread_id)"><Delete /></el-icon>
        </div>
        <div v-if="!threads.length" class="empty-hint">还没有咨询记录</div>
      </div>
    </div>

    <div class="chat">
      <div ref="chatRef" class="chat-box">
        <div v-if="!messages.length" class="intro">
          <h3>智能分诊助手</h3>
          <p class="muted">描述不适症状，我会推荐就诊科室，并告诉您近期可预约的号源。</p>
          <div class="samples">
            <div v-for="item in samples" :key="item" class="sample" @click="quickAsk(item)">{{ item }}</div>
          </div>
        </div>
        <div v-for="(item, index) in messages" :key="index" class="chat-item" :class="{ mine: item.role === 'user' }">
          <div class="chat-bubble">{{ item.content || (sending && index === messages.length - 1 ? '正在思考…' : '') }}</div>
        </div>
      </div>

      <div class="input-bar">
        <el-input
          v-model="input"
          type="textarea"
          :rows="2"
          resize="none"
          maxlength="500"
          placeholder="例如：咳嗽三天，有点低烧，应该挂哪个科？"
          @keydown.enter.exact.prevent="send"
        />
        <el-button type="primary" :loading="sending" @click="send">发送</el-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { nextTick, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '@/api'
import { useAuthStore } from '@/stores/auth'

interface ThreadItem {
  thread_id: string
  title: string
}

interface Message {
  role: 'user' | 'assistant'
  content: string
}

const auth = useAuthStore()
const threads = ref<ThreadItem[]>([])
const currentThread = ref('')
const messages = ref<Message[]>([])
const input = ref('')
const sending = ref(false)
const chatRef = ref<HTMLElement>()

const samples = ['孩子发烧到 38.5 度，需要挂急诊吗？', '最近总是胃疼，挂哪个科合适？', '帮我查一下明天上午的内科号源']

async function loadThreads() {
  const { data } = await api.threads()
  threads.value = data
  if (!threads.value.length) {
    await newThread()
  } else if (!currentThread.value) {
    currentThread.value = threads.value[0].thread_id
  }
}

async function newThread() {
  const { data } = await api.createThread('新的咨询')
  threads.value.unshift(data)
  currentThread.value = data.thread_id
  messages.value = []
}

function switchThread(id: string) {
  currentThread.value = id
  messages.value = []
}

async function removeThread(id: string) {
  await ElMessageBox.confirm('删除后该会话记录不可恢复，确认删除？', '提示', { type: 'warning' })
  await api.deleteThread(id)
  threads.value = threads.value.filter((item) => item.thread_id !== id)
  if (currentThread.value === id) {
    if (threads.value.length) {
      currentThread.value = threads.value[0].thread_id
    } else {
      await newThread()
    }
    messages.value = []
  }
}

async function scrollToBottom() {
  await nextTick()
  if (chatRef.value) {
    chatRef.value.scrollTop = chatRef.value.scrollHeight
  }
}

async function send() {
  const text = input.value.trim()
  if (!text || sending.value) return
  if (!currentThread.value) await newThread()

  messages.value.push({ role: 'user', content: text })
  messages.value.push({ role: 'assistant', content: '' })
  input.value = ''
  sending.value = true
  await scrollToBottom()

  const token = localStorage.getItem('imcs_token')
  try {
    const response = await fetch('/api/ai/chat', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`
      },
      body: JSON.stringify({ thread_id: currentThread.value, message: text })
    })

    if (!response.ok || !response.body) {
      throw new Error('请求失败')
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    let finished = false

    while (!finished) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const blocks = buffer.split('\n\n')
      buffer = blocks.pop() || ''
      for (const block of blocks) {
        const line = block.replace(/^data: /, '').trim()
        if (!line) continue
        if (line === '[DONE]') {
          finished = true
          break
        }
        try {
          const payload = JSON.parse(line)
          if (payload.type === 'token') {
            messages.value[messages.value.length - 1].content += payload.content
            await scrollToBottom()
          } else if (payload.type === 'error') {
            ElMessage.error(payload.content)
          }
        } catch {
          continue
        }
      }
    }
  } catch {
    ElMessage.error('对话失败，请稍后重试')
  } finally {
    sending.value = false
  }
}

function quickAsk(text: string) {
  input.value = text
  send()
}

onMounted(loadThreads)
</script>

<style scoped>
.assistant {
  display: flex;
  gap: 14px;
  height: calc(100vh - 56px);
}

.threads {
  width: 210px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.new-btn {
  width: 100%;
}

.thread-list {
  flex: 1;
  overflow-y: auto;
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 6px;
}

.thread {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 9px 10px;
  border-radius: 6px;
  font-size: 13px;
  cursor: pointer;
  color: #4b5563;
}

.thread:hover,
.thread.active {
  background: #f2f6ff;
  color: #2f6fed;
}

.thread-title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.thread-del {
  opacity: 0;
}

.thread:hover .thread-del {
  opacity: 1;
}

.chat {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.intro {
  padding: 24px 8px;
}

.intro h3 {
  margin: 0 0 6px;
  font-size: 16px;
  font-weight: 500;
}

.samples {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 16px;
}

.sample {
  padding: 9px 12px;
  background: #fff;
  border: 1px dashed #d5dae3;
  border-radius: 6px;
  font-size: 13px;
  color: #5f6875;
  cursor: pointer;
  width: fit-content;
}

.sample:hover {
  border-color: #2f6fed;
  color: #2f6fed;
}

.input-bar {
  display: flex;
  gap: 10px;
  align-items: flex-end;
}
</style>
