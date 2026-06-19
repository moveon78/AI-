<template>
  <div class="page-stack">
    <section class="path-header">
      <el-card>
        <div v-if="linkedHint" class="linked-banner">
          <el-tag type="primary" effect="plain">{{ linkedSourceLabel }}</el-tag>
          <span>{{ linkedHint }}</span>
        </div>
        <div v-if="focusedStageMeta" class="linked-banner focus-banner">
          <el-tag type="success" effect="plain">已定位阶段</el-tag>
          <span>{{ focusedStageMeta.pathTitle }} · {{ focusedStageMeta.stageName }}</span>
        </div>
        <div class="header-row">
          <div>
            <h2>个性化学习路径</h2>
            <p>基于你的画像和练习数据，AI 规划的科学学习路线</p>
          </div>
          <div class="path-controls">
            <el-select v-model="selectedSubject" placeholder="选择科目" @change="loadEvaluations">
              <el-option v-for="s in subjects" :key="s" :label="s" :value="s" />
            </el-select>
            <el-button type="primary" @click="generatePath" :loading="generating" :disabled="!selectedSubject">
              <el-icon><MagicStick /></el-icon>
              生成学习路径
            </el-button>
            <el-button @click="runEvaluation" :loading="evaluating" :disabled="!selectedSubject">
              学习评估
            </el-button>
          </div>
        </div>
      </el-card>
    </section>

    <section class="path-metrics">
      <div class="metric-tile">
        <span>已有路径</span>
        <strong>{{ paths.length }}</strong>
      </div>
      <div class="metric-tile">
        <span>当前阶段</span>
        <strong>{{ currentPath ? `${currentPath.current_stage || 1}/${stageCount || 1}` : '-' }}</strong>
      </div>
      <div class="metric-tile">
        <span>预计时长</span>
        <strong>{{ currentPath ? `${Number(currentPath.total_estimated_hours || 0).toFixed(1)}h` : '-' }}</strong>
      </div>
      <div class="metric-tile">
        <span>推荐资源</span>
        <strong>{{ resourceCount }}</strong>
      </div>
    </section>

    <!-- 路径概览 -->
    <section v-if="currentPath" class="path-layout">
      <el-card>
        <div class="overview-top">
          <div>
            <h3>{{ currentPath.title || '学习路径' }}</h3>
            <p>{{ currentPath.description || '' }}</p>
          </div>
          <div class="overview-meta">
            <el-tag type="info">预计 {{ (currentPath.total_estimated_hours || 0).toFixed(1) }} 小时</el-tag>
            <el-tag :type="currentPath.status === 'active' ? 'success' : 'info'">{{ currentPath.status === 'active' ? '进行中' : '未开始' }}</el-tag>
          </div>
        </div>

        <div class="progress-band">
          <div>
            <span>学习进度</span>
            <strong>{{ progressPercent }}%</strong>
          </div>
          <el-progress :percentage="progressPercent" :stroke-width="10" />
        </div>

        <!-- 阶段时间线 -->
        <div v-if="currentPath.stages?.length" class="stages-timeline">
          <div class="section-title compact">
            <div>
              <h4>学习阶段</h4>
              <p>优先完成当前阶段，再按依赖顺序推进。</p>
            </div>
          </div>
          <div class="timeline">
            <div
              v-for="(stage, i) in currentPath.stages"
              :key="i"
              :id="`stage-anchor-${i + 1}`"
              class="stage-node"
              :class="stageStatus(i)"
            >
              <div class="stage-marker">
                <span class="stage-num">{{ i + 1 }}</span>
                <div class="stage-line" v-if="i < currentPath.stages.length - 1"></div>
              </div>
              <div class="stage-content">
                <div class="stage-head">
                  <strong>{{ stage.name || `阶段 ${i + 1}` }}</strong>
                  <el-tag size="small" type="warning">{{ stage.estimated_hours }}h</el-tag>
                </div>
                <p v-if="stage.goals?.length" class="stage-goals">
                  目标：<template v-for="(g, gi) in stage.goals" :key="gi"><em>{{ g }}</em><template v-if="gi < stage.goals.length - 1">、</template></template>
                </p>
                <div v-if="stage.topics?.length" class="stage-tags">
                  <el-tag v-for="(t, ti) in stage.topics" :key="ti" size="small" effect="plain">{{ t }}</el-tag>
                </div>
                <div v-if="stage.resources?.length" class="stage-resources">
                  <span class="label">推荐资源：</span>
                  <span v-for="(r, ri) in stage.resources" :key="ri" class="res-link">{{ r }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div v-else class="empty-stages">
          <p>暂无阶段数据，请点击"生成学习路径"</p>
        </div>
      </el-card>

      <aside class="path-side">
        <el-card>
          <div class="side-section">
            <h4>当前聚焦</h4>
            <template v-if="displayStage">
              <strong>{{ displayStage.name || `阶段 ${displayStageIndex}` }}</strong>
              <p v-if="displayStage.goals?.length">{{ displayStage.goals[0] }}</p>
              <div class="stage-tags">
                <el-tag v-for="topic in (displayStage.topics || []).slice(0, 5)" :key="topic" size="small" effect="plain">
                  {{ topic }}
                </el-tag>
              </div>
              <p v-if="!isFocusedStageCurrent" class="focus-note">当前为图谱定位阶段，路径实际推进仍以“当前阶段”为准。</p>
              <el-button
                v-if="!isFocusedStageCurrent"
                plain
                size="small"
                @click="clearStageFocus"
              >
                返回当前阶段
              </el-button>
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
            </template>
            <el-empty v-else description="暂无当前阶段" :image-size="70" />
          </div>
        </el-card>

        <el-card>
          <div class="side-section">
            <h4>最近评估</h4>
            <template v-if="latestEvaluation">
              <div class="score-ring">{{ Number(latestEvaluation.overall_score || 0).toFixed(0) }}</div>
              <p>{{ latestEvaluation.motivational_message || latestEvaluation.specific_feedback }}</p>
              <div class="stage-tags">
                <el-tag
                  v-for="item in (latestEvaluation.weaknesses_to_address || []).slice(0, 4)"
                  :key="item"
                  type="danger"
                  size="small"
                  effect="plain"
                >
                  {{ item }}
                </el-tag>
              </div>
            </template>
            <el-empty v-else description="暂无评估报告" :image-size="70" />
          </div>
        </el-card>

        <el-card v-if="paths.length > 1">
          <div class="side-section">
            <h4>历史路径</h4>
            <button
              v-for="p in paths"
              :key="p.id"
              type="button"
              class="history-item"
              :class="{ active: currentPath?.id === p.id }"
              @click="switchPath(p)"
            >
              <strong>{{ p.title || '学习路径' }}</strong>
              <span>{{ p.subject || '综合' }} · {{ p.stages?.length || 0 }} 个阶段</span>
            </button>
          </div>
        </el-card>
      </aside>
    </section>

    <section v-if="latestEvaluation" class="evaluation-report">
      <el-card>
        <div class="section-title compact">
          <div>
            <h3>学习效果评估报告</h3>
            <p>评估结果会反向触发路径调整和后续资源推荐。</p>
          </div>
          <el-tag type="success" effect="plain">已入库</el-tag>
        </div>
        <div class="report-grid">
          <div class="dimension-list">
            <div
              v-for="(score, key) in latestEvaluation.dimensions || {}"
              :key="key"
              class="dimension-row"
            >
              <span>{{ dimensionLabel(key) }}</span>
              <el-progress :percentage="Number(score || 0)" :stroke-width="8" />
            </div>
          </div>
          <div class="markdown-body" v-html="renderMarkdown(latestEvaluation.report || latestEvaluation.specific_feedback || '')"></div>
        </div>
      </el-card>
    </section>

    <!-- 空状态 -->
    <section v-else class="empty-path">
      <el-card>
        <div class="empty-center">
          <el-icon :size="64" color="#d1d5db"><TrendCharts /></el-icon>
          <h3>还没有学习路径</h3>
          <p>选择科目后，AI 将根据你的画像和练习数据生成个性化路径</p>
          <div class="subject-actions">
            <el-button type="primary" size="large" @click="generatePath" :disabled="!selectedSubject" :loading="generating">
              开始规划
            </el-button>
          </div>
        </div>
      </el-card>
    </section>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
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
const resourceCount = computed(() => {
  return (currentPath.value?.stages || []).reduce((sum, stage) => sum + (stage.resources?.length || 0), 0)
})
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
const linkedSourceLabel = computed(() => route.query.source === 'knowledge-graph' ? '来自知识图谱' : '来自 AI 推荐')
const focusedStageMeta = computed(() => {
  if (!currentPath.value || !focusedStageIndex.value) return null
  return {
    pathTitle: currentPath.value.title || '学习路径',
    stageName: currentPath.value.stages?.[focusedStageIndex.value - 1]?.name || `阶段 ${focusedStageIndex.value}`
  }
})
const linkedHint = computed(() => {
  if (!['recommendation', 'knowledge-graph'].includes(route.query.source)) return ''
  const topic = route.query.topic ? `，优先衔接 ${route.query.topic}` : ''
  if (route.query.source === 'knowledge-graph') {
    return `已从知识图谱切换到 ${selectedSubject.value || '当前科目'} 的路径规划${topic}。`
  }
  return `已按 ${selectedSubject.value || '当前科目'} 的推荐结果切换到学习路径${topic}。`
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
        ? paths.value.find(item => String(item.id) === routedPathId) || null
        : null
      if (!currentPath.value) {
        currentPath.value = routedSubject
          ? paths.value.find(item => item.subject === routedSubject) || paths.value[0]
          : paths.value[0]
      }
      if (currentPath.value?.subject && currentPath.value.subject !== 'general' && !selectedSubject.value) {
        selectedSubject.value = currentPath.value.subject
      }
      syncStageFocus()
      await scrollToFocusedStage()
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
  try { const p = await api.getProfile(user.value.id); if (p.exists) profileData = p.profile } catch {}

  let statsData = {}
  try { statsData = await api.getPracticeStatistics(user.value.id) } catch {}

  generating.value = true
  try {
    const path = await api.planPath({
      user_id: user.value.id,
      subject: selectedSubject.value,
      profile: profileData,
      progress_data: statsData
    })
    currentPath.value = path
    ElMessage.success('学习路径已生成！')
    await Promise.all([loadPaths(), loadEvaluations()])
  } catch (e) {
    ElMessage.error('生成路径失败')
  } finally {
    generating.value = false
  }
}

async function runEvaluation() {
  if (!selectedSubject.value) return
  let profileData = null
  let statsData = {}
  try { const p = await api.getProfile(user.value.id); if (p.exists) profileData = p.profile } catch {}
  try { statsData = await api.getPracticeStatistics(user.value.id) } catch {}
  evaluating.value = true
  try {
    const result = await api.evaluateLearning({
      user_id: user.value.id,
      subject: selectedSubject.value,
      profile: profileData,
      stats: statsData
    })
    ElMessage.success(result.adjusted_path_id ? '评估完成，学习路径已自动调整' : '评估报告已生成')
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

function switchPath(p) {
  currentPath.value = p
  focusedStageIndex.value = null
  if (p.subject && p.subject !== 'general') selectedSubject.value = p.subject
  loadEvaluations()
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

  const dimensions = payload.dimensions && typeof payload.dimensions === 'object' ? payload.dimensions : {}
  const quickDimensions = payload.quick_stats?.dimensions && typeof payload.quick_stats.dimensions === 'object'
    ? payload.quick_stats.dimensions
    : {}

  const overallScore = Number(payload.overall_score ?? payload.quick_stats?.overall_score ?? 0) || 0
  const normalized = {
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

  normalized.report = buildEvaluationReport(normalized)
  return normalized
}

function buildEvaluationReport(evaluation) {
  if (!evaluation) return ''
  const strengths = evaluation.strengths?.length
    ? evaluation.strengths.map(item => `- ${item}`).join('\n')
    : '- 暂无明显优势摘要，建议继续积累练习数据。'
  const weaknesses = evaluation.weaknesses_to_address?.length
    ? evaluation.weaknesses_to_address.map(item => `- ${item}`).join('\n')
    : '- 当前暂无突出短板，可继续保持。'
  const nextFocus = evaluation.next_focus_recommendations?.length
    ? evaluation.next_focus_recommendations.map(item => `- ${item}`).join('\n')
    : '- 建议继续完成当前学习路径中的阶段任务。'
  const feedback = evaluation.specific_feedback || '系统已完成本次学习效果评估。'

  return [
    '# 学习效果评估报告',
    '',
    '## 综合得分',
    '',
    `${Number(evaluation.overall_score || 0).toFixed(0)}`,
    '',
    '## 优势',
    '',
    strengths,
    '',
    '## 待提升',
    '',
    weaknesses,
    '',
    '## 个性化反馈',
    '',
    feedback,
    '',
    '## 下一步建议',
    '',
    nextFocus
  ].join('\n')
}

function renderMarkdown(text) {
  return marked.parse(text || '')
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
.linked-banner {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 14px;
  padding: 12px 14px;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  border-radius: var(--radius);
  color: #1d4ed8;
}

.focus-banner {
  background: #f0fdf4;
  border-color: #bbf7d0;
  color: #15803d;
}

.header-row { display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap; }
.header-row h2 { margin: 0; font-size: 22px; }
.header-row p { margin: 4px 0 0; color: var(--color-muted); }
.path-controls { display: flex; gap: 10px; flex-wrap: wrap; }
.path-controls .el-select { width: 180px; }

.path-metrics {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
}

.metric-tile {
  min-height: 86px;
  padding: 16px;
  background: #ffffff;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  box-shadow: var(--shadow-soft);
}

.metric-tile span {
  display: block;
  color: var(--color-muted);
  font-size: 13px;
}

.metric-tile strong {
  display: block;
  margin-top: 8px;
  color: var(--color-text);
  font-size: 26px;
}

.path-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 18px;
}

.overview-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 20px; flex-wrap: wrap; }
.overview-top h3 { margin: 0; font-size: 18px; color: #2563eb; }
.overview-top p { margin: 4px 0 0; color: #666; }
.overview-meta { display: flex; gap: 8px; flex-shrink: 0; }

.progress-band {
  display: grid;
  gap: 10px;
  margin-top: 18px;
  padding: 14px;
  background: #f9fafb;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}

.progress-band > div {
  display: flex;
  justify-content: space-between;
  color: var(--color-muted);
  font-size: 13px;
}

.progress-band strong {
  color: var(--color-primary);
}

.stages-timeline { margin-top: 20px; }
.stages-timeline h4 { margin: 0 0 14px; }
.section-title.compact { margin-bottom: 14px; }

.timeline { display: flex; flex-direction: column; gap: 0; position: relative; padding-left: 28px; }

.stage-node { position: relative; padding-bottom: 24px; }
.stage-node:last-child { padding-bottom: 0; }

.stage-marker { position: absolute; left: -28px; display: flex; flex-direction: column; align-items: center; }
.stage-num {
  width: 28px; height: 28px; border-radius: 50%;
  background: #e5e7eb; color: #666;
  display: grid; place-items: center;
  font-size: 13px; font-weight: 700; z-index: 1;
}
.stage-node.active .stage-num { background: #2563eb; color: #fff; box-shadow: 0 0 0 5px #dbeafe; }
.stage-node.focused .stage-num { box-shadow: 0 0 0 5px rgba(34, 197, 94, 0.16); border: 2px solid #22c55e; }
.stage-node.done .stage-num { background: #16a34a; color: #fff; }

.stage-line {
  width: 2px; flex: 1; background: #e5e7eb;
  min-height: 20px;
}
.stage-node.done .stage-line { background: #86efac; }

.stage-content { background: #f9fafb; border: 1px solid var(--color-border); border-radius: 10px; padding: 14px 18px; }
.stage-node.active .stage-content { background: #eff6ff; border-color: #bfdbfe; }
.stage-node.focused .stage-content { background: #f0fdf4; border-color: #86efac; }
.stage-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
.stage-head strong { font-size: 15px; }
.stage-goals { margin: 6px 0; font-size: 13px; color: #555; }
.stage-goals em { color: #2563eb; font-style: normal; }
.stage-tags, .stage-resources { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; align-items: center; }
.stage-resources .label { font-size: 12px; color: var(--color-muted); }
.res-link { font-size: 13px; color: #2563eb; cursor: pointer; }

.path-side {
  display: grid;
  gap: 14px;
  align-content: start;
}

.side-section h4 {
  margin: 0 0 12px;
}

.side-section > strong {
  display: block;
  margin-bottom: 8px;
}

.side-section p {
  margin: 0 0 12px;
  color: var(--color-muted);
  line-height: 1.7;
}

.focus-note {
  margin: 10px 0 12px;
  color: #15803d;
  font-size: 12px;
}
.score-ring {
  width: 72px;
  height: 72px;
  display: grid;
  place-items: center;
  margin-bottom: 12px;
  border-radius: 50%;
  background: #eff6ff;
  border: 6px solid #bfdbfe;
  color: #1d4ed8;
  font-size: 24px;
  font-weight: 800;
}
.evaluation-report {
  margin-top: 18px;
}
.report-grid {
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr);
  gap: 20px;
}
.dimension-list {
  display: grid;
  gap: 12px;
  align-content: start;
}
.dimension-row {
  padding: 12px;
  background: #f9fafb;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}
.dimension-row span {
  display: block;
  margin-bottom: 8px;
  color: var(--color-muted);
  font-size: 13px;
}
.markdown-body {
  line-height: 1.8;
}
.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3) {
  margin-top: 0;
}
.markdown-body :deep(ul) {
  padding-left: 20px;
}

.empty-path .empty-center { text-align: center; padding: 40px 20px; }
.empty-path h3 { margin: 16px 0 8px; }
.empty-path p { color: var(--color-muted); margin-bottom: 24px; }
.subject-actions { display: flex; justify-content: center; }
.history-item {
  display: block;
  width: 100%;
  padding: 10px 12px;
  margin-top: 8px;
  text-align: left;
  background: #f9fafb;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  cursor: pointer;
  transition: all 0.2s;
}
.history-item:hover,
.history-item.active { border-color: #2563eb; background: #eff6ff; }
.history-item span { display: block; font-size: 12px; color: var(--color-muted); margin-top: 4px; }

@media (max-width: 980px) {
  .path-layout,
  .path-metrics,
  .report-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .overview-top { flex-direction: column; }
  .path-controls { flex-direction: column; align-items: stretch; width: 100%; }
  .path-controls .el-select,
  .path-controls .el-button { width: 100%; }
}
</style>
