<template>
  <div class="login-page">
    <div class="login-card">
      <div class="brand">
        <div class="brand-mark">IM</div>
        <div>
          <h1>智能医疗预约诊疗系统</h1>
          <p class="muted">分诊 · 挂号 · 接诊 · 检查 · 处方 · 收费 · 发药</p>
        </div>
      </div>

      <el-tabs v-model="tab" class="tabs">
        <el-tab-pane label="登录" name="login">
          <el-form :model="loginForm" label-position="top" @submit.prevent="handleLogin">
            <el-form-item label="用户名">
              <el-input v-model="loginForm.username" placeholder="请输入用户名" />
            </el-form-item>
            <el-form-item label="密码">
              <el-input v-model="loginForm.password" type="password" show-password placeholder="请输入密码" />
            </el-form-item>
            <el-button type="primary" class="submit" :loading="loading" @click="handleLogin">登 录</el-button>
          </el-form>
          <div class="tips">
            <span>患者：patient01 / Patient@123</span>
            <span>医生：doctor01 / Doctor@123</span>
          </div>
        </el-tab-pane>

        <el-tab-pane label="患者注册" name="register">
          <el-form :model="registerForm" label-position="top" @submit.prevent="handleRegister">
            <el-form-item label="姓名">
              <el-input v-model="registerForm.full_name" placeholder="请输入真实姓名" />
            </el-form-item>
            <el-form-item label="用户名">
              <el-input v-model="registerForm.username" placeholder="至少 3 位" />
            </el-form-item>
            <el-form-item label="手机号">
              <el-input v-model="registerForm.phone" placeholder="选填" />
            </el-form-item>
            <el-form-item label="密码">
              <el-input v-model="registerForm.password" type="password" show-password placeholder="至少 6 位" />
            </el-form-item>
            <el-button type="primary" class="submit" :loading="loading" @click="handleRegister">注 册</el-button>
          </el-form>
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api } from '@/api'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const tab = ref('login')
const loading = ref(false)
const loginForm = reactive({ username: '', password: '' })
const registerForm = reactive({ full_name: '', username: '', phone: '', password: '' })

async function handleLogin() {
  if (!loginForm.username || !loginForm.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    await auth.login(loginForm.username, loginForm.password)
    const redirect = (route.query.redirect as string) || '/portal'
    router.push(redirect)
  } finally {
    loading.value = false
  }
}

async function handleRegister() {
  if (!registerForm.full_name || !registerForm.username || !registerForm.password) {
    ElMessage.warning('请填写完整信息')
    return
  }
  loading.value = true
  try {
    const { data } = await api.register({ ...registerForm })
    localStorage.setItem('imcs_token', data.access_token)
    localStorage.setItem('imcs_user', JSON.stringify(data.user))
    ElMessage.success('注册成功')
    router.push('/portal')
    location.reload()
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(160deg, #eef3fb 0%, #f7f9fc 60%, #eef7f4 100%);
}

.login-card {
  width: 420px;
  padding: 32px 36px 24px;
  background: #fff;
  border-radius: 12px;
  border: 1px solid #e8ecf2;
}

.brand {
  display: flex;
  gap: 12px;
  align-items: center;
  margin-bottom: 20px;
}

.brand-mark {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background: #2f6fed;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 15px;
}

.brand h1 {
  font-size: 17px;
  margin: 0 0 4px;
  font-weight: 500;
}

.brand p {
  margin: 0;
}

.submit {
  width: 100%;
  margin-top: 4px;
}

.tips {
  margin-top: 14px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  font-size: 12px;
  color: #a0a6b1;
}
</style>
