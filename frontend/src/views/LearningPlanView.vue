<template>
  <div class="learn bits-ready" v-loading="loading">
    <!-- No path -->
    <section v-if="!loading && !currentPath" class="card empty">
      <h2>选择科目，开始学习</h2>
      <div class="empty-row">
        <el-select v-model="selectedSubject" placeholder="科目" size="large" style="min-width: 180px">
          <el-option v-for="s in subjects" :key="s" :label="s" :value="s" />
        </el-select>
        <StarBorder
          tag="button"
          type="button"
          :disabled="!selectedSubject || generating"
          @click="generatePath"
        >
          {{ generating ? '创建中…' : '开始' }}
        </StarBorder>
      </div>
    </section>

    <template v-else-if="currentPath">
      <!-- Compact top: path + stage stepper (real navigation) -->
      <header class="topbar card">
        <div class="topbar-left">
          <strong class="path-name">{{ currentPath.title || selectedSubject || '学习' }}</strong>
          <span class="path-meta">
            {{ currentStageIndex }}/{{ normalizedStages.length }} ·
            <CountUp :value="progressPercent" suffix="%" />
          </span>
        </div>
        <div class="stage-stepper" role="tablist" aria-label="阶段">
          <button
            v-for="stage in normalizedStages"
            :key="stage.id"
            type="button"
            role="tab"
            class="step"
            :class="[
              stage.state,
              { selected: stage.index === selectedStageIndex, locked: stage.locked }
            ]"
            :aria-selected="stage.index === selectedStageIndex"
            :aria-disabled="stage.locked"
            :disabled="stage.locked"
            :title="stage.locked ? '完成当前阶段后解锁' : stage.name"
            @click="selectStage(stage.index)"
          >
            <i>{{ stage.state === 'completed' ? '✓' : stage.index }}</i>
            <span>{{ stage.name }}</span>
          </button>
        </div>
      </header>

      <!-- Focus board: everything actionable above the fold -->
      <section class="focus card" v-loading="progressLoading || preparing">
        <div class="focus-head">
          <div>
            <span class="state-pill" :class="selectedStageStateClass">{{ selectedStageStateLabel }}</span>
            <h1>{{ selectedStageLabel }}</h1>
            <p class="goal-line">{{ shortGoal }}</p>
          </div>
          <div class="focus-score" aria-label="阶段完成度">
            <strong><CountUp :value="stageProgress?.percent ?? 0" suffix="%" /></strong>
            <span>完成</span>
          </div>
        </div>

        <div v-if="masteryObjectives.length" class="objective-grid">
          <article
            v-for="objective in masteryObjectives"
            :key="objective.objective_id"
            :class="masteryStateMeta(objective.state).tone"
          >
            <div>
              <strong>{{ objective.title }}</strong>
              <span v-if="objective.is_prerequisite">关键前置</span>
              <span v-else>拓展目标</span>
            </div>
            <em>{{ masteryStateMeta(objective.state).label }}</em>
            <p>{{ masteryStateMeta(objective.state).description }}</p>
          </article>
        </div>

        <!-- Topics as status chips -->
        <div v-if="lectureTopics.length" class="topics">
          <button
            v-for="topic in lectureTopics"
            :key="topic"
            type="button"
            class="topic"
            :class="{
              covered: coveredTopics.includes(topic),
              missing: missingTopics.includes(topic)
            }"
            @click="openStageResources(topic)"
          >
            {{ topic }}
          </button>
        </div>

        <!-- Checklist compact -->
        <ul class="checks">
          <li v-for="item in checklist" :key="item.key" :class="{ done: item.done }">
            <span class="mark">{{ item.done ? '✓' : '' }}</span>
            <div class="check-main">
              <strong>{{ item.label }}</strong>
              <div class="bar">
                <i :style="{ width: `${meterPercent(item)}%` }"></i>
              </div>
            </div>
            <em>
              {{ item.current }}/{{ item.required }}{{ item.unit || '' }}
              <template v-if="item.key === 'practice' && item.accuracy != null">
                · {{ item.accuracy }}%
              </template>
            </em>
          </li>
        </ul>

        <!-- Lectures ready to open (real objects) -->
        <div v-if="stageResources.length" class="lectures">
          <div class="lectures-label">讲义</div>
          <button
            v-for="res in stageResources"
            :key="res.id"
            type="button"
            class="lecture-row"
            @click="openResourceById(res)"
          >
            <span class="lecture-status" :class="res.learning_status">
              {{ resourceEvidenceLabel(res) }}
            </span>
            <strong>{{ res.title || res.topic || '讲义' }}</strong>
            <em>›</em>
          </button>
        </div>
        <div v-else class="lecture-preparation" :class="{ failed: preparationError }">
          <strong>
            {{ preparing ? `系统正在自动准备 ${plannedLectureCount} 份讲义…` : `系统已智能规划 ${plannedLectureCount} 份讲义` }}
          </strong>
          <span v-if="preparing">生成完成后会直接显示在这里，无需手动操作</span>
          <span v-else-if="preparationError">{{ preparationError }}</span>
          <span v-else>正在等待自动准备任务</span>
          <button
            v-if="preparationError"
            type="button"
            class="btn-secondary"
            @click="ensurePrepared(selectedStageIndex, { force: true })"
          >
            重试自动准备
          </button>
        </div>

        <!-- Single primary + secondary actions -->
        <div class="actions">
          <button
            type="button"
            class="btn-primary lg"
            :disabled="primaryBusy"
            @click="doPrimaryAction"
          >
            {{ primaryLabel }}
          </button>
          <button type="button" class="btn-secondary" @click="openPractice">自由练习</button>
          <button
            v-if="canCompleteStage && selectedStage?.state === 'current'"
            type="button"
            class="btn-secondary"
            :disabled="completing"
            @click="finishStage"
          >
            {{ completing ? '提交中…' : '完成阶段' }}
          </button>
          <button
            v-if="selectedStage?.state !== 'current'"
            type="button"
            class="btn-text"
            @click="selectStage(currentStageIndex)"
          >
            回到进行中
          </button>
        </div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'
import {
  buildResourceRoute,
  buildPracticeRoute,
  planLearningPathForUser
} from '../utils/learningContext'
import {
  canAccessStage,
  normalizeAccessibleStageIndex,
  shouldAutoPrepareStage,
  shouldPrepareStage
} from '../utils/stageAccess.mjs'
import { CountUp, StarBorder } from '../components/bits'
import {
  buildMasteryAssessmentRoute,
  deriveMasteryPrimaryAction,
  masteryStateMeta,
  pickNextLecture,
  resourceEvidenceLabel,
  sortLecturesForStage
} from '../utils/mastery.mjs'

const route = useRoute()
const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const paths = ref([])
const selectedStageIndex = ref(1)
const subjects = ref([])
const selectedSubject = ref('')
const loading = ref(true)
const generating = ref(false)
const progressLoading = ref(false)
const preparing = ref(false)
const preparationError = ref('')
const completing = ref(false)
const stageProgress = ref(null)
const preparedStages = ref(new Set())
const routeSyncReady = ref(false)
const correctingStageRoute = ref(false)

const currentPath = computed(() => {
  const pathId = typeof route.query.path_id === 'string' ? route.query.path_id : ''
  const subject = typeof route.query.subject === 'string' ? route.query.subject : selectedSubject.value
  if (pathId) {
    return paths.value.find((p) => String(p.id) === pathId) || paths.value[0] || null
  }
  if (subject) {
    return paths.value.find((p) => p.subject === subject) || paths.value[0] || null
  }
  return paths.value[0] || null
})

const currentStageIndex = computed(() => Math.max(Number(currentPath.value?.current_stage || 1), 1))
const rawStages = computed(() => currentPath.value?.stages || [])
const progressPercent = computed(() => {
  const total = rawStages.value.length || 1
  return currentPath.value ? Math.round((Math.min(currentStageIndex.value, total) / total) * 100) : 0
})

const normalizedStages = computed(() =>
  rawStages.value.map((stage, index) => {
    const stageIndex = index + 1
    const state =
      stageIndex < currentStageIndex.value
        ? 'completed'
        : stageIndex === currentStageIndex.value
          ? 'current'
          : 'pending'
    return {
      id: stage.id || `${stageIndex}-${stage.name || 'stage'}`,
      index: stageIndex,
      state,
      locked: !canAccessStage(stageIndex, currentStageIndex.value),
      name: stage.name || `阶段 ${stageIndex}`,
      topics: stage.topics || [],
      goals: stage.goals || [],
      completion: stage.completion || null
    }
  })
)

const currentStage = computed(
  () => normalizedStages.value.find((s) => s.index === currentStageIndex.value) || normalizedStages.value[0] || null
)
const selectedStage = computed(
  () => normalizedStages.value.find((s) => s.index === selectedStageIndex.value) || currentStage.value
)
const selectedStageLabel = computed(() => selectedStage.value?.name || '—')
const selectedStageStateLabel = computed(() => {
  if (selectedStage.value?.state === 'completed') return '已完成'
  if (selectedStage.value?.state === 'current') return '进行中'
  return '未开始'
})
const selectedStageStateClass = computed(() => selectedStage.value?.state || 'pending')

const shortGoal = computed(() => {
  const goal = selectedStage.value?.goals?.[0]
  if (goal && goal.length < 48) return goal
  const topics = selectedStage.value?.topics || []
  if (topics.length) return topics.slice(0, 3).join(' · ')
  return stageProgress.value?.completion?.summary || ''
})

const checklist = computed(() => stageProgress.value?.checklist || [])
const lectureTopics = computed(
  () =>
    stageProgress.value?.completion?.lecture_topics ||
    selectedStage.value?.completion?.lecture_topics ||
    selectedStage.value?.topics ||
    []
)
const coveredTopics = computed(() => checklist.value.find((c) => c.key === 'topics')?.covered || [])
const missingTopics = computed(() => checklist.value.find((c) => c.key === 'topics')?.missing || [])
const canCompleteStage = computed(() => Boolean(stageProgress.value?.can_complete))
const stageResources = computed(() => sortLecturesForStage(stageProgress.value?.resources || []))
const plannedLectureCount = computed(() => Math.max(
  3,
  Number(
    stageProgress.value?.lecture_plan?.planned_count ||
      stageProgress.value?.completion?.required_lectures ||
      selectedStage.value?.completion?.required_lectures ||
      masteryObjectives.value.length ||
      3
  )
))
const masteryObjectives = computed(() => stageProgress.value?.objectives || [])

const primaryAction = computed(() => {
  const action = deriveMasteryPrimaryAction(stageProgress.value)
  if (action.type === 'learn' && preparing.value) return { ...action, label: '准备讲义中…' }
  return action
})
const primaryLabel = computed(() => primaryAction.value.label)
const primaryBusy = computed(() => preparing.value || completing.value)

onMounted(async () => {
  loading.value = true
  try {
    await loadSubjects()
    await loadPaths()
    await syncStageFromQuery()
    await loadStageProgress({ autoPrepare: true })
  } finally {
    routeSyncReady.value = true
    loading.value = false
  }
})

watch(
  () => [route.query.stage_index, route.query.path_id, route.query.subject],
  async () => {
    if (!routeSyncReady.value || correctingStageRoute.value) return
    await syncStageFromQuery()
    await loadStageProgress({ autoPrepare: true })
  }
)

async function syncStageFromQuery() {
  const stageQ = Number(route.query.stage_index)
  const accessibleStage = normalizeAccessibleStageIndex(
    stageQ,
    currentStageIndex.value,
    normalizedStages.value.length
  )
  selectedStageIndex.value = accessibleStage
  if (currentPath.value?.subject) {
    selectedSubject.value = currentPath.value.subject
  }
  if (stageQ >= 1 && stageQ !== accessibleStage && currentPath.value) {
    correctingStageRoute.value = true
    try {
      await router.replace({
        path: '/learn',
        query: {
          ...route.query,
          path_id: String(currentPath.value.id || ''),
          subject: currentPath.value.subject || selectedSubject.value || '',
          stage_index: String(accessibleStage),
          source: 'learn'
        }
      })
    } finally {
      correctingStageRoute.value = false
    }
  }
}

async function loadSubjects() {
  try {
    const data = await api.getSubjects()
    subjects.value = data.subjects || []
    if (!selectedSubject.value && subjects.value.length) {
      selectedSubject.value = subjects.value.includes('Python') ? 'Python' : subjects.value[0]
    }
  } catch {
    subjects.value = ['Python', '数学', '英语', '物理', '化学', '数据结构']
    selectedSubject.value = 'Python'
  }
}

async function loadPaths() {
  try {
    const data = await api.getPaths(user.value.id)
    paths.value = data.paths || []
    if (currentPath.value?.subject) {
      selectedSubject.value = currentPath.value.subject
    }
  } catch (error) {
    console.error(error)
  }
}

async function generatePath() {
  if (!selectedSubject.value) return
  generating.value = true
  try {
    await planLearningPathForUser(api, user.value.id, selectedSubject.value)
    preparedStages.value = new Set()
    await loadPaths()
    selectedStageIndex.value = currentStageIndex.value
    await loadStageProgress({ autoPrepare: true })
    ElMessage.success('已准备好学习路径')
  } catch (error) {
    console.error(error)
    ElMessage.error('创建失败')
  } finally {
    generating.value = false
  }
}

function selectStage(index) {
  if (!canAccessStage(index, currentStageIndex.value)) return
  if (index === selectedStageIndex.value) {
    // Already focused — give real feedback via primary action
    doPrimaryAction()
    return
  }
  if (currentPath.value) {
    router.replace({
      path: '/learn',
      query: {
        path_id: String(currentPath.value.id || ''),
        subject: currentPath.value.subject || selectedSubject.value || '',
        stage_index: String(index),
        source: 'learn'
      }
    })
  }
}

async function loadStageProgress({ autoPrepare = false } = {}) {
  if (
    !currentPath.value?.id ||
    !selectedStageIndex.value ||
    !canAccessStage(selectedStageIndex.value, currentStageIndex.value)
  ) {
    stageProgress.value = null
    return
  }
  progressLoading.value = true
  try {
    stageProgress.value = await api.getStageProgress(
      currentPath.value.id,
      selectedStageIndex.value,
      user.value.id
    )
  } catch (error) {
    console.error(error)
    buildLocalFallback()
  } finally {
    progressLoading.value = false
  }

  if (autoPrepare && shouldAutoPrepareStage(
    stageProgress.value,
    selectedStageIndex.value,
    currentStageIndex.value
  )) {
    await ensurePrepared(selectedStageIndex.value)
  }
}

function buildLocalFallback() {
  const stage = selectedStage.value
  if (!stage?.completion) {
    stageProgress.value = null
    return
  }
  stageProgress.value = {
    percent: 0,
    can_complete: false,
    completion: stage.completion,
    checklist: [
      {
        key: 'lectures',
        label: '讲义',
        detail: '',
        required: stage.completion.required_lectures,
        current: 0,
        done: false,
        unit: '份'
      },
      {
        key: 'topics',
        label: '知识点',
        detail: '',
        required: stage.completion.lecture_topics?.length || 0,
        current: 0,
        done: false,
        unit: '个',
        covered: [],
        missing: stage.completion.lecture_topics || []
      },
      {
        key: 'practice',
        label: '练习',
        detail: '',
        required: stage.completion.required_practice,
        current: 0,
        done: false,
        unit: '题',
        accuracy: 0,
        accuracy_required: Math.round((stage.completion.min_accuracy || 0.65) * 100)
      }
    ],
    resources: [],
    lecture_plan: {
      planned_count: Math.max(3, Number(stage.completion.required_lectures || 3)),
      ready_count: 0,
      status: 'pending'
    },
    next_action: { type: 'learn', label: '开始学习', topic: stage.completion.lecture_topics?.[0] }
  }
}

async function ensurePrepared(stageIndex, { quiet = false, force = false } = {}) {
  if (!currentPath.value?.id) return
  if (!shouldPrepareStage(stageIndex, currentStageIndex.value)) return
  const key = `${currentPath.value.id}:${stageIndex}`
  if (!force && preparedStages.value.has(key)) return true

  // Only prepare if we know there are missing topics or no resources
  let progress = stageProgress.value
  if (stageIndex !== selectedStageIndex.value || !progress) {
    try {
      progress = await api.getStageProgress(currentPath.value.id, stageIndex, user.value.id)
    } catch {
      return
    }
  }
  if (!shouldAutoPrepareStage(progress, stageIndex, currentStageIndex.value)) {
    preparedStages.value = new Set([...preparedStages.value, key])
    return true
  }

  preparationError.value = ''
  if (!quiet) preparing.value = true
  try {
    const result = await api.prepareStagePack(currentPath.value.id, stageIndex, {
      user_id: user.value.id
    })
    if (stageIndex === selectedStageIndex.value) {
      stageProgress.value = result
    }
    const isReady = !shouldAutoPrepareStage(result, stageIndex, currentStageIndex.value)
    if (isReady) preparedStages.value = new Set([...preparedStages.value, key])
    return isReady
  } catch (error) {
    console.error(error)
    preparationError.value = error?.response?.data?.detail || '自动准备讲义失败，请稍后重试'
    if (!quiet) ElMessage.error('自动准备讲义失败')
    return false
  } finally {
    if (!quiet) preparing.value = false
  }
}

function meterPercent(item) {
  if (!item?.required) return 0
  return Math.min(100, Math.round((Number(item.current || 0) / Number(item.required)) * 100))
}

function doPrimaryAction() {
  const type = primaryAction.value.type
  if (type === 'complete') {
    finishStage()
    return
  }
  if (type === 'practice') {
    openPractice()
    return
  }
  if (['diagnostic', 'stage_gate', 'review'].includes(type)) {
    openMasteryAssessment(type === 'review' ? 'delayed_review' : type)
    return
  }
  startStageLearning()
}

function openMasteryAssessment(assessmentType, resourceId = null) {
  if (!currentPath.value?.id) return
  router.push(buildMasteryAssessmentRoute({
    pathId: currentPath.value.id,
    stageIndex: selectedStageIndex.value,
    assessmentType,
    resourceId,
    subject: currentPath.value.subject || '',
    stageName: selectedStage.value?.name || ''
  }))
}

async function finishStage() {
  if (!currentPath.value?.id) return
  if (!canCompleteStage.value) {
    ElMessage.warning('先完成清单里的讲义和练习')
    return
  }
  completing.value = true
  try {
    const result = await api.completeStage(currentPath.value.id, selectedStageIndex.value, {
      user_id: user.value.id
    })
    if (!result.ok) {
      stageProgress.value = result.progress || stageProgress.value
      ElMessage.warning(result.message || '尚未达标')
      return
    }
    ElMessage.success(result.message || '阶段已完成')
    preparedStages.value = new Set([...preparedStages.value])
    await loadPaths()
    selectedStageIndex.value = result.current_stage || currentStageIndex.value
    await loadStageProgress({ autoPrepare: true })
  } catch (error) {
    console.error(error)
    ElMessage.error('无法完成阶段')
  } finally {
    completing.value = false
  }
}

function openStageResources(topic) {
  if (!currentPath.value) {
    router.push('/resources')
    return
  }
  router.push(
    buildResourceRoute({
      source: 'learning-plan',
      subject: currentPath.value.subject || '',
      topic: topic || lectureTopics.value[0] || selectedStage.value?.name || '',
      stageName: selectedStage.value?.name || '',
      pathId: currentPath.value.id || '',
      stageIndex: selectedStageIndex.value,
      pathTitle: currentPath.value.title || '',
      type: '',
      autoGenerate: false
    })
  )
}

function openResourceById(res) {
  if (res?.id) {
    router.push({
      path: '/resources',
      query: {
        source: 'learning-plan',
        subject: currentPath.value?.subject || '',
        topic: res.topic || '',
        stage_name: selectedStage.value?.name || '',
        path_id: String(currentPath.value?.id || ''),
        stage_index: String(selectedStageIndex.value || ''),
        resource_id: String(res.id)
      }
    })
    return
  }
  openStageResources(res?.topic)
}

function openPractice() {
  const topic =
    primaryAction.value.topic ||
    stageProgress.value?.next_action?.topic ||
    selectedStage.value?.topics?.[0] ||
    selectedStage.value?.name ||
    ''
  router.push(
    buildPracticeRoute({
      source: 'learning-plan',
      subject: currentPath.value?.subject || '',
      topic,
      stageName: selectedStage.value?.name || '',
      mode: 'stage'
    })
  )
}

async function startStageLearning() {
  const topic =
    missingTopics.value[0] ||
    lectureTopics.value[0] ||
    selectedStage.value?.topics?.[0] ||
    selectedStage.value?.name
  const nextLecture = pickNextLecture(stageResources.value)
  if (nextLecture) {
    openResourceById(nextLecture)
    return
  }
  if (stageResources.value.length) {
    openResourceById(stageResources.value[0])
    return
  }
  const ready = await ensurePrepared(selectedStageIndex.value, { force: true })
  if (!ready) return
  const generated = pickNextLecture(stageResources.value) || stageResources.value[0]
  if (generated) openResourceById(generated)
}
</script>

<style scoped>
.learn {
  display: grid;
  gap: 14px;
  max-width: 820px;
}

.card {
  border-radius: 18px;
  border: 0.5px solid var(--glass-stroke-soft, rgba(16, 32, 24, 0.08));
  background: var(--glass-inset, rgba(255, 255, 255, 0.42));
  box-shadow: var(--glass-highlight-soft, inset 0 1px 0 rgba(255, 255, 255, 0.65));
  backdrop-filter: none;
  -webkit-backdrop-filter: none;
}

.empty {
  padding: 36px 28px;
}

.empty h2 {
  margin: 0 0 18px;
  font-size: 1.35rem;
  letter-spacing: -0.03em;
  color: var(--ink-strong);
}

.empty-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
}

/* Top bar + stepper */
.topbar {
  padding: 14px 16px 12px;
  display: grid;
  gap: 12px;
}

.topbar-left {
  display: flex;
  align-items: baseline;
  gap: 10px;
  min-width: 0;
}

.path-name {
  font-size: 0.95rem;
  color: var(--ink-strong);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.path-meta {
  flex-shrink: 0;
  font-size: 0.75rem;
  color: var(--ink-faint);
  font-variant-numeric: tabular-nums;
}

.stage-stepper {
  display: flex;
  gap: 6px;
  overflow-x: auto;
  padding-bottom: 2px;
  scrollbar-width: thin;
}

.step {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  flex: 0 0 auto;
  max-width: 160px;
  min-height: 34px;
  padding: 0 10px 0 6px;
  border-radius: 999px;
  border: 1px solid var(--line-default);
  background: var(--surface-chip);
  color: var(--ink-soft);
  cursor: pointer;
  transition:
    background 140ms ease,
    border-color 140ms ease,
    color 140ms ease,
    box-shadow 140ms ease;
}

.step i {
  display: grid;
  width: 22px;
  height: 22px;
  place-items: center;
  border-radius: 50%;
  background: var(--surface-muted);
  font-style: normal;
  font-size: 0.72rem;
  font-weight: 700;
}

.step span {
  font-size: 0.78rem;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.step:hover {
  border-color: rgba(var(--brand-rgb), 0.25);
  color: var(--ink-strong);
}

.step:disabled,
.step.locked {
  cursor: not-allowed;
  opacity: 0.42;
}

.step:disabled:hover,
.step.locked:hover {
  border-color: var(--line-default);
  color: var(--ink-soft);
  box-shadow: none;
}

.step.selected {
  border-color: rgba(var(--brand-rgb), 0.4);
  background: rgba(var(--brand-rgb), 0.08);
  color: var(--ink-strong);
  box-shadow: 0 0 0 3px rgba(var(--brand-rgb), 0.08);
}

.step.current:not(.selected) {
  border-color: rgba(var(--brand-rgb), 0.22);
}

.step.completed i {
  background: var(--success-soft);
  color: var(--success-500);
}

.step.selected i {
  background: var(--brand-600);
  color: var(--brand-on, #faf7f2);
}

/* Focus board */
.focus {
  padding: 22px 22px 20px;
  display: grid;
  gap: 16px;
}

.focus-head {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
}

.state-pill {
  display: inline-flex;
  padding: 3px 8px;
  border-radius: 999px;
  font-size: 0.7rem;
  font-weight: 700;
  background: var(--surface-muted);
  color: var(--ink-soft);
}

.state-pill.current {
  background: rgba(var(--brand-rgb), 0.1);
  color: var(--brand-600);
}

.state-pill.completed {
  background: var(--success-soft);
  color: var(--success-500);
}

.focus-head h1 {
  margin: 8px 0 0;
  font-size: 1.45rem;
  letter-spacing: -0.03em;
  color: var(--ink-strong);
  line-height: 1.25;
}

.goal-line {
  margin: 8px 0 0;
  font-size: 0.9rem;
  color: var(--ink-soft);
  line-height: 1.5;
  max-width: 42ch;
}

.focus-score {
  text-align: right;
  flex-shrink: 0;
}

.focus-score strong {
  display: block;
  font-size: 1.6rem;
  font-variant-numeric: tabular-nums;
  color: var(--ink-strong);
  letter-spacing: -0.03em;
}

.focus-score span {
  font-size: 0.72rem;
  color: var(--ink-faint);
}

.topics {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.topic {
  border: 0;
  border-radius: 999px;
  padding: 6px 11px;
  font-size: 0.78rem;
  font-weight: 600;
  cursor: pointer;
  background: var(--surface-muted);
  color: var(--ink-soft);
}

.topic.covered {
  background: var(--success-soft);
  color: var(--success-500);
}

.topic.missing {
  background: var(--warning-soft);
  color: var(--warning-500);
}

.topic:hover {
  filter: brightness(0.97);
}

.checks {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 8px;
}

.objective-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 9px;
}

.objective-grid article {
  padding: 12px;
  border: 1px solid var(--line-default);
  border-radius: 13px;
  background: var(--surface-raised);
}

.objective-grid article > div {
  display: flex;
  justify-content: space-between;
  gap: 8px;
}

.objective-grid strong { color: var(--ink-strong); font-size: .84rem; }
.objective-grid span, .objective-grid p { color: var(--ink-faint); font-size: .7rem; }
.objective-grid p { margin: 5px 0 0; }
.objective-grid em { display: inline-block; margin-top: 8px; font-style: normal; font-size: .74rem; font-weight: 700; }
.objective-grid article.success { border-color: rgba(45, 135, 88, .25); background: rgba(45, 135, 88, .06); }
.objective-grid article.success em { color: var(--success-500); }
.objective-grid article.danger { border-color: rgba(190, 70, 70, .25); background: rgba(190, 70, 70, .06); }
.objective-grid article.danger em { color: var(--danger-500); }
.objective-grid article.warning em { color: var(--warning-500); }

.checks li {
  display: grid;
  grid-template-columns: 24px 1fr auto;
  gap: 10px;
  align-items: center;
  padding: 10px 12px;
  border-radius: 12px;
  border: 1px solid var(--line-soft);
  background: var(--surface-chip);
}

.checks li.done {
  border-color: rgba(61, 107, 79, 0.22);
  background: rgba(61, 107, 79, 0.06);
}

.mark {
  width: 24px;
  height: 24px;
  border-radius: 7px;
  display: grid;
  place-items: center;
  background: var(--surface-muted);
  color: var(--success-500);
  font-size: 0.75rem;
  font-weight: 700;
}

.checks li.done .mark {
  background: var(--success-soft);
}

.check-main strong {
  display: block;
  font-size: 0.84rem;
  color: var(--ink-strong);
  margin-bottom: 4px;
}

.bar {
  height: 5px;
  border-radius: 99px;
  background: var(--track-bg);
  overflow: hidden;
}

.bar i {
  display: block;
  height: 100%;
  background: linear-gradient(90deg, var(--brand-500), var(--brand-600));
}

.checks em {
  font-style: normal;
  font-size: 0.75rem;
  color: var(--ink-soft);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.lectures {
  display: grid;
  gap: 6px;
}

.lectures-label {
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  color: var(--ink-faint);
  text-transform: uppercase;
}

.lecture-row {
  display: grid;
  grid-template-columns: auto 1fr auto;
  gap: 10px;
  align-items: center;
  width: 100%;
  text-align: left;
  padding: 11px 12px;
  border-radius: 12px;
  border: 1px solid var(--line-soft);
  background: var(--surface-raised);
  cursor: pointer;
  transition: border-color 140ms ease, background 140ms ease;
}

.lecture-row:hover {
  border-color: rgba(var(--brand-rgb), 0.28);
  background: rgba(var(--brand-rgb), 0.04);
}

.lecture-status {
  font-size: 0.68rem;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 999px;
  background: var(--warning-soft);
  color: var(--warning-500);
}

.lecture-status.completed {
  background: var(--success-soft);
  color: var(--success-500);
}

.lecture-row strong {
  font-size: 0.88rem;
  color: var(--ink-strong);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.lecture-row em {
  font-style: normal;
  color: var(--ink-faint);
}

.lectures-empty {
  font-size: 0.85rem;
  color: var(--ink-faint);
  padding: 4px 0;
}

.lecture-preparation {
  display: grid;
  gap: 6px;
  padding: 14px 16px;
  border: 1px dashed var(--line-default);
  border-radius: 12px;
  color: var(--ink-soft);
  background: var(--surface-chip);
}

.lecture-preparation strong {
  color: var(--ink-strong);
}

.lecture-preparation span {
  font-size: 0.8rem;
}

.lecture-preparation.failed {
  border-color: rgba(185, 73, 60, 0.28);
}

.lecture-preparation .btn-secondary {
  justify-self: start;
  margin-top: 4px;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  padding-top: 4px;
}

.btn-primary,
.btn-secondary,
.btn-text {
  border: 0;
  border-radius: 10px;
  min-height: 42px;
  padding: 0 16px;
  font-weight: 600;
  font-size: 0.9rem;
  cursor: pointer;
}

.btn-primary {
  background: linear-gradient(180deg, var(--brand-500), var(--brand-600));
  color: var(--brand-on, #faf7f2);
  box-shadow: 0 2px 10px rgba(var(--brand-rgb), 0.2);
}

.btn-primary.lg {
  min-width: 148px;
}

.btn-primary:disabled {
  opacity: 0.55;
  cursor: not-allowed;
  box-shadow: none;
}

.btn-secondary {
  background: var(--surface-raised);
  border: 1px solid var(--line-default);
  color: var(--ink-default);
}

.btn-text {
  background: transparent;
  color: var(--brand-600);
  min-height: 36px;
}

@media (max-width: 640px) {
  .focus {
    padding: 18px 16px;
  }
  .focus-head h1 {
    font-size: 1.25rem;
  }
  .step span {
    max-width: 72px;
  }
  .actions {
    flex-direction: column;
    align-items: stretch;
  }
  .btn-primary.lg {
    width: 100%;
  }
}
</style>
