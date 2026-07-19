<template>
  <div class="practice-center-page">
    <section class="section-card practice-toolbar">
      <div class="toolbar-row">
        <div class="toolbar-copy">
          <span class="section-kicker">练习中心</span>
          <h2>做题 · 复盘 · 进度</h2>
        </div>
        <div class="toolbar-metrics">
          <div class="metric-pill">
            <span>练习题数</span>
            <strong>{{ stats.total_questions || 0 }}</strong>
          </div>
          <div class="metric-pill">
            <span>正确率</span>
            <strong>{{ formatPercent(stats.accuracy || 0) }}</strong>
          </div>
          <div class="metric-pill">
            <span>错题</span>
            <strong>{{ wrongCount }}</strong>
          </div>
        </div>
      </div>

      <div class="tab-bar" role="tablist">
        <button
          v-for="item in tabItems"
          :key="item.key"
          type="button"
          role="tab"
          class="tab-btn"
          :class="{ active: activeTab === item.key }"
          :aria-selected="activeTab === item.key"
          @click="setTab(item.key)"
        >
          {{ item.label }}
        </button>
      </div>

      <div v-if="weakPointList.length || recommendedSubjects.length" class="quick-row">
        <div v-if="weakPointList.length" class="quick-block">
          <span class="quick-label">薄弱点</span>
          <div class="tag-row">
            <el-tag
              v-for="point in weakPointList.slice(0, 4)"
              :key="point"
              type="danger"
              effect="plain"
              size="small"
            >
              {{ point }}
            </el-tag>
          </div>
        </div>
        <div v-if="recommendedSubjects.length" class="quick-block">
          <span class="quick-label">推荐再练</span>
          <div class="tag-row">
            <button
              v-for="subject in recommendedSubjects"
              :key="subject"
              type="button"
              class="subject-chip"
              @click="goToBankSubject(subject)"
            >
              {{ subject }}
            </button>
          </div>
        </div>
        <button type="button" class="btn-text analytics-link" @click="router.push('/analytics')">
          学习分析 →
        </button>
      </div>
    </section>

    <section class="practice-body section-card">
      <KeepAlive :max="3">
        <component :is="activeComponent" :key="activeTab" :embedded="true" />
      </KeepAlive>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '../api'
import QuestionBank from './QuestionBank.vue'
import History from './History.vue'
import Progress from './Progress.vue'
import WrongQuestions from './WrongQuestions.vue'

const route = useRoute()
const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const stats = ref({ total_questions: 0, correct_count: 0, accuracy: 0, subject_stats: {} })

const tabItems = [
  { key: 'bank', label: '题库' },
  { key: 'history', label: '复盘' },
  { key: 'wrong', label: '错题库' },
  { key: 'progress', label: '进度' }
]

const activeTab = computed(() => {
  const queryTab = typeof route.query.tab === 'string' ? route.query.tab : 'bank'
  return tabItems.some(item => item.key === queryTab) ? queryTab : 'bank'
})

const activeComponent = computed(() => {
  if (activeTab.value === 'history') return History
  if (activeTab.value === 'progress') return Progress
  if (activeTab.value === 'wrong') return WrongQuestions
  return QuestionBank
})

const wrongCount = computed(() =>
  Math.max((stats.value.total_questions || 0) - (stats.value.correct_count || 0), 0)
)

const weakPointList = computed(() => {
  const pool = new Set()
  Object.values(stats.value.subject_stats || {}).forEach((item) => {
    for (const point of normalizeWeakPoints(item?.weak_points)) {
      pool.add(point)
    }
  })
  return [...pool]
})

const recommendedSubjects = computed(() => {
  return Object.entries(stats.value.subject_stats || {})
    .sort(([, a], [, b]) => Number(a?.accuracy || 0) - Number(b?.accuracy || 0))
    .map(([subject]) => subject)
    .slice(0, 3)
})

onMounted(() => {
  loadStats()
})

async function loadStats() {
  try {
    stats.value = await api.getPracticeStatistics(user.value.id)
  } catch (error) {
    console.error(error)
  }
}

function setTab(tab) {
  if (tab === activeTab.value) return
  const nextQuery = { ...route.query, tab }
  if (tab !== 'history') {
    delete nextQuery.record_id
    delete nextQuery.question_id
  }
  if (tab !== 'bank') {
    delete nextQuery.subject
  }
  router.replace({ path: '/practice-center', query: nextQuery })
}

function goToBankSubject(subject) {
  router.replace({
    path: '/practice-center',
    query: { tab: 'bank', subject }
  })
}

function formatPercent(value) {
  return `${Number(value || 0).toFixed(1)}%`
}

function normalizeWeakPoints(value) {
  if (!value) return []
  if (Array.isArray(value)) return value.filter(Boolean)
  if (typeof value === 'string') {
    try {
      const parsed = JSON.parse(value)
      return Array.isArray(parsed) ? parsed.filter(Boolean) : []
    } catch {
      return value
        .split(/[、,，；;\n]/)
        .map(item => item.trim())
        .filter(Boolean)
    }
  }
  return []
}
</script>

<style scoped>
.practice-center-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.practice-toolbar {
  padding: 20px 22px;
}

.toolbar-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.toolbar-copy h2 {
  margin: 4px 0 0;
  font-size: 1.35rem;
  letter-spacing: -0.02em;
}

.toolbar-metrics {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.metric-pill {
  min-width: 92px;
  padding: 10px 14px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.72);
  border: 1px solid rgba(84, 88, 96, 0.08);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.7);
}

.metric-pill span {
  display: block;
  color: var(--ink-faint);
  font-size: 0.72rem;
  font-weight: 600;
}

.metric-pill strong {
  display: block;
  margin-top: 4px;
  color: var(--ink-strong);
  font-size: 1.15rem;
}

.tab-bar {
  display: flex;
  gap: 8px;
  margin-top: 16px;
  padding: 4px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.5);
  border: 1px solid rgba(84, 88, 96, 0.08);
}

.tab-btn {
  flex: 1;
  min-height: 40px;
  padding: 0 14px;
  border: 0;
  border-radius: 12px;
  color: var(--ink-soft);
  font-weight: 600;
  background: transparent;
  transition:
    background var(--motion-fast) var(--ease-standard),
    color var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-fast) var(--ease-standard);
}

.tab-btn.active {
  color: var(--brand-700);
  background: rgba(255, 252, 248, 0.96);
  box-shadow: 0 6px 16px rgba(34, 37, 41, 0.06);
}

.tab-btn:hover:not(.active) {
  color: var(--ink-strong);
  background: rgba(255, 255, 255, 0.55);
}

.quick-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 14px 18px;
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px solid rgba(84, 88, 96, 0.08);
}

.quick-block {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.quick-label {
  color: var(--ink-faint);
  font-size: 0.74rem;
  font-weight: 600;
}

.tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.subject-chip {
  min-height: 28px;
  padding: 0 12px;
  border-radius: 999px;
  border: 1px solid rgba(111, 133, 168, 0.18);
  background: var(--brand-soft);
  color: var(--brand-700);
  font-size: 0.8rem;
  font-weight: 600;
}

.subject-chip:hover {
  background: rgba(111, 133, 168, 0.2);
}

.analytics-link {
  margin-left: auto;
}

.practice-body {
  padding: 0;
  overflow: hidden;
}

.practice-body :deep(.page-stack) {
  gap: 0;
}

.practice-body :deep(.el-card) {
  border: 0;
  border-radius: 0;
  box-shadow: none;
  background: transparent;
}

.practice-body :deep(.el-card + .el-card) {
  border-top: 1px solid rgba(84, 88, 96, 0.08);
}

.practice-body :deep(.el-card__body) {
  padding: 20px 22px;
}

.practice-body :deep(.section-title) {
  margin-bottom: 12px;
}

.practice-body :deep(.section-title h2) {
  font-size: 1.15rem;
}

.practice-body :deep(.section-title p) {
  display: none;
}

@media (max-width: 900px) {
  .toolbar-row {
    flex-direction: column;
  }

  .toolbar-metrics {
    width: 100%;
  }

  .metric-pill {
    flex: 1;
  }

  .analytics-link {
    margin-left: 0;
  }
}

@media (max-width: 760px) {
  .tab-bar {
    flex-direction: column;
  }
}
</style>
