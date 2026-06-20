<template>
  <section class="login-view" :class="{ 'teacher-login-view': isTeacherPlatform }">
    <template v-if="isTeacherPlatform">
      <div class="teacher-login-stage">
        <div class="teacher-login-shell">
          <div class="auth-shell">
            <div class="auth-story">
              <div class="auth-story-copy">
                <span>{{ authMode === 'login' ? 'Welcome back' : 'Ready to begin' }}</span>
                <h2>{{ authMode === 'login' ? `继续进入${platformLabel}` : `先进入${platformLabel}` }}</h2>
                <p>{{ authDescription }}</p>

                <div class="goal-summary">
                  <strong>当前入口说明</strong>
                  <div class="goal-chip">
                    <span>{{ selectedGoalLabel }}</span>
                    <small>{{ selectedGoalDescription }}</small>
                  </div>
                </div>
              </div>
            </div>

            <div class="auth-panel">
              <div class="auth-switch" role="tablist" aria-label="登录或注册">
                <button type="button" :class="{ active: authMode === 'login' }" @click="authMode = 'login'">登录</button>
                <button type="button" :class="{ active: authMode === 'register' }" @click="authMode = 'register'">注册</button>
              </div>

              <el-form
                v-if="authMode === 'login'"
                ref="loginFormRef"
                :model="loginForm"
                :rules="loginRules"
                label-position="top"
              >
                <el-form-item label="用户名" prop="username">
                  <el-input v-model.trim="loginForm.username" placeholder="输入你的用户名" prefix-icon="User" size="large" />
                </el-form-item>
                <el-form-item label="密码" prop="password">
                  <el-input
                    v-model="loginForm.password"
                    type="password"
                    placeholder="输入登录密码"
                    prefix-icon="Lock"
                    size="large"
                    show-password
                    @keyup.enter="handleLogin"
                  />
                </el-form-item>
                <el-button class="auth-submit" type="primary" :loading="loading" @click="handleLogin">登录</el-button>
              </el-form>

              <el-form
                v-else
                ref="registerFormRef"
                :model="registerForm"
                :rules="registerRules"
                label-position="top"
              >
                <el-form-item label="用户名" prop="username">
                  <el-input v-model.trim="registerForm.username" placeholder="创建一个用户名" prefix-icon="User" size="large" />
                </el-form-item>
                <el-form-item label="邮箱" prop="email">
                  <el-input v-model.trim="registerForm.email" placeholder="用于找回与通知" prefix-icon="Message" size="large" />
                </el-form-item>
                <el-form-item label="密码" prop="password">
                  <el-input
                    v-model="registerForm.password"
                    type="password"
                    placeholder="至少 6 位密码"
                    prefix-icon="Lock"
                    size="large"
                    show-password
                  />
                </el-form-item>
                <el-button class="auth-submit" type="primary" :loading="loading" @click="handleRegister">注册并进入</el-button>
              </el-form>
            </div>
          </div>
        </div>
      </div>
    </template>

    <template v-else>
      <OnboardingPage
        v-model="intake"
        @login="openLoginDialog"
        @continue="openRegisterFromGuide"
      />

      <el-dialog
        v-model="authDialogVisible"
        class="guide-auth-dialog"
        width="min(92vw, 920px)"
        destroy-on-close
      >
        <div class="auth-shell">
          <div class="auth-story">
            <div class="auth-story-copy">
              <span>{{ authMode === 'login' ? 'Welcome back' : 'Ready to begin' }}</span>
              <h2>{{ authMode === 'login' ? `继续进入${platformLabel}` : `先为${platformLabel}收束起点` }}</h2>
              <p>{{ authDescription }}</p>

              <div class="goal-summary">
                <strong>当前已选择方向</strong>
                <div class="goal-chip">
                  <span>{{ selectedGoalLabel }}</span>
                  <small>{{ selectedGoalDescription }}</small>
                </div>
              </div>
            </div>
          </div>

          <div class="auth-panel">
            <div class="auth-switch" role="tablist" aria-label="登录或注册">
              <button type="button" :class="{ active: authMode === 'login' }" @click="authMode = 'login'">登录</button>
              <button type="button" :class="{ active: authMode === 'register' }" @click="authMode = 'register'">注册</button>
            </div>

            <el-form
              v-if="authMode === 'login'"
              ref="loginFormRef"
              :model="loginForm"
              :rules="loginRules"
              label-position="top"
            >
              <el-form-item label="用户名" prop="username">
                <el-input v-model.trim="loginForm.username" placeholder="输入你的用户名" prefix-icon="User" size="large" />
              </el-form-item>
              <el-form-item label="密码" prop="password">
                <el-input
                  v-model="loginForm.password"
                  type="password"
                  placeholder="输入登录密码"
                  prefix-icon="Lock"
                  size="large"
                  show-password
                  @keyup.enter="handleLogin"
                />
              </el-form-item>
              <el-button class="auth-submit" type="primary" :loading="loading" @click="handleLogin">登录</el-button>
            </el-form>

            <el-form
              v-else
              ref="registerFormRef"
              :model="registerForm"
              :rules="registerRules"
              label-position="top"
            >
              <el-form-item label="用户名" prop="username">
                <el-input v-model.trim="registerForm.username" placeholder="创建一个用户名" prefix-icon="User" size="large" />
              </el-form-item>
              <el-form-item label="邮箱" prop="email">
                <el-input v-model.trim="registerForm.email" placeholder="用于找回与通知" prefix-icon="Message" size="large" />
              </el-form-item>
              <el-form-item label="密码" prop="password">
                <el-input
                  v-model="registerForm.password"
                  type="password"
                  placeholder="至少 6 位密码"
                  prefix-icon="Lock"
                  size="large"
                  show-password
                />
              </el-form-item>
              <el-button class="auth-submit" type="primary" :loading="loading" @click="handleRegister">注册并开始</el-button>
            </el-form>
          </div>
        </div>
      </el-dialog>
    </template>
  </section>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'
import OnboardingPage from '../components/onboarding/OnboardingPage.vue'
import {
  GUIDED_STORAGE_KEY,
  buildGuidedIntakeSummary,
  buildGuidedProfileMessage,
  getGoalByValue
} from '../config/onboarding'

const router = useRouter()
const route = useRoute()

const intake = ref({
  goal: ''
})

const authDialogVisible = ref(false)
const authMode = ref('register')
const loading = ref(false)

const loginFormRef = ref(null)
const registerFormRef = ref(null)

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
    { min: 6, message: '密码长度至少 6 位', trigger: 'blur' }
  ]
}

const selectedGoal = computed(() => getGoalByValue(intake.value.goal))
const platform = computed(() => {
  const value = typeof route.query.platform === 'string' ? route.query.platform : 'undergraduate'
  return ['undergraduate', 'graduate', 'teacher'].includes(value) ? value : 'undergraduate'
})
const isTeacherPlatform = computed(() => platform.value === 'teacher')
const platformLabel = computed(() => {
  if (platform.value === 'graduate') return '研究生平台'
  if (platform.value === 'teacher') return '教师备课平台'
  return '本科生平台'
})
const redirectTarget = computed(() => {
  if (typeof route.query.redirect === 'string' && route.query.redirect) return route.query.redirect
  if (platform.value === 'graduate') return '/graduate/dashboard'
  if (platform.value === 'teacher') return '/teacher/dashboard'
  return '/home'
})
const selectedGoalLabel = computed(() => {
  if (isTeacherPlatform.value) return '教师端直接登录后进入备课工作台'
  return intake.value.goal ? selectedGoal.value.label : '还没选择，先体验平台也可以'
})
const selectedGoalDescription = computed(() => (
  isTeacherPlatform.value
    ? '教师端不经过学生引导页，登录后会直接进入教师备课与教学资料生成平台。'
    : intake.value.goal
      ? selectedGoal.value.description
      : '你可以先直接登录；如果稍后补选目标，首页入口和建议会更容易收束到一个明确方向。'
))

const authDescription = computed(() => (
  isTeacherPlatform.value
    ? (
        authMode.value === 'login'
          ? '登录后会直接进入教师备课与教学资料生成平台，继续使用备课资料、教案草稿、课堂导入和教学资源入口。'
          : '注册完成后会直接进入教师备课工作台，不经过学生引导流程。'
      )
    : (
        authMode.value === 'login'
          ? `登录后会直接读取你刚刚选择的学习方向，并把它收束到${platformLabel.value}当前可用的入口。`
          : `注册完成后，我会把这个方向写入你的学习起点，并优先安排${platformLabel.value}的首页入口、推荐重点与学习主线。`
      )
))

function persistIntake() {
  if (isTeacherPlatform.value) {
    localStorage.removeItem(GUIDED_STORAGE_KEY)
    return
  }
  if (!intake.value.goal) {
    localStorage.removeItem(GUIDED_STORAGE_KEY)
    return
  }
  localStorage.setItem(GUIDED_STORAGE_KEY, JSON.stringify(buildGuidedIntakeSummary(intake.value.goal)))
}

onMounted(() => {
  if (isTeacherPlatform.value) {
    authMode.value = 'login'
  }
})

function openLoginDialog() {
  authMode.value = 'login'
  authDialogVisible.value = true
  persistIntake()
}

function openRegisterFromGuide() {
  authMode.value = 'register'
  authDialogVisible.value = true
  persistIntake()
}

const handleLogin = async () => {
  try {
    await loginFormRef.value?.validate()
  } catch {
    return
  }

  loading.value = true
  try {
    const res = await api.login(loginForm.value)
    localStorage.setItem('user', JSON.stringify(res.user))
    persistIntake()
    ElMessage.success('登录成功')
    authDialogVisible.value = false
    router.push(redirectTarget.value)
  } catch (error) {
    console.error(error)
  } finally {
    loading.value = false
  }
}

const handleRegister = async () => {
  try {
    await registerFormRef.value?.validate()
  } catch {
    return
  }

  loading.value = true
  try {
    const createdUser = await api.register(registerForm.value)
    const user = {
      id: createdUser.id,
      username: createdUser.username,
      email: createdUser.email
    }
    localStorage.setItem('user', JSON.stringify(user))

    try {
      await api.initProfile(user.id)
    } catch {}

    try {
      if (!isTeacherPlatform.value && intake.value.goal) {
        await api.profileChat(user.id, buildGuidedProfileMessage(intake.value.goal))
      }
    } catch {}

    persistIntake()
    ElMessage.success(isTeacherPlatform.value ? '注册成功，已进入教师备课平台' : '注册成功，已为你准备学习起点')
    authDialogVisible.value = false
    router.push(redirectTarget.value)
  } catch (error) {
    console.error(error)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-view {
  min-height: 100vh;
}

.teacher-login-view {
  padding: 32px 20px;
  background:
    radial-gradient(circle at top left, rgba(216, 206, 193, 0.38), transparent 32%),
    radial-gradient(circle at bottom right, rgba(202, 212, 228, 0.34), transparent 34%),
    linear-gradient(180deg, #f7f1ea 0%, #eee5da 100%);
}

.teacher-login-stage {
  width: min(1120px, 100%);
  margin: 0 auto;
}

.teacher-login-shell {
  padding: 16px;
  border-radius: 42px;
  background: rgba(255, 252, 248, 0.62);
  border: 1px solid rgba(33, 36, 42, 0.06);
  box-shadow: 0 30px 60px rgba(34, 37, 41, 0.08);
  backdrop-filter: blur(12px);
}

:deep(.guide-auth-dialog) {
  border-radius: 40px;
  background: linear-gradient(180deg, rgba(255, 252, 248, 0.98), rgba(243, 238, 232, 0.96));
  box-shadow: 0 36px 74px rgba(34, 37, 41, 0.16);
}

:deep(.guide-auth-dialog .el-dialog__header) {
  padding: 0;
  margin: 0;
}

:deep(.guide-auth-dialog .el-dialog__body) {
  padding: 0;
}

.auth-shell {
  display: grid;
  grid-template-columns: minmax(300px, 0.95fr) minmax(0, 1.05fr);
  gap: 20px;
  padding: 34px;
}

.auth-story {
  display: grid;
  align-content: start;
  gap: 20px;
  padding: 30px;
  border-radius: 34px;
  background:
    radial-gradient(circle at top left, rgba(216, 206, 193, 0.92), transparent 38%),
    linear-gradient(180deg, rgba(248, 244, 239, 0.98), rgba(236, 230, 223, 0.92));
  border: 1px solid rgba(33, 36, 42, 0.08);
}

.auth-story-copy span {
  color: #6f85a8;
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.auth-story-copy h2 {
  margin: 10px 0 0;
  color: #20252d;
  font-size: clamp(1.7rem, 1.48rem + 0.5vw, 2.1rem);
  line-height: 1.18;
  letter-spacing: -0.05em;
}

.auth-story-copy p {
  margin: 12px 0 0;
  color: #6d7481;
  line-height: 1.76;
}

.goal-summary {
  display: grid;
  gap: 12px;
  margin-top: 20px;
}

.goal-summary strong {
  color: #20252d;
  font-size: 0.96rem;
}

.goal-chip {
  display: grid;
  gap: 6px;
  padding: 18px 20px;
  background: rgba(255, 255, 255, 0.76);
  border: 1px solid rgba(33, 36, 42, 0.08);
  border-radius: 26px;
  box-shadow: 0 12px 28px rgba(34, 37, 41, 0.06);
}

.goal-chip span {
  color: #20252d;
  font-size: 1rem;
  font-weight: 700;
  letter-spacing: 0;
  text-transform: none;
}

.goal-chip small {
  color: #6d7481;
  line-height: 1.7;
}

.auth-panel {
  padding: 8px 8px 4px;
}

.auth-switch {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  padding: 5px;
  margin-bottom: 22px;
  background: rgba(242, 237, 231, 0.92);
  border: 1px solid rgba(33, 36, 42, 0.08);
  border-radius: 999px;
}

.auth-switch button {
  min-height: 44px;
  color: #6d7481;
  background: transparent;
  border: 0;
  border-radius: 999px;
  font-weight: 700;
  transition:
    background 200ms ease,
    color 160ms ease,
    box-shadow 200ms ease;
}

.auth-switch button.active {
  color: #586d8f;
  background: rgba(255, 255, 255, 0.98);
  box-shadow: 0 10px 22px rgba(34, 37, 41, 0.06);
}

.auth-switch button:focus-visible {
  outline: none;
  box-shadow: 0 0 0 4px rgba(111, 133, 168, 0.14);
}

.auth-submit {
  width: 100%;
  min-height: 50px;
  margin-top: 6px;
}

@media (max-width: 860px) {
  .auth-shell {
    grid-template-columns: 1fr;
    padding: 18px;
  }
}
</style>
