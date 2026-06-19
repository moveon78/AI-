<template>
  <div class="app-shell">
    <aside class="app-sidebar">
      <div class="brand">
        <div class="brand-mark">学</div>
        <div>
          <div class="brand-title">智能刷题平台</div>
          <div class="brand-subtitle">Smart Learning</div>
        </div>
      </div>

      <el-menu
        :default-active="activeMenu"
        router
        class="side-menu"
      >
        <el-menu-item v-for="item in navItems" :key="item.path" :index="item.path">
          <el-icon><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
        </el-menu-item>
      </el-menu>
    </aside>

    <div class="app-main">
      <header class="app-topbar">
        <div>
          <h1>{{ pageTitle }}</h1>
          <p>{{ pageSubtitle }}</p>
        </div>

        <div class="topbar-actions">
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
          v-for="item in navItems"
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

const route = useRoute()
const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))

const navItems = [
  { path: '/home', label: '首页', icon: 'HomeFilled' },
  { path: '/profile', label: '学情诊断', icon: 'UserFilled' },
  { path: '/tutor', label: 'AI辅导', icon: 'ChatDotRound' },
  { path: '/questions', label: '题库', icon: 'Reading' },
  { path: '/learning-path', label: '学习路径', icon: 'Guide' },
  { path: '/knowledge-graph', label: '知识图谱', icon: 'Share' },
  { path: '/resources', label: '资源中心', icon: 'FolderOpened' },
  { path: '/import', label: '资料导入', icon: 'UploadFilled' },
  { path: '/history', label: '历史', icon: 'Clock' },
  { path: '/progress', label: '进度', icon: 'TrendCharts' },
  { path: '/recommendations', label: 'AI推荐', icon: 'MagicStick' }
]

const activeMenu = computed(() => {
  if (route.path.startsWith('/practice')) return '/questions'
  return route.path
})

const pageTitle = computed(() => route.meta.title || '智能刷题平台')
const pageSubtitle = computed(() => route.meta.subtitle || '用清晰的数据和练习反馈推进学习')

const logout = () => {
  localStorage.removeItem('user')
  ElMessage.success('已退出登录')
  router.push('/login')
}
</script>
