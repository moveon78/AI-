<template>
  <div class="page-stack analytics-page bits-ready">
    <section class="section-card">
      <div class="head">
        <div>
          <h2>分析</h2>
          <p class="sub">正确率、练习量与薄弱知识点集中展示</p>
        </div>
        <div class="head-actions">
          <button type="button" class="btn-secondary" @click="runEvaluate" :disabled="evaluating">
            {{ evaluating ? '评估中…' : '刷新评估' }}
          </button>
          <StarBorder tag="button" type="button" @click="goPractice">去练习</StarBorder>
        </div>
      </div>
      <MetricStrip :items="summaryMetrics" />
    </section>

    <section v-if="weakPoints.length" class="section-card weak-card">
      <div class="head">
        <div>
          <h3>薄弱点</h3>
          <p class="sub">建议优先巩固这些内容</p>
        </div>
        <button type="button" class="btn-primary" @click="goWeakPractice">去练这些</button>
      </div>
      <div class="weak-tags">
        <button
          v-for="point in weakPoints"
          :key="point"
          type="button"
          class="weak-tag"
          @click="goWeakPractice(point)"
        >
          {{ point }}
        </button>
      </div>
    </section>

    <Progress />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'
import Progress from './Progress.vue'
import MetricStrip from '../components/ui/MetricStrip.vue'
import { StarBorder } from '../components/bits'
import { buildPracticeRoute } from '../utils/learningContext'

const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const stats = ref({
  total_questions: 0,
  correct_count: 0,
  accuracy: 0,
  subject_stats: {}
})
const paths = ref([])
const evaluating = ref(false)
const evaluationWeak = ref([])

const primarySubject = computed(() => {
  const pathSubject = paths.value[0]?.subject
  if (pathSubject && pathSubject !== 'general') return pathSubject
  const subjects = Object.keys(stats.value.subject_stats || {})
  return subjects[0] || ''
})

const weakPoints = computed(() => {
  const pool = new Set(evaluationWeak.value.filter(Boolean))
  Object.values(stats.value.subject_stats || {}).forEach((item) => {
    for (const point of normalizeWeakPoints(item?.weak_points)) {
      pool.add(point)
    }
  })
  return [...pool].slice(0, 8)
})

const summaryMetrics = computed(() => [
  { label: '累计', value: stats.value.total_questions || 0, unit: '题' },
  { label: '正确率', value: Number(stats.value.accuracy || 0).toFixed(0), unit: '%' },
  { label: '正确', value: stats.value.correct_count || 0, unit: '' },
  {
    label: '科目',
    value: Object.keys(stats.value.subject_stats || {}).length,
    unit: ''
  }
])

onMounted(async () => {
  try {
    const [statsData, pathData] = await Promise.all([
      api.getPracticeStatistics(user.value.id),
      api.getPaths(user.value.id).catch(() => ({ paths: [] }))
    ])
    stats.value = statsData
    paths.value = pathData.paths || []

    try {
      const evals = await api.getEvaluations(user.value.id, { limit: 1 })
      const latest = (evals.evaluations || [])[0]
      if (latest?.weaknesses_to_address) {
        evaluationWeak.value = normalizeWeakPoints(latest.weaknesses_to_address)
      }
    } catch {}
  } catch (error) {
    console.error(error)
  }
})

function goPractice() {
  router.push(
    buildPracticeRoute({
      source: 'analytics',
      subject: primarySubject.value,
      tab: 'bank'
    })
  )
}

function goWeakPractice(point) {
  const topic = typeof point === 'string' ? point : weakPoints.value[0] || ''
  router.push(
    buildPracticeRoute({
      source: 'analytics',
      subject: primarySubject.value,
      topic,
      mode: 'weak',
      tab: 'bank'
    })
  )
}

async function runEvaluate() {
  if (!primarySubject.value) {
    ElMessage.warning('暂无科目数据，先去练习几题吧')
    return
  }
  evaluating.value = true
  try {
    let profileData = null
    try {
      const p = await api.getProfile(user.value.id)
      if (p.exists) profileData = p.profile
    } catch {}
    const result = await api.evaluateLearning({
      user_id: user.value.id,
      subject: primarySubject.value,
      profile: profileData
    })
    evaluationWeak.value = normalizeWeakPoints(
      result?.weaknesses_to_address || result?.next_focus_recommendations || []
    )
    ElMessage.success('评估已更新')
  } catch (error) {
    console.error(error)
    ElMessage.error('评估失败')
  } finally {
    evaluating.value = false
  }
}

function normalizeWeakPoints(value) {
  if (!value) return []
  if (Array.isArray(value)) return value.map(String).filter(Boolean)
  if (typeof value === 'string') {
    try {
      const parsed = JSON.parse(value)
      if (Array.isArray(parsed)) return parsed.map(String).filter(Boolean)
    } catch {}
    return value.split(/[,，;；\n]/).map((s) => s.trim()).filter(Boolean)
  }
  return []
}
</script>

<style scoped>
.head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.head h2,
.head h3 {
  margin: 0;
  font-size: 0.95rem;
  font-weight: 650;
  color: var(--ink-strong);
}

.sub {
  margin: 4px 0 0;
  font-size: 0.8rem;
  color: var(--ink-faint);
}

.head-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.btn-primary,
.btn-secondary {
  border: 0;
  border-radius: 10px;
  min-height: 36px;
  padding: 0 14px;
  font-weight: 600;
  font-size: 0.85rem;
  cursor: pointer;
}

.btn-primary {
  background: linear-gradient(145deg, var(--brand-500), var(--brand-700));
  color: #fff;
}

.btn-secondary {
  background: var(--surface-raised);
  border: 1px solid var(--line-default);
  color: var(--ink-default);
}

.btn-primary:disabled,
.btn-secondary:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.weak-card {
  padding: 20px;
}

.weak-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.weak-tag {
  border: 1px solid rgba(196, 60, 60, 0.22);
  background: var(--danger-soft);
  color: var(--danger-500);
  border-radius: 999px;
  padding: 6px 12px;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
}

.weak-tag:hover {
  filter: brightness(0.97);
}
</style>
