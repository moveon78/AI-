<template>
  <div class="app-shell">
    <aside class="app-sidebar" aria-label="主导航">
      <div class="sidebar-scroll">
        <div class="nav-group">
          <el-menu :default-active="activeMenu" class="side-menu">
            <el-menu-item v-for="item in primaryNavItems" :key="item.path" :index="item.path" @click="navigateMain(item.path)">
              <el-icon><component :is="item.icon" /></el-icon>
              <span>{{ item.label }}</span>
            </el-menu-item>
          </el-menu>
        </div>

        <div class="nav-group secondary-group">
          <div class="nav-label">更多</div>
          <el-menu :default-active="activeMenu" class="side-menu">
            <el-menu-item v-for="item in moreNavItems" :key="item.path" :index="item.path" @click="navigateMain(item.path)">
              <el-icon><component :is="item.icon" /></el-icon>
              <span>{{ item.label }}</span>
            </el-menu-item>
          </el-menu>
        </div>
      </div>
    </aside>

    <div class="app-main">
      <!-- 右上角账户：替代整条顶栏 -->
      <div class="account-dock">
        <div class="desktop-subject-switcher subject-switcher">
          <span>当前学科</span>
          <el-select
            v-model="selectedSubject"
            :disabled="switching || generating"
            placeholder="选择学科"
            @change="handleSubjectChange"
          >
            <el-option-group label="已有路径">
              <el-option v-for="item in existingSubjects" :key="item.subject" :label="item.subject" :value="item.subject" />
            </el-option-group>
            <el-option-group v-if="newSubjects.length" label="新学科">
              <el-option v-for="item in newSubjects" :key="item.subject" :label="item.subject" :value="item.subject" />
            </el-option-group>
          </el-select>
        </div>
        <el-dropdown
          trigger="click"
          placement="bottom-end"
          :teleported="true"
          popper-class="account-dropdown-popper"
          @visible-change="onMenuVisible"
        >
          <button
            type="button"
            class="account-trigger"
            :class="{ open: menuOpen }"
            :aria-expanded="menuOpen"
            aria-haspopup="menu"
            aria-label="打开账户菜单"
          >
            <span class="account-avatar" aria-hidden="true">{{ userInitial }}</span>
            <span class="account-meta">
              <strong>{{ displayName }}</strong>
              <em>{{ accountHint }}</em>
            </span>
            <el-icon class="account-caret"><ArrowDown /></el-icon>
          </button>

          <template #dropdown>
            <div class="account-panel" role="menu">
              <div class="account-panel-head">
                <span class="account-avatar lg" aria-hidden="true">{{ userInitial }}</span>
                <div class="account-panel-copy">
                  <strong>{{ displayName }}</strong>
                  <span>{{ accountSubline }}</span>
                </div>
              </div>

              <div class="mobile-subject-switcher subject-switcher">
                <span>当前学科</span>
                <el-select
                  v-model="selectedSubject"
                  :disabled="switching || generating"
                  placeholder="选择学科"
                  @change="handleSubjectChange"
                >
                  <el-option-group label="已有路径">
                    <el-option v-for="item in existingSubjects" :key="item.subject" :label="item.subject" :value="item.subject" />
                  </el-option-group>
                  <el-option-group v-if="newSubjects.length" label="新学科">
                    <el-option v-for="item in newSubjects" :key="item.subject" :label="item.subject" :value="item.subject" />
                  </el-option-group>
                </el-select>
              </div>

              <div class="account-panel-section">
                <button type="button" class="account-item" role="menuitem" @click="goProfile">
                  <el-icon><UserFilled /></el-icon>
                  <span class="account-item-text">
                    <strong>学情画像</strong>
                    <em>查看完整度与学习偏好</em>
                  </span>
                </button>
                <button type="button" class="account-item" role="menuitem" @click="goAnalytics">
                  <el-icon><DataAnalysis /></el-icon>
                  <span class="account-item-text">
                    <strong>学习分析</strong>
                    <em>正确率与薄弱点</em>
                  </span>
                </button>
                <button type="button" class="account-item" role="menuitem" @click="goSetup">
                  <el-icon><Setting /></el-icon>
                  <span class="account-item-text">
                    <strong>学习设置</strong>
                    <em>科目与引导偏好</em>
                  </span>
                </button>
              </div>

              <div class="account-panel-foot">
                <button type="button" class="account-item danger" role="menuitem" @click="logout">
                  <el-icon><SwitchButton /></el-icon>
                  <span class="account-item-text">
                    <strong>退出登录</strong>
                    <em>清除本机会话</em>
                  </span>
                </button>
              </div>
            </div>
          </template>
        </el-dropdown>
      </div>

      <nav class="mobile-nav" aria-label="主导航">
        <button
          v-for="item in mobileNavItems"
          :key="item.path"
          :class="{ active: activeMenu === item.path }"
          type="button"
          @click="navigateMain(item.path)"
        >
          <el-icon><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
        </button>
      </nav>

      <main class="page-content">
        <slot />
      </main>

      <el-dialog v-model="setupDialogVisible" title="创建学科学习路径" width="min(92vw, 460px)" :close-on-click-modal="!generating" @closed="restoreSubjectSelection">
        <p class="setup-subject">为 <strong>{{ pendingSubject }}</strong> 选择学习目标</p>
        <el-radio-group v-model="selectedGoal" class="goal-list" :disabled="generating">
          <el-radio v-for="goal in onboardingGoals" :key="goal.value" :value="goal.value" border>
            {{ goal.label }} · {{ goal.description }}
          </el-radio>
        </el-radio-group>
        <PathGenerationProgress :state="generationState" @retry="confirmSubjectSetup" />
        <template #footer>
          <el-button :disabled="generating" @click="cancelSubjectSetup">取消</el-button>
          <el-button type="primary" :loading="generating" @click="confirmSubjectSetup">生成并切换</el-button>
        </template>
      </el-dialog>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'
import { useSubjectContext } from '../composables/useSubjectContext'
import { buildSubjectQuery, subjectNeedsSetup } from '../utils/subjectContext.mjs'
import { planLearningPathForUser } from '../utils/learningContext'
import { buildGuidedProfileMessage, markSetupComplete, onboardingGoals } from '../config/onboarding'
import PathGenerationProgress from '../components/PathGenerationProgress.vue'
import {
  advancePathGeneration,
  createPathGenerationState,
  failPathGeneration
} from '../utils/pathGeneration.mjs'

const route = useRoute()
const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const menuOpen = ref(false)
const selectedSubject = ref('')
const previousSubject = ref('')
const pendingSubject = ref('')
const selectedGoal = ref(onboardingGoals[0].value)
const setupDialogVisible = ref(false)
const generating = ref(false)
const generationState = ref(createPathGenerationState())
const {
  context,
  currentSubject,
  currentPath,
  subjectOptions,
  switching,
  loadContext,
  switchContext,
  resetContext
} = useSubjectContext()

const existingSubjects = computed(() => subjectOptions.value.filter(item => !subjectNeedsSetup(item.subject, subjectOptions.value)))
const newSubjects = computed(() => subjectOptions.value.filter(item => subjectNeedsSetup(item.subject, subjectOptions.value)))

watch(currentSubject, (subject) => {
  if (!setupDialogVisible.value) selectedSubject.value = subject || ''
}, { immediate: true })

onMounted(async () => {
  if (!user.value.id) return
  try {
    await loadContext(api, user.value.id)
    selectedSubject.value = currentSubject.value || ''
  } catch (error) {
    console.error(error)
  }
})

const primaryNavItems = [
  { path: '/home', label: '今日', icon: 'HomeFilled' },
  { path: '/learn', label: '学习', icon: 'Guide' },
  { path: '/practice-center', label: '练习', icon: 'Reading' },
  { path: '/resources', label: '资源', icon: 'FolderOpened' },
  { path: '/tutor', label: '辅导', icon: 'ChatDotRound' },
  { path: '/profile', label: '我的', icon: 'UserFilled' }
]

const moreNavItems = [
  { path: '/analytics', label: '分析', icon: 'DataAnalysis' },
  { path: '/knowledge-graph', label: '图谱', icon: 'Connection' },
  { path: '/resources/manage', label: '上传', icon: 'UploadFilled' }
]

const mobileNavItems = [
  { path: '/home', label: '今日', icon: 'HomeFilled' },
  { path: '/learn', label: '学习', icon: 'Guide' },
  { path: '/practice-center', label: '练习', icon: 'Reading' },
  { path: '/resources', label: '资源', icon: 'FolderOpened' },
  { path: '/tutor', label: '辅导', icon: 'ChatDotRound' },
  { path: '/profile', label: '我的', icon: 'UserFilled' }
]

const activeMenu = computed(() => {
  if (route.path.startsWith('/practice/')) return '/practice-center'
  if (route.path.startsWith('/resources/manage')) return '/resources/manage'
  if (route.path.startsWith('/resources')) return '/resources'
  if (route.path.startsWith('/learn') || route.path.startsWith('/learning-plan')) return '/learn'
  return route.path
})

const displayName = computed(() => {
  const name = String(user.value.username || '').trim()
  return name || '学习者'
})

const userInitial = computed(() => {
  const name = displayName.value
  return name.slice(0, 1).toUpperCase()
})

const accountHint = computed(() => {
  if (user.value.email) return String(user.value.email)
  if (user.value.id) return `ID ${user.value.id}`
  return '已登录'
})

const accountSubline = computed(() => {
  if (user.value.email) return String(user.value.email)
  return '本地会话 · 智能学习平台'
})

function onMenuVisible(visible) {
  menuOpen.value = visible
}

function closeDropdown() {
  // el-dropdown closes on item click by default for dropdown-item;
  // custom buttons need manual blur
  menuOpen.value = false
  document.activeElement?.blur?.()
}

function goProfile() {
  closeDropdown()
  navigateMain('/profile')
}

function goAnalytics() {
  closeDropdown()
  navigateMain('/analytics')
}

function navigateMain(path) {
  closeDropdown()
  router.push({ path, query: buildSubjectQuery(currentPath.value) })
}

async function handleSubjectChange(subject) {
  if (!subject || switching.value || generating.value) return
  previousSubject.value = currentSubject.value || ''
  const option = subjectOptions.value.find(item => item.subject === subject)
  if (!option || subjectNeedsSetup(subject, subjectOptions.value)) {
    pendingSubject.value = subject
    selectedGoal.value = onboardingGoals[0].value
    generationState.value = createPathGenerationState()
    setupDialogVisible.value = true
    return
  }

  try {
    const nextContext = await switchContext(api, user.value.id, {
      subject,
      path_id: option.path_id ?? option.id
    })
    selectedSubject.value = nextContext.active_subject || subject
    await router.push({ path: '/home', query: buildSubjectQuery(nextContext.current_path) })
  } catch (error) {
    selectedSubject.value = previousSubject.value
    ElMessage.error('学科切换失败，请重试')
  }
}

function restoreSubjectSelection() {
  if (!generating.value && setupDialogVisible.value === false) {
    selectedSubject.value = currentSubject.value || previousSubject.value
  }
}

function cancelSubjectSetup() {
  setupDialogVisible.value = false
  selectedSubject.value = previousSubject.value
}

async function confirmSubjectSetup() {
  if (!pendingSubject.value || generating.value) return
  generating.value = true
  generationState.value = advancePathGeneration(createPathGenerationState(), 'profile')
  try {
    try {
      await api.profileChat(user.value.id, buildGuidedProfileMessage(selectedGoal.value, pendingSubject.value))
    } catch (error) {
      console.error(error)
    }
    const path = await planLearningPathForUser(api, user.value.id, pendingSubject.value, {
      onProgress: ({ phase, progress }) => {
        generationState.value = advancePathGeneration(generationState.value, phase, { progress })
      }
    })
    if (!path?.id) throw new Error('学习路径生成结果缺少 id')
    generationState.value = advancePathGeneration(generationState.value, 'switching')
    const nextContext = await switchContext(api, user.value.id, {
      subject: pendingSubject.value,
      path_id: path.id
    })
    generationState.value = advancePathGeneration(generationState.value, 'complete')
    markSetupComplete({ subject: pendingSubject.value, goal: selectedGoal.value, pathId: path.id })
    selectedSubject.value = nextContext.active_subject || pendingSubject.value
    setupDialogVisible.value = false
    ElMessage.success('学习路径已生成')
    await router.push({ path: '/home', query: buildSubjectQuery(nextContext.current_path || path) })
  } catch (error) {
    console.error(error)
    generationState.value = failPathGeneration(generationState.value, error)
  } finally {
    generating.value = false
  }
}

function goSetup() {
  closeDropdown()
  router.push('/setup')
}

const logout = () => {
  closeDropdown()
  resetContext()
  localStorage.removeItem('user')
  ElMessage.success('已退出')
  router.push('/')
}
</script>

<style scoped>
.sidebar-scroll {
  display: flex;
  flex-direction: column;
  flex: 1 1 auto;
  height: 100%;
  min-height: 0;
  gap: 4px;
  overflow-y: auto;
  overflow-x: hidden;
  scrollbar-width: thin;
}

.nav-group {
  margin-top: 2px;
}

.secondary-group {
  margin-top: auto;
  padding-top: 16px;
}

.secondary-group::before {
  content: '';
  display: block;
  height: 1px;
  margin: 0 8px 12px;
  background: linear-gradient(90deg, transparent, rgba(26, 25, 23, 0.1), transparent);
}

.nav-label {
  padding: 0 12px 8px;
  font-size: 0.68rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--ink-faint);
}

/* ── Account dock (top-right) ─────────────────────────── */

.account-dock {
  position: sticky;
  top: var(--rail-gap, 12px);
  z-index: 40;
  display: flex;
  justify-content: flex-end;
  align-items: center;
  margin: var(--rail-gap, 12px) 0 0;
  padding: 0 2px 0 0;
  pointer-events: none;
  gap: 10px;
}

.account-dock :deep(.el-dropdown),
.desktop-subject-switcher {
  pointer-events: auto;
}

.subject-switcher {
  display: flex;
  align-items: center;
  gap: 8px;
}

.subject-switcher > span {
  color: var(--ink-faint);
  font-size: 12px;
  white-space: nowrap;
}

.subject-switcher :deep(.el-select) {
  width: 150px;
}

.mobile-subject-switcher {
  display: none;
  padding: 12px 14px;
  border-bottom: 1px solid var(--color-border);
}

.goal-list {
  display: grid;
  gap: 10px;
}

.goal-list :deep(.el-radio) {
  width: 100%;
  margin: 0;
}

.setup-subject {
  margin: 0 0 16px;
  color: var(--ink-default);
}

.account-trigger {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  min-height: 44px;
  max-width: min(260px, 72vw);
  padding: 5px 12px 5px 6px;
  border: 0.5px solid var(--glass-stroke);
  border-radius: 999px;
  background: var(--glass-veil), var(--glass-fill-chrome);
  box-shadow: var(--glass-highlight), var(--glass-shadow-float);
  backdrop-filter: blur(16px) saturate(160%);
  -webkit-backdrop-filter: blur(16px) saturate(160%);
  color: var(--ink-default);
  cursor: pointer;
  transition:
    border-color var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-fast) var(--ease-standard),
    background var(--motion-fast) var(--ease-standard),
    transform var(--motion-fast) var(--ease-standard);
}

.account-trigger:hover,
.account-trigger.open {
  border-color: var(--glass-stroke);
  box-shadow: var(--glass-highlight), var(--glass-shadow-float);
  transform: translateY(-0.5px);
}

.account-trigger:focus-visible {
  outline: none;
  box-shadow:
    var(--glass-highlight),
    var(--glass-shadow-float),
    0 0 0 3px rgba(24, 48, 34, 0.12);
}

.account-avatar {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  flex-shrink: 0;
  border-radius: 50%;
  color: #fff;
  font-size: 0.85rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  background: linear-gradient(145deg, #5c574f, #1c1b19);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.18);
}

.account-avatar.lg {
  width: 44px;
  height: 44px;
  font-size: 1.05rem;
}

.account-meta {
  display: grid;
  gap: 1px;
  min-width: 0;
  text-align: left;
}

.account-meta strong {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 0.84rem;
  font-weight: 650;
  color: var(--ink-strong);
  line-height: 1.2;
}

.account-meta em {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-style: normal;
  font-size: 0.7rem;
  color: var(--ink-faint);
  line-height: 1.2;
}

.account-caret {
  flex-shrink: 0;
  color: var(--ink-faint);
  font-size: 0.75rem;
  transition: transform var(--motion-fast) var(--ease-standard);
}

.account-trigger.open .account-caret {
  transform: rotate(180deg);
  color: var(--ink-soft);
}

/* Dropdown panel content (rendered via teleported popper — unscoped styles below) */
.account-panel {
  width: min(300px, 86vw);
  padding: 6px;
}

.account-panel-head {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 12px 14px;
  margin-bottom: 4px;
  border-bottom: 1px solid var(--line-soft);
}

.account-panel-copy {
  display: grid;
  gap: 3px;
  min-width: 0;
}

.account-panel-copy strong {
  font-size: 0.95rem;
  color: var(--ink-strong);
  line-height: 1.25;
}

.account-panel-copy span {
  font-size: 0.75rem;
  color: var(--ink-faint);
  line-height: 1.35;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.account-panel-section,
.account-panel-foot {
  display: grid;
  gap: 2px;
  padding: 4px 0;
}

.account-panel-foot {
  margin-top: 2px;
  padding-top: 6px;
  border-top: 1px solid var(--line-soft);
}

.account-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  width: 100%;
  padding: 10px 12px;
  border: none;
  border-radius: 12px;
  background: transparent;
  color: var(--ink-default);
  text-align: left;
  cursor: pointer;
  transition: background var(--motion-fast) var(--ease-standard);
}

.account-item:hover {
  background: rgba(28, 27, 25, 0.05);
}

.account-item .el-icon {
  margin-top: 2px;
  font-size: 1.05rem;
  color: var(--ink-soft);
  flex-shrink: 0;
}

.account-item-text {
  display: grid;
  gap: 2px;
  min-width: 0;
}

.account-item-text strong {
  font-size: 0.86rem;
  font-weight: 600;
  color: var(--ink-strong);
  line-height: 1.25;
}

.account-item-text em {
  font-style: normal;
  font-size: 0.72rem;
  color: var(--ink-faint);
  line-height: 1.35;
}

.account-item.danger:hover {
  background: rgba(181, 69, 58, 0.08);
}

.account-item.danger .el-icon,
.account-item.danger .account-item-text strong {
  color: var(--danger-500, #b5453a);
}

@media (max-width: 980px) {
  .secondary-group {
    margin-top: 8px;
    padding-top: 0;
  }
  .secondary-group::before { display: none; }

  .account-dock {
    margin: 10px 12px 0;
  }

  .account-meta em {
    display: none;
  }

  .account-trigger {
    max-width: none;
    padding-right: 10px;
  }

  .desktop-subject-switcher {
    display: none;
  }

  .mobile-subject-switcher {
    display: flex;
  }
}

@media (max-width: 520px) {
  .account-meta {
    display: none;
  }

  .account-trigger {
    min-height: 40px;
    padding: 4px;
    gap: 0;
  }

  .account-caret {
    display: none;
  }
}
</style>

<!-- Teleported dropdown lives outside scoped root -->
<style>
.account-dropdown-popper.el-popper,
.account-dropdown-popper {
  padding: 0 !important;
  border: 0.5px solid var(--glass-stroke, rgba(255, 255, 255, 0.55)) !important;
  border-radius: 16px !important;
  background:
    linear-gradient(155deg, rgba(255, 255, 255, 0.55), rgba(255, 255, 255, 0.28)),
    rgba(255, 255, 255, 0.6) !important;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.85),
    0 8px 32px rgba(24, 48, 34, 0.12),
    inset 0 4px 20px rgba(255, 255, 255, 0.3) !important;
  backdrop-filter: blur(16px) saturate(160%);
  -webkit-backdrop-filter: blur(16px) saturate(160%);
  overflow: hidden;
}

.account-dropdown-popper .el-dropdown-menu {
  padding: 0;
  border: none;
  background: transparent;
  box-shadow: none;
}

.account-dropdown-popper .el-popper__arrow::before {
  background: rgba(255, 255, 255, 0.72) !important;
  border: 0.5px solid var(--glass-stroke, rgba(255, 255, 255, 0.55)) !important;
}
</style>
