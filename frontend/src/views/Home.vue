<template>
  <div class="page-stack home-page">
    <!-- 1. 顶部学习概览 -->
    <section class="section-card overview-card">
      <div class="overview-main">
        <span class="section-kicker">你好，{{ displayName }}</span>
        <h2 class="overview-title">{{ overviewTitle }}</h2>
        <p class="overview-desc">{{ overviewDescription }}</p>

        <div class="overview-meta">
          <span class="meta-chip">{{ subjectLabel }}</span>
          <span class="meta-chip">{{ currentStageLabel }}</span>
          <span v-if="pathProgressPercent > 0" class="meta-chip info">路径 {{ pathProgressPercent }}%</span>
        </div>
      </div>

      <div class="overview-actions">
        <button type="button" class="btn-primary" @click="goPrimaryAction">
          {{ primaryActionLabel }}
        </button>
        <button
          v-if="currentPath"
          type="button"
          class="btn-secondary"
          @click="goLearningPlan"
        >
          查看路径
        </button>
      </div>
    </section>

    <!-- 2. 今日学习任务 -->
    <section class="section-card task-card">
      <SectionHeader
        kicker="今日任务"
        :subtitle-as-title="todayTask.title"
        :description="todayTask.summary"
        compact
      >
        <template #action>
          <InfoHint
            title="任务说明"
            :content="todayTask.detailLines"
          />
        </template>
      </SectionHeader>

      <div class="task-body">
        <div class="task-facts">
          <div class="fact">
            <span>预计用时</span>
            <strong>{{ todayTask.duration }}</strong>
          </div>
          <div class="fact">
            <span>状态</span>
            <strong>
              <span class="status-pill" :class="todayTask.statusClass">{{ todayTask.status }}</span>
            </strong>
          </div>
          <div class="fact">
            <span>推荐动作</span>
            <strong>{{ todayTask.actionHint }}</strong>
          </div>
        </div>

        <div class="task-actions">
          <button type="button" class="btn-primary" @click="goTaskAction">
            {{ todayTask.actionLabel }}
          </button>
          <button type="button" class="btn-text" @click="goLearningPlan">
            查看全部任务
          </button>
        </div>
      </div>
    </section>

    <!-- 3. 学习进度 -->
    <section class="section-card progress-card">
      <SectionHeader
        kicker="学习进度"
        subtitle-as-title="关键指标"
        description="详细数据请在学习分析中查看。"
        compact
      >
        <template #action>
          <button type="button" class="btn-text" @click="router.push('/analytics')">
            学习分析
          </button>
        </template>
      </SectionHeader>

      <MetricStrip :items="progressMetrics" />

      <div v-if="currentPath" class="path-progress-bar panel-muted">
        <div class="path-progress-head">
          <span>当前路径进度</span>
          <strong>{{ pathProgressPercent }}%</strong>
        </div>
        <div class="progress-track">
          <div class="progress-value" :style="{ width: `${pathProgressPercent}%` }"></div>
        </div>
      </div>
    </section>

    <!-- 4. 快捷功能入口 -->
    <section class="section-card entries-card">
      <SectionHeader
        kicker="快捷入口"
        subtitle-as-title="常用功能"
        compact
      >
        <template #action>
          <button type="button" class="btn-text" @click="showAllFeatures = true">
            全部功能
          </button>
        </template>
      </SectionHeader>

      <QuickEntryGrid :items="quickEntries" @select="onQuickEntry" />
    </section>

    <!-- 5. 最近学习记录 -->
    <section class="section-card recent-card">
      <SectionHeader
        kicker="最近学习"
        subtitle-as-title="近期练习记录"
        compact
      >
        <template #action>
          <button
            type="button"
            class="btn-text"
            @click="router.push({ path: '/practice-center', query: { tab: 'history' } })"
          >
            全部记录
          </button>
        </template>
      </SectionHeader>

      <div v-if="recentRecords.length" class="recent-list">
        <article v-for="item in recentRecords" :key="item.id" class="recent-item">
          <div class="recent-copy">
            <strong>{{ item.title }}</strong>
            <p>
              <span>{{ item.subject }}</span>
              <span>·</span>
              <span>{{ item.timeLabel }}</span>
            </p>
          </div>
          <div class="recent-side">
            <span class="status-pill" :class="item.correct ? 'success' : 'warning'">
              {{ item.correct ? '正确' : '待复盘' }}
            </span>
            <button type="button" class="btn-text" @click="continueRecord(item)">
              {{ item.correct ? '查看' : '去复盘' }}
            </button>
          </div>
        </article>
      </div>

      <EmptyState
        v-else
        title="还没有练习记录"
        description="完成几道题后，这里会显示最近学习内容。"
        action-label="开始练习"
        @action="router.push('/practice-center')"
      />
    </section>

    <el-drawer v-model="showAllFeatures" title="全部功能" size="360px" direction="rtl">
      <div class="all-features">
        <button
          v-for="item in allFeatureItems"
          :key="item.path"
          type="button"
          class="feature-row"
          @click="goFeature(item.path)"
        >
          <strong>{{ item.label }}</strong>
          <span>{{ item.hint }}</span>
        </button>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'
import { GUIDED_STORAGE_KEY } from '../config/onboarding'
import { buildResourceRoute } from '../utils/learningContext'
import SectionHeader from '../components/ui/SectionHeader.vue'
import MetricStrip from '../components/ui/MetricStrip.vue'
import QuickEntryGrid from '../components/ui/QuickEntryGrid.vue'
import EmptyState from '../components/ui/EmptyState.vue'
import InfoHint from '../components/ui/InfoHint.vue'

const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const guidedIntake = ref(JSON.parse(localStorage.getItem(GUIDED_STORAGE_KEY) || 'null'))
const stats = ref({
  total_questions: 0,
  correct_count: 0,
  accuracy: 0,
  subject_stats: {}
})
const paths = ref([])
const currentPath = ref(null)
const latestEvaluation = ref(null)
const recommendation = ref(null)
const historyRecords = ref([])
const showAllFeatures = ref(false)

const displayName = computed(() => user.value.username || '同学')
const currentStageIndex = computed(() => Math.max((currentPath.value?.current_stage || 1) - 1, 0))
const currentStage = computed(() => currentPath.value?.stages?.[currentStageIndex.value] || null)

const subjectLabel = computed(() => {
  return currentPath.value?.subject
    || guidedIntake.value?.label
    || '未设定科目'
})

const currentStageLabel = computed(() => {
  if (!currentPath.value?.stages?.length) return '尚未生成路径'
  return currentStage.value?.name || `阶段 ${currentStageIndex.value + 1}`
})

const pathProgressPercent = computed(() => {
  if (!currentPath.value?.stages?.length) return 0
  const total = currentPath.value.stages.length
  const current = Math.min(currentPath.value.current_stage || 1, total)
  return Math.round((current / total) * 100)
})

const overviewTitle = computed(() => {
  if (currentPath.value?.title) return currentPath.value.title
  return guidedIntake.value?.homeTitle || '开始今天的学习'
})

const overviewDescription = computed(() => {
  if (currentStage.value?.goals?.[0]) return currentStage.value.goals[0]
  if (currentPath.value?.description) return currentPath.value.description
  return guidedIntake.value?.homeDescription || '完成今日任务，稳步推进学习路径。'
})

const hasWeakPoints = computed(() => {
  const weak = latestEvaluation.value?.weaknesses_to_address
    || recommendation.value?.weak_points
    || []
  return weak.length > 0
})

const primaryActionLabel = computed(() => {
  if (!currentPath.value) return '生成学习路径'
  if (hasWeakPoints.value) return '去练习'
  return '继续学习'
})

const todayTask = computed(() => {
  if (!currentPath.value) {
    return {
      title: '生成你的学习路径',
      summary: '根据画像与目标生成阶段式路线，明确先学什么。',
      duration: '约 5 分钟',
      status: '待开始',
      statusClass: 'warning',
      actionLabel: '生成路径',
      actionHint: '去学习路径',
      action: 'plan',
      detailLines: [
        '学习路径会结合你的科目目标与练习反馈生成。',
        '生成后，首页会自动对齐当前阶段与下一步任务。'
      ]
    }
  }

  const topic = currentStage.value?.topics?.[0]
    || recommendation.value?.route_topics?.[0]
    || currentStage.value?.name
    || '当前阶段内容'
  const weak = (latestEvaluation.value?.weaknesses_to_address
    || recommendation.value?.weak_points
    || []).filter(Boolean)
  const hours = currentStage.value?.estimated_hours
  const duration = hours ? `约 ${hours} 小时（阶段）` : '约 25 分钟'

  if (weak.length) {
    return {
      title: `优先巩固：${weak[0]}`,
      summary: weak.slice(0, 2).join('、') || '围绕薄弱点做一轮练习。',
      duration,
      status: '建议练习',
      statusClass: 'warning',
      actionLabel: '开始练习',
      actionHint: '练习中心',
      action: 'practice',
      detailLines: [
        recommendation.value?.recommendations || '根据最近练习反馈，建议先补齐薄弱点。',
        `当前阶段：${currentStageLabel.value}`,
        topic ? `相关主题：${topic}` : ''
      ].filter(Boolean)
    }
  }

  return {
    title: `学习：${topic}`,
    summary: currentStage.value?.goals?.[0]
      || recommendation.value?.route_steps?.[0]
      || '继续推进当前阶段的核心内容。',
    duration,
    status: '进行中',
    statusClass: 'info',
    actionLabel: '开始学习',
    actionHint: '阶段资源',
    action: 'resource',
    detailLines: [
      `当前阶段：${currentStageLabel.value}`,
      currentStage.value?.goals?.[0] || '完成阶段目标后再进入下一站。',
      (currentStage.value?.topics || []).slice(0, 3).join('、') || ''
    ].filter(Boolean)
  }
})

const todayAnsweredCount = computed(() => {
  const start = new Date()
  start.setHours(0, 0, 0, 0)
  return historyRecords.value.filter((item) => {
    if (!item.created_at) return false
    return new Date(item.created_at) >= start
  }).length
})

const progressMetrics = computed(() => [
  { label: '今日完成', value: todayAnsweredCount.value, unit: '题' },
  { label: '正确率', value: Number(stats.value.accuracy || 0).toFixed(1), unit: '%' },
  { label: '累计练习', value: stats.value.total_questions || 0, unit: '题' },
  { label: '路径进度', value: pathProgressPercent.value, unit: '%' }
])

const quickEntries = [
  { path: '/practice-center', label: '开始练习', hint: '题库与复盘', icon: 'Reading' },
  { path: '/profile', label: '学情诊断', hint: '画像与建议', icon: 'UserFilled' },
  { path: '/learning-plan', label: '学习路径', hint: '阶段与规划', icon: 'Guide' },
  { path: '/tutor', label: 'AI 辅导', hint: '即时答疑', icon: 'ChatDotRound' },
  { path: '/resources', label: '学习资源', hint: '讲义与示例', icon: 'FolderOpened' }
]

const allFeatureItems = [
  ...quickEntries,
  { path: '/analytics', label: '学习分析', hint: '进度与薄弱点' },
  { path: '/knowledge-graph', label: '知识图谱', hint: '知识点关联' },
  { path: '/resources/manage', label: '学习工具', hint: '导入与维护' },
  { path: '/practice-center?tab=history', label: '练习历史', hint: '答题记录' }
]

const recentRecords = computed(() => {
  return historyRecords.value.slice(0, 3).map((row) => ({
    id: row.id,
    title: row.question?.title || '题目已删除',
    subject: row.question?.subject || '未分类',
    correct: !!row.is_correct,
    timeLabel: formatRelativeTime(row.created_at),
    raw: row
  }))
})

onMounted(async () => {
  await Promise.all([
    loadStatistics(),
    loadPaths(),
    loadEvaluations(),
    loadHistory()
  ])
  await loadRecommendation()
})

function goPrimaryAction() {
  if (!currentPath.value) {
    router.push(guidedIntake.value?.route || '/learning-plan')
    return
  }
  goTaskAction()
}

function goTaskAction() {
  const action = todayTask.value.action
  if (action === 'plan') {
    router.push(guidedIntake.value?.route || '/learning-plan')
    return
  }
  if (action === 'practice') {
    router.push('/practice-center')
    return
  }
  goCurrentStageResources()
}

function goLearningPlan() {
  if (!currentPath.value) {
    router.push('/learning-plan')
    return
  }
  router.push({
    path: '/learning-plan',
    query: {
      path_id: String(currentPath.value?.id || ''),
      subject: currentPath.value?.subject || '',
      stage_index: String(currentPath.value?.current_stage || 1),
      source: 'home'
    }
  })
}

function goCurrentStageResources() {
  router.push(buildResourceRoute({
    source: 'learning-plan',
    subject: currentPath.value?.subject || '',
    topic: currentStage.value?.topics?.[0] || currentStage.value?.name || '',
    stageName: currentStage.value?.name || '',
    pathId: currentPath.value?.id || '',
    pathTitle: currentPath.value?.title || '',
    type: 'lecture_doc'
  }))
}

function onQuickEntry(item) {
  if (!item?.path) return
  router.push(item.path)
}

function goFeature(path) {
  showAllFeatures.value = false
  if (!path) return
  if (path.includes('?')) {
    const [base, queryString] = path.split('?')
    const query = Object.fromEntries(new URLSearchParams(queryString))
    router.push({ path: base, query })
    return
  }
  router.push(path)
}

function continueRecord(item) {
  const query = { tab: 'history' }
  if (item?.id) query.record_id = String(item.id)
  if (item?.raw?.question_id) query.question_id = String(item.raw.question_id)
  router.push({ path: '/practice-center', query })
}

async function loadStatistics() {
  try {
    stats.value = await api.getPracticeStatistics(user.value.id)
  } catch (error) {
    console.error(error)
  }
}

async function loadPaths() {
  try {
    const data = await api.getPaths(user.value.id)
    paths.value = data.paths || []
    currentPath.value = paths.value[0] || null
  } catch (error) {
    console.error(error)
  }
}

async function loadEvaluations() {
  try {
    const data = await api.getEvaluations(user.value.id, { limit: 1 })
    latestEvaluation.value = normalizeEvaluation((data.evaluations || [])[0] || null)
  } catch (error) {
    console.error(error)
  }
}

async function loadHistory() {
  try {
    const data = await api.getPracticeHistory(user.value.id, { limit: 20 })
    historyRecords.value = data.records || []
  } catch (error) {
    console.error(error)
  }
}

async function loadRecommendation() {
  const subject = currentPath.value?.subject
  if (!subject || subject === 'general') return
  try {
    recommendation.value = await api.getRecommendations(user.value.id, subject)
  } catch (error) {
    console.error(error)
  }
}

function cleanJsonLikeText(text) {
  return String(text || '')
    .replace(/```json/gi, '')
    .replace(/```/g, '')
    .replace(/[“”]/g, '"')
    .replace(/[‘’]/g, "'")
    .replace(/：/g, ':')
    .trim()
}

function parseJsonLikeText(text) {
  const cleaned = cleanJsonLikeText(text)
  if (!cleaned) return null
  const candidates = [cleaned]
  const match = cleaned.match(/\{[\s\S]*\}/)
  if (match) candidates.unshift(match[0])
  for (const candidate of candidates) {
    try {
      return JSON.parse(candidate)
    } catch {}
  }
  return null
}

function normalizeStringList(value) {
  if (Array.isArray(value)) return value.map(item => String(item).trim()).filter(Boolean)
  if (typeof value === 'string' && value.trim()) {
    return value
      .split(/[\n,;；]/)
      .map(item => item.replace(/^[-*]\s*/, '').trim())
      .filter(Boolean)
  }
  return []
}

function normalizeEvaluation(raw) {
  if (!raw) return null
  let payload = { ...raw }
  const embedded = parseJsonLikeText(raw.report) || parseJsonLikeText(raw.specific_feedback)
  if (embedded && typeof embedded === 'object') {
    payload = { ...payload, ...embedded }
  }
  const specificFeedback = typeof payload.specific_feedback === 'string'
    ? cleanJsonLikeText(payload.specific_feedback)
    : ''
  return {
    ...payload,
    weaknesses_to_address: normalizeStringList(payload.weaknesses_to_address),
    next_focus_recommendations: normalizeStringList(payload.next_focus_recommendations),
    motivational_message: typeof payload.motivational_message === 'string' ? payload.motivational_message.trim() : '',
    specific_feedback: /^[\[{]/.test(specificFeedback) ? '' : specificFeedback
  }
}

function formatRelativeTime(value) {
  if (!value) return '刚刚'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '刚刚'
  const diff = Date.now() - date.getTime()
  const minutes = Math.floor(diff / 60000)
  if (minutes < 1) return '刚刚'
  if (minutes < 60) return `${minutes} 分钟前`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours} 小时前`
  const days = Math.floor(hours / 24)
  if (days < 7) return `${days} 天前`
  return date.toLocaleDateString('zh-CN', { month: 'numeric', day: 'numeric' })
}
</script>

<style scoped>
.home-page {
  gap: 16px;
}

.overview-card {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
}

.overview-main {
  min-width: 0;
  flex: 1;
}

.overview-title {
  margin: 6px 0 0;
  font-size: var(--text-title);
  line-height: 1.3;
  letter-spacing: -0.02em;
}

.overview-desc {
  margin: 8px 0 0;
  max-width: 52ch;
  color: var(--ink-soft);
  font-size: 0.92rem;
  line-height: 1.6;
}

.overview-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 14px;
}

.meta-chip {
  display: inline-flex;
  align-items: center;
  min-height: 28px;
  padding: 0 10px;
  border-radius: var(--radius-pill);
  background: rgba(255, 255, 255, 0.62);
  border: 1px solid rgba(84, 88, 96, 0.08);
  color: var(--ink-soft);
  font-size: 0.78rem;
  font-weight: 600;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.65);
}

.meta-chip.info {
  color: var(--brand-700);
  background: var(--brand-soft);
  border-color: rgba(111, 133, 168, 0.16);
}

.overview-actions {
  display: flex;
  flex-direction: column;
  gap: 8px;
  flex-shrink: 0;
}

.task-body {
  display: grid;
  gap: 16px;
}

.task-facts {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.fact {
  padding: 12px 14px;
  border-radius: var(--radius);
  background: rgba(255, 255, 255, 0.62);
  border: 1px solid rgba(84, 88, 96, 0.08);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.7);
}

.fact span {
  display: block;
  color: var(--ink-faint);
  font-size: 0.74rem;
  font-weight: 600;
}

.fact strong {
  display: block;
  margin-top: 6px;
  color: var(--ink-strong);
  font-size: 0.95rem;
  font-weight: 600;
}

.task-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.path-progress-bar {
  margin-top: 14px;
}

.path-progress-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
  color: var(--ink-soft);
  font-size: 0.84rem;
}

.path-progress-head strong {
  color: var(--brand-700);
}

.progress-track {
  height: 8px;
  border-radius: 999px;
  background: rgba(111, 133, 168, 0.14);
  overflow: hidden;
}

.progress-value {
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--brand-500), var(--brand-700));
  transition: width var(--motion-base) var(--ease-standard);
}

.recent-list {
  display: grid;
  gap: 10px;
}

.recent-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 14px;
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: var(--radius);
  background: rgba(255, 255, 255, 0.62);
  box-shadow: 0 8px 18px rgba(34, 37, 41, 0.03);
}

.recent-copy {
  min-width: 0;
}

.recent-copy strong {
  display: block;
  color: var(--ink-strong);
  font-size: 0.92rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.recent-copy p {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 4px 0 0;
  color: var(--ink-faint);
  font-size: 0.8rem;
}

.recent-side {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}

.all-features {
  display: grid;
  gap: 8px;
}

.feature-row {
  display: grid;
  gap: 4px;
  width: 100%;
  padding: 14px 16px;
  text-align: left;
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: var(--radius);
  background: rgba(255, 255, 255, 0.72);
}

.feature-row strong {
  color: var(--ink-strong);
  font-size: 0.92rem;
}

.feature-row span {
  color: var(--ink-soft);
  font-size: 0.8rem;
}

.feature-row:hover {
  border-color: rgba(111, 133, 168, 0.22);
  background: rgba(255, 252, 248, 0.96);
}

@media (max-width: 900px) {
  .overview-card {
    flex-direction: column;
  }

  .overview-actions {
    flex-direction: row;
    width: 100%;
  }

  .overview-actions .btn-primary,
  .overview-actions .btn-secondary {
    flex: 1;
  }

  .task-facts {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .recent-item {
    flex-direction: column;
    align-items: flex-start;
  }

  .recent-side {
    width: 100%;
    justify-content: space-between;
  }
}
</style>
