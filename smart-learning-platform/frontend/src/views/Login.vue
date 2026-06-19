<template>
  <main class="login-page">
    <section class="login-hero">
      <div class="brand-mark">学</div>
      <h1>智能刷题学习平台</h1>
      <p>用题库练习、进度追踪和 AI 分析构建更清晰的学习节奏。</p>

      <div class="feature-list">
        <div>
          <el-icon><Reading /></el-icon>
          <span>多科目题库练习</span>
        </div>
        <div>
          <el-icon><TrendCharts /></el-icon>
          <span>学习进度追踪</span>
        </div>
        <div>
          <el-icon><MagicStick /></el-icon>
          <span>AI 个性化建议</span>
        </div>
      </div>
    </section>

    <el-card class="login-card">
      <div class="login-card-head">
        <h2>欢迎使用</h2>
        <p>登录或注册后开始练习</p>
      </div>

      <el-tabs v-model="activeTab" class="login-tabs">
        <el-tab-pane label="登录" name="login">
          <el-form :model="loginForm" :rules="loginRules" ref="loginFormRef">
            <el-form-item prop="username">
              <el-input
                v-model="loginForm.username"
                placeholder="用户名"
                prefix-icon="User"
                size="large"
              />
            </el-form-item>
            <el-form-item prop="password">
              <el-input
                v-model="loginForm.password"
                type="password"
                placeholder="密码"
                prefix-icon="Lock"
                size="large"
                @keyup.enter="handleLogin"
              />
            </el-form-item>
            <el-button
              type="primary"
              size="large"
              class="full-button"
              @click="handleLogin"
              :loading="loading"
            >
              登录
            </el-button>
          </el-form>
        </el-tab-pane>

        <el-tab-pane label="注册" name="register">
          <el-form :model="registerForm" :rules="registerRules" ref="registerFormRef">
            <el-form-item prop="username">
              <el-input
                v-model="registerForm.username"
                placeholder="用户名"
                prefix-icon="User"
                size="large"
              />
            </el-form-item>
            <el-form-item prop="email">
              <el-input
                v-model="registerForm.email"
                placeholder="邮箱"
                prefix-icon="Message"
                size="large"
              />
            </el-form-item>
            <el-form-item prop="password">
              <el-input
                v-model="registerForm.password"
                type="password"
                placeholder="密码"
                prefix-icon="Lock"
                size="large"
              />
            </el-form-item>
            <el-button
              type="primary"
              size="large"
              class="full-button"
              @click="handleRegister"
              :loading="loading"
            >
              注册
            </el-button>
          </el-form>
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </main>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'

const router = useRouter()
const activeTab = ref('login')
const loading = ref(false)

const loginForm = ref({
  username: '',
  password: ''
})

const registerForm = ref({
  username: '',
  email: '',
  password: ''
})

const loginRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

const registerRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度至少6位', trigger: 'blur' }
  ]
}

const loginFormRef = ref(null)
const registerFormRef = ref(null)

const handleLogin = async () => {
  await loginFormRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        const res = await api.login(loginForm.value)
        localStorage.setItem('user', JSON.stringify(res.user))
        ElMessage.success('登录成功！')
        router.push('/home')
      } catch (error) {
        console.error(error)
      } finally {
        loading.value = false
      }
    }
  })
}

const handleRegister = async () => {
  await registerFormRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        await api.register(registerForm.value)
        ElMessage.success('注册成功！请登录')
        activeTab.value = 'login'
        loginForm.value.username = registerForm.value.username
      } catch (error) {
        console.error(error)
      } finally {
        loading.value = false
      }
    }
  })
}
</script>

<style scoped>
.login-page {
  display: grid;
  grid-template-columns: minmax(320px, 520px) minmax(340px, 420px);
  gap: 48px;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  padding: 36px;
  background:
    linear-gradient(90deg, rgba(37, 99, 235, 0.06) 1px, transparent 1px),
    linear-gradient(rgba(37, 99, 235, 0.06) 1px, transparent 1px),
    #f6f8fb;
  background-size: 34px 34px;
}

.login-hero {
  display: grid;
  gap: 18px;
}

.login-hero .brand-mark {
  display: grid;
  width: 52px;
  height: 52px;
  place-items: center;
  color: #ffffff;
  font-size: 22px;
  font-weight: 800;
  background: var(--color-primary);
  border-radius: var(--radius);
}

.login-hero h1 {
  margin: 0;
  font-size: 40px;
  line-height: 1.18;
}

.login-hero p {
  max-width: 470px;
  margin: 0;
  color: var(--color-muted);
  font-size: 16px;
  line-height: 1.8;
}

.feature-list {
  display: grid;
  gap: 12px;
  margin-top: 8px;
}

.feature-list div {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #374151;
}

.feature-list .el-icon {
  color: var(--color-primary);
  font-size: 20px;
}

.login-card {
  width: 100%;
}

.login-card :deep(.el-card__body) {
  padding: 28px;
}

.login-card-head {
  margin-bottom: 18px;
}

.login-card-head h2 {
  margin: 0 0 6px;
  font-size: 24px;
}

.login-card-head p {
  margin: 0;
  color: var(--color-muted);
}

.login-tabs {
  margin-top: 6px;
}

.full-button {
  width: 100%;
}

@media (max-width: 860px) {
  .login-page {
    grid-template-columns: 1fr;
    gap: 28px;
    padding: 22px;
  }

  .login-hero h1 {
    font-size: 32px;
  }
}
</style>

