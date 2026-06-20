<template>
  <div class="app-shell">
    <aside class="app-sidebar">
      <div class="brand-shell">
        <div class="brand">
          <div class="brand-mark">学</div>
          <div>
            <div class="brand-title">{{ brandTitle }}</div>
            <p>{{ brandSubtitle }}</p>
          </div>
        </div>
        <div class="brand-note">
          <div>
            <strong>当前主线</strong>
            <span>{{ companionText }}</span>
          </div>
        </div>
      </div>

      <div
        v-for="(group, index) in navGroups"
        :key="group.label"
        class="nav-group"
        :class="{ 'secondary-group': index === navGroups.length - 1 }"
      >
        <span class="nav-heading">{{ group.label }}</span>
        <el-menu :default-active="activeMenu" router class="side-menu focus-menu">
          <el-menu-item v-for="item in group.items" :key="item.path" :index="item.path">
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
          v-for="item in flatNavItems"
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

const workspace = computed(() => route.meta.workspace || 'undergraduate')

const undergraduateNavGroups = [
  {
    label: '学习主线',
    items: [
      { path: '/home', label: '首页', icon: 'HomeFilled' },
      { path: '/practice-center', label: '练习', icon: 'Reading' },
      { path: '/learning-plan', label: '规划', icon: 'Guide' },
      { path: '/tutor', label: 'AI辅导', icon: 'ChatDotRound' }
    ]
  },
  {
    label: '工具与记录',
    items: [
      { path: '/resources/manage', label: '工具', icon: 'UploadFilled' },
      { path: '/knowledge-graph', label: '图谱', icon: 'Connection' },
      { path: '/profile', label: '档案', icon: 'UserFilled' },
      { path: '/resources', label: '资源', icon: 'FolderOpened' }
    ]
  }
]

const graduateNavGroups = [
  {
    label: '论文辅助',
    items: [
      { path: '/graduate/dashboard', label: '研究生首页', icon: 'HomeFilled' },
      { path: '/graduate/paper-assistant', label: '论文辅助', icon: 'EditPen' },
      { path: '/graduate/topic-assistant', label: '论文选题助手', icon: 'Reading' },
      { path: '/graduate/proposal-assistant', label: '开题报告辅助', icon: 'Document' },
      { path: '/graduate/structure-generator', label: '论文结构生成', icon: 'Tickets' },
      { path: '/graduate/writing-optimizer', label: '论文表达优化', icon: 'EditPen' },
      { path: '/graduate/literature-summary', label: '文献速读摘要', icon: 'Reading' }
    ]
  },
  {
    label: '研究资源',
    items: [
      { path: '/graduate/knowledge-graph', label: '专业知识图谱', icon: 'Connection' },
      { path: '/graduate/resources', label: '研究资源中心', icon: 'FolderOpened' },
      { path: '/graduate/learning-path', label: '研究学习路径', icon: 'Guide' },
      { path: '/graduate/tutor', label: 'AI 研究辅导', icon: 'ChatDotRound' },
      { path: '/graduate/assessment', label: '研究能力评估', icon: 'DataAnalysis' }
    ]
  },
  {
    label: '更多工具',
    items: [
      { path: '/graduate/question-bank', label: '专业题库', icon: 'Collection' },
      { path: '/graduate/history', label: '专业学习记录', icon: 'Clock' },
      { path: '/graduate/progress', label: '专业能力进度', icon: 'TrendCharts' }
    ]
  }
]

const teacherNavGroups = [
  {
    label: '备课中心',
    items: [
      { path: '/teacher/dashboard', label: '备课首页', icon: 'HomeFilled' },
      { path: '/teacher/prep-materials', label: '备课资料', icon: 'Files' },
      { path: '/teacher/lesson-draft', label: '教案草稿', icon: 'Document' },
      { path: '/teacher/class-intro', label: '课堂导入', icon: 'ChatLineRound' },
      { path: '/teacher/knowledge-explanation', label: '知识讲解', icon: 'Reading' }
    ]
  },
  {
    label: '教学资料',
    items: [
      { path: '/teacher/resources', label: '教学资源', icon: 'FolderOpened' },
      { path: '/teacher/my-materials', label: '我的资料', icon: 'CollectionTag' },
      { path: '/teacher/course-graph', label: '课程图谱', icon: 'Connection' },
      { path: '/teacher/question-bank', label: '题库素材', icon: 'Collection' }
    ]
  },
  {
    label: '教学辅助',
    items: [
      { path: '/teacher/in-class-exercises', label: '随堂练习', icon: 'Edit' },
      { path: '/teacher/class-questions', label: '课堂提问', icon: 'QuestionFilled' },
      { path: '/teacher/blackboard-structure', label: '板书结构', icon: 'Grid' },
      { path: '/teacher/ai-assistant', label: 'AI 助手', icon: 'ChatDotRound' }
    ]
  }
]

const navGroups = computed(() => {
  if (workspace.value === 'graduate') return graduateNavGroups
  if (workspace.value === 'teacher') return teacherNavGroups
  return undergraduateNavGroups
})

const flatNavItems = computed(() => navGroups.value.flatMap((group) => group.items))

const activeMenu = computed(() => {
  if (route.path.startsWith('/practice/')) return '/practice-center'
  return route.path
})

const pageTitle = computed(() => route.meta.title || '智能刷题学习平台')
const activeGoalLabel = computed(() => guidedIntake.value?.label || '继续当前学习')
const activeNavItem = computed(() => flatNavItems.value.find((item) => item.path === activeMenu.value))
const brandTitle = computed(() => {
  if (workspace.value === 'graduate') return '研究生论文与专业研究平台'
  if (workspace.value === 'teacher') return '教师备课与教学资料生成平台'
  return '智能刷题学习平台'
})
const brandSubtitle = computed(() => {
  if (workspace.value === 'graduate') return '研究驾驶舱'
  if (workspace.value === 'teacher') return '备课工作台'
  return '学习驾驶舱'
})
const companionText = computed(() => {
  if (workspace.value === 'graduate') return '围绕论文选题、开题报告、结构设计、文献摘要和专业知识体系组织入口。'
  if (workspace.value === 'teacher') return '围绕备课资料、教案草稿、课堂导入、知识讲解和教学资源沉淀来组织入口。'
  return guidedIntake.value?.homeTitle || '回到当前任务，继续学习，不必重新找入口。'
})
const activeGroupLabel = computed(() => {
  const group = navGroups.value.find((item) => item.items.some((navItem) => navItem.path === activeMenu.value))
  return group?.label || '当前页面'
})
const pageTaskHint = computed(() => {
  const defaultHint = route.meta.subtitle || '用更像课程产品的方式继续你的学习主线'
  const hints = {
    LearningPlanView: '先看当前位置、当前阶段和下一步动作，不在这里展开无关解释。',
    AITutor: '把当前卡点直接丢进对话区，左侧补充上下文，右侧只保留必要辅助。',
    ResourceHub: '先确认当前要继续学什么，再筛选或生成真正能接着学下去的资源。',
    GraduateDashboard: '先把论文主线、研究资料沉淀和专业知识体系入口收束到一个清晰首页。',
    TeacherDashboard: '先把备课资料生成、我的资料沉淀和课堂辅助入口收束到一条清晰主线。'
  }
  return hints[route.name] || defaultHint
})
const pageContextLabel = computed(() => {
  if (route.name === 'GraduateDashboard') return '研究首页'
  if (route.name === 'TeacherDashboard') return '备课首页'
  if (route.name === 'LearningPlanView') return '路线总览'
  if (route.name === 'AITutor') return '即时辅导'
  if (route.name === 'ResourceHub') return '继续学习'
  return activeNavItem.value?.label || activeGroupLabel.value
})
const focusChipLabel = computed(() => {
  if (workspace.value === 'graduate') return '当前研究区'
  if (workspace.value === 'teacher') return '当前备课区'
  if (route.name === 'GraduateDashboard') return '当前平台'
  if (route.name === 'TeacherDashboard') return '当前平台'
  if (route.name === 'LearningPlanView') return '当前阶段'
  if (route.name === 'AITutor') return '当前模式'
  if (route.name === 'ResourceHub') return '当前重点'
  return '当前重点'
})
const focusChipValue = computed(() => {
  if (workspace.value === 'graduate') return activeNavItem.value?.label || '研究主线'
  if (workspace.value === 'teacher') return activeNavItem.value?.label || '备课主线'
  if (route.name === 'GraduateDashboard') return '研究生专业学习'
  if (route.name === 'TeacherDashboard') return '教师教学资料'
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
  router.push('/start')
}
</script>

<style scoped>
.brand-shell {
  display: grid;
  gap: 20px;
  flex-shrink: 0;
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
  flex-shrink: 0;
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
