<template>
  <div class="page-stack home-page">
    <section class="home-hero section-card">
      <div class="home-hero-grid" :class="{ 'is-empty': !currentPath }">
        <article class="featured-course-card" :class="{ 'is-empty': !currentPath }">
          <div class="featured-header">
            <div>
              <span class="section-kicker">{{ guidedIntake?.label || '继续学习' }}</span>
              <h2 class="featured-title">{{ featuredTitle }}</h2>
              <p class="featured-description">{{ featuredDescription }}</p>
            </div>
            <span class="progress-badge">{{ progressLabel }}</span>
          </div>

          <div class="featured-meta">
            <div class="meta-pill">
              <span>当前阶段</span>
              <strong>{{ currentStageLabel }}</strong>
            </div>
            <div class="meta-pill">
              <span>先学什么</span>
              <strong>{{ nextLearningLabel }}</strong>
            </div>
            <div class="meta-pill">
              <span>推荐资源</span>
              <strong>{{ stageResourceLabel }}</strong>
            </div>
          </div>

          <div class="what-next-card">
            <span class="overview-label">现在先做什么</span>
            <h3>{{ heroActionHeadline }}</h3>
            <p>{{ heroActionCopy }}</p>
            <div class="spotlight-tags">
              <span v-for="tag in spotlightTags" :key="tag">{{ tag }}</span>
            </div>
          </div>

          <div class="featured-actions">
            <el-button type="primary" size="large" @click="goPrimaryAction">
              {{ primaryActionLabel }}
            </el-button>
            <el-button size="large" plain @click="goToCurrentStageResources">
              查看阶段资源
            </el-button>
          </div>
        </article>

        <aside class="hero-side">
          <article class="mentor-card">
            <span class="section-kicker">今日重心</span>
            <strong>{{ focusSummary.title }}</strong>
            <p>{{ focusSummary.text }}</p>
            <div class="focus-tags">
              <span v-for="tag in focusSummary.tags" :key="tag">{{ tag }}</span>
            </div>
          </article>

          <article class="mentor-card compact">
            <span class="section-kicker">学习状态</span>
            <div class="mini-metrics">
              <div>
                <span>练习题数</span>
                <strong>{{ stats.total_questions || 0 }}</strong>
              </div>
              <div>
                <span>正确率</span>
                <strong>{{ Number(stats.accuracy || 0).toFixed(1) }}%</strong>
              </div>
              <div>
                <span>资源沉淀</span>
                <strong>{{ resourceCount }}</strong>
              </div>
              <div>
                <span>路径数</span>
                <strong>{{ paths.length }}</strong>
              </div>
            </div>
          </article>
        </aside>
      </div>
    </section>

    <section class="learning-strip">
      <div class="section-title compact">
        <div>
          <h3>当前路线站点</h3>
          <p>点击任一阶段都会进入规划页对应的详情层，而不是只停留在展示卡片。</p>
        </div>
      </div>

      <div class="module-strip">
        <button
          v-for="card in pathModuleCards"
          :key="card.key"
          type="button"
          class="pathway-card"
          :class="card.state"
          @click="goToStage(card.stageIndex)"
        >
          <span class="module-step">{{ card.step }}</span>
          <strong>{{ card.title }}</strong>
          <p>{{ card.description }}</p>
          <small>{{ card.meta }}</small>
        </button>
      </div>
    </section>

    <section class="bento-grid home-bento-grid">
      <article class="section-card grouped-card bento-span-7">
        <div class="section-title compact">
          <div>
            <h3>推荐摘要</h3>
            <p>保留推荐能力，但只输出当前最需要理解和执行的内容。</p>
          </div>
        </div>

        <div class="recommendation-shell">
          <article class="recommendation-panel lead">
            <span>{{ recommendationModeLabel }}</span>
            <strong>{{ recommendationHeadline }}</strong>
            <p>{{ recommendationCopy }}</p>
          </article>

          <div class="recommendation-list">
            <article v-for="item in recommendationCards" :key="item.title" class="recommendation-panel">
              <span>{{ item.kicker }}</span>
              <strong>{{ item.title }}</strong>
              <p>{{ item.copy }}</p>
            </article>
          </div>
        </div>
      </article>

      <article class="section-card grouped-card bento-span-5">
        <div class="section-title compact">
          <div>
            <h3>辅助入口</h3>
            <p>只保留和当前阶段强相关的三个入口，不再堆叠重复动作。</p>
          </div>
        </div>

        <div class="entry-group">
          <button type="button" class="entry-card" @click="goToCurrentStageResources">
            <strong>查看阶段资源</strong>
            <small>带着当前阶段上下文进入资源页</small>
          </button>
          <button type="button" class="entry-card" @click="goToCurrentStageGraph">
            <strong>查看关联图谱</strong>
            <small>辅助理解当前阶段涉及的知识结构</small>
          </button>
          <button type="button" class="entry-card" @click="$router.push('/practice-center')">
            <strong>进入练习中心</strong>
            <small>围绕当前科目继续做题和复盘</small>
          </button>
        </div>
      </article>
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
const heroActionHeadline = computed(() => currentPath.value ? `先进入 ${currentStageLabel.value} 的详情层` : '先生成第一条学习路径')
const heroActionCopy = computed(() => {
  if (currentPath.value) {
    return currentStage.value?.topics?.slice(0, 3).join(' · ') || '进入规划页后，会先看到当前阶段的目标、原因和推荐资源。'
  }
  return '生成路径后，首页会自动对齐当前阶段、推荐资源和下一步动作。'
})
const spotlightTags = computed(() => {
  if (currentPath.value) {
    return [
      ...(currentStage.value?.topics || []),
      ...(currentStage.value?.resources || [])
    ].filter(Boolean).slice(0, 4)
  }
  return ['学习画像', '练习反馈', '课程资料', '路径排序']
})
const primaryActionLabel = computed(() => currentPath.value ? '继续当前阶段' : '生成学习路径')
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

const pathModuleCards = computed(() => {
  const stages = currentPath.value?.stages || []
  if (!stages.length) {
    return [
      { key: 'empty-1', step: '01', title: '等待路径生成', description: '先根据画像与练习数据生成你的学习路线。', meta: '点击后进入规划页', state: 'upcoming', stageIndex: 1 }
    ]
  }
  return stages.slice(0, 5).map((stage, index) => ({
    key: `${stage.name || 'module'}-${index}`,
    step: String(index + 1).padStart(2, '0'),
    title: stage.name || `阶段 ${index + 1}`,
    description: stage.goals?.[0] || stage.topics?.slice(0, 2).join(' · ') || '继续学习当前模块。',
    meta: `${stage.estimated_hours || 0}h · ${(stage.topics || []).length} 个知识点`,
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
  router.push(guidedIntake.value?.route || '/learning-plan')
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
    pathId: currentPath.value?.id || '',
    pathTitle: currentPath.value?.title || '',
    type: 'lecture_doc'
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

.home-hero {
  padding: 34px;
}

.home-hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.18fr) minmax(300px, 0.82fr);
  gap: 18px;
  align-items: stretch;
}

.featured-course-card,
.mentor-card,
.grouped-card {
  border: 1px solid rgba(210, 220, 215, 0.74);
}

.featured-course-card {
  display: grid;
  gap: 22px;
  padding: 32px;
  border-radius: 36px;
  background:
    radial-gradient(circle at top right, rgba(203, 212, 227, 0.72), transparent 28%),
    linear-gradient(180deg, rgba(255, 253, 250, 0.98), rgba(245, 239, 232, 0.94));
  box-shadow: 0 24px 48px rgba(34, 37, 41, 0.06);
}

.featured-header {
  display: flex;
  justify-content: space-between;
  gap: 18px;
  align-items: flex-start;
}

.section-kicker {
  display: inline-flex;
  color: var(--brand-700);
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.featured-header h2 {
  margin: 10px 0 10px;
  font-size: clamp(2rem, 1.7rem + 0.8vw, 3rem);
  line-height: 1.05;
  letter-spacing: -0.045em;
}

.featured-header p,
.what-next-card p,
.mentor-card p,
.pathway-card p,
.pathway-card small,
.entry-card small,
.recommendation-panel p {
  margin: 0;
  color: var(--ink-soft);
  line-height: 1.72;
}

.progress-badge {
  display: inline-flex;
  flex: 0 0 auto;
  align-items: center;
  min-height: 38px;
  padding: 0 14px;
  color: var(--ink-strong);
  background: rgba(255, 255, 255, 0.86);
  border: 1px solid rgba(111, 133, 168, 0.16);
  border-radius: 999px;
  font-size: 0.85rem;
  font-weight: 700;
  box-shadow: 0 10px 24px rgba(34, 37, 41, 0.04);
}

.featured-meta,
.recommendation-list,
.entry-group,
.mini-metrics {
  display: grid;
  gap: 12px;
}

.featured-meta {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.meta-pill,
.what-next-card,
.mentor-card,
.pathway-card,
.entry-card,
.recommendation-panel {
  background: rgba(255, 255, 255, 0.84);
  border-radius: 26px;
  box-shadow: 0 12px 28px rgba(34, 37, 41, 0.04);
}

.meta-pill {
  padding: 14px 16px;
  border: 1px solid rgba(33, 36, 42, 0.06);
}

.meta-pill span,
.mini-metrics span,
.recommendation-panel span,
.overview-label {
  display: block;
  color: var(--ink-faint);
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.meta-pill strong,
.mentor-card strong,
.mini-metrics strong,
.entry-card strong,
.recommendation-panel strong,
.pathway-card strong {
  display: block;
  margin-top: 8px;
  color: var(--ink-strong);
  font-size: 1.02rem;
}

.what-next-card {
  display: grid;
  gap: 12px;
  padding: 20px;
  border: 1px solid rgba(33, 36, 42, 0.07);
  background:
    radial-gradient(circle at top right, rgba(202, 212, 228, 0.72), transparent 30%),
    linear-gradient(180deg, rgba(250, 246, 241, 0.94), rgba(242, 236, 229, 0.92));
}

.what-next-card h3 {
  margin: 0;
  font-size: 1.42rem;
  line-height: 1.2;
}

.spotlight-tags,
.focus-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.spotlight-tags span,
.focus-tags span {
  display: inline-flex;
  min-height: 30px;
  align-items: center;
  padding: 0 12px;
  color: var(--ink-default);
  background: rgba(255, 255, 255, 0.82);
  border: 1px solid rgba(111, 133, 168, 0.1);
  border-radius: 999px;
  font-size: 0.82rem;
}

.featured-actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.hero-side {
  display: grid;
  gap: 16px;
}

.mentor-card {
  display: grid;
  gap: 14px;
  padding: 24px;
}

.mentor-card.compact {
  align-content: start;
}

.mini-metrics {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.mini-metrics div {
  padding: 14px;
  background: rgba(247, 243, 238, 0.92);
  border-radius: 18px;
}

.learning-strip {
  display: grid;
  gap: 14px;
}

.module-strip {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 12px;
}

.pathway-card,
.entry-card {
  display: grid;
  gap: 10px;
  padding: 18px;
  text-align: left;
  border: 1px solid rgba(33, 36, 42, 0.06);
  transition:
    transform var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-base) var(--ease-premium),
    border-color var(--motion-fast) var(--ease-standard);
}

.pathway-card:hover,
.entry-card:hover {
  transform: translateY(-2px);
  border-color: rgba(111, 133, 168, 0.2);
  box-shadow: 0 18px 34px rgba(34, 37, 41, 0.07);
}

.pathway-card.current {
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(237, 241, 247, 0.94));
}

.pathway-card.done {
  background: linear-gradient(180deg, rgba(249, 246, 242, 0.98), rgba(241, 236, 231, 0.94));
}

.module-step {
  color: var(--brand-700);
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.14em;
}

.home-bento-grid {
  gap: 18px;
}

.recommendation-shell {
  display: grid;
  gap: 12px;
}

.recommendation-panel {
  padding: 18px;
  border: 1px solid rgba(33, 36, 42, 0.06);
}

.recommendation-panel.lead {
  background:
    radial-gradient(circle at top right, rgba(202, 212, 228, 0.7), transparent 30%),
    linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(243, 238, 231, 0.94));
}

.recommendation-list {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.entry-group {
  margin-top: 8px;
}

@media (max-width: 1180px) {
  .home-hero-grid,
  .home-bento-grid {
    grid-template-columns: 1fr;
  }

  .module-strip {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 900px) {
  .featured-meta,
  .recommendation-list,
  .module-strip {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 760px) {
  .home-hero {
    padding: 18px;
  }

  .featured-course-card,
  .mentor-card,
  .grouped-card {
    padding: 18px;
  }

  .featured-header,
  .featured-actions {
    flex-direction: column;
  }

  .featured-meta,
  .recommendation-list,
  .module-strip,
  .mini-metrics {
    grid-template-columns: 1fr;
  }

  .featured-actions :deep(.el-button) {
    width: 100%;
  }
}
</style>
