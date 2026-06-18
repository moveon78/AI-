<template>
  <div class="page-stack learning-path-page">
    <section class="path-hero section-card">
      <div class="path-hero-grid" :class="{ 'is-empty': !currentPath }">
        <article class="path-hero-copy">
          <span class="section-kicker">课程路径</span>
          <h1>{{ currentPath?.title || '个性化学习路径' }}</h1>
          <p>{{ currentPath?.description || '根据学习画像、练习反馈和课程资料，把当前最值得推进的内容收束成一条清晰主线。' }}</p>

          <div class="path-control-row">
            <el-select v-model="selectedSubject" placeholder="选择科目" @change="loadEvaluations">
              <el-option v-for="subject in subjects" :key="subject" :label="subject" :value="subject" />
            </el-select>
            <el-button type="primary" @click="generatePath" :loading="generating" :disabled="!selectedSubject">
              <el-icon><MagicStick /></el-icon>
              生成学习路径
            </el-button>
            <el-button @click="runEvaluation" :loading="evaluating" :disabled="!selectedSubject">
              重新评估
            </el-button>
          </div>

          <div class="path-meta-grid">
            <div class="meta-card">
              <span>当前阶段</span>
              <strong>{{ currentPath ? `${currentPath.current_stage || 1}/${stageCount || 1}` : '-' }}</strong>
            </div>
            <div class="meta-card">
              <span>预计时长</span>
              <strong>{{ currentPath ? `${Number(currentPath.total_estimated_hours || 0).toFixed(1)}h` : '-' }}</strong>
            </div>
            <div class="meta-card">
              <span>推荐资源</span>
              <strong>{{ resourceCount }}</strong>
            </div>
          </div>

          <div class="path-hero-preview">
            <article
              v-for="item in plannerPreviewCards"
              :key="item.key"
              class="preview-card"
              :class="item.state"
            >
              <span>{{ item.step }}</span>
              <strong>{{ item.title }}</strong>
              <p>{{ item.desc }}</p>
            </article>
          </div>
        </article>

        <aside class="path-hero-side">
          <article class="mentor-card">
            <div>
              <strong>{{ displayStage?.name || '等待路径生成' }}</strong>
              <p>{{ displayStage?.goals?.[0] || linkedHint || '从路径里挑出最值得继续的模块，不必自己重新规划。' }}</p>
            </div>
          </article>

          <article v-if="!currentPath" class="planner-card">
            <span class="section-kicker">开始方式</span>
            <h3>先选一门学科，首页就会切成课程产品视图。</h3>
            <p>路径生成后，当前阶段、模块缩略卡和资源推荐会一起收束到首页与路径页的主视图里。</p>
            <div class="planner-tags">
              <span v-for="tag in plannerTags" :key="tag">{{ tag }}</span>
            </div>
          </article>

          <article v-if="latestEvaluation" class="evaluation-card">
            <span class="section-kicker">最近评估</span>
            <div class="score-ring">{{ Number(latestEvaluation.overall_score || 0).toFixed(0) }}</div>
            <p>{{ latestEvaluation.motivational_message || latestEvaluation.specific_feedback }}</p>
          </article>
        </aside>
      </div>
    </section>

    <section v-if="currentPath" class="current-program">
      <div class="section-title compact">
        <div>
          <h3>当前主课程</h3>
          <p>先看到“现在学什么”和“接下来去哪里”，时间线细节退后。</p>
        </div>
        <div class="header-actions">
          <el-tag type="success" effect="plain">{{ currentStageLabel }}</el-tag>
          <el-button
            type="primary"
            plain
            size="small"
            @click="advanceCurrentPath"
            :loading="advancing"
            :disabled="!isFocusedStageCurrent"
          >
            完成当前阶段
          </el-button>
        </div>
      </div>

      <article class="program-card section-card">
        <div class="program-top">
          <div>
            <span class="section-kicker">{{ currentPath.subject || '综合方向' }}</span>
            <h3>{{ currentPath.title || '学习路径' }}</h3>
            <p>{{ displayStage?.goals?.[0] || currentPath.description || '系统已为你准备好接下来的课程模块。' }}</p>
          </div>
          <div class="program-pills">
            <span>{{ progressPercent }}% 已推进</span>
            <span>{{ stageCount }} 个阶段</span>
          </div>
        </div>

        <div class="module-grid">
          <button
            v-for="card in currentStageCards"
            :key="card.key"
            type="button"
            class="module-card"
            :class="card.state"
            @click="focusStage(card.stageIndex)"
          >
            <span class="module-step">{{ card.step }}</span>
            <strong>{{ card.title }}</strong>
            <p>{{ card.description }}</p>
            <small>{{ card.meta }}</small>
          </button>
        </div>
      </article>
    </section>

    <section v-if="paths.length" class="path-catalog">
      <div class="section-title compact">
        <div>
          <h3>路径目录</h3>
          <p>把已有路径组织成更像课程组的浏览方式，而不是列表式管理。</p>
        </div>
      </div>

      <div class="catalog-grid">
        <article
          v-for="path in orderedPaths"
          :key="path.id"
          class="catalog-card section-card"
          :class="{ active: currentPath?.id === path.id }"
        >
          <div class="catalog-head">
            <div>
              <span class="section-kicker">{{ path.subject || '综合方向' }}</span>
              <h3>{{ path.title || '学习路径' }}</h3>
              <p>{{ path.description || '根据画像和练习反馈生成的阶段式学习路线。' }}</p>
            </div>
            <el-button plain size="small" @click="switchPath(path)">查看此路径</el-button>
          </div>

          <div class="catalog-modules">
            <div v-for="(stage, index) in (path.stages || []).slice(0, 4)" :key="`${path.id}-${index}`" class="catalog-module">
              <span>{{ String(index + 1).padStart(2, '0') }}</span>
              <strong>{{ stage.name || `阶段 ${index + 1}` }}</strong>
              <small>{{ stage.topics?.slice(0, 2).join(' · ') || stage.goals?.[0] || '继续推进该阶段。' }}</small>
            </div>
          </div>
        </article>
      </div>
    </section>

    <section v-if="currentPath" class="path-details">
      <div class="section-title compact">
        <div>
          <h3>阶段详情</h3>
          <p>这里保留更完整的阶段时间线与推荐资源，作为主课程卡之后的细节层。</p>
        </div>
        <el-button v-if="!isFocusedStageCurrent" plain size="small" @click="clearStageFocus">返回当前阶段</el-button>
      </div>

      <div class="details-grid">
        <article class="section-card roadmap-card">
          <div class="timeline">
            <div
              v-for="(stage, index) in currentPath.stages || []"
              :key="index"
              :id="`stage-anchor-${index + 1}`"
              class="timeline-row"
              :class="stageStatus(index)"
            >
              <div class="timeline-marker">
                <span>{{ index + 1 }}</span>
                <div v-if="index < (currentPath.stages?.length || 0) - 1" class="timeline-line"></div>
              </div>
              <div class="timeline-card">
                <div class="timeline-head">
                  <strong>{{ stage.name || `阶段 ${index + 1}` }}</strong>
                  <small>{{ stage.estimated_hours || 0 }}h</small>
                </div>
                <p>{{ stage.goals?.[0] || stage.topics?.slice(0, 2).join(' · ') || '继续推进这一阶段的学习任务。' }}</p>
                <div class="timeline-tags">
                  <span v-for="topic in (stage.topics || []).slice(0, 5)" :key="topic">{{ topic }}</span>
                </div>
              </div>
            </div>
          </div>
        </article>

        <aside class="details-side">
          <article class="section-card side-card">
            <h4>推荐资源</h4>
            <div v-if="displayStage?.resources?.length" class="resource-list">
              <span v-for="item in displayStage.resources" :key="item">{{ item }}</span>
            </div>
            <el-empty v-else description="该阶段暂无额外推荐资源" :image-size="60" />
          </article>

          <article class="section-card side-card">
            <h4>维度评估</h4>
            <div v-if="latestEvaluation?.dimensions" class="dimension-list">
              <div v-for="(score, key) in latestEvaluation.dimensions" :key="key" class="dimension-row">
                <div class="dimension-row-head">
                  <span>{{ dimensionLabel(key) }}</span>
                  <strong>{{ Number(score || 0).toFixed(0) }}</strong>
                </div>
                <el-progress :percentage="Number(score || 0)" :stroke-width="8" />
              </div>
            </div>
            <el-empty v-else description="暂无评估数据" :image-size="60" />
          </article>
        </aside>
      </div>
    </section>

    <section v-if="!currentPath" class="empty-path">
      <article class="section-card empty-card">
        <h3>还没有学习路径</h3>
        <p>先选择科目并生成一条路径，页面就会切换成课程组浏览模式。</p>
        <el-button type="primary" size="large" @click="generatePath" :disabled="!selectedSubject" :loading="generating">
          开始规划
        </el-button>
      </article>
    </section>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'

const route = useRoute()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const paths = ref([])
const currentPath = ref(null)
const subjects = ref([])
const selectedSubject = ref('')
const generating = ref(false)
const evaluating = ref(false)
const advancing = ref(false)
const evaluations = ref([])
const focusedStageIndex = ref(null)

const stageCount = computed(() => currentPath.value?.stages?.length || 0)
const resourceCount = computed(() => (currentPath.value?.stages || []).reduce((sum, stage) => sum + (stage.resources?.length || 0), 0))
const progressPercent = computed(() => {
  if (!stageCount.value) return 0
  const current = Math.min(currentPath.value?.current_stage || 1, stageCount.value)
  return Math.round((current / stageCount.value) * 100)
})
const currentStage = computed(() => {
  const index = Math.max((currentPath.value?.current_stage || 1) - 1, 0)
  return currentPath.value?.stages?.[index] || null
})
const displayStageIndex = computed(() => focusedStageIndex.value || (currentPath.value?.current_stage || 1))
const displayStage = computed(() => {
  const index = Math.max(displayStageIndex.value - 1, 0)
  return currentPath.value?.stages?.[index] || null
})
const isFocusedStageCurrent = computed(() => displayStageIndex.value === (currentPath.value?.current_stage || 1))
const latestEvaluation = computed(() => normalizeEvaluation(evaluations.value[0] || null))
const linkedHint = computed(() => {
  if (!['recommendation', 'knowledge-graph'].includes(route.query.source)) return ''
  const topic = route.query.topic ? `，当前优先衔接 ${route.query.topic}` : ''
  return `该路径已根据外部入口重新聚焦${topic}。`
})
const currentStageLabel = computed(() => displayStage.value?.name || `阶段 ${displayStageIndex.value}`)

const currentStageCards = computed(() => {
  const stages = currentPath.value?.stages || []
  if (!stages.length) return []
  return stages.map((stage, index) => ({
    key: `${stage.name || 'stage'}-${index}`,
    stageIndex: index + 1,
    step: String(index + 1).padStart(2, '0'),
    title: stage.name || `阶段 ${index + 1}`,
    description: stage.goals?.[0] || stage.topics?.slice(0, 2).join(' · ') || '继续推进该阶段学习任务。',
    meta: `${stage.estimated_hours || 0}h · ${(stage.topics || []).length} 个知识点`,
    state: index + 1 === (currentPath.value?.current_stage || 1) ? 'current' : index + 1 < (currentPath.value?.current_stage || 1) ? 'done' : 'upcoming'
  }))
})
const plannerPreviewCards = computed(() => {
  const stages = currentPath.value?.stages || []
  if (stages.length) {
    return stages.slice(0, 3).map((stage, index) => ({
      key: `${stage.name || 'preview'}-${index}`,
      step: String(index + 1).padStart(2, '0'),
      title: stage.name || `阶段 ${index + 1}`,
      desc: stage.goals?.[0] || stage.topics?.slice(0, 2).join(' · ') || '推进这一阶段的课程任务。',
      state: index + 1 === (currentPath.value?.current_stage || 1) ? 'current' : index + 1 < (currentPath.value?.current_stage || 1) ? 'done' : 'upcoming'
    }))
  }
  return [
    { key: 'seed-1', step: '01', title: '读取学习画像', desc: '先理解目标、节奏和当前短板。', state: 'current' },
    { key: 'seed-2', step: '02', title: '整理课程资料', desc: '把知识材料和资源沉淀纳入排序依据。', state: 'upcoming' },
    { key: 'seed-3', step: '03', title: '生成主线模块', desc: '产出首页主卡与路径页模块视图。', state: 'upcoming' }
  ]
})
const plannerTags = computed(() => currentPath.value
  ? []
  : ['当前阶段', '模块缩略卡', '推荐资源', '评估联动'])

const orderedPaths = computed(() => {
  if (!paths.value.length) return []
  if (!currentPath.value) return paths.value
  return [currentPath.value, ...paths.value.filter((item) => item.id !== currentPath.value.id)]
})

onMounted(async () => {
  syncRouteContext()
  await Promise.all([loadSubjects(), loadPaths(), loadEvaluations()])
  if (route.query.auto_generate === '1' && selectedSubject.value) {
    await generatePath()
  }
})

watch(
  () => route.query,
  async () => {
    syncRouteContext()
    await Promise.all([loadPaths(), loadEvaluations()])
  }
)

async function loadSubjects() {
  try {
    const data = await api.getSubjects()
    subjects.value = data.subjects || []
    if (!selectedSubject.value && subjects.value.length) selectedSubject.value = subjects.value[0]
  } catch {}
}

async function loadPaths() {
  try {
    const data = await api.getPaths(user.value.id)
    paths.value = data.paths || []
    if (paths.value.length > 0) {
      const routedSubject = typeof route.query.subject === 'string' ? route.query.subject : ''
      const routedPathId = typeof route.query.path_id === 'string' ? route.query.path_id : ''
      currentPath.value = routedPathId
        ? paths.value.find((item) => String(item.id) === routedPathId) || null
        : null
      if (!currentPath.value) {
        currentPath.value = routedSubject
          ? paths.value.find((item) => item.subject === routedSubject) || paths.value[0]
          : paths.value[0]
      }
      if (currentPath.value?.subject && currentPath.value.subject !== 'general') {
        selectedSubject.value = currentPath.value.subject
      }
      syncStageFocus()
      await scrollToFocusedStage()
    } else {
      currentPath.value = null
    }
  } catch {}
}

async function loadEvaluations() {
  try {
    const params = selectedSubject.value ? { subject: selectedSubject.value } : {}
    const data = await api.getEvaluations(user.value.id, params)
    evaluations.value = data.evaluations || []
  } catch {}
}

async function generatePath() {
  if (!selectedSubject.value) return

  let profileData = null
  try {
    const p = await api.getProfile(user.value.id)
    if (p.exists) profileData = p.profile
  } catch {}

  let statsData = {}
  try {
    statsData = await api.getPracticeStatistics(user.value.id)
  } catch {}

  generating.value = true
  try {
    const path = await api.planPath({
      user_id: user.value.id,
      subject: selectedSubject.value,
      profile: profileData,
      progress_data: statsData
    })
    currentPath.value = path
    ElMessage.success('学习路径已生成')
    await Promise.all([loadPaths(), loadEvaluations()])
  } catch {
    ElMessage.error('生成路径失败')
  } finally {
    generating.value = false
  }
}

async function runEvaluation() {
  if (!selectedSubject.value) return
  let profileData = null
  let statsData = {}
  try {
    const p = await api.getProfile(user.value.id)
    if (p.exists) profileData = p.profile
  } catch {}
  try {
    statsData = await api.getPracticeStatistics(user.value.id)
  } catch {}
  evaluating.value = true
  try {
    const result = await api.evaluateLearning({
      user_id: user.value.id,
      subject: selectedSubject.value,
      profile: profileData,
      stats: statsData
    })
    ElMessage.success(result.adjusted_path_id ? '评估完成，路径已自动调整' : '评估报告已生成')
    await Promise.all([loadEvaluations(), loadPaths()])
  } catch {
    ElMessage.error('评估失败')
  } finally {
    evaluating.value = false
  }
}

async function advanceCurrentPath() {
  if (!currentPath.value?.id) return
  advancing.value = true
  try {
    await api.advancePath(currentPath.value.id, {
      user_id: user.value.id,
      event: { action: 'complete_stage', stage: currentPath.value.current_stage || 1 }
    })
    ElMessage.success('当前阶段已完成')
    await loadPaths()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '阶段更新失败')
  } finally {
    advancing.value = false
  }
}

function switchPath(path) {
  currentPath.value = path
  focusedStageIndex.value = null
  if (path.subject && path.subject !== 'general') {
    selectedSubject.value = path.subject
  }
  loadEvaluations()
}

function focusStage(stageIndex) {
  focusedStageIndex.value = stageIndex
  scrollToFocusedStage()
}

function stageStatus(index) {
  const current = currentPath.value?.current_stage || 1
  const focused = focusedStageIndex.value || 0
  return {
    active: index + 1 === current,
    focused: focused > 0 && index + 1 === focused,
    done: index + 1 < current,
    upcoming: index + 1 > current
  }
}

function syncRouteContext() {
  if (typeof route.query.subject === 'string' && route.query.subject) {
    selectedSubject.value = route.query.subject
  }
  focusedStageIndex.value = null
  if (typeof route.query.stage_index === 'string' && route.query.stage_index) {
    const parsed = Number(route.query.stage_index)
    if (Number.isFinite(parsed) && parsed > 0) {
      focusedStageIndex.value = parsed
    }
  }
}

function syncStageFocus() {
  if (!currentPath.value) {
    focusedStageIndex.value = null
    return
  }
  if (!focusedStageIndex.value) return
  const max = currentPath.value.stages?.length || 0
  if (focusedStageIndex.value > max) {
    focusedStageIndex.value = max || null
  }
}

async function scrollToFocusedStage() {
  if (!focusedStageIndex.value) return
  await nextTick()
  const target = document.getElementById(`stage-anchor-${focusedStageIndex.value}`)
  target?.scrollIntoView({ behavior: 'smooth', block: 'center' })
}

function clearStageFocus() {
  focusedStageIndex.value = null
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
  const directCandidates = [cleaned]
  const match = cleaned.match(/\{[\s\S]*\}/)
  if (match) directCandidates.unshift(match[0])

  for (const candidate of directCandidates) {
    try {
      return JSON.parse(candidate)
    } catch {}
  }
  return null
}

function normalizeStringList(value) {
  if (Array.isArray(value)) return value.map((item) => String(item).trim()).filter(Boolean)
  if (typeof value === 'string' && value.trim()) {
    return value
      .split(/[\n,;；]/)
      .map((item) => item.replace(/^[-*]\s*/, '').trim())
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

  const dimensions = payload.dimensions && typeof payload.dimensions === 'object' ? payload.dimensions : {}
  const quickDimensions = payload.quick_stats?.dimensions && typeof payload.quick_stats.dimensions === 'object'
    ? payload.quick_stats.dimensions
    : {}

  const overallScore = Number(payload.overall_score ?? payload.quick_stats?.overall_score ?? 0) || 0
  return {
    ...payload,
    overall_score: overallScore,
    dimensions: {
      accuracy_score: Number(dimensions.accuracy_score ?? quickDimensions.accuracy_score ?? 0) || 0,
      efficiency_score: Number(dimensions.efficiency_score ?? quickDimensions.efficiency_score ?? 0) || 0,
      stability_score: Number(dimensions.stability_score ?? quickDimensions.stability_score ?? 0) || 0,
      progress_score: Number(dimensions.progress_score ?? quickDimensions.progress_score ?? 0) || 0,
      coverage_score: Number(dimensions.coverage_score ?? quickDimensions.coverage_score ?? 0) || 0
    },
    strengths: normalizeStringList(payload.strengths),
    weaknesses_to_address: normalizeStringList(payload.weaknesses_to_address),
    next_focus_recommendations: normalizeStringList(payload.next_focus_recommendations),
    specific_feedback: typeof payload.specific_feedback === 'string' ? cleanJsonLikeText(payload.specific_feedback) : '',
    motivational_message: typeof payload.motivational_message === 'string' ? payload.motivational_message.trim() : ''
  }
}

function dimensionLabel(key) {
  const map = {
    accuracy_score: '准确率',
    efficiency_score: '效率',
    stability_score: '稳定性',
    progress_score: '进步幅度',
    coverage_score: '覆盖度'
  }
  return map[key] || key
}
</script>

<style scoped>
.learning-path-page {
  gap: 22px;
}

.path-hero,
.program-card,
.catalog-card,
.roadmap-card,
.side-card,
.empty-card {
  padding: 28px;
}

.path-hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.06fr) minmax(280px, 0.94fr);
  gap: 18px;
}

.path-hero-copy h1,
.program-top h3,
.catalog-head h3 {
  margin: 10px 0 10px;
  letter-spacing: -0.04em;
}

.path-hero-copy h1 {
  font-size: clamp(2rem, 1.7rem + 0.8vw, 2.9rem);
  line-height: 1.08;
}

.path-hero-copy p,
.program-top p,
.catalog-head p,
.mentor-card p,
.evaluation-card p,
.module-card p,
.catalog-module small,
.timeline-card p {
  margin: 0;
  color: var(--ink-soft);
  line-height: 1.76;
}

.path-control-row {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  margin-top: 22px;
}

.path-control-row :deep(.el-select) {
  width: 190px;
}

.path-meta-grid,
.module-grid,
.catalog-grid {
  display: grid;
  gap: 12px;
}

.path-meta-grid {
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin-top: 22px;
}

.path-hero-preview {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  margin-top: 18px;
}

.meta-card,
.mentor-card,
.planner-card,
.evaluation-card,
.module-card,
.catalog-module,
.preview-card,
.timeline-card,
.side-card {
  border: 1px solid rgba(16, 36, 64, 0.06);
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.9);
  box-shadow: 0 10px 24px rgba(16, 36, 64, 0.04);
}

.meta-card {
  padding: 16px;
}

.meta-card span,
.program-pills span,
.module-step,
.catalog-module span,
.timeline-card small {
  color: var(--ink-faint);
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.meta-card strong {
  display: block;
  margin-top: 8px;
  color: var(--ink-strong);
  font-size: 1.1rem;
}

.path-hero-side {
  display: grid;
  gap: 16px;
}

.mentor-card,
.planner-card,
.evaluation-card {
  display: grid;
  gap: 12px;
  padding: 20px;
}

.evaluation-card {
  justify-items: start;
}

.planner-card h3 {
  margin: 0;
  font-size: 1.2rem;
  line-height: 1.32;
}

.planner-card p {
  margin: 0;
  color: var(--ink-soft);
  line-height: 1.78;
}

.planner-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.planner-tags span {
  display: inline-flex;
  min-height: 30px;
  align-items: center;
  padding: 0 12px;
  color: var(--ink-default);
  background: rgba(241, 246, 243, 0.98);
  border-radius: 999px;
  font-size: 0.82rem;
}

.preview-card {
  display: grid;
  gap: 8px;
  padding: 16px;
}

.preview-card.current {
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(238, 245, 240, 0.96));
}

.preview-card span {
  color: var(--brand-700);
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.preview-card strong {
  color: var(--ink-strong);
}

.preview-card p {
  margin: 0;
  color: var(--ink-soft);
  line-height: 1.7;
}

.score-ring {
  display: grid;
  width: 72px;
  height: 72px;
  place-items: center;
  color: var(--brand-700);
  background: rgba(235, 243, 238, 0.96);
  border: 6px solid rgba(82, 119, 107, 0.12);
  border-radius: 50%;
  font-size: 1.6rem;
  font-weight: 800;
}

.current-program,
.path-catalog,
.path-details {
  display: grid;
  gap: 14px;
}

.header-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.program-top {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
}

.program-pills {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.program-pills span {
  display: inline-flex;
  min-height: 34px;
  align-items: center;
  padding: 0 12px;
  color: var(--ink-default);
  background: rgba(241, 246, 243, 0.96);
  border-radius: 999px;
}

.module-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
  margin-top: 20px;
}

.module-card {
  display: grid;
  gap: 10px;
  padding: 18px;
  text-align: left;
  transition:
    transform var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-base) var(--ease-premium),
    border-color var(--motion-fast) var(--ease-standard);
}

.module-card.current,
.catalog-card.active {
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(238, 245, 240, 0.96));
}

.module-card:hover,
.catalog-card:hover {
  transform: translateY(-2px);
  border-color: rgba(82, 119, 107, 0.18);
  box-shadow: 0 16px 30px rgba(16, 36, 64, 0.07);
}

.module-card strong,
.catalog-module strong,
.timeline-head strong,
.mentor-card strong,
.side-card h4 {
  color: var(--ink-strong);
}

.catalog-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.catalog-card {
  transition:
    transform var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-base) var(--ease-premium),
    border-color var(--motion-fast) var(--ease-standard);
}

.catalog-head {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
}

.catalog-modules {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-top: 18px;
}

.catalog-module {
  display: grid;
  gap: 8px;
  padding: 16px;
}

.details-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 320px;
  gap: 18px;
}

.timeline {
  display: grid;
  gap: 14px;
}

.timeline-row {
  display: grid;
  grid-template-columns: 32px minmax(0, 1fr);
  gap: 14px;
}

.timeline-marker {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.timeline-marker span {
  display: grid;
  width: 32px;
  height: 32px;
  place-items: center;
  color: var(--ink-soft);
  background: rgba(241, 246, 243, 0.98);
  border-radius: 50%;
  font-size: 0.9rem;
  font-weight: 700;
}

.timeline-row.active .timeline-marker span {
  color: white;
  background: var(--brand-600);
}

.timeline-row.focused .timeline-marker span {
  box-shadow: 0 0 0 5px rgba(76, 139, 103, 0.16);
}

.timeline-row.done .timeline-marker span {
  color: white;
  background: var(--success-500);
}

.timeline-line {
  width: 2px;
  min-height: 34px;
  margin-top: 8px;
  background: rgba(202, 213, 208, 0.8);
}

.timeline-card {
  padding: 16px 18px;
}

.timeline-row.active .timeline-card,
.timeline-row.focused .timeline-card {
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(239, 246, 241, 0.96));
}

.timeline-head {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  align-items: center;
  margin-bottom: 8px;
}

.timeline-tags,
.resource-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}

.timeline-tags span,
.resource-list span {
  display: inline-flex;
  min-height: 30px;
  align-items: center;
  padding: 0 12px;
  color: var(--ink-default);
  background: rgba(241, 246, 243, 0.98);
  border-radius: 999px;
  font-size: 0.82rem;
}

.details-side {
  display: grid;
  gap: 16px;
}

.side-card {
  padding: 20px;
}

.side-card h4 {
  margin: 0 0 14px;
}

.dimension-list {
  display: grid;
  gap: 12px;
}

.dimension-row {
  padding: 12px 0;
}

.dimension-row-head {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 8px;
}

.dimension-row-head span {
  color: var(--ink-soft);
}

.dimension-row-head strong {
  color: var(--ink-strong);
}

.empty-card {
  display: grid;
  justify-items: center;
  gap: 12px;
  padding: 40px 20px;
  text-align: center;
}

.empty-card h3 {
  margin: 0;
}

.empty-card p {
  max-width: 38ch;
  margin: 0;
  color: var(--ink-soft);
  line-height: 1.76;
}

@media (max-width: 1180px) {
  .path-hero-grid,
  .details-grid {
    grid-template-columns: 1fr;
  }

  .module-grid,
  .catalog-grid,
  .path-hero-preview {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 900px) {
  .path-meta-grid,
  .catalog-modules,
  .path-hero-preview {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .path-hero,
  .program-card,
  .catalog-card,
  .roadmap-card,
  .side-card {
    padding: 18px;
  }

  .path-control-row,
  .program-top,
  .catalog-head,
  .header-actions {
    flex-direction: column;
    align-items: stretch;
  }

  .path-control-row :deep(.el-select),
  .path-control-row :deep(.el-button),
  .catalog-head :deep(.el-button),
  .header-actions :deep(.el-button) {
    width: 100%;
  }

  .module-grid,
  .catalog-grid {
    grid-template-columns: 1fr;
  }

  .timeline-row {
    grid-template-columns: 26px minmax(0, 1fr);
    gap: 10px;
  }

  .timeline-marker span {
    width: 26px;
    height: 26px;
    font-size: 0.82rem;
  }
}
</style>
