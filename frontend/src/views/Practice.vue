<template>
  <div class="practice-page">
    <el-card v-if="question" v-loading="loading" class="practice-card">
      <div class="practice-head">
        <div class="question-meta">
          <el-tag :type="getDifficultyType(question.difficulty)" effect="plain">
            {{ getDifficultyText(question.difficulty) }}
          </el-tag>
          <el-tag type="info" effect="plain">{{ question.subject }}</el-tag>
          <el-tag type="warning" effect="plain">{{ getQuestionTypeText(question.question_type) }}</el-tag>
        </div>

        <div class="timer-chip">
          <el-icon><Timer /></el-icon>
          <span>{{ formatTime(timeSpent) }}</span>
        </div>
      </div>

      <section class="question-block">
        <h2>{{ question.title }}</h2>
        <p>{{ question.content }}</p>
      </section>

      <div v-if="!submitted" class="options">
        <QuestionRenderer v-model="answerData" :question="question" />
      </div>

      <div v-if="!submitted" class="submit-row">
        <el-button
          type="primary"
          size="large"
          @click="submitAnswer"
          :disabled="!hasAnswer"
          :loading="submitting"
        >
          提交答案
        </el-button>
        <el-button size="large" @click="returnToPracticeCenter">
          返回练习中心
        </el-button>
      </div>

      <section v-if="submitted" class="result-section">
        <div class="result-card" :class="{ correct: !isSubjectiveQuestion && result.is_correct, wrong: !isSubjectiveQuestion && result.is_correct === false, subjective: isSubjectiveQuestion }">
          <el-icon v-if="!isSubjectiveQuestion"><component :is="result.is_correct ? 'CircleCheckFilled' : 'CircleCloseFilled'" /></el-icon>
          <div>
            <h3>{{ isSubjectiveQuestion ? '已完成评分' : (result.is_correct ? '回答正确' : '回答错误') }}</h3>
            <p v-if="isSubjectiveQuestion">用时 {{ formatTime(timeSpent) }}，请结合评分点和 AI 建议完善答案。</p>
            <p v-else>用时 {{ formatTime(timeSpent) }}，请结合解析完成复盘。</p>
          </div>
        </div>

        <div class="answer-review">
          <div>
            <span>你的答案</span>
            <strong>{{ displayAnswer }}</strong>
          </div>
          <div>
            <span>{{ isSubjectiveQuestion ? '参考要点' : '正确答案' }}</span>
            <strong>{{ correctAnswer }}</strong>
          </div>
          <div v-if="explanation" class="review-explanation">
            <span>解析</span>
            <p>{{ explanation }}</p>
          </div>
        </div>

        <div v-if="aiAnalysis" class="ai-analysis">
          <div class="ai-analysis-head">
            <el-icon><MagicStick /></el-icon>
            <strong>AI 智能分析</strong>
          </div>
          <div class="text-block">{{ aiAnalysis }}</div>
        </div>

        <div v-if="aiFeedback" class="ai-analysis">
          <div class="ai-analysis-head"><el-icon><MagicStick /></el-icon><strong>AI 辅助评价</strong></div>
          <div class="text-block">{{ aiFeedback }}</div>
        </div>

        <div v-if="submitted" class="followup-entry-card">
          <div>
            <strong>智能复盘助手</strong>
            <p>围绕这道题继续追问，我会结合你的作答、标准答案和解析继续讲解。</p>
          </div>
          <div class="followup-entry-actions">
            <el-button type="warning" plain @click="followupVisible = true">打开智能复盘助手</el-button>
            <el-button plain @click="addToReview">加入复盘</el-button>
            <el-button plain @click="openKnowledgeExploration">查看知识探索树</el-button>
          </div>
        </div>

        <div class="action-buttons">
          <el-button type="primary" size="large" @click="nextQuestion">
            <el-icon><DArrowRight /></el-icon>
            下一题
          </el-button>
          <el-button size="large" @click="returnToPracticeCenter">
            返回练习中心
          </el-button>
          <el-button size="large" @click="$router.push('/home')">
            返回首页
          </el-button>
        </div>
      </section>
    </el-card>

    <QuestionFollowupDialog
      v-model="followupVisible"
      :user-id="user.id"
      scenario="practice_followup"
      :conversation-key="String(result?.id || '')"
      :record-id="result?.id"
      :title="`${question?.subject || ''} · ${question?.title || '当前题目'} · 题后复盘`"
      :subject="question?.subject || ''"
      :question-id="question?.id"
      :question-title="question?.title || ''"
      :question-content="question?.content || ''"
      :context="followupContext"
      :root-content="aiAnalysis || explanation"
      :intro-message="followupIntro"
      :segment-options="followupSegments"
      placeholder="例如：为什么这里应该选 B？你能再画一个遍历过程图给我吗？"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'
import QuestionFollowupDialog from '../components/QuestionFollowupDialog.vue'
import QuestionRenderer from '../components/questions/QuestionRenderer.vue'

const route = useRoute()
const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))

const loading = ref(false)
const submitting = ref(false)
const question = ref(null)
const answerData = ref({})
const submitted = ref(false)
const result = ref(null)
const correctAnswer = ref('')
const explanation = ref('')
const aiAnalysis = ref('')
const aiFeedback = ref('')
const followupVisible = ref(false)

const followupSegments = computed(() => {
  const blocks = [aiAnalysis.value, explanation.value]
    .map(text => String(text || '').trim())
    .filter(Boolean)
    .flatMap(text => text.split(/\n{2,}/))
    .map(text => text.replace(/^#{1,6}\s*/gm, '').trim())
    .filter(text => text.length >= 12)
    .slice(0, 8)
  return blocks.map(text => ({
    label: text.length > 48 ? `${text.slice(0, 48)}...` : text,
    value: text
  }))
})

const followupIntro = computed(() => {
  if (isSubjectiveQuestion.value) {
    return '你的答案已完成评分点评价，可以继续把思路讲得更完整。\n\n你可以：\n- 勾选评分点或解析中还想深入的部分\n- 问我哪些要点还可以补充\n- 让我用一个例子帮你完善答案'
  }
  const outcome = result.value?.is_correct
    ? '你这道题答对了，我们可以继续往“为什么这样想”再深挖一层。'
    : '这道题答错了没关系，我们就借这次机会把知识点真正吃透。'
  return `${outcome}\n\n你可以：\n- 勾选刚才讲解里还没看懂的部分\n- 直接问我为什么正确答案是 **${correctAnswer.value || '当前答案'}**\n- 让我换一个更直观的例子或图解继续讲`
})

const followupContext = computed(() => {
  return [
    `题目：${question.value?.title || ''}`,
    `题干：${question.value?.content || ''}`,
    `我的答案：${displayAnswer.value || ''}`,
    `${isSubjectiveQuestion.value ? '参考要点' : '正确答案'}：${correctAnswer.value || ''}`,
    `标准解析：${explanation.value || ''}`,
    `AI分析：${aiAnalysis.value || ''}`,
    isSubjectiveQuestion.value ? `评分：${result.value?.score ?? 0}` : `作答结果：${result.value?.is_correct ? '正确' : '错误'}`
  ].filter(Boolean).join('\n')
})

const normalizedQuestionType = computed(() => question.value?.question_type === 'essay' ? 'short_answer' : question.value?.question_type || 'single_choice')
const isSubjectiveQuestion = computed(() => normalizedQuestionType.value === 'short_answer')
const hasAnswer = computed(() => {
  const data = answerData.value || {}
  if (normalizedQuestionType.value === 'multiple_choice') return Array.isArray(data.selected) && data.selected.length > 0
  if (normalizedQuestionType.value === 'true_false') return typeof data.value === 'boolean'
  if (normalizedQuestionType.value === 'fill_blank') return Array.isArray(data.blanks) && data.blanks.some(item => String(item || '').trim())
  if (normalizedQuestionType.value === 'short_answer') return Boolean(String(data.text || '').trim())
  return Boolean(String(data.selected || '').trim())
})
const displayAnswer = computed(() => formatAnswerData(answerData.value, normalizedQuestionType.value))

const timeSpent = ref(0)
let timer = null

onMounted(async () => {
  const restored = await loadQuestion()
  if (!restored) startTimer()
})

onUnmounted(() => {
  stopTimer()
})

const loadQuestion = async () => {
  loading.value = true
  try {
    const questionId = route.params.id
    question.value = await api.getQuestion(questionId)
    answerData.value = createEmptyAnswer(question.value)
    submitted.value = false
    result.value = null
    aiAnalysis.value = ''
    aiFeedback.value = ''
    correctAnswer.value = ''
    explanation.value = ''
    timeSpent.value = 0
    followupVisible.value = false
    const recordId = Number(route.query.record_id)
    if (recordId && user.value.id) {
      const record = await api.getPracticeRecord(recordId, user.value.id)
      if (Number(record.question_id) === Number(questionId)) {
        const fullQuestion = await api.getQuestionFull(questionId)
        answerData.value = record.answer_data || createLegacyAnswerData(question.value, record.user_answer)
        timeSpent.value = Number(record.time_spent || 0)
        result.value = record
        correctAnswer.value = fullQuestion.correct_answer || ''
        explanation.value = fullQuestion.explanation || ''
        aiAnalysis.value = record.ai_analysis || ''
        aiFeedback.value = record.ai_feedback || ''
        submitted.value = true
        stopTimer()
        return true
      }
    }
    return false
  } catch (error) {
    console.error(error)
    ElMessage.error('加载题目失败')
  } finally {
    loading.value = false
  }
}

const startTimer = () => {
  stopTimer()
  timer = setInterval(() => {
    timeSpent.value++
  }, 1000)
}

const stopTimer = () => {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
}

const formatTime = (seconds) => {
  const mins = Math.floor(seconds / 60)
  const secs = seconds % 60
  return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
}

const getDifficultyType = (difficulty) => {
  const types = { easy: 'success', medium: 'warning', hard: 'danger' }
  return types[difficulty] || 'info'
}

const getDifficultyText = (difficulty) => {
  const texts = { easy: '简单', medium: '中等', hard: '困难' }
  return texts[difficulty] || difficulty
}

const getQuestionTypeText = (type) => {
  const texts = {
    single_choice: '单选题',
    multiple_choice: '多选题',
    true_false: '判断题',
    fill_blank: '填空题',
    short_answer: '简答题',
    essay: '简答题'
  }
  return texts[type] || type
}

function createEmptyAnswer(currentQuestion) {
  const type = currentQuestion?.question_type === 'essay' ? 'short_answer' : currentQuestion?.question_type
  if (type === 'multiple_choice') return { selected: [] }
  if (type === 'true_false') return { value: null }
  if (type === 'fill_blank') return { blanks: [] }
  if (type === 'short_answer') return { text: '' }
  return { selected: '' }
}

function createLegacyAnswerData(currentQuestion, value) {
  const type = currentQuestion?.question_type === 'essay' ? 'short_answer' : currentQuestion?.question_type
  if (type === 'multiple_choice') return { selected: String(value || '').match(/[A-Z]/gi) || [] }
  if (type === 'true_false') return { value: ['true', '正确', '对', '是', '1'].includes(String(value || '').toLowerCase()) }
  if (type === 'fill_blank') return { blanks: String(value || '').split('||') }
  if (type === 'short_answer') return { text: String(value || '') }
  return { selected: String(value || '').charAt(0).toUpperCase() }
}

function formatAnswerData(data, type) {
  if (type === 'multiple_choice') return (data?.selected || []).join(', ')
  if (type === 'true_false') return data?.value === true ? '正确' : data?.value === false ? '错误' : ''
  if (type === 'fill_blank') return (data?.blanks || []).join('；')
  if (type === 'short_answer') return data?.text || ''
  return data?.selected || ''
}

const submitAnswer = async () => {
  submitting.value = true
  stopTimer()

  try {
    const practiceData = {
      question_id: question.value.id,
      user_answer: displayAnswer.value,
      answer_data: answerData.value,
      time_spent: timeSpent.value
    }

    result.value = await api.submitPractice(practiceData, user.value.id)

    const fullQuestion = await api.getQuestionFull(question.value.id)
    correctAnswer.value = fullQuestion.correct_answer
    explanation.value = fullQuestion.explanation
    aiAnalysis.value = result.value.ai_analysis
    aiFeedback.value = result.value.ai_feedback || ''

    submitted.value = true
    followupVisible.value = true

    if (isSubjectiveQuestion.value) {
      ElMessage.success('已完成评分，请查看评分点反馈')
    } else if (result.value.is_correct) {
      ElMessage.success('回答正确！')
    } else {
      ElMessage.error('回答错误，请查看解析')
    }
  } catch (error) {
    console.error(error)
    ElMessage.error('提交失败')
    startTimer()
  } finally {
    submitting.value = false
  }
}

const nextQuestion = async () => {
  try {
    const data = await api.getQuestions({ limit: 1, skip: Math.floor(Math.random() * 10) })
    if (data.length > 0) {
      await router.push({ path: `/practice/${data[0].id}`, query: { ...route.query } })
      const restored = await loadQuestion()
      if (!restored) startTimer()
    } else {
      ElMessage.warning('没有更多题目了')
    }
  } catch (error) {
    console.error(error)
  }
}

const returnToPracticeCenter = () => {
  const query = { tab: 'bank' }
  if (route.query.bank_scope === 'custom') {
    query.bank_scope = 'custom'
    if (route.query.bank_id) query.bank_id = String(route.query.bank_id)
  } else {
    for (const key of ['subject', 'difficulty', 'category', 'question_type']) {
      if (route.query[key]) query[key] = String(route.query[key])
    }
  }
  router.push({ path: '/practice-center', query })
}

const openKnowledgeExploration = () => {
  if (!question.value?.id) return
  router.push({
    path: `/knowledge-exploration/${question.value.id}`,
    query: { record_id: String(result.value?.id || ''), return_to: 'practice' }
  })
}

const addToReview = async () => {
  if (!question.value?.id || !user.value.id) return
  try {
    await api.createReviewTask({ user_id: user.value.id, source_type: 'question', source_id: String(question.value.id) })
    ElMessage.success('已加入今日复盘')
  } catch {}
}
</script>

<style scoped>
.practice-page {
  max-width: 920px;
  margin: 0 auto;
}

.practice-card :deep(.el-card__body) {
  padding: 24px;
}

.practice-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 22px;
}

.question-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.timer-chip {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 36px;
  padding: 0 12px;
  color: var(--color-primary);
  background: var(--color-primary-soft);
  border-radius: var(--radius);
  font-weight: 700;
}

.question-block {
  padding: 18px;
  background: var(--surface-muted);
  border: 1px solid var(--line-soft);
  border-radius: var(--radius);
}

.question-block h2 {
  margin: 0 0 14px;
  font-size: 24px;
}

.question-block p {
  margin: 0;
  color: #374151;
  font-size: 17px;
  line-height: 1.9;
}

.options {
  margin: 22px 0;
}

/* 覆盖全局 pill 样式：竖排选项时 border-radius:999px 会变成大椭圆 */
.options :deep(.el-radio-group) {
  display: grid;
  width: 100%;
  gap: 12px;
  padding: 0;
  background: transparent;
  border: none;
  border-radius: 0;
  box-shadow: none;
}

.options :deep(.el-radio) {
  margin-right: 0;
  height: auto;
}

.options :deep(.el-radio__label) {
  width: 100%;
  white-space: normal;
  line-height: 1.6;
}

.option-card {
  width: 100%;
  height: auto;
  min-height: 48px;
  margin: 0;
  padding: 12px 14px;
  white-space: normal;
  background: #ffffff;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}

.option-card:hover {
  border-color: var(--color-primary);
}

.options :deep(.el-radio.is-checked .option-card),
.options :deep(.el-radio.is-checked) {
  border-color: var(--color-primary);
}

.answer-input {
  margin: 22px 0;
}

.submit-row,
.action-buttons {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 12px;
  margin-top: 24px;
}

.result-section {
  display: grid;
  gap: 18px;
  margin-top: 24px;
}

.result-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px;
  border-radius: var(--radius);
}

.result-card .el-icon {
  font-size: 34px;
}

.result-card h3 {
  margin: 0 0 6px;
}

.result-card p {
  margin: 0;
}

.result-card.correct {
  color: #166534;
  background: #f0fdf4;
}

.result-card.wrong {
  color: #991b1b;
  background: #fef2f2;
}

.result-card.subjective {
  color: #435b7e;
  background: #f3f6fb;
}

.answer-review {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.answer-review > div,
.ai-analysis {
  padding: 16px;
  background: #ffffff;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}

.answer-review span {
  display: block;
  margin-bottom: 6px;
  color: var(--color-muted);
  font-size: 13px;
}

.review-explanation {
  grid-column: 1 / -1;
}

.review-explanation p {
  margin: 0;
  line-height: 1.8;
}

.ai-analysis-head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
  color: var(--color-primary);
}

.followup-entry-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  padding: 16px;
  background: #fffaf0;
  border: 1px solid #fde68a;
  border-radius: var(--radius);
}

.followup-entry-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
}

.followup-entry-card p {
  margin: 6px 0 0;
  color: #7c5c00;
  line-height: 1.7;
}

@media (max-width: 760px) {
  .practice-card :deep(.el-card__body) {
    padding: 16px;
  }

  .practice-head,
  .answer-review {
    grid-template-columns: 1fr;
    align-items: stretch;
    flex-direction: column;
  }

  .submit-row .el-button,
  .action-buttons .el-button {
    width: 100%;
  }

  .followup-entry-card {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
