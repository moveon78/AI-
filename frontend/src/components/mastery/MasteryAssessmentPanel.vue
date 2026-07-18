<template>
  <section class="assessment-shell">
    <header class="assessment-head">
      <button type="button" class="btn-text" @click="backToStage">← 返回学习阶段</button>
      <div>
        <span>{{ meta.title }}</span>
        <h1>{{ stageName || meta.title }}</h1>
        <p>{{ meta.description }}</p>
      </div>
      <strong v-if="attempt">第 {{ attempt.attempt_number }} 次</strong>
    </header>

    <div v-if="loading" class="assessment-state" v-loading="true">正在准备有效题目…</div>
    <div v-else-if="error" class="assessment-state error">
      <strong>暂时无法开始测验</strong>
      <p>{{ error }}</p>
      <button type="button" class="btn-primary" @click="start">重试</button>
    </div>

    <template v-else-if="result">
      <section class="result-card" :class="{ passed: result.passed }">
        <div>
          <span>{{ result.passed ? '本次达标' : '需要回补' }}</span>
          <strong>{{ result.score_percent }}%</strong>
          <p>{{ result.correct }}/{{ result.total }} 题正确</p>
        </div>
        <p v-if="result.remediation_message">{{ result.remediation_message }}</p>
      </section>

      <div class="objective-results">
        <article v-for="(item, key) in result.objective_results" :key="key">
          <div>
            <strong>{{ item.title }}</strong>
            <span>{{ item.is_prerequisite ? '关键前置' : '拓展目标' }}</span>
          </div>
          <em :class="item.state">{{ masteryStateMeta(item.state).label }} · {{ item.accuracy }}%</em>
        </article>
      </div>

      <div class="feedback-list">
        <article v-for="(item, index) in result.answer_feedback" :key="item.question_id">
          <div class="feedback-title">
            <strong>第 {{ index + 1 }} 题</strong>
            <span :class="item.is_correct ? 'correct' : 'wrong'">
              {{ item.is_correct ? '回答正确' : `正确答案：${item.correct_answer}` }}
            </span>
          </div>
          <p>{{ item.explanation || '本题暂无补充解析。' }}</p>
        </article>
      </div>

      <div class="result-actions">
        <button
          v-if="primaryNextLabel"
          type="button"
          class="btn-primary"
          @click="followNextStep"
        >
          {{ primaryNextLabel }}
        </button>
        <button v-if="!result.passed" type="button" class="btn-secondary" @click="retry">
          换一组题再试
        </button>
        <button type="button" class="btn-secondary" @click="backToStage">返回阶段页</button>
      </div>
    </template>

    <form v-else-if="attempt" class="question-list" @submit.prevent="submit">
      <article v-for="(question, index) in attempt.questions" :key="question.id" class="question-card">
        <div class="question-kicker">
          <span>第 {{ index + 1 }} 题</span>
          <em>{{ question.objective_title }}</em>
        </div>
        <h2>{{ question.content }}</h2>
        <el-radio-group
          v-if="question.options?.length"
          v-model="answers[question.id].answer"
          class="option-list"
        >
          <el-radio
            v-for="(option, optionIndex) in question.options"
            :key="optionIndex"
            :value="String.fromCharCode(65 + optionIndex)"
            border
          >
            {{ option }}
          </el-radio>
        </el-radio-group>
        <el-input
          v-else
          v-model="answers[question.id].answer"
          placeholder="请输入答案"
          size="large"
        />
        <div class="confidence-row">
          <span>你对这个答案的信心：</span>
          <button
            v-for="item in confidenceOptions"
            :key="item.value"
            type="button"
            :class="{ active: answers[question.id].confidence === item.value }"
            @click="answers[question.id].confidence = item.value"
          >
            {{ item.label }}
          </button>
        </div>
      </article>
      <footer class="submit-bar">
        <span>已完成 {{ completedCount }}/{{ attempt.questions.length }} 题</span>
        <button type="submit" class="btn-primary" :disabled="!allAnswered || submitting">
          {{ submitting ? '评分中…' : '提交测验' }}
        </button>
      </footer>
    </form>
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../../api'
import {
  assessmentTypeMeta,
  buildMasteryAssessmentRoute,
  formatAssessmentErrorDetail,
  getOrCreateMasteryAttemptKey,
  masteryAttemptStorageKey,
  masteryStateMeta,
  resolveLearningNextStep
} from '../../utils/mastery.mjs'

const props = defineProps({
  pathId: { type: [Number, String], required: true },
  stageIndex: { type: [Number, String], required: true },
  assessmentType: { type: String, required: true },
  resourceId: { type: [Number, String], default: null },
  subject: { type: String, default: '' },
  stageName: { type: String, default: '' }
})

const emit = defineEmits(['completed'])
const router = useRouter()
const user = JSON.parse(localStorage.getItem('user') || '{}')
const attempt = ref(null)
const result = ref(null)
const loading = ref(false)
const submitting = ref(false)
const error = ref('')
const answers = reactive({})
const confidenceOptions = [
  { value: 'low', label: '不确定' },
  { value: 'medium', label: '比较确定' },
  { value: 'high', label: '非常确定' }
]

const meta = computed(() => assessmentTypeMeta[props.assessmentType] || assessmentTypeMeta.diagnostic)
const completedCount = computed(() =>
  (attempt.value?.questions || []).filter((question) => {
    const answer = answers[question.id]
    return String(answer?.answer || '').trim() && answer?.confidence
  }).length
)
const allAnswered = computed(() =>
  Boolean(attempt.value?.questions?.length) && completedCount.value === attempt.value.questions.length
)

const nextStep = computed(() => {
  if (!result.value) return null
  return resolveLearningNextStep(result.value.next_step || {}, {
    pathId: props.pathId,
    stageIndex: props.stageIndex,
    subject: props.subject
  })
})

const primaryNextLabel = computed(() => {
  if (!result.value) return ''
  if (result.value.remediation_resource) return '学习补救讲义'
  const step = nextStep.value
  if (!step) return ''
  if (step.type === 'retry' && !result.value.passed) return ''
  if (step.type === 'back_to_stage') return ''
  return step.label || ''
})

onMounted(start)

function attemptContext() {
  return {
    userId: user.id,
    pathId: props.pathId,
    stageIndex: props.stageIndex,
    assessmentType: props.assessmentType,
    resourceId: props.resourceId || ''
  }
}

async function start({ fresh = false } = {}) {
  loading.value = true
  error.value = ''
  result.value = null
  try {
    const key = getOrCreateMasteryAttemptKey(attemptContext(), { fresh })
    const payload = await api.startStageAssessment(props.pathId, props.stageIndex, {
      user_id: user.id,
      assessment_type: props.assessmentType,
      resource_id: props.resourceId || undefined,
      idempotency_key: key
    })
    attempt.value = payload
    for (const question of payload.questions || []) {
      answers[question.id] = { answer: '', confidence: '' }
    }
  } catch (requestError) {
    error.value = formatAssessmentErrorDetail(requestError.response?.data?.detail)
  } finally {
    loading.value = false
  }
}

async function submit() {
  if (!allAnswered.value || !attempt.value) return
  submitting.value = true
  try {
    result.value = await api.submitStageAssessment(attempt.value.attempt_id, {
      user_id: user.id,
      answers: attempt.value.questions.map((question) => ({
        question_id: question.id,
        answer: answers[question.id].answer,
        confidence: answers[question.id].confidence
      }))
    })
    sessionStorage.removeItem(masteryAttemptStorageKey(attemptContext()))
    emit('completed', result.value)
  } catch (requestError) {
    error.value = requestError.response?.data?.detail || '提交失败，请稍后重试'
  } finally {
    submitting.value = false
  }
}

async function retry() {
  attempt.value = null
  Object.keys(answers).forEach((key) => delete answers[key])
  sessionStorage.removeItem(masteryAttemptStorageKey(attemptContext()))
  await start({ fresh: true })
}

function backToStage() {
  router.push({
    path: '/learn',
    query: {
      path_id: String(props.pathId),
      stage_index: String(props.stageIndex),
      subject: props.subject,
      source: 'mastery-assessment'
    }
  })
}

function openRemediation(resourceId) {
  router.push({
    path: '/resources',
    query: {
      path_id: String(props.pathId),
      stage_index: String(props.stageIndex),
      resource_id: String(resourceId),
      subject: props.subject,
      source: 'mastery-remediation'
    }
  })
}

function openLecture(resourceId) {
  router.push({
    path: '/resources',
    query: {
      source: 'learning-plan',
      path_id: String(props.pathId),
      stage_index: String(props.stageIndex),
      resource_id: String(resourceId),
      subject: props.subject,
      stage_name: props.stageName || ''
    }
  })
}

function followNextStep() {
  if (result.value?.remediation_resource?.id) {
    openRemediation(result.value.remediation_resource.id)
    return
  }
  const step = nextStep.value
  if (!step) {
    backToStage()
    return
  }
  if (step.type === 'remediation' && step.resource_id) {
    openRemediation(step.resource_id)
    return
  }
  if (step.type === 'next_lecture') {
    if (step.resource_id) {
      openLecture(step.resource_id)
      return
    }
    backToStage()
    return
  }
  if (['stage_gate', 'diagnostic', 'review'].includes(step.type)) {
    router.push(
      buildMasteryAssessmentRoute({
        pathId: step.path_id || props.pathId,
        stageIndex: step.stage_index || props.stageIndex,
        assessmentType: step.type === 'review' ? 'delayed_review' : step.type,
        subject: step.subject || props.subject,
        stageName: props.stageName || ''
      })
    )
    return
  }
  // complete / back_to_stage / default → stage page (user taps 完成阶段 there)
  backToStage()
}
</script>

<style scoped>
.assessment-shell { display: grid; gap: 18px; max-width: 920px; margin: 0 auto; }
.assessment-head { display: grid; grid-template-columns: auto 1fr auto; gap: 18px; align-items: start; padding: 20px; border: 1px solid var(--line-default); border-radius: 18px; background: var(--surface-card); }
.assessment-head span { color: var(--brand-600); font-size: .75rem; font-weight: 700; }
.assessment-head h1 { margin: 4px 0; font-size: 1.55rem; }
.assessment-head p, .assessment-state p, .result-card p { margin: 0; color: var(--ink-soft); }
.assessment-state { min-height: 220px; display: grid; place-content: center; gap: 12px; text-align: center; border: 1px solid var(--line-default); border-radius: 18px; background: var(--surface-card); }
.assessment-state.error { color: var(--danger-500); }
.question-list, .feedback-list, .objective-results { display: grid; gap: 12px; }
.question-card, .feedback-list article, .objective-results article { padding: 18px; border: 1px solid var(--line-default); border-radius: 16px; background: var(--surface-card); }
.question-kicker, .feedback-title, .objective-results article { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.question-kicker span { color: var(--brand-600); font-size: .75rem; font-weight: 700; }
.question-kicker em, .objective-results span { color: var(--ink-faint); font-size: .75rem; font-style: normal; }
.question-card h2 { margin: 12px 0 16px; font-size: 1rem; line-height: 1.7; }
.option-list { display: grid; gap: 9px; }
.option-list :deep(.el-radio) { width: 100%; height: auto; min-height: 42px; margin: 0; padding: 10px 12px; }
.confidence-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-top: 14px; }
.confidence-row span { color: var(--ink-soft); font-size: .78rem; }
.confidence-row button { border: 1px solid var(--line-default); border-radius: 999px; background: transparent; padding: 6px 10px; cursor: pointer; }
.confidence-row button.active { border-color: var(--brand-500); background: rgba(var(--brand-rgb), .1); color: var(--brand-700); }
.submit-bar, .result-actions {
  position: sticky;
  bottom: 12px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 14px;
  border: 0.5px solid var(--glass-stroke, rgba(255, 255, 255, 0.55));
  border-radius: 16px;
  background: var(--glass-veil, linear-gradient(155deg, rgba(255, 255, 255, 0.55), rgba(255, 255, 255, 0.28))),
    var(--glass-fill-chrome, rgba(255, 255, 255, 0.6));
  box-shadow: var(--glass-highlight, inset 0 1px 0 rgba(255, 255, 255, 0.85)),
    var(--glass-shadow-float, 0 8px 32px rgba(24, 48, 34, 0.12));
  backdrop-filter: blur(16px) saturate(160%);
  -webkit-backdrop-filter: blur(16px) saturate(160%);
}
.result-card { display: flex; justify-content: space-between; align-items: end; gap: 18px; padding: 22px; border: 1px solid rgba(190, 70, 70, .25); border-radius: 18px; background: rgba(190, 70, 70, .06); }
.result-card.passed { border-color: rgba(44, 140, 92, .25); background: rgba(44, 140, 92, .07); }
.result-card strong { display: block; margin: 4px 0; font-size: 2.2rem; }
.objective-results em { padding: 6px 10px; border-radius: 999px; font-style: normal; background: var(--surface-muted); }
.objective-results em.stable, .objective-results em.provisional { color: var(--success-600, #23845b); }
.objective-results em.needs_review { color: var(--danger-500); }
.feedback-title .correct { color: var(--success-600, #23845b); }
.feedback-title .wrong { color: var(--danger-500); }
@media (max-width: 720px) { .assessment-head { grid-template-columns: 1fr; } .result-card, .submit-bar, .result-actions { position: static; align-items: stretch; flex-direction: column; } }
</style>
