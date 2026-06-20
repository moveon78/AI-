<template>
  <div class="page-stack home-page">
    <section class="home-shell">
      <section class="home-hero-card section-card">
        <div class="hero-layout">
          <article class="current-path-card">
            <div class="path-head">
              <div>
                <span class="section-kicker">{{ guidedIntake?.label || '当前路径' }}</span>
                <h2>{{ featuredTitle }}</h2>
                <p>{{ featuredDescription }}</p>
              </div>
              <div class="progress-pill">
                <div class="progress-pill-track">
                  <div class="progress-pill-value" :style="{ width: `${pathProgressPercent}%` }"></div>
                </div>
                <span>{{ progressLabel }}</span>
              </div>
            </div>

            <div class="hero-info-grid">
              <article class="hero-info-cell">
                <span>当前阶段</span>
                <strong>{{ currentStageLabel }}</strong>
              </article>
              <article class="hero-info-cell">
                <span>先学什么</span>
                <strong>{{ nextLearningLabel }}</strong>
              </article>
              <article class="hero-info-cell">
                <span>推荐资源</span>
                <strong>{{ stageResourceLabel }}</strong>
              </article>
            </div>

            <div class="next-step-card">
              <div class="step-kicker">
                <i></i>
                <span>现在先做什么</span>
              </div>
              <h3>{{ heroActionHeadline }}</h3>
              <p>{{ heroActionCopy }}</p>
              <div class="tag-row">
                <span v-for="tag in spotlightTags" :key="tag" class="tag-chip" :class="{ accent: highlightedTags.includes(tag) }">
                  {{ tag }}
                </span>
              </div>
            </div>

            <div class="hero-actions">
              <button type="button" class="primary-pill-button" @click="goPrimaryAction">
                {{ primaryActionButtonText }}
              </button>
              <button type="button" class="secondary-pill-button" @click="goToCurrentStageResources">
                查看阶段资源
              </button>
            </div>
          </article>

          <aside class="hero-side-column">
            <article class="side-card">
              <div class="side-card-head">
                <div class="side-icon warm">
                  <span></span>
                </div>
                <h3>今日重心</h3>
              </div>
              <strong class="side-title">{{ focusSummary.title }}</strong>
              <p class="side-copy">{{ focusSummary.text }}</p>
              <div class="tag-row compact">
                <span v-for="tag in focusSummary.tags" :key="tag" class="tag-chip">{{ tag }}</span>
              </div>
            </article>

            <article class="side-card stats-card">
              <h3>学习状态</h3>
              <div class="stats-grid">
                <article v-for="item in statCards" :key="item.label" class="stat-box">
                  <span>{{ item.label }}</span>
                  <strong>
                    {{ item.value }}
                    <small v-if="item.unit">{{ item.unit }}</small>
                  </strong>
                </article>
              </div>
            </article>
          </aside>
        </div>
      </section>

      <section class="roadmap-section">
        <div class="section-copy">
          <h3>当前路线站点</h3>
          <p>点击任一阶段都会进入规划页对应的详情层，而不是只停留在展示卡片。</p>
        </div>

        <div class="roadmap-shell">
          <div class="roadmap-line">
            <div class="roadmap-line-value" :style="{ width: `${pathProgressPercent}%` }"></div>
          </div>

          <div class="roadmap-grid">
            <button
              v-for="card in pathModuleCards"
              :key="card.key"
              type="button"
              class="roadmap-card"
              :class="card.state"
              @click="goToStage(card.stageIndex)"
            >
              <div class="roadmap-node">
                <span v-if="card.state === 'done'">✓</span>
                <span v-else>{{ card.stageIndex }}</span>
              </div>

              <span v-if="card.state === 'current'" class="roadmap-badge current">进行中</span>
              <span v-else-if="card.state === 'done'" class="roadmap-badge done">已完成</span>

              <strong>{{ card.title }}</strong>
              <p>{{ card.description }}</p>
              <div class="roadmap-meta">
                <span>{{ card.duration }}</span>
                <i></i>
                <span>{{ card.topicCount }} 个知识点</span>
              </div>
            </button>
          </div>
        </div>
      </section>

      <section class="bottom-layout">
        <article class="section-card recommendation-card">
          <div class="section-head">
            <div>
              <h3>推荐摘要</h3>
              <p>保留推荐能力，只输出当前最需要理解和执行的内容。</p>
            </div>
            <span class="mode-badge">{{ recommendationModeLabel }}</span>
          </div>

          <div class="recommendation-lead">
            <div class="step-kicker">
              <i></i>
              <span>AI 学习建议</span>
            </div>
            <h4>{{ recommendationHeadline }}</h4>
            <p>{{ recommendationCopy }}</p>
          </div>

          <div class="recommendation-grid">
            <article v-for="item in recommendationCards" :key="item.title" class="recommendation-cell">
              <span>{{ item.kicker }}</span>
              <strong>{{ item.title }}</strong>
              <p>{{ item.copy }}</p>
            </article>
          </div>
        </article>

        <aside class="action-sidebar">
          <div class="section-copy compact">
            <h3>辅助入口</h3>
            <p>当前阶段的三个快捷操作，随时切换上下文。</p>
          </div>

          <button type="button" class="action-entry-card" @click="goToCurrentStageResources">
            <div class="entry-icon cool"></div>
            <div class="entry-copy">
              <strong>查看阶段资源</strong>
              <p>带着当前阶段上下文进入资源页</p>
            </div>
            <span class="entry-arrow">›</span>
          </button>

          <button type="button" class="action-entry-card" @click="goToCurrentStageGraph">
            <div class="entry-icon green"></div>
            <div class="entry-copy">
              <strong>查看关联图谱</strong>
              <p>辅助理解当前阶段涉及的知识结构</p>
            </div>
            <span class="entry-arrow">›</span>
          </button>

          <button type="button" class="action-entry-card" @click="goPracticeCenter">
            <div class="entry-icon amber"></div>
            <div class="entry-copy">
              <strong>进入练习中心</strong>
              <p>围绕当前科目继续做题和复盘</p>
            </div>
            <span class="entry-arrow">›</span>
          </button>
        </aside>
      </section>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'
import { GUIDED_STORAGE_KEY } from '../config/onboarding'
import { buildResourceRoute } from '../utils/learningContext'

const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const guidedIntake = ref(JSON.parse(localStorage.getItem(GUIDED_STORAGE_KEY) || 'null'))
const stats = ref({
  total_questions: 0,
  accuracy: 0,
  subject_stats: {}
})
const profile = ref(null)
const paths = ref([])
const currentPath = ref(null)
const latestEvaluation = ref(null)
const materials = ref([])
const resources = ref([])
const recommendation = ref(null)

const resourceCount = computed(() => resources.value.length)
const currentStageIndex = computed(() => Math.max((currentPath.value?.current_stage || 1) - 1, 0))
const currentStage = computed(() => currentPath.value?.stages?.[currentStageIndex.value] || null)
const currentStageLabel = computed(() => {
  if (!currentPath.value?.stages?.length) return '还未开始'
  return currentStage.value?.name || `阶段 ${currentStageIndex.value + 1}`
})
const pathProgressPercent = computed(() => {
  if (!currentPath.value?.stages?.length) return 0
  const current = Math.min(currentPath.value.current_stage || 1, currentPath.value.stages.length)
  return Math.round((current / currentPath.value.stages.length) * 100)
})
const progressLabel = computed(() => currentPath.value ? `${pathProgressPercent.value}% 已推进` : '等待生成路径')
const nextLearningLabel = computed(() => currentStage.value?.topics?.[0] || currentStage.value?.goals?.[0] || '生成路径后自动收束')
const stageResourceLabel = computed(() => currentStage.value?.resources?.[0] || '资源页将按当前阶段自动推荐')
const featuredTitle = computed(() => currentPath.value?.title || guidedIntake.value?.homeTitle || '先把你的学习主线跑起来')
const featuredDescription = computed(() => {
  if (currentStage.value?.goals?.length) return currentStage.value.goals[0]
  if (currentPath.value?.description) return currentPath.value.description
  return guidedIntake.value?.homeDescription || '首页只回答你现在该学什么、为什么先学这个，以及下一步点哪里。'
})
const heroActionHeadline = computed(() => currentPath.value ? `先进入${currentStageLabel.value}的详情层` : '先生成第一条学习路径')
const heroActionCopy = computed(() => {
  if (currentPath.value) {
    return currentStage.value?.topics?.slice(0, 3).join('、') || '进入规划页后，会先看到当前阶段的目标、原因和推荐资源。'
  }
  return '生成路径后，首页会自动对齐当前阶段、推荐资源和下一步动作。'
})
const primaryActionButtonText = computed(() => currentPath.value ? '继续当前阶段' : '生成学习路径')
const spotlightTags = computed(() => {
  if (currentPath.value) {
    return [
      ...(currentStage.value?.topics || []),
      ...(currentStage.value?.resources || [])
    ].filter(Boolean).slice(0, 4)
  }
  return ['学习画像', '练习反馈', '课程资料', '路径排序']
})
const highlightedTags = computed(() => (currentStage.value?.topics || []).slice(0, 2))
const recommendationModeLabel = computed(() => {
  if (recommendation.value?.mode === 'progress_based') return '基于练习反馈'
  if (currentPath.value) return '并入当前主线'
  return '等待路径生成'
})
const recommendationHeadline = computed(() => {
  if (recommendation.value?.route_topics?.length) return `优先围绕 ${recommendation.value.route_topics[0]} 继续推进`
  return currentPath.value ? '推荐能力已经并入首页与规划页' : '推荐能力会在主线生成后自动收口'
})
const recommendationCopy = computed(() => {
  if (recommendation.value?.recommendations) return recommendation.value.recommendations
  return '不再单独解释完整推荐页，而是直接输出当前主线相关的下一步建议。'
})
const recommendationCards = computed(() => {
  const weak = recommendation.value?.weak_points || latestEvaluation.value?.weaknesses_to_address || []
  const routeTopics = recommendation.value?.route_topics || []
  const steps = recommendation.value?.route_steps || []
  return [
    {
      kicker: '优先知识点',
      title: weak[0] || routeTopics[0] || nextLearningLabel.value,
      copy: weak.length > 1 ? weak.slice(0, 2).join('、') : '围绕当前阶段的核心主题优先推进。'
    },
    {
      kicker: '推荐动作',
      title: steps[0] || '先看阶段详情，再进资源或练习',
      copy: steps.length > 1 ? steps[1] : '这一步会让首页、规划和资源页保持同一条主线。'
    }
  ]
})
const focusSummary = computed(() => {
  const weakPoints = latestEvaluation.value?.weaknesses_to_address || []
  if (weakPoints.length) {
    return {
      title: '优先补齐最近短板',
      text: weakPoints.slice(0, 2).join('、'),
      tags: (latestEvaluation.value?.next_focus_recommendations || []).slice(0, 3)
    }
  }
  return {
    title: currentStageLabel.value,
    text: currentStage.value?.goals?.[0] || guidedIntake.value?.homeDescription || '继续围绕当前主线推进，不被重复入口打断。',
    tags: currentStage.value?.topics?.slice(0, 3) || ['学习主线', '资源联动', '练习反馈']
  }
})
const statCards = computed(() => [
  { label: '练习题数', value: stats.value.total_questions || 0, unit: '' },
  { label: '正确率', value: Number(stats.value.accuracy || 0).toFixed(1), unit: '%' },
  { label: '资源浏览', value: resourceCount.value, unit: '' },
  { label: '路径数', value: paths.value.length, unit: '' }
])

const pathModuleCards = computed(() => {
  const stages = currentPath.value?.stages || []
  if (!stages.length) {
    return [
      {
        key: 'empty-1',
        title: '等待路径生成',
        description: '先根据画像与练习数据生成你的学习路线。',
        duration: '待生成',
        topicCount: 0,
        state: 'upcoming',
        stageIndex: 1
      }
    ]
  }
  return stages.slice(0, 5).map((stage, index) => ({
    key: `${stage.name || 'module'}-${index}`,
    title: stage.name || `阶段 ${index + 1}`,
    description: stage.goals?.[0] || stage.topics?.slice(0, 2).join('、') || '继续学习当前模块。',
    duration: stage.estimated_hours ? `${stage.estimated_hours} 周` : '按当前节奏推进',
    topicCount: (stage.topics || []).length,
    state: index === currentStageIndex.value ? 'current' : index < currentStageIndex.value ? 'done' : 'upcoming',
    stageIndex: index + 1
  }))
})

onMounted(async () => {
  await Promise.all([
    loadStatistics(),
    loadProfile(),
    loadPaths(),
    loadEvaluations(),
    loadMaterials(),
    loadResources()
  ])
  await loadRecommendation()
})

function goPrimaryAction() {
  if (currentPath.value?.stages?.length) {
    goToStage(currentPath.value.current_stage || 1)
    return
  }
  const subject =
    guidedIntake.value?.subject ||
    profile.value?.target_subject ||
    Object.keys(stats.value.subject_stats || {})[0] ||
    ''
  router.push({
    path: guidedIntake.value?.route || '/learning-plan',
    query: {
      auto_generate: '1',
      subject
    }
  })
}

function goToStage(stageIndex) {
  router.push({
    path: '/learning-plan',
    query: {
      path_id: String(currentPath.value?.id || ''),
      subject: currentPath.value?.subject || '',
      stage_index: String(stageIndex),
      source: 'home'
    }
  })
}

function goToCurrentStageResources() {
  router.push(buildResourceRoute({
    source: 'learning-plan',
    subject: currentPath.value?.subject || '',
    topic: currentStage.value?.topics?.[0] || currentStage.value?.name || '',
    stageName: currentStage.value?.name || '',
    stageIndex: currentPath.value?.current_stage || '',
    pathId: currentPath.value?.id || '',
    pathTitle: currentPath.value?.title || '',
    type: ''
  }))
}

function goToCurrentStageGraph() {
  router.push({
    path: '/knowledge-graph',
    query: {
      subject: currentPath.value?.subject || '',
      topic: currentStage.value?.topics?.[0] || currentStage.value?.name || ''
    }
  })
}

function goPracticeCenter() {
  router.push('/practice-center')
}

const loadStatistics = async () => {
  try {
    stats.value = await api.getPracticeStatistics(user.value.id)
  } catch (error) {
    console.error(error)
  }
}

const loadProfile = async () => {
  try {
    const data = await api.getProfile(user.value.id)
    if (data.exists) profile.value = data.profile
  } catch (error) {
    console.error(error)
  }
}

const loadPaths = async () => {
  try {
    const data = await api.getPaths(user.value.id)
    paths.value = data.paths || []
    currentPath.value = paths.value[0] || null
  } catch (error) {
    console.error(error)
  }
}

const loadEvaluations = async () => {
  try {
    const data = await api.getEvaluations(user.value.id, { limit: 1 })
    latestEvaluation.value = normalizeEvaluation((data.evaluations || [])[0] || null)
  } catch (error) {
    console.error(error)
  }
}

const loadMaterials = async () => {
  try {
    const data = await api.getMaterials(user.value.id)
    materials.value = data.materials || []
  } catch (error) {
    console.error(error)
  }
}

const loadResources = async () => {
  try {
    const data = await api.getUserResources(user.value.id, { limit: 200 })
    resources.value = data.resources || []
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
    .replace(/[‘’]/g, '"')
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
</script>

<style scoped>
.home-page {
  gap: 24px;
}

.home-shell {
  display: grid;
  gap: 28px;
  animation: fadeUp var(--motion-slow) var(--ease-premium);
}

.home-hero-card {
  padding: 32px;
}

.hero-layout,
.bottom-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 280px;
  gap: 20px;
  align-items: start;
}

.current-path-card,
.side-card,
.recommendation-card,
.action-entry-card,
.roadmap-card {
  border: 1px solid rgba(84, 88, 96, 0.08);
  background: rgba(255, 255, 255, 0.84);
  box-shadow: 0 12px 28px rgba(34, 37, 41, 0.04);
}

.current-path-card {
  display: grid;
  gap: 22px;
  padding: 32px;
  border-radius: 28px;
  background:
    radial-gradient(circle at top right, rgba(203, 212, 227, 0.72), transparent 28%),
    linear-gradient(180deg, rgba(255, 253, 250, 0.98), rgba(245, 239, 232, 0.94));
}

.path-head,
.section-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 18px;
}

.section-kicker,
.hero-info-cell span,
.step-kicker span,
.stat-box span,
.recommendation-cell span {
  display: block;
  color: var(--ink-faint);
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  line-height: 1.4;
}

.path-head h2 {
  margin: 10px 0 10px;
  font-size: clamp(2rem, 1.7rem + 0.8vw, 3rem);
  line-height: 1.05;
  letter-spacing: -0.045em;
  text-wrap: balance;
}

.path-head p,
.section-copy p,
.side-copy,
.recommendation-lead p,
.recommendation-cell p,
.entry-copy p,
.roadmap-card p {
  margin: 0;
  color: var(--ink-soft);
  line-height: 1.72;
}

.progress-pill {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  border-radius: 999px;
  background: rgba(238, 242, 255, 0.92);
  border: 1px solid rgba(208, 219, 255, 0.92);
  flex-shrink: 0;
}

.progress-pill-track {
  width: 72px;
  height: 4px;
  border-radius: 999px;
  overflow: hidden;
  background: rgba(208, 219, 255, 0.92);
}

.progress-pill-value {
  height: 100%;
  border-radius: 999px;
  background: var(--brand-600);
}

.progress-pill span {
  color: var(--brand-700);
  font-size: 0.74rem;
  font-weight: 700;
  white-space: nowrap;
}

.hero-info-grid,
.stats-grid,
.recommendation-grid {
  display: grid;
  gap: 12px;
}

.hero-info-grid {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.hero-info-cell,
.recommendation-cell {
  padding: 14px 16px;
  border-radius: 16px;
  border: 1px solid rgba(228, 234, 255, 0.92);
  background: rgba(248, 249, 255, 0.92);
}

.hero-info-cell strong,
.recommendation-cell strong,
.entry-copy strong,
.side-title,
.roadmap-card strong {
  display: block;
  margin-top: 8px;
  color: var(--ink-strong);
  font-size: 0.95rem;
  line-height: 1.4;
  word-break: break-word;
}

.next-step-card {
  display: grid;
  gap: 12px;
  padding: 20px;
  border-radius: 22px;
  border: 1px solid rgba(228, 234, 255, 0.92);
  background:
    radial-gradient(circle at top right, rgba(202, 212, 228, 0.72), transparent 30%),
    linear-gradient(180deg, rgba(248, 249, 255, 0.98), rgba(240, 243, 250, 0.94));
}

.step-kicker {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.step-kicker i,
.side-icon span {
  display: block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--brand-600);
}

.next-step-card h3,
.recommendation-lead h4 {
  margin: 0;
  color: var(--ink-strong);
  font-size: 1.1rem;
  line-height: 1.25;
}

.tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.tag-row.compact {
  gap: 6px;
}

.tag-chip {
  display: inline-flex;
  align-items: center;
  min-height: 30px;
  padding: 0 12px;
  border-radius: 999px;
  border: 1px solid rgba(84, 88, 96, 0.08);
  background: rgba(245, 244, 240, 0.96);
  color: var(--ink-soft);
  font-size: 0.78rem;
  line-height: 1.4;
}

.tag-chip.accent {
  color: var(--brand-700);
  background: rgba(238, 242, 255, 0.92);
  border-color: rgba(208, 219, 255, 0.92);
}

.hero-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.primary-pill-button,
.secondary-pill-button,
.roadmap-card,
.action-entry-card {
  appearance: none;
  outline: none;
  cursor: pointer;
  transition:
    transform var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-base) var(--ease-premium),
    border-color var(--motion-fast) var(--ease-standard),
    background var(--motion-fast) var(--ease-standard),
    color var(--motion-fast) var(--ease-standard);
}

.primary-pill-button,
.secondary-pill-button {
  min-height: 44px;
  padding: 0 20px;
  border-radius: 999px;
  font-size: 0.82rem;
  font-weight: 700;
  border: 1px solid transparent;
}

.primary-pill-button {
  color: #fff;
  background: var(--brand-600);
  box-shadow: 0 12px 24px rgba(94, 117, 162, 0.18);
}

.secondary-pill-button {
  color: var(--ink-soft);
  background: rgba(255, 255, 255, 0.84);
  border-color: rgba(84, 88, 96, 0.1);
}

.primary-pill-button:hover,
.secondary-pill-button:hover,
.roadmap-card:hover,
.action-entry-card:hover {
  transform: translateY(-2px);
}

.hero-side-column,
.action-sidebar {
  display: grid;
  gap: 16px;
}

.side-card {
  display: grid;
  gap: 14px;
  padding: 24px;
  border-radius: 22px;
}

.side-card-head {
  display: flex;
  align-items: center;
  gap: 10px;
}

.side-card h3 {
  margin: 0;
  color: var(--ink-strong);
  font-size: 0.92rem;
}

.side-icon {
  display: grid;
  width: 26px;
  height: 26px;
  place-items: center;
  border-radius: 10px;
}

.side-icon.warm {
  background: rgba(255, 247, 237, 0.94);
}

.stats-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.stat-box {
  padding: 14px;
  border-radius: 16px;
  border: 1px solid rgba(228, 234, 255, 0.92);
  background: rgba(248, 249, 255, 0.92);
}

.stat-box strong {
  display: block;
  margin-top: 8px;
  color: var(--ink-strong);
  font-size: 1.35rem;
  line-height: 1;
}

.stat-box small {
  margin-left: 2px;
  color: var(--ink-soft);
  font-size: 0.8rem;
  font-weight: 600;
}

.roadmap-section,
.action-sidebar,
.section-copy {
  display: grid;
  gap: 14px;
}

.section-copy h3,
.section-head h3 {
  margin: 0;
  color: var(--ink-strong);
  font-size: 1.1rem;
}

.roadmap-shell {
  position: relative;
  padding-top: 6px;
}

.roadmap-line {
  position: absolute;
  top: 22px;
  left: 28px;
  right: 28px;
  height: 1px;
  background: rgba(228, 234, 255, 0.92);
}

.roadmap-line-value {
  height: 100%;
  background: var(--brand-600);
}

.roadmap-grid {
  position: relative;
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 14px;
}

.roadmap-card {
  position: relative;
  display: grid;
  gap: 10px;
  min-height: 220px;
  padding: 18px;
  text-align: left;
  border-radius: 20px;
}

.roadmap-card.current {
  border-color: rgba(196, 207, 255, 0.92);
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(237, 241, 247, 0.94));
  box-shadow: 0 0 0 2px rgba(196, 207, 255, 0.92), 0 6px 16px rgba(94, 117, 162, 0.12);
}

.roadmap-card.done {
  background: linear-gradient(180deg, rgba(249, 246, 242, 0.98), rgba(241, 236, 231, 0.94));
}

.roadmap-card.upcoming {
  opacity: 0.56;
}

.roadmap-node {
  display: grid;
  width: 32px;
  height: 32px;
  place-items: center;
  border-radius: 50%;
  background: rgba(240, 240, 238, 0.96);
  color: var(--ink-soft);
  font-size: 0.76rem;
  font-weight: 800;
  z-index: 1;
}

.roadmap-card.done .roadmap-node {
  background: rgba(220, 252, 231, 0.92);
  color: #16914a;
}

.roadmap-card.current .roadmap-node {
  color: #fff;
  background: var(--brand-600);
}

.roadmap-badge {
  display: inline-flex;
  width: fit-content;
  min-height: 22px;
  padding: 0 10px;
  border-radius: 999px;
  font-size: 0.68rem;
  font-weight: 700;
  align-items: center;
}

.roadmap-badge.current {
  color: var(--brand-700);
  background: rgba(238, 242, 255, 0.92);
}

.roadmap-badge.done {
  color: #16914a;
  background: rgba(220, 252, 231, 0.92);
}

.roadmap-card strong {
  margin-top: 0;
}

.roadmap-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: auto;
}

.roadmap-meta span {
  color: var(--ink-soft);
  font-size: 0.7rem;
}

.roadmap-meta i {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: rgba(148, 163, 184, 0.45);
}

.recommendation-card {
  display: grid;
  gap: 18px;
  padding: 28px;
  border-radius: 24px;
}

.mode-badge {
  display: inline-flex;
  align-items: center;
  min-height: 28px;
  padding: 0 12px;
  border-radius: 999px;
  background: rgba(255, 247, 237, 0.94);
  border: 1px solid rgba(254, 215, 170, 0.92);
  color: #ea580c;
  font-size: 0.7rem;
  font-weight: 700;
  white-space: nowrap;
}

.recommendation-lead {
  display: grid;
  gap: 10px;
  padding: 22px;
  border-radius: 22px;
  border: 1px solid rgba(228, 234, 255, 0.92);
  background:
    radial-gradient(circle at top right, rgba(202, 212, 228, 0.7), transparent 30%),
    linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(243, 238, 231, 0.94));
}

.recommendation-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.recommendation-cell {
  background: rgba(245, 244, 240, 0.96);
  border-color: rgba(84, 88, 96, 0.08);
}

.action-entry-card {
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr) 16px;
  align-items: start;
  gap: 14px;
  padding: 18px;
  border-radius: 20px;
  text-align: left;
}

.entry-icon {
  width: 40px;
  height: 40px;
  border-radius: 14px;
}

.entry-icon.cool {
  background: rgba(238, 242, 255, 0.94);
}

.entry-icon.green {
  background: rgba(240, 253, 244, 0.94);
}

.entry-icon.amber {
  background: rgba(255, 247, 237, 0.94);
}

.entry-copy strong {
  margin-top: 0;
}

.entry-copy p {
  margin-top: 4px;
  font-size: 0.78rem;
  line-height: 1.6;
}

.entry-arrow {
  color: var(--ink-soft);
  font-size: 1.2rem;
  line-height: 1;
  opacity: 0.62;
}

.primary-pill-button:focus-visible,
.secondary-pill-button:focus-visible,
.roadmap-card:focus-visible,
.action-entry-card:focus-visible {
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.16);
}

@keyframes fadeUp {
  from {
    opacity: 0;
    transform: translateY(14px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@media (prefers-reduced-motion: reduce) {
  .home-shell,
  .roadmap-card,
  .action-entry-card,
  .primary-pill-button,
  .secondary-pill-button {
    animation: none;
    transition: none;
  }
}

@media (max-width: 1220px) {
  .hero-layout,
  .bottom-layout {
    grid-template-columns: 1fr;
  }

  .action-sidebar {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    align-items: stretch;
  }

  .action-sidebar .section-copy {
    grid-column: 1 / -1;
  }
}

@media (max-width: 980px) {
  .roadmap-grid,
  .hero-info-grid,
  .recommendation-grid,
  .action-sidebar {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 760px) {
  .home-hero-card,
  .recommendation-card {
    padding: 20px;
  }

  .current-path-card,
  .side-card,
  .action-entry-card {
    padding: 18px;
  }

  .path-head,
  .section-head,
  .hero-actions {
    flex-direction: column;
    align-items: stretch;
  }

  .hero-info-grid,
  .stats-grid,
  .roadmap-grid,
  .recommendation-grid,
  .action-sidebar {
    grid-template-columns: 1fr;
  }

  .roadmap-line {
    display: none;
  }

  .primary-pill-button,
  .secondary-pill-button {
    width: 100%;
  }
}
</style>
