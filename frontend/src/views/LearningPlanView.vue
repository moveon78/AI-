<template>
  <div class="page-stack learning-plan-view">
    <section class="plan-shell">
      <div class="plan-main">
        <section class="plan-hero section-card">
          <span class="section-kicker">当前学习状态</span>
          <h2>先明确现在处在哪一步，再决定这一步先学什么。</h2>
          <p>
            根据当前学习阶段、已掌握内容和后续目标，为你生成清晰的学习路径与下一步建议。
          </p>

          <div class="plan-entry-bar">
            <el-select
              v-model="selectedSubject"
              class="plan-subject-select"
              placeholder="选择要生成路径的科目"
              filterable
              clearable
            >
              <el-option v-for="subject in subjects" :key="subject" :label="subject" :value="subject" />
            </el-select>
            <el-button
              type="primary"
              size="large"
              @click="generatePath"
              :loading="generating"
              :disabled="!selectedSubject"
            >
              {{ currentPath ? '重新生成学习路径' : '生成学习路径' }}
            </el-button>
          </div>

          <div class="hero-info-grid">
            <article class="hero-info-card">
              <span>当前路径</span>
              <strong>{{ currentPath?.title || '等待生成' }}</strong>
            </article>
            <article class="hero-info-card">
              <span>当前阶段</span>
              <strong>{{ currentStageLabel }}</strong>
            </article>
            <article class="hero-info-card accent">
              <span>下一步</span>
              <strong>{{ nextStepLabel }}</strong>
            </article>
          </div>

          <div class="hero-actions">
            <el-button
              type="primary"
              size="large"
              @click="continueCurrentStage"
              :disabled="!currentPath"
            >
              {{ currentPath ? '继续当前阶段' : '先生成学习路径' }}
            </el-button>
            <el-button plain size="large" @click="refreshPlan">
              重新评估
            </el-button>
            <el-button plain size="large" @click="openGraph">
              查看相关图谱
            </el-button>
          </div>
        </section>

        <section class="plan-board section-card">
          <div class="board-head">
            <div>
              <h3>学习路径总览</h3>
              <p>{{ progressSummary }}</p>
            </div>
            <div class="board-progress">
              <div class="board-progress-track">
                <div class="board-progress-value" :style="{ width: `${progressPercent}%` }"></div>
              </div>
              <span>{{ progressPercent }}%</span>
            </div>
          </div>

          <div class="stage-list">
            <button
              v-for="stage in normalizedStages"
              :key="stage.id"
              type="button"
              class="stage-row"
              :class="[stage.state, { selected: selectedStage?.index === stage.index }]"
              @click="selectStage(stage.index)"
              :aria-pressed="selectedStage?.index === stage.index"
            >
              <div class="stage-badge">
                <span v-if="stage.state !== 'completed'">{{ stage.step }}</span>
                <span v-else>✓</span>
              </div>

              <div class="stage-copy">
                <div class="stage-row-head">
                  <strong>{{ stage.name }}</strong>
                  <span v-if="stage.state === 'current'" class="stage-chip current">进行中</span>
                  <span v-else-if="stage.state === 'completed'" class="stage-chip done">已完成</span>
                </div>
                <p>{{ stage.description }}</p>
              </div>

              <div class="stage-meta">
                <span>{{ stage.duration }}</span>
                <span>{{ stage.topicCount }} 个主题</span>
              </div>
            </button>
          </div>
        </section>

        <section ref="detailSectionRef" class="stage-detail section-card" :class="{ spotlight: detailSpotlight }">
          <div class="detail-head">
            <div>
              <div class="detail-kickers">
                <span class="detail-kicker primary">阶段详情</span>
                <span class="detail-kicker" :class="selectedStageStateClass">{{ selectedStageStateLabel }}</span>
              </div>
              <h3>{{ selectedStageLabel }}</h3>
            </div>
            <button type="button" class="detail-link" @click="selectStage(currentStageIndex)">查看当前</button>
          </div>

          <div class="detail-grid">
            <div class="detail-block">
              <span>阶段目标</span>
              <p>{{ selectedStageGoal }}</p>
            </div>
            <div class="detail-block">
              <span>进入前提</span>
              <p>{{ selectedStagePrerequisite }}</p>
            </div>
            <div class="detail-block">
              <span>优先主题</span>
              <div class="pill-list">
                <span v-for="topic in selectedStageTopics" :key="topic" class="topic-pill">
                  {{ topic }}
                </span>
              </div>
            </div>
            <div class="detail-block">
              <span>推荐资源</span>
              <div class="resource-link-list">
                <button
                  v-for="resource in selectedStageResources"
                  :key="resource"
                  type="button"
                  class="resource-link"
                  @click="openStageResources(resource)"
                >
                  {{ resource }}
                </button>
              </div>
            </div>
            <div class="detail-block wide">
              <span>完成这一阶段的判定标准</span>
              <div class="criteria-list">
                <article v-for="item in selectedStageCriteria" :key="item.metric + item.description" class="criteria-item" :class="{ passed: item.passed }">
                  <strong>{{ item.description }}</strong>
                  <p>{{ formatCriteriaProgress(item) }}</p>
                </article>
              </div>
            </div>
          </div>

          <div class="detail-actions">
            <el-button type="primary" @click="startStageLearning">
              开始学习
            </el-button>
            <el-button plain @click="openPractice">
              去练习
            </el-button>
            <el-button plain @click="openGraph">
              查看相关图谱
            </el-button>
          </div>
        </section>
      </div>

      <aside class="plan-sidebar">
        <section class="section-card side-card">
          <h4>阶段摘要</h4>
          <div class="sidebar-stack">
            <div class="sidebar-item">
              <span>本阶段目标</span>
              <p>{{ selectedStageGoal }}</p>
            </div>
            <div class="sidebar-item">
              <span>推荐主题</span>
              <div class="sidebar-topic-list">
                <div v-for="topic in selectedStageTopics" :key="topic" class="sidebar-topic-row">
                  <i></i>
                  <strong>{{ topic }}</strong>
                </div>
              </div>
            </div>
            <div class="sidebar-item">
              <span>推荐资源</span>
              <div class="sidebar-resource-list">
                <button
                  v-for="resource in selectedStageResources"
                  :key="resource"
                  type="button"
                  class="sidebar-resource-link"
                  @click="openStageResources(resource)"
                >
                  {{ resource }}
                </button>
              </div>
            </div>
          </div>
        </section>

        <section class="section-card side-card">
          <h4>推荐能力</h4>
          <p class="sidebar-caption">本阶段完成后预计建立以下能力：</p>
          <div class="ability-list">
            <span v-for="item in recommendedSkills" :key="item">{{ item }}</span>
          </div>
        </section>

        <section class="section-card side-card">
          <h4>辅助入口</h4>
          <div class="quick-link-list">
            <button type="button" class="quick-link" @click="openStageResources()">
              <span>查看阶段资源</span>
              <small>带着当前阶段上下文进入资源页</small>
            </button>
            <button type="button" class="quick-link" @click="openGraph">
              <span>查看关联图谱</span>
              <small>把当前主题放回知识结构继续理解</small>
            </button>
            <button type="button" class="quick-link" @click="selectStage(1)">
              <span>返回路径起点</span>
              <small>重新查看主线的第一阶段安排</small>
            </button>
          </div>
        </section>
      </aside>
    </section>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'
import { buildResourceRoute } from '../utils/learningContext'

const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const paths = ref([])
const subjects = ref([])
const recommendation = ref(null)
const selectedStageIndex = ref(1)
const selectedSubject = ref('')
const generating = ref(false)
const detailSectionRef = ref(null)
const detailSpotlight = ref(false)
let detailSpotlightTimer = null
const ensuredStageKeys = new Set()

const currentPath = computed(() => paths.value[0] || null)
const currentStageIndex = computed(() => Math.max(Number(currentPath.value?.current_stage || 1), 1))
const rawStages = computed(() => currentPath.value?.stages || [])
const progressPercent = computed(() => {
  const total = rawStages.value.length || 1
  return currentPath.value ? Math.round((Math.min(currentStageIndex.value, total) / total) * 100) : 0
})
const progressSummary = computed(() => `${Math.min(currentStageIndex.value, rawStages.value.length || 0)} / ${rawStages.value.length || 0} 阶段 · ${progressPercent.value}% 已推进`)
const normalizedStages = computed(() => rawStages.value.map((stage, index) => {
  const stageIndex = index + 1
  const state = stageIndex < currentStageIndex.value
    ? 'completed'
    : stageIndex === currentStageIndex.value
      ? 'current'
      : 'pending'
  return {
    id: stage.id || `${stageIndex}-${stage.name || 'stage'}`,
    index: stageIndex,
    step: String(stageIndex).padStart(2, '0'),
    state,
    name: stage.name || `阶段 ${stageIndex}`,
    description: stage.description || stage.goals?.[0] || stage.topics?.slice(0, 2).join('、') || '系统会根据当前主线生成阶段说明。',
    duration: stage.estimated_hours ? `约 ${stage.estimated_hours} 小时` : '建议按当前节奏推进',
    topicCount: stage.topics?.length || 0,
    topics: stage.topics || [],
    resources: stage.resources || [],
    prerequisites: stage.prerequisites || [],
    goals: stage.goals || []
  }
}))
const currentStage = computed(() => normalizedStages.value.find((stage) => stage.index === currentStageIndex.value) || normalizedStages.value[0] || null)
const selectedStage = computed(() => normalizedStages.value.find((stage) => stage.index === selectedStageIndex.value) || currentStage.value)
const currentStageLabel = computed(() => currentStage.value?.name || '等待生成')
const nextStepLabel = computed(() => selectedStage.value?.resources?.[0] || selectedStage.value?.topics?.[0] || '进入当前阶段详情层')
const selectedStageLabel = computed(() => selectedStage.value?.name || '等待生成')
const selectedStageStateLabel = computed(() => {
  if (selectedStage.value?.state === 'completed') return '已完成'
  if (selectedStage.value?.state === 'current') return '进行中'
  return '待开始'
})
const selectedStageStateClass = computed(() => selectedStage.value?.state || 'pending')
const selectedStageGoal = computed(() => selectedStage.value?.goals?.[0] || selectedStage.value?.topics?.slice(0, 2).join('，') || '先生成学习路径，系统会收束这个阶段最值得优先推进的目标。')
const selectedStagePrerequisite = computed(() => selectedStage.value?.prerequisites?.[0] || '完成上一阶段的基础内容后，再进入这一阶段会更顺畅。')
const selectedStageTopics = computed(() => {
  const topics = selectedStage.value?.topics?.slice(0, 4) || []
  return topics.length ? topics : ['基础语法', '控制流程', '函数定义']
})
const selectedStageResources = computed(() => {
  const resources = selectedStage.value?.resources?.slice(0, 2) || []
  return resources.length ? resources : ['Python 官方文档', '阶段讲义与代码示例']
})
const selectedStageCriteria = computed(() => {
  const checks = selectedStage.value?.progress_snapshot?.checks
  if (Array.isArray(checks) && checks.length) return checks
  return (selectedStage.value?.completion_criteria || []).map(item => ({
    ...item,
    current: 0,
    passed: false
  }))
})
const recommendedSkills = computed(() => {
  const fromRecommendation = [
    ...(recommendation.value?.weak_points || []),
    ...(recommendation.value?.route_topics || [])
  ].filter(Boolean)
  const fromStage = selectedStageTopics.value
  return [...new Set([...fromStage, ...fromRecommendation])].slice(0, 6)
})

onMounted(async () => {
  await loadSubjects()
  await loadPaths()
  await loadRecommendation()
  await ensureCurrentStagePack()
  if (!currentPath.value && selectedSubject.value) {
    const query = new URLSearchParams(window.location.search)
    if (query.get('auto_generate') === '1') {
      await generatePath()
    }
  }
})

async function loadSubjects() {
  try {
    const data = await api.getSubjects()
    subjects.value = data.subjects || []
    if (!selectedSubject.value && subjects.value.length) {
      selectedSubject.value = subjects.value[0]
    }
  } catch (error) {
    console.error(error)
  }
}

async function loadPaths() {
  try {
    const data = await api.getPaths(user.value.id)
    paths.value = data.paths || []
    selectedStageIndex.value = currentStageIndex.value
    if (currentPath.value?.subject && currentPath.value.subject !== 'general') {
      selectedSubject.value = currentPath.value.subject
    }
    await ensureCurrentStagePack()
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

async function refreshPlan() {
  await loadPaths()
  await loadRecommendation()
}

async function generatePath() {
  if (!selectedSubject.value) return

  let profileData = null
  let statsData = {}
  try {
    const profileRes = await api.getProfile(user.value.id)
    if (profileRes.exists) profileData = profileRes.profile
  } catch (error) {
    console.error(error)
  }
  try {
    statsData = await api.getPracticeStatistics(user.value.id)
  } catch (error) {
    console.error(error)
  }

  generating.value = true
  try {
    await api.planPath({
      user_id: user.value.id,
      subject: selectedSubject.value,
      profile: profileData,
      progress_data: statsData
    })
    ElMessage.success('学习路径已生成')
    await loadPaths()
    await loadRecommendation()
    await ensureCurrentStagePack(true)
  } catch (error) {
    console.error(error)
    ElMessage.error('生成路径失败')
  } finally {
    generating.value = false
  }
}

function selectStage(index) {
  selectedStageIndex.value = index
  focusDetailPanel()
}

function continueCurrentStage() {
  if (!currentPath.value) {
    generatePath()
    return
  }
  selectedStageIndex.value = currentStageIndex.value
  focusDetailPanel()
}

function openStageResources(resource) {
  if (!currentPath.value) {
    router.push('/resources')
    return
  }
  router.push(buildResourceRoute({
    source: 'learning-plan',
    subject: currentPath.value.subject || '',
    topic: selectedStage.value?.topics?.[0] || resource || selectedStage.value?.name || '',
    stageName: selectedStage.value?.name || '',
    stageIndex: selectedStage.value?.index || currentStageIndex.value,
    pathId: currentPath.value.id || '',
    pathTitle: currentPath.value.title || '',
    type: '',
    autoGenerate: false
  }))
}

function openGraph() {
  router.push({
    path: '/knowledge-graph',
    query: {
      subject: currentPath.value?.subject || '',
      topic: selectedStage.value?.topics?.[0] || ''
    }
  })
}

function startStageLearning() {
  if (!currentPath.value) {
    router.push('/resources')
    return
  }
  router.push(buildResourceRoute({
    source: 'learning-plan',
    subject: currentPath.value.subject || '',
    topic: selectedStage.value?.topics?.[0] || selectedStage.value?.resources?.[0] || selectedStage.value?.name || '',
    stageName: selectedStage.value?.name || '',
    stageIndex: selectedStage.value?.index || currentStageIndex.value,
    pathId: currentPath.value.id || '',
    pathTitle: currentPath.value.title || '',
    type: '',
    autoGenerate: true
  }))
}

function openPractice() {
  router.push({
    path: '/practice-center',
    query: {
      subject: currentPath.value?.subject || '',
      topic: selectedStage.value?.topics?.[0] || '',
      source: 'learning-plan'
    }
  })
}

async function focusDetailPanel() {
  await nextTick()
  detailSpotlight.value = false
  if (detailSpotlightTimer) clearTimeout(detailSpotlightTimer)
  requestAnimationFrame(() => {
    detailSpotlight.value = true
    detailSectionRef.value?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
    detailSpotlightTimer = window.setTimeout(() => {
      detailSpotlight.value = false
      detailSpotlightTimer = null
    }, 900)
  })
}

async function ensureCurrentStagePack(force = false) {
  if (!currentPath.value?.id) return
  const key = `${currentPath.value.id}:${currentStageIndex.value}`
  if (!force && ensuredStageKeys.has(key)) return
  try {
    let profileData = null
    try {
      const profileRes = await api.getProfile(user.value.id)
      if (profileRes.exists) profileData = profileRes.profile
    } catch (error) {
      console.error(error)
    }
    await api.ensureStagePack(currentPath.value.id, {
      user_id: user.value.id,
      stage_index: currentStageIndex.value,
      profile: profileData
    })
    ensuredStageKeys.add(key)
  } catch (error) {
    console.error(error)
  }
}

function formatCriteriaProgress(item) {
  const current = Number(item.current || 0)
  const target = Number(item.target || 0)
  const metric = item.metric || ''
  if (metric === 'practice_accuracy') {
    return `当前 ${current.toFixed(1)}%，目标 ${target}%`
  }
  if (!target) return `当前 ${current}`
  return `当前 ${current} / 目标 ${target}`
}
</script>

<style scoped>
.learning-plan-view {
  gap: 24px;
}

.plan-shell {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 252px;
  gap: 24px;
  align-items: start;
  animation: fadeUp var(--motion-slow) var(--ease-premium);
}

.plan-main {
  display: grid;
  gap: 20px;
}

.plan-sidebar {
  display: grid;
  gap: 16px;
}

.plan-hero,
.plan-board,
.stage-detail,
.side-card {
  padding: 34px;
}

.plan-hero h2 {
  margin: 12px 0 0;
  max-width: 8.8em;
  font-size: clamp(2.2rem, 1.9rem + 0.72vw, 3.05rem);
  line-height: 1.18;
  letter-spacing: -0.05em;
  text-wrap: balance;
  word-break: keep-all;
}

.plan-hero p {
  max-width: 56ch;
  margin: 16px 0 0;
  color: var(--ink-soft);
  font-size: 0.95rem;
  line-height: 1.82;
}

.plan-entry-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
  margin-top: 24px;
}

.plan-subject-select {
  width: min(320px, 100%);
}

.hero-info-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  margin-top: 30px;
}

.hero-info-card,
.sidebar-item,
.quick-link,
.detail-block {
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.78);
  box-shadow: 0 10px 22px rgba(34, 37, 41, 0.04);
}

.hero-info-card {
  min-height: 96px;
  padding: 17px 18px 15px;
  background: rgba(247, 249, 255, 0.82);
  border-color: rgba(228, 234, 255, 0.92);
}

.hero-info-card.accent {
  border-color: rgba(111, 133, 168, 0.18);
  background:
    linear-gradient(180deg, rgba(241, 245, 252, 0.96), rgba(248, 244, 238, 0.9)),
    rgba(255, 255, 255, 0.82);
}

.hero-info-card span,
.sidebar-item span,
.detail-block span {
  display: block;
  color: var(--ink-faint);
  font-size: 0.74rem;
  font-weight: 700;
  line-height: 1.45;
  letter-spacing: 0.04em;
}

.hero-info-card strong {
  display: block;
  margin-top: 9px;
  color: var(--ink-strong);
  font-size: 0.98rem;
  line-height: 1.42;
  word-break: break-word;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 24px;
}

.board-head,
.detail-head {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
}

.board-head h3,
.stage-detail h3 {
  margin: 0;
  font-size: 1.15rem;
}

.board-head p {
  margin: 6px 0 0;
  color: var(--ink-soft);
  font-size: 0.82rem;
}

.board-progress {
  display: flex;
  align-items: center;
  gap: 10px;
}

.board-progress-track {
  width: 112px;
  height: 6px;
  border-radius: 999px;
  overflow: hidden;
  background: rgba(235, 235, 235, 0.92);
}

.board-progress-value {
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--brand-600), var(--brand-500));
}

.board-progress span {
  color: var(--ink-soft);
  font-size: 0.78rem;
  font-weight: 600;
}

.stage-list {
  display: grid;
  gap: 12px;
  margin-top: 26px;
}

.stage-row {
  position: relative;
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr) auto;
  gap: 16px;
  align-items: start;
  width: 100%;
  padding: 18px 20px 18px 18px;
  text-align: left;
  appearance: none;
  outline: none;
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.74);
  transition:
    transform var(--motion-fast) var(--ease-standard),
    border-color var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-fast) var(--ease-standard),
    opacity var(--motion-fast) var(--ease-standard);
}

.stage-row.current {
  border-color: rgba(111, 133, 168, 0.24);
  background:
    linear-gradient(180deg, rgba(241, 245, 252, 0.96), rgba(248, 244, 238, 0.9)),
    rgba(255, 255, 255, 0.82);
  box-shadow: 0 12px 24px rgba(94, 117, 162, 0.08);
}

.stage-row.current::before {
  content: "";
  position: absolute;
  left: 0;
  top: 14px;
  bottom: 14px;
  width: 3px;
  border-radius: 0 999px 999px 0;
  background: var(--brand-600);
}

.stage-row.pending {
  opacity: 0.42;
}

.stage-row:hover {
  transform: translateY(-1px);
  border-color: rgba(111, 133, 168, 0.2);
  box-shadow: 0 18px 32px rgba(34, 37, 41, 0.07);
}

.stage-row:active {
  transform: translateY(0);
}

.stage-row.selected {
  border-color: rgba(96, 122, 171, 0.34);
  box-shadow:
    0 0 0 2px rgba(120, 144, 189, 0.14),
    0 18px 34px rgba(94, 117, 162, 0.1);
}

.stage-row.selected::after {
  content: "已定位到详情";
  position: absolute;
  right: 18px;
  top: 14px;
  color: var(--brand-700);
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.04em;
}

.stage-badge {
  display: grid;
  width: 34px;
  height: 34px;
  place-items: center;
  border-radius: 50%;
  background: rgba(235, 235, 235, 0.92);
  color: var(--ink-soft);
  font-size: 0.76rem;
  font-weight: 700;
}

.stage-row.completed .stage-badge {
  background: rgba(220, 252, 231, 0.92);
  color: #16914a;
}

.stage-row.current .stage-badge {
  background: linear-gradient(145deg, var(--brand-600), var(--brand-500));
  color: #fff;
}

.stage-copy {
  min-width: 0;
}

.stage-row-head {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.stage-row-head strong {
  color: var(--ink-strong);
  font-size: 1.02rem;
  line-height: 1.4;
  word-break: break-word;
}

.stage-row.current .stage-row-head strong {
  color: var(--brand-700);
}

.stage-row p {
  margin: 8px 0 0;
  color: var(--ink-soft);
  font-size: 0.83rem;
  line-height: 1.68;
}

.stage-chip,
.detail-kicker {
  display: inline-flex;
  align-items: center;
  min-height: 24px;
  padding: 0 10px;
  border-radius: 999px;
  font-size: 0.7rem;
  font-weight: 700;
}

.stage-chip.current,
.detail-kicker.current {
  color: var(--brand-700);
  background: rgba(224, 232, 255, 0.92);
}

.stage-chip.done,
.detail-kicker.completed {
  color: #16914a;
  background: rgba(220, 252, 231, 0.92);
}

.detail-kicker.pending {
  color: var(--ink-soft);
  background: rgba(239, 239, 239, 0.92);
}

.detail-kicker.primary {
  color: var(--brand-700);
  background: rgba(238, 242, 255, 0.92);
}

.stage-meta {
  text-align: right;
  min-width: 90px;
}

.stage-meta span {
  display: block;
  color: var(--ink-soft);
  font-size: 0.8rem;
}

.stage-meta span + span {
  margin-top: 4px;
}

.detail-kickers {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 10px;
}

.detail-link {
  color: var(--ink-soft);
  font-size: 0.8rem;
  appearance: none;
  outline: none;
  border: none;
  background: transparent;
}

.detail-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
  margin-top: 24px;
}

.detail-block.wide {
  grid-column: 1 / -1;
}

.detail-block {
  padding: 18px;
}

.detail-block p {
  margin: 10px 0 0;
  color: var(--ink-default);
  font-size: 0.85rem;
  line-height: 1.78;
  word-break: break-word;
}

.pill-list,
.resource-link-list,
.ability-list,
.quick-link-list,
.sidebar-stack {
  display: grid;
  gap: 12px;
}

.pill-list {
  display: flex;
  flex-wrap: wrap;
  margin-top: 12px;
}

.topic-pill,
.ability-list span {
  display: inline-flex;
  align-items: center;
  min-height: 30px;
  padding: 0 12px;
  border-radius: 999px;
  font-size: 0.78rem;
}

.topic-pill {
  color: var(--brand-700);
  background: rgba(238, 242, 255, 0.92);
  line-height: 1.45;
}

.resource-link-list {
  margin-top: 12px;
}

.criteria-list {
  display: grid;
  gap: 10px;
  margin-top: 12px;
}

.criteria-item {
  padding: 14px 16px;
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: 16px;
  background: rgba(250, 249, 246, 0.9);
}

.criteria-item.passed {
  border-color: rgba(34, 197, 94, 0.18);
  background: rgba(240, 253, 244, 0.92);
}

.criteria-item strong {
  display: block;
  color: var(--ink-strong);
  font-size: 0.84rem;
  line-height: 1.55;
}

.criteria-item p {
  margin: 6px 0 0;
  color: var(--ink-soft);
  font-size: 0.78rem;
  line-height: 1.6;
}

.resource-link {
  justify-self: start;
  color: var(--brand-700);
  font-size: 0.83rem;
  text-align: left;
  appearance: none;
  outline: none;
  border: none;
  line-height: 1.6;
  background: transparent;
}

.resource-link:hover,
.sidebar-resource-link:hover {
  color: var(--brand-700);
}

.detail-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 24px;
  padding-top: 20px;
  border-top: 1px solid rgba(84, 88, 96, 0.08);
}

.stage-detail {
  scroll-margin-top: 88px;
  transition:
    box-shadow 0.24s ease,
    border-color 0.24s ease,
    transform 0.24s ease;
}

.stage-detail.spotlight {
  border-color: rgba(111, 133, 168, 0.26);
  box-shadow:
    0 0 0 3px rgba(120, 144, 189, 0.12),
    0 18px 40px rgba(94, 117, 162, 0.12);
  transform: translateY(-2px);
}

.side-card h4 {
  margin: 0;
  color: var(--ink-strong);
  font-size: 1rem;
}

.side-card + .side-card {
  margin-top: 0;
}

.sidebar-stack {
  margin-top: 16px;
}

.sidebar-item {
  padding: 16px;
}

.sidebar-item p,
.sidebar-caption {
  margin: 8px 0 0;
  color: var(--ink-soft);
  font-size: 0.82rem;
  line-height: 1.74;
  word-break: break-word;
}

.sidebar-topic-list,
.sidebar-resource-list {
  display: grid;
  gap: 8px;
  margin-top: 12px;
}

.sidebar-topic-row {
  display: flex;
  gap: 8px;
  align-items: center;
}

.sidebar-topic-row i {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--brand-600);
}

.sidebar-topic-row strong {
  color: var(--ink-default);
  font-size: 0.83rem;
  font-weight: 500;
}

.sidebar-resource-link {
  justify-self: start;
  text-align: left;
  color: var(--brand-700);
  font-size: 0.8rem;
  appearance: none;
  outline: none;
  border: none;
  line-height: 1.6;
  background: transparent;
}

.ability-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 14px;
}

.ability-list span {
  color: var(--ink-soft);
  background: rgba(245, 244, 240, 0.96);
  border: 1px solid rgba(84, 88, 96, 0.08);
}

.quick-link-list {
  margin-top: 14px;
}

.quick-link {
  display: grid;
  gap: 4px;
  padding: 14px 16px;
  text-align: left;
  appearance: none;
  outline: none;
  transition:
    transform var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-fast) var(--ease-standard),
    border-color var(--motion-fast) var(--ease-standard);
}

.quick-link:hover {
  transform: translateY(-1px);
  border-color: rgba(111, 133, 168, 0.18);
  box-shadow: 0 16px 28px rgba(34, 37, 41, 0.06);
}

.quick-link span {
  color: var(--ink-strong);
  font-size: 0.83rem;
  font-weight: 600;
  line-height: 1.45;
}

.quick-link small {
  color: var(--ink-soft);
  font-size: 0.76rem;
  line-height: 1.66;
}

.stage-row:focus-visible,
.detail-link:focus-visible,
.resource-link:focus-visible,
.sidebar-resource-link:focus-visible,
.quick-link:focus-visible {
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.16);
}

.plan-shell {
  animation: none;
}

.stage-row,
.quick-link {
  transition:
    background-color 0.16s ease,
    border-color 0.16s ease,
    box-shadow 0.16s ease,
    opacity 0.16s ease,
    transform 0.16s ease;
}

.stage-row:hover,
.quick-link:hover {
  transform: translateY(-0.5px);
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
  .plan-shell,
  .stage-row,
  .quick-link {
    animation: none;
    transition: none;
  }
}

@media (max-width: 1280px) {
  .plan-shell {
    grid-template-columns: 1fr;
  }

  .plan-sidebar {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 980px) {
  .hero-info-grid,
  .detail-grid,
  .plan-sidebar {
    grid-template-columns: 1fr;
  }

  .stage-row {
    grid-template-columns: 40px minmax(0, 1fr);
  }

  .stage-meta {
    grid-column: 2;
    text-align: left;
  }

  .stage-row.selected::after {
    position: static;
    display: inline-flex;
    margin-top: 8px;
  }
}

@media (max-width: 760px) {
  .plan-hero,
  .plan-board,
  .stage-detail,
  .side-card {
    padding: 22px;
  }

  .plan-hero h2 {
    max-width: none;
    font-size: clamp(1.9rem, 1.55rem + 1vw, 2.45rem);
  }

  .hero-actions,
  .detail-actions {
    flex-direction: column;
    align-items: stretch;
  }

  .board-head,
  .detail-head {
    flex-direction: column;
    align-items: stretch;
  }

  .board-progress {
    justify-content: flex-start;
  }

  .stage-row {
    grid-template-columns: 1fr;
  }

  .stage-badge {
    margin-bottom: 2px;
  }

  .stage-meta {
    grid-column: auto;
  }
}
</style>
