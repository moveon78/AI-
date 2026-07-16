<template>
  <div class="app-shell">
    <aside class="app-sidebar">
      <div class="brand-shell">
        <div class="brand">
          <div class="brand-mark">学</div>
          <div>
            <div class="brand-title">智能学习</div>
            <p>专注当前任务</p>
          </div>
        </div>
        <div v-if="activeGoalLabel" class="brand-note">
          <span class="chip-label">当前科目</span>
          <strong>{{ activeGoalLabel }}</strong>
        </div>
      </div>

      <div class="nav-group">
        <span class="nav-heading">学习流程</span>
        <el-menu :default-active="activeMenu" router class="side-menu focus-menu">
          <el-menu-item v-for="item in primaryNavItems" :key="item.path" :index="item.path">
            <el-icon><component :is="item.icon" /></el-icon>
            <span>{{ item.label }}</span>
          </el-menu-item>
        </el-menu>
      </div>

      <div class="nav-group secondary-group">
        <span class="nav-heading">更多</span>
        <el-menu :default-active="activeMenu" router class="side-menu utility-menu">
          <el-menu-item v-for="item in moreNavItems" :key="item.path" :index="item.path">
            <el-icon><component :is="item.icon" /></el-icon>
            <span>{{ item.label }}</span>
          </el-menu-item>
        </el-menu>
      </div>
    </aside>

    <div class="app-main">
      <header class="app-topbar">
        <div class="topbar-copy">
          <h1>{{ pageTitle }}</h1>
          <p v-if="pageTaskHint">{{ pageTaskHint }}</p>
        </div>

        <div class="topbar-actions">
          <div class="user-chip">
            <el-icon><UserFilled /></el-icon>
            <span>{{ user.username || '学习者' }}</span>
          </div>
          <el-button plain size="small" @click="logout">退出</el-button>
        </div>
      </header>

      <nav class="mobile-nav" aria-label="主导航">
        <button
          v-for="item in mobileNavItems"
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

const primaryNavItems = [
  { path: '/home', label: '学习首页', icon: 'HomeFilled' },
  { path: '/practice-center', label: '练习中心', icon: 'Reading' },
  { path: '/learning-plan', label: '学习路径', icon: 'Guide' },
  { path: '/tutor', label: 'AI 辅导', icon: 'ChatDotRound' },
  { path: '/resources', label: '学习资源', icon: 'FolderOpened' },
  { path: '/analytics', label: '学习分析', icon: 'DataAnalysis' },
  { path: '/profile', label: '个人中心', icon: 'UserFilled' }
]

const moreNavItems = [
  { path: '/knowledge-graph', label: '知识图谱', icon: 'Connection' },
  { path: '/resources/manage', label: '学习工具', icon: 'UploadFilled' }
]

const mobileNavItems = [
  { path: '/home', label: '首页', icon: 'HomeFilled' },
  { path: '/practice-center', label: '练习', icon: 'Reading' },
  { path: '/learning-plan', label: '路径', icon: 'Guide' },
  { path: '/tutor', label: '辅导', icon: 'ChatDotRound' },
  { path: '/resources', label: '资源', icon: 'FolderOpened' },
  { path: '/analytics', label: '分析', icon: 'DataAnalysis' },
  { path: '/profile', label: '我的', icon: 'UserFilled' }
]

const activeMenu = computed(() => {
  if (route.path.startsWith('/practice/')) return '/practice-center'
  if (route.path.startsWith('/resources/manage')) return '/resources/manage'
  if (route.path.startsWith('/resources')) return '/resources'
  return route.path
})

const pageTitle = computed(() => route.meta.title || '智能刷题学习平台')
const activeGoalLabel = computed(() => guidedIntake.value?.label || '')
const pageTaskHint = computed(() => route.meta.subtitle || '')

const logout = () => {
  localStorage.removeItem('user')
  ElMessage.success('已退出登录')
  router.push('/login')
}
</script>

<style scoped>
.brand-shell {
  display: grid;
  gap: 14px;
}

.brand p {
  margin: 4px 0 0;
  color: var(--ink-soft);
  font-size: 0.75rem;
}

.brand-note {
  padding: 12px 14px;
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.8), rgba(243, 238, 231, 0.92)),
    rgba(255, 255, 255, 0.62);
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: 22px;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.7);
}

.brand-note .chip-label {
  display: block;
  color: var(--ink-faint);
  font-size: 0.7rem;
  font-weight: 600;
}

.brand-note strong {
  display: block;
  margin-top: 2px;
  color: var(--ink-strong);
  font-size: 0.88rem;
  font-weight: 600;
  line-height: 1.4;
}

.nav-group {
  margin-top: 18px;
}

.secondary-group {
  margin-top: auto;
  padding-top: 16px;
  border-top: 1px solid var(--line-soft);
}

.nav-heading {
  display: inline-flex;
  margin: 0 10px 8px;
  color: var(--ink-faint);
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.06em;
}

.topbar-copy {
  min-width: 0;
}

@media (max-width: 980px) {
  .brand-note {
    display: none;
  }

  .secondary-group {
    margin-top: 16px;
    padding-top: 0;
    border-top: 0;
  }
}

@media (max-width: 760px) {
  .topbar-actions {
    width: 100%;
  }
}
</style>
