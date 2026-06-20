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

      <div v-if="question.options && !submitted" class="options">
        <el-radio-group v-model="userAnswer" v-if="question.question_type === 'single_choice'">
          <el-radio
            v-for="(option, index) in parseOptions(question.options)"
            :key="index"
            :label="option.charAt(0)"
            class="option-card"
          >
            {{ option }}
          </el-radio>
        </el-radio-group>
      </div>

      <div v-if="!question.options && !submitted" class="answer-input">
        <el-input
          v-model="userAnswer"
          placeholder="请输入你的答案"
          size="large"
          clearable
        />
      </div>

      <div v-if="!submitted" class="submit-row">
        <el-button
          type="primary"
          size="large"
          @click="submitAnswer"
          :disabled="!userAnswer"
          :loading="submitting"
        >
          提交答案
        </el-button>
        <el-button size="large" @click="$router.push('/practice-center')">
          返回练习中心
        </el-button>
      </div>

      <section v-if="submitted" class="result-section">
        <div class="result-card" :class="{ correct: result.is_correct, wrong: !result.is_correct }">
          <el-icon><component :is="result.is_correct ? 'CircleCheckFilled' : 'CircleCloseFilled'" /></el-icon>
          <div>
            <h3>{{ result.is_correct ? '回答正确' : '回答错误' }}</h3>
            <p>用时 {{ formatTime(timeSpent) }}，请结合解析完成复盘。</p>
          </div>
        </div>

        <div class="answer-review">
          <div>
            <span>你的答案</span>
            <strong>{{ userAnswer }}</strong>
          </div>
          <div>
            <span>正确答案</span>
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

        <div v-if="submitted" class="followup-entry-card">
          <div>
            <strong>智能复盘助手</strong>
            <p>围绕这道题继续追问，我会结合你的作答、标准答案和解析继续讲解。</p>
          </div>
          <el-button type="warning" plain @click="followupVisible = true">
            打开智能复盘助手
          </el-button>
        </div>

        <div class="action-buttons">
          <el-button type="primary" size="large" @click="nextQuestion">
            <el-icon><DArrowRight /></el-icon>
            下一题
          </el-button>
          <el-button size="large" @click="$router.push('/practice-center')">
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
      :title="`${question?.subject || ''} · ${question?.title || '当前题目'} · 题后复盘`"
      :subject="question?.subject || ''"
      :context="followupContext"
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

const route = useRoute()
const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))

const loading = ref(false)
const submitting = ref(false)
const question = ref(null)
const userAnswer = ref('')
const submitted = ref(false)
const result = ref(null)
const correctAnswer = ref('')
const explanation = ref('')
const aiAnalysis = ref('')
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
  const outcome = result.value?.is_correct
    ? '你这道题答对了，我们可以继续往“为什么这样想”再深挖一层。'
    : '这道题答错了没关系，我们就借这次机会把知识点真正吃透。'
  return `${outcome}\n\n你可以：\n- 勾选刚才讲解里还没看懂的部分\n- 直接问我为什么正确答案是 **${correctAnswer.value || '当前答案'}**\n- 让我换一个更直观的例子或图解继续讲`
})

const followupContext = computed(() => {
  return [
    `题目：${question.value?.title || ''}`,
    `题干：${question.value?.content || ''}`,
    `我的答案：${userAnswer.value || ''}`,
    `正确答案：${correctAnswer.value || ''}`,
    `标准解析：${explanation.value || ''}`,
    `AI分析：${aiAnalysis.value || ''}`,
    `作答结果：${result.value?.is_correct ? '正确' : '错误'}`
  ].filter(Boolean).join('\n')
})

const timeSpent = ref(0)
let timer = null

onMounted(async () => {
  await loadQuestion()
  startTimer()
})

onUnmounted(() => {
  stopTimer()
})

const loadQuestion = async () => {
  loading.value = true
  try {
    const questionId = route.params.id
    question.value = await api.getQuestion(questionId)
    userAnswer.value = ''
    submitted.value = false
    result.value = null
    aiAnalysis.value = ''
    correctAnswer.value = ''
    explanation.value = ''
    timeSpent.value = 0
    followupVisible.value = false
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

const parseOptions = (options) => {
  try {
    return JSON.parse(options)
  } catch {
    return []
  }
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
    fill_blank: '填空题',
    essay: '问答题'
  }
  return texts[type] || type
}

const submitAnswer = async () => {
  submitting.value = true
  stopTimer()

  try {
    const practiceData = {
      question_id: question.value.id,
      user_answer: userAnswer.value,
      time_spent: timeSpent.value
    }

    result.value = await api.submitPractice(practiceData, user.value.id)

    const fullQuestion = await api.getQuestionFull(question.value.id)
    correctAnswer.value = fullQuestion.correct_answer
    explanation.value = fullQuestion.explanation
    aiAnalysis.value = result.value.ai_analysis

    submitted.value = true
    followupVisible.value = true

    if (result.value.is_correct) {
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
      await router.push(`/practice/${data[0].id}`)
      await loadQuestion()
      startTimer()
    } else {
      ElMessage.warning('没有更多题目了')
    }
  } catch (error) {
    console.error(error)
  }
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
  background: #f9fafb;
  border: 1px solid var(--color-border);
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

.options :deep(.el-radio-group) {
  display: grid;
  width: 100%;
  gap: 12px;
}

.options :deep(.el-radio) {
  width: 100%;
  margin-right: 0;
}

.options :deep(.el-radio__label) {
  display: block;
  width: 100%;
  padding-left: 10px;
  color: var(--ink-default);
  line-height: 1.8;
  white-space: normal;
}

.options :deep(.el-radio__input) {
  align-self: flex-start;
  margin-top: 3px;
}

.options :deep(.el-radio__inner) {
  width: 18px;
  height: 18px;
}

.option-card {
  display: flex;
  align-items: flex-start;
  width: 100%;
  min-height: 56px;
  margin: 0;
  padding: 14px 16px;
  background: #ffffff;
  border: 1px solid var(--color-border);
  border-radius: 18px;
  transition:
    border-color var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-fast) var(--ease-standard),
    transform var(--motion-fast) var(--ease-standard);
}

.option-card:hover {
  border-color: rgba(111, 133, 168, 0.36);
  box-shadow: 0 10px 20px rgba(34, 37, 41, 0.05);
  transform: translateY(-1px);
}

.options :deep(.el-radio.is-checked.option-card) {
  border-color: rgba(111, 133, 168, 0.48);
  background: rgba(246, 249, 255, 0.92);
  box-shadow: 0 12px 24px rgba(34, 37, 41, 0.05);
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

.followup-entry-card p {
  margin: 6px 0 0;
  color: #7c5c00;
  line-height: 1.7;
}

@media (max-width: 760px) {
  .practice-card :deep(.el-card__body) {
    padding: 16px;
  }

  .practice-head {
    flex-direction: column;
    align-items: stretch;
  }

  .answer-review {
    grid-template-columns: 1fr;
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
