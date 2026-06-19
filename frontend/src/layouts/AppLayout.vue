<template>
  <div class="app-shell">
    <aside class="app-sidebar">
      <div class="brand-shell">
        <div class="brand">
          <div class="brand-mark">学</div>
          <div>
            <div class="brand-title">智能刷题学习平台</div>
            <p>学习驾驶舱</p>
          </div>
        </div>
        <div class="brand-note">
          <div>
            <strong>当前主线</strong>
            <span>{{ companionText }}</span>
          </div>
        </div>
      </div>

      <div class="nav-group">
        <span class="nav-heading">学习主线</span>
        <el-menu :default-active="activeMenu" router class="side-menu focus-menu">
          <el-menu-item v-for="item in focusNavItems" :key="item.path" :index="item.path">
            <el-icon><component :is="item.icon" /></el-icon>
            <span>{{ item.label }}</span>
          </el-menu-item>
        </el-menu>
      </div>

      <div class="nav-group secondary-group">
        <span class="nav-heading">工具与记录</span>
        <el-menu :default-active="activeMenu" router class="side-menu utility-menu">
          <el-menu-item v-for="item in utilityNavItems" :key="item.path" :index="item.path">
            <el-icon><component :is="item.icon" /></el-icon>
            <span>{{ item.label }}</span>
          </el-menu-item>
        </el-menu>
      </div>
    </aside>

    <div class="app-main">
      <header class="app-topbar">
        <div class="topbar-copy">
          <span class="page-eyebrow">{{ activeGroupLabel }}</span>
          <div class="topbar-title-row">
            <h1>{{ pageTitle }}</h1>
            <span class="topbar-path-chip">{{ pageContextLabel }}</span>
          </div>
          <p>{{ pageTaskHint }}</p>
        </div>

        <div class="topbar-actions">
          <div class="streak-chip">
            <span class="chip-label">{{ focusChipLabel }}</span>
            <strong>{{ focusChipValue }}</strong>
          </div>
          <div class="user-chip">
            <el-icon><UserFilled /></el-icon>
            <span>{{ user.username || '学习者' }}</span>
          </div>
          <el-button plain @click="logout">
            <el-icon><SwitchButton /></el-icon>
            退出
          </el-button>
        </div>
      </header>

      <nav class="mobile-nav" aria-label="主导航">
        <button
          v-for="item in focusNavItems"
          :key="item.path"
          :class="{ active: activeMenu === item.path }"
          type="button"
          @click="router.push(item.path)"
        >
          <el-icon><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
        </button>
        <button
          v-for="item in utilityNavItems"
          :key="item.path"
          :class="{ active: activeMenu === item.path }"
          type="button"
          @click="router.push(item.path)"
        >
          <el-icon><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
        </button>
      </nav>

      <main class="page-content">
        <slot />
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { GUIDED_STORAGE_KEY } from '../config/onboarding'

const route = useRoute()
const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const guidedIntake = ref(JSON.parse(localStorage.getItem(GUIDED_STORAGE_KEY) || 'null'))

const focusNavItems = [
  { path: '/home', label: '首页', icon: 'HomeFilled' },
  { path: '/practice-center', label: '练习', icon: 'Reading' },
  { path: '/learning-plan', label: '规划', icon: 'Guide' },
  { path: '/tutor', label: 'AI辅导', icon: 'ChatDotRound' }
]

const utilityNavItems = [
  { path: '/resources/manage', label: '工具', icon: 'UploadFilled' },
  { path: '/knowledge-graph', label: '图谱', icon: 'Connection' },
  { path: '/profile', label: '档案', icon: 'UserFilled' },
  { path: '/resources', label: '资源', icon: 'FolderOpened' }
]

const activeMenu = computed(() => {
  if (route.path.startsWith('/practice/')) return '/practice-center'
  return route.path
})

const pageTitle = computed(() => route.meta.title || '智能刷题学习平台')
const activeGoalLabel = computed(() => guidedIntake.value?.label || '继续当前学习')
const companionText = computed(() => guidedIntake.value?.homeTitle || '回到当前任务，继续学习，不必重新找入口。')
const activeGroupLabel = computed(() => {
  const inFocus = focusNavItems.some((item) => item.path === activeMenu.value)
  return inFocus ? '学习主线' : '工具区'
})
const pageTaskHint = computed(() => {
  const defaultHint = route.meta.subtitle || '用更像课程产品的方式继续你的学习主线'
  const hints = {
    LearningPlanView: '先看当前位置、当前阶段和下一步动作，不在这里展开无关解释。',
    AITutor: '把当前卡点直接丢进对话区，左侧补充上下文，右侧只保留必要辅助。',
    ResourceHub: '先确认当前要继续学什么，再筛选或生成真正能接着学下去的资源。'
  }
  return hints[route.name] || defaultHint
})
const pageContextLabel = computed(() => {
  if (route.name === 'LearningPlanView') return '路线总览'
  if (route.name === 'AITutor') return '即时辅导'
  if (route.name === 'ResourceHub') return '继续学习'
  return activeGroupLabel.value
})
const focusChipLabel = computed(() => {
  if (route.name === 'LearningPlanView') return '当前阶段'
  if (route.name === 'AITutor') return '当前模式'
  if (route.name === 'ResourceHub') return '当前重点'
  return '当前重点'
})
const focusChipValue = computed(() => {
  if (route.name === 'AITutor') {
    return typeof route.query.subject === 'string' && route.query.subject
      ? `${route.query.subject} 辅导`
      : '等待提问'
  }
  if (route.name === 'ResourceHub') {
    return typeof route.query.topic === 'string' && route.query.topic
      ? route.query.topic
      : activeGoalLabel.value
  }
  if (route.name === 'LearningPlanView') {
    return typeof route.query.subject === 'string' && route.query.subject
      ? `${route.query.subject} 主线`
      : activeGoalLabel.value
  }
  return activeGoalLabel.value
})

const logout = () => {
  localStorage.removeItem('user')
  ElMessage.success('已退出登录')
  router.push('/login')
}
</script>

<style scoped>
.brand-shell {
  display: grid;
  gap: 20px;
}

.brand p {
  margin: 6px 0 0;
  color: var(--ink-soft);
  font-size: 0.76rem;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.brand-note {
  display: grid;
  gap: 6px;
  align-items: center;
  padding: 14px;
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.8), rgba(243, 238, 231, 0.92)),
    rgba(255, 255, 255, 0.62);
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: 26px;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.7);
}

.brand-note strong {
  display: block;
  color: var(--ink-strong);
  font-size: 0.86rem;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.brand-note span {
  display: block;
  margin-top: 4px;
  color: var(--ink-soft);
  font-size: 0.84rem;
  line-height: 1.6;
}

.nav-group {
  margin-top: 24px;
}

.secondary-group {
  margin-top: auto;
  padding-top: 22px;
}

.nav-heading {
  display: inline-flex;
  margin: 0 10px 10px;
  color: var(--ink-faint);
  font-size: 0.74rem;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.topbar-copy {
  display: grid;
  gap: 6px;
  min-width: 0;
}

.page-eyebrow {
  display: inline-flex;
  color: var(--brand-700);
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.topbar-title-row {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.topbar-path-chip {
  display: inline-flex;
  align-items: center;
  min-height: 30px;
  padding: 0 12px;
  color: var(--brand-700);
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  background: rgba(255, 255, 255, 0.52);
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: var(--radius-pill);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.65);
}

.streak-chip {
  display: grid;
  gap: 2px;
  min-width: 164px;
  padding: 10px 16px;
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.82), rgba(243, 238, 231, 0.94)),
    rgba(255, 255, 255, 0.62);
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: 22px;
  box-shadow: 0 10px 20px rgba(34, 37, 41, 0.04);
}

.chip-label {
  color: var(--ink-faint);
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.streak-chip strong {
  color: var(--ink-strong);
  font-size: 0.94rem;
}

@media (max-width: 980px) {
  .brand-note {
    display: none;
  }

  .secondary-group {
    margin-top: 18px;
    padding-top: 0;
  }
}

@media (max-width: 760px) {
  .topbar-title-row {
    align-items: flex-start;
  }

  .topbar-actions {
    justify-content: stretch;
  }

  .streak-chip,
  .user-chip,
  .topbar-actions :deep(.el-button) {
    width: 100%;
  }
}
</style>
