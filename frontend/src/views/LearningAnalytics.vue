<template>
  <div class="page-stack analytics-page">
    <section class="section-card analytics-hero">
      <SectionHeader
        kicker="学习分析"
        title="用数据看清下一步"
        description="按当前范围查看练习表现，再生成针对性的学习任务。"
      >
        <template #action>
          <button type="button" class="btn-primary" :loading="diagnosisLoading" @click="generateDiagnosis">
            {{ diagnosis ? '重新生成诊断' : 'AI 学情诊断' }}
          </button>
        </template>
      </SectionHeader>

      <div class="summary-inline">
        <span>已练 <strong>{{ analytics.summary.total_practiced }}</strong> 题</span>
        <span>正确率 <strong>{{ formatPercent(analytics.summary.accuracy) }}</strong></span>
        <span>平均用时 <strong>{{ formatDuration(analytics.summary.average_duration_seconds) }}</strong></span>
      </div>
    </section>

    <section class="section-card analytics-card" v-loading="loading">
      <div class="analytics-filters" aria-label="学习分析筛选">
        <div class="filter-group">
          <button type="button" :class="{ active: dimension === 'subject' }" @click="changeDimension('subject')">按科目</button>
          <button type="button" :class="{ active: dimension === 'bank_path' }" @click="changeDimension('bank_path')">按自建题库路径</button>
        </div>
        <div class="filter-group range-group">
          <button v-for="item in rangeOptions" :key="item.value" type="button" :class="{ active: rangeKey === item.value }" @click="changeRange(item.value)">{{ item.label }}</button>
        </div>
      </div>

      <div class="chart-heading">
        <div>
          <h3>练习数量与正确率</h3>
          <p>当前筛选范围内的每日练习变化</p>
        </div>
        <div class="chart-legend"><span><i class="practice-dot" />练习数量</span><span><i class="accuracy-dot" />正确率</span></div>
      </div>

      <div v-if="analytics.trend.length" class="analytics-chart" role="img" aria-label="练习数量与正确率趋势图">
        <svg viewBox="0 0 100 50" preserveAspectRatio="none">
          <polyline class="practice-line" :points="practicePoints" />
          <polyline class="accuracy-line" :points="accuracyPoints" />
        </svg>
        <div class="chart-axis"><span v-for="item in chartLabels" :key="item.date">{{ item.label }}</span></div>
      </div>
      <el-empty v-else description="当前筛选范围内还没有练习记录" :image-size="52" />

      <div class="list-heading"><h3>当前范围明细</h3><span>{{ analytics.rows.length }} 项</span></div>
      <div v-if="analytics.rows.length" class="analytics-list">
        <div class="analytics-row list-head"><span>名称</span><span>题库路径</span><span>已练题数</span><span>正确率</span><span>最近练习</span><span>操作</span></div>
        <div v-for="row in analytics.rows" :key="`${row.path}-${row.name}`" class="analytics-row">
          <strong>{{ row.name }}</strong>
          <span class="row-path">{{ row.path }}</span>
          <span>{{ row.total_practiced }}</span>
          <span>{{ formatPercent(row.accuracy) }}</span>
          <span>{{ formatDate(row.last_practiced_at) }}</span>
          <button type="button" class="row-action" @click="startTargetedPractice(row)">专项练习</button>
        </div>
      </div>
      <el-empty v-else description="暂无可展示的练习明细" :image-size="42" />
    </section>

    <section class="section-card diagnosis-card" v-loading="diagnosisLoading">
      <div class="diagnosis-header">
        <div class="diagnosis-mark">AI</div>
        <div><h2>AI 学情诊断</h2><p>仅依据当前筛选范围内已保存的练习、错题、耗时、题型与复盘数据生成。</p></div>
        <button v-if="diagnosis" type="button" class="btn-secondary diagnosis-refresh" @click="generateDiagnosis">重新生成</button>
      </div>
      <p v-if="analytics.data_limited" class="data-limited">当前练习记录较少，分析结果仅供参考。</p>

      <el-empty v-if="!diagnosis && !diagnosisLoading" description="点击“AI 学情诊断”生成当前范围分析" :image-size="52" />
      <template v-else-if="diagnosis">
        <div class="diagnosis-grid">
          <article><h3>当前学习状态概述</h3><p>{{ diagnosis.overview }}</p></article>
          <article><h3>主要薄弱点</h3><ul v-if="diagnosis.weak_points?.length"><li v-for="item in diagnosis.weak_points" :key="`${item.subject}-${item.topic}`">{{ item.subject }} · {{ item.topic }}<small>错 {{ item.wrong_count }} 题，正确率 {{ formatPercent(item.accuracy) }}</small></li></ul><p v-else>当前范围内未发现集中的错题知识点。</p></article>
          <article><h3>薄弱原因分析</h3><ul v-if="diagnosis.reasons?.length"><li v-for="reason in diagnosis.reasons" :key="reason">{{ reason }}</li></ul><p v-else>数据不足以判断明确原因，请继续完成练习。</p></article>
          <article><h3>下一步可执行建议</h3><div v-if="diagnosis.recommendations?.length" class="recommendations"><div v-for="item in diagnosis.recommendations" :key="`${item.action}-${item.subject}-${item.topic}`" class="recommendation"><p>{{ item.text }}</p><div><button v-if="item.action === 'practice'" type="button" class="row-action" @click="startTargetedPractice(item)">开始专项练习</button><button v-else type="button" class="row-action" :disabled="!item.review_question_ids?.length || reviewJoining" @click="addRecommendedReviews(item)">加入复盘</button></div></div></div><p v-else>暂未生成可执行任务，可重新生成或继续练习。</p></article>
        </div>
        <p class="diagnosis-time">生成于 {{ formatDate(diagnosisCreatedAt) }} · 数据快照已保存</p>
      </template>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'
import SectionHeader from '../components/ui/SectionHeader.vue'

const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const loading = ref(false)
const diagnosisLoading = ref(false)
const reviewJoining = ref(false)
const dimension = ref('subject')
const rangeKey = ref('7d')
const diagnosis = ref(null)
const diagnosisCreatedAt = ref(null)
const rangeOptions = [
  { value: '7d', label: '近 7 天' },
  { value: '30d', label: '近 30 天' },
  { value: 'all', label: '全部时间' }
]
const analytics = ref(emptyAnalytics())

function emptyAnalytics () {
  return { summary: { total_practiced: 0, accuracy: 0, average_duration_seconds: 0 }, trend: [], rows: [], data_limited: true }
}

const chartLabels = computed(() => {
  const trend = analytics.value.trend || []
  if (trend.length <= 7) return trend.map(item => ({ ...item, label: item.date.slice(5) }))
  return [trend[0], trend[Math.floor(trend.length / 2)], trend[trend.length - 1]].map(item => ({ ...item, label: item.date.slice(5) }))
})
const practicePoints = computed(() => makePoints(analytics.value.trend, item => item.total_practiced))
const accuracyPoints = computed(() => makePoints(analytics.value.trend, item => item.accuracy, 100))

function makePoints (items, valueOf, fixedMax = null) {
  if (!items?.length) return ''
  const max = fixedMax || Math.max(...items.map(valueOf), 1)
  const denominator = Math.max(items.length - 1, 1)
  return items.map((item, index) => `${(index / denominator) * 100},${48 - (Number(valueOf(item) || 0) / max) * 43}`).join(' ')
}
function formatPercent (value) { return `${Number(value || 0).toFixed(1)}%` }
function formatDuration (seconds) { return seconds ? `${Math.round(seconds)} 秒` : '—' }
function formatDate (value) { return value ? new Date(value).toLocaleString('zh-CN', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' }) : '—' }

async function loadAnalytics () {
  if (!user.value.id) return
  loading.value = true
  try {
    analytics.value = await api.getLearningAnalytics(user.value.id, { dimension: dimension.value, range_key: rangeKey.value })
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '学习分析加载失败')
  } finally { loading.value = false }
}

async function loadDiagnosis () {
  if (!user.value.id) return
  try {
    const data = await api.getLearningDiagnosis(user.value.id, { dimension: dimension.value, range_key: rangeKey.value })
    diagnosis.value = data.diagnosis || null
    diagnosisCreatedAt.value = data.created_at || null
  } catch { diagnosis.value = null; diagnosisCreatedAt.value = null }
}

async function reloadScope () { await Promise.all([loadAnalytics(), loadDiagnosis()]) }
async function changeDimension (value) { if (dimension.value !== value) { dimension.value = value; await reloadScope() } }
async function changeRange (value) { if (rangeKey.value !== value) { rangeKey.value = value; await reloadScope() } }

async function generateDiagnosis () {
  if (!user.value.id) return
  diagnosisLoading.value = true
  try {
    const data = await api.generateLearningDiagnosis(user.value.id, { dimension: dimension.value, range_key: rangeKey.value })
    diagnosis.value = data.diagnosis
    diagnosisCreatedAt.value = data.created_at
    analytics.value = data.snapshot || analytics.value
    ElMessage.success('学情诊断已生成')
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '学情诊断生成失败，请稍后重试')
  } finally { diagnosisLoading.value = false }
}

function startTargetedPractice (target) {
  const query = { tab: 'bank' }
  if (target.subject) query.subject = target.subject
  if (target.topic) query.category = target.topic
  if (target.question_bank_id) { query.bank_scope = 'custom'; query.bank_id = String(target.question_bank_id) }
  router.push({ path: '/practice-center', query })
}

async function addRecommendedReviews (target) {
  const ids = [...new Set(target.review_question_ids || [])]
  if (!ids.length) return
  reviewJoining.value = true
  try {
    await Promise.all(ids.map(sourceId => api.createReviewTask({ user_id: user.value.id, source_type: 'question', source_id: String(sourceId) })))
    ElMessage.success(`已加入 ${ids.length} 个复盘任务`)
  } catch (error) { ElMessage.error(error.response?.data?.detail || '加入复盘失败') } finally { reviewJoining.value = false }
}

onMounted(reloadScope)
</script>

<style scoped>
.analytics-page { gap: 16px; }
.analytics-hero, .analytics-card, .diagnosis-card { padding: 22px 24px; }
.summary-inline { display:flex; flex-wrap:wrap; gap:20px; margin-top:16px; color:var(--ink-soft); font-size:.9rem; }.summary-inline strong { margin-left:4px; color:var(--ink-default); font-size:1.05rem; }
.analytics-filters { display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap; padding-bottom:16px; border-bottom:1px solid var(--line-soft); }.filter-group { display:flex; flex-wrap:wrap; gap:7px; }.filter-group button { border:1px solid var(--line-soft); border-radius:10px; padding:8px 12px; color:var(--ink-soft); background:#fff; font:inherit; font-weight:700; cursor:pointer; }.filter-group button.active { border-color:#a9c0df; color:var(--brand-700); background:#edf4ff; }
.chart-heading, .diagnosis-header { display:flex; align-items:flex-start; justify-content:space-between; gap:16px; margin:20px 0 12px; }.chart-heading h3, .list-heading h3, .diagnosis-header h2 { margin:0; color:var(--ink-default); font-size:1.05rem; }.chart-heading p, .diagnosis-header p { margin:6px 0 0; color:var(--ink-faint); font-size:.82rem; }.chart-legend { display:flex; gap:12px; color:var(--ink-faint); font-size:.78rem; white-space:nowrap; }.chart-legend i { display:inline-block; width:8px; height:8px; margin-right:4px; border-radius:50%; }.practice-dot { background:#6f8db9; }.accuracy-dot { background:#d7a65c; }
.analytics-chart { position:relative; height:252px; padding:15px 18px 29px; overflow:hidden; border:1px solid var(--line-soft); border-radius:15px; background:repeating-linear-gradient(to bottom, transparent 0, transparent 49px, rgba(215,210,200,.52) 50px); }.analytics-chart svg { width:100%; height:100%; overflow:visible; }.analytics-chart polyline { fill:none; stroke-width:1.3; vector-effect:non-scaling-stroke; }.practice-line { stroke:#6f8db9; }.accuracy-line { stroke:#d7a65c; stroke-dasharray:4 3; }.chart-axis { position:absolute; display:flex; justify-content:space-between; left:18px; right:18px; bottom:8px; color:var(--ink-faint); font-size:.72rem; }
.list-heading { display:flex; justify-content:space-between; align-items:center; margin:24px 0 8px; }.list-heading span { color:var(--ink-faint); font-size:.78rem; }.analytics-list { border-top:1px solid var(--line-soft); }.analytics-row { display:grid; grid-template-columns:minmax(110px,1.05fr) minmax(170px,1.55fr) .58fr .65fr .85fr auto; gap:12px; align-items:center; padding:12px 4px; border-bottom:1px solid var(--line-soft); color:var(--ink-soft); font-size:.85rem; }.analytics-row strong { color:var(--ink-default); }.list-head { padding:9px 4px; color:var(--ink-faint); font-size:.74rem; }.row-path { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }.row-action { border:1px solid #b8c9e0; border-radius:9px; padding:7px 10px; color:#587aaa; background:#fff; font:inherit; font-size:.78rem; font-weight:700; cursor:pointer; }.row-action:disabled { color:var(--ink-faint); border-color:var(--line-soft); cursor:not-allowed; }
.diagnosis-mark { flex:0 0 auto; display:grid; place-items:center; width:34px; height:34px; border-radius:50%; color:var(--brand-700); background:#eaf1ff; font-size:.78rem; font-weight:800; }.diagnosis-header { align-items:center; }.diagnosis-header > div:nth-child(2) { flex:1; }.diagnosis-refresh { flex:0 0 auto; }.data-limited { margin:0 0 12px; padding:9px 11px; border-radius:10px; color:#99764c; background:#fff8eb; font-size:.82rem; }.diagnosis-grid { display:grid; grid-template-columns:1fr 1fr; gap:12px; }.diagnosis-grid article { min-width:0; padding:15px; border:1px solid var(--line-soft); border-radius:14px; background:rgba(255,255,255,.56); }.diagnosis-grid h3 { margin:0 0 9px; color:#4d6179; font-size:.9rem; }.diagnosis-grid p, .diagnosis-grid li { margin:0; color:var(--ink-soft); line-height:1.7; font-size:.86rem; }.diagnosis-grid ul { margin:0; padding-left:18px; }.diagnosis-grid small { display:block; color:var(--ink-faint); }.recommendations { display:grid; gap:10px; }.recommendation { display:flex; align-items:center; justify-content:space-between; gap:8px; }.diagnosis-time { margin:13px 0 0; color:var(--ink-faint); text-align:right; font-size:.76rem; }
@media (max-width:760px) { .analytics-hero, .analytics-card, .diagnosis-card { padding:16px; }.analytics-filters { align-items:flex-start; flex-direction:column; }.analytics-chart { height:210px; }.analytics-row { grid-template-columns:minmax(0,1fr) auto; gap:8px; }.analytics-row > :nth-child(2), .analytics-row > :nth-child(5) { display:none; }.list-head > :nth-child(n+3) { display:none; }.diagnosis-header { align-items:flex-start; flex-wrap:wrap; }.diagnosis-refresh { margin-left:46px; }.diagnosis-grid { grid-template-columns:1fr; }.recommendation { align-items:flex-start; flex-direction:column; }.chart-legend { display:none; } }
</style>
