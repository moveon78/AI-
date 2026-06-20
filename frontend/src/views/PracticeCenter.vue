<template>
  <div class="page-stack practice-center-page">
    <section class="workspace-hero section-card">
      <div class="workspace-hero-grid">
        <article class="hero-main">
          <span class="section-kicker">练习中心</span>
          <h2>把做题、复盘和进度放在同一条练习主线上。</h2>
          <p>
            在这里开始刷题、回看历史、定位薄弱点，再决定下一轮该练什么，不需要在多个页面之间来回切换。
          </p>

          <div class="mode-switch">
            <button
              v-for="item in tabItems"
              :key="item.key"
              type="button"
              class="mode-chip"
              :class="{ active: activeTab === item.key }"
              @click="setTab(item.key)"
            >
              <span>{{ item.label }}</span>
              <small>{{ item.desc }}</small>
            </button>
          </div>
        </article>

        <aside class="hero-side">
          <div class="side-stat-card">
            <span>总练习题数</span>
            <strong>{{ stats.total_questions || 0 }}</strong>
          </div>
          <div class="side-stat-card">
            <span>整体正确率</span>
            <strong>{{ formatPercent(stats.accuracy || 0) }}</strong>
          </div>
          <div class="side-stat-card">
            <span>最近 7 天记录</span>
            <strong>{{ recentRecords.length }}</strong>
          </div>
        </aside>
      </div>
    </section>

    <section class="workspace-layout">
      <div class="workspace-main">
        <component :is="activeComponent" />
      </div>

      <aside class="workspace-sidebar">
        <article class="section-card sidebar-card">
          <div class="sidebar-title">
            <h3>练习摘要</h3>
            <p>把最值得现在处理的练习信息压缩到右侧。</p>
          </div>
          <div class="summary-grid">
            <div class="summary-item">
              <span>当前视图</span>
              <strong>{{ activeTabLabel }}</strong>
            </div>
            <div class="summary-item">
              <span>学习科目</span>
              <strong>{{ subjectCount }}</strong>
            </div>
            <div class="summary-item">
              <span>正确数</span>
              <strong>{{ stats.correct_count || 0 }}</strong>
            </div>
            <div class="summary-item">
              <span>错题数</span>
              <strong>{{ Math.max((stats.total_questions || 0) - (stats.correct_count || 0), 0) }}</strong>
            </div>
          </div>
        </article>

        <article class="section-card sidebar-card">
          <div class="sidebar-title">
            <h3>最近关注点</h3>
            <p>优先把最近暴露出的短板先补掉。</p>
          </div>
          <div class="tag-group">
            <el-tag
              v-for="point in weakPointList.slice(0, 8)"
              :key="point"
              type="danger"
              effect="plain"
            >
              {{ point }}
            </el-tag>
            <span v-if="!weakPointList.length" class="empty-copy">先完成几轮练习，系统会自动提炼薄弱点。</span>
          </div>
        </article>

        <article class="section-card sidebar-card">
          <div class="sidebar-title">
            <h3>推荐再练</h3>
            <p>从你已经有数据的科目继续推进，能更快形成闭环。</p>
          </div>
          <div class="recommend-list">
            <button
              v-for="subject in recommendedSubjects"
              :key="subject"
              type="button"
              class="recommend-card"
              @click="goToBankSubject(subject)"
            >
              <strong>{{ subject }}</strong>
              <small>直接切到该科目题库</small>
            </button>
          </div>
        </article>
      </aside>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '../api'
import QuestionBank from './QuestionBank.vue'
import History from './History.vue'
import Progress from './Progress.vue'

const route = useRoute()
const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const stats = ref({ total_questions: 0, correct_count: 0, accuracy: 0, subject_stats: {} })
const recentRecords = ref([])

const tabItems = [
  { key: 'bank', label: '题库', desc: '开始做题与筛选专题' },
  { key: 'history', label: '复盘', desc: '回看历史与 AI 分析' },
  { key: 'progress', label: '进度', desc: '追踪正确率和短板' }
]

const activeTab = computed(() => {
  const queryTab = typeof route.query.tab === 'string' ? route.query.tab : 'bank'
  return tabItems.some(item => item.key === queryTab) ? queryTab : 'bank'
})
const activeTabLabel = computed(() => tabItems.find(item => item.key === activeTab.value)?.label || '题库')
const activeComponent = computed(() => {
  if (activeTab.value === 'history') return History
  if (activeTab.value === 'progress') return Progress
  return QuestionBank
})
const subjectCount = computed(() => Object.keys(stats.value.subject_stats || {}).length)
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
  const subjectStats = Object.entries(stats.value.subject_stats || {})
    .sort(([, a], [, b]) => Number(a?.accuracy || 0) - Number(b?.accuracy || 0))
    .map(([subject]) => subject)
  return subjectStats.slice(0, 3)
})

onMounted(async () => {
  await Promise.all([loadStats(), loadHistory()])
})

watch(() => route.query.tab, async () => {
  if (activeTab.value === 'history') {
    await loadHistory()
  }
})

async function loadStats() {
  try {
    stats.value = await api.getPracticeStatistics(user.value.id)
  } catch (error) {
    console.error(error)
  }
}

async function loadHistory() {
  try {
    const data = await api.getPracticeHistory(user.value.id)
    recentRecords.value = (data.records || []).slice(0, 7)
  } catch (error) {
    console.error(error)
  }
}

function setTab(tab) {
  router.replace({
    path: '/practice-center',
    query: {
      ...route.query,
      tab
    }
  })
}

function goToBankSubject(subject) {
  router.replace({
    path: '/practice-center',
    query: {
      tab: 'bank',
      subject
    }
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
  gap: 24px;
}

.workspace-hero,
.sidebar-card {
  padding: 30px;
}

.workspace-hero-grid,
.workspace-layout {
  display: grid;
  gap: 18px;
}

.workspace-hero-grid {
  grid-template-columns: minmax(0, 1.28fr) 280px;
  align-items: stretch;
}

.workspace-layout {
  grid-template-columns: minmax(0, 1fr) 320px;
  align-items: start;
}

.workspace-main,
.workspace-sidebar,
.hero-main,
.hero-side {
  min-width: 0;
}

.hero-main h2 {
  margin: 10px 0;
  font-size: clamp(2rem, 1.68rem + 0.62vw, 2.75rem);
  line-height: 1.08;
  letter-spacing: -0.05em;
}

.hero-main p,
.sidebar-title p,
.mode-chip small,
.recommend-card small,
.empty-copy {
  color: var(--ink-soft);
  line-height: 1.76;
}

.mode-switch,
.summary-grid,
.tag-group,
.recommend-list {
  display: grid;
  gap: 12px;
}

.mode-switch {
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin-top: 22px;
}

.mode-chip,
.recommend-card,
.side-stat-card,
.summary-item {
  text-align: left;
  border: 1px solid rgba(33, 36, 42, 0.08);
  border-radius: 26px;
  background: rgba(255, 255, 255, 0.84);
  box-shadow: 0 12px 28px rgba(34, 37, 41, 0.04);
}

.mode-chip {
  appearance: none;
  width: 100%;
  display: grid;
  gap: 6px;
  padding: 16px 18px;
  transition:
    transform var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-base) var(--ease-premium),
    border-color var(--motion-fast) var(--ease-standard);
}

.mode-chip.active,
.mode-chip:hover,
.recommend-card:hover {
  transform: translateY(-2px);
  border-color: rgba(111, 133, 168, 0.18);
  box-shadow: 0 18px 32px rgba(34, 37, 41, 0.07);
}

.mode-chip span,
.sidebar-title h3,
.summary-item strong,
.recommend-card strong {
  color: var(--ink-strong);
}

.hero-side,
.workspace-sidebar {
  display: grid;
  gap: 16px;
}

.side-stat-card,
.summary-item {
  padding: 16px;
}

.side-stat-card span,
.summary-item span {
  display: block;
  color: var(--ink-faint);
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.side-stat-card strong,
.summary-item strong {
  display: block;
  margin-top: 8px;
  font-size: 1.22rem;
}

.sidebar-title {
  margin-bottom: 14px;
}

.sidebar-title h3 {
  margin: 0 0 6px;
}

.summary-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.recommend-card {
  appearance: none;
  width: 100%;
  display: grid;
  gap: 6px;
  padding: 16px 18px;
}

@media (max-width: 1180px) {
  .workspace-layout,
  .workspace-hero-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .workspace-hero,
  .sidebar-card {
    padding: 18px;
  }

  .mode-switch,
  .summary-grid {
    grid-template-columns: 1fr;
  }
}
</style>
