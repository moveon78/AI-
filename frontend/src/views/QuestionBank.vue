<template>
  <div class="page-stack question-bank-page" :class="{ embedded }">
    <el-card v-if="!embedded" class="catalog-hero-card">
      <div class="section-title">
        <div>
          <h2>题库分类</h2>
          <p>按科目归档题目，点击分类可快速筛选。</p>
        </div>
        <el-tag effect="plain">共 {{ totalQuestions }} 题</el-tag>
      </div>

      <div class="category-grid" v-loading="categoryLoading">
        <button
          v-for="category in visibleCategories"
          :key="category.subject"
          type="button"
          class="category-item"
          :class="{ active: filters.subject === category.subject }"
          @click="selectCategory(category.subject)"
        >
          <span>{{ category.subject }}</span>
          <strong>{{ category.total }}</strong>
          <small>
            简单 {{ category.easy }} / 中等 {{ category.medium }} / 困难 {{ category.hard }}
          </small>
        </button>
      </div>

      <div v-if="specializationCards.length" class="specialization-panel">
        <div class="section-title compact">
          <div>
            <h3>{{ filters.subject || '专题题库' }}</h3>
          </div>
        </div>
        <div class="specialization-grid">
          <button
            v-for="item in specializationCards"
            :key="item.name"
            type="button"
            class="specialization-item"
            :class="{ active: filters.category === item.name }"
            @click="selectSpecialization(item.name)"
          >
            <span>{{ item.name }}</span>
            <strong>{{ item.total }}</strong>
          </button>
        </div>
      </div>
    </el-card>

    <el-card class="catalog-filter-card">
      <div class="section-title" v-if="embedded">
        <div>
          <h2>题库</h2>
        </div>
        <el-tag effect="plain">{{ totalQuestions || questions.length }} 题</el-tag>
      </div>

      <div v-if="embedded" class="category-scroll" v-loading="categoryLoading">
        <button
          type="button"
          class="category-chip"
          :class="{ active: !filters.subject }"
          @click="selectCategory('')"
        >
          全部
        </button>
        <button
          v-for="category in visibleCategories"
          :key="category.subject"
          type="button"
          class="category-chip"
          :class="{ active: filters.subject === category.subject }"
          @click="selectCategory(category.subject)"
        >
          {{ category.subject }}
          <em>{{ category.total }}</em>
        </button>
      </div>

      <div class="toolbar">
        <el-select v-model="filters.subject" placeholder="选择科目" clearable @change="onFilterChange">
          <el-option
            v-for="subject in subjects"
            :key="subject"
            :label="subject"
            :value="subject"
          />
        </el-select>

        <el-select v-model="filters.difficulty" placeholder="选择难度" clearable @change="onFilterChange">
          <el-option label="简单" value="easy" />
          <el-option label="中等" value="medium" />
          <el-option label="困难" value="hard" />
        </el-select>

        <el-select v-model="filters.question_type" placeholder="选择题型" clearable @change="onFilterChange">
          <el-option label="全部" value="" />
          <el-option label="单选题" value="single_choice" />
          <el-option label="多选题" value="multiple_choice" />
          <el-option label="判断题" value="true_false" />
          <el-option label="填空题" value="fill_blank" />
          <el-option label="简答题" value="short_answer" />
        </el-select>

        <el-select v-model="filters.category" placeholder="选择专业方向" clearable @change="onFilterChange">
          <el-option
            v-for="item in specializationOptions"
            :key="item"
            :label="item"
            :value="item"
          />
        </el-select>

        <el-button type="primary" @click="loadQuestions">
          <el-icon><Search /></el-icon>
          搜索
        </el-button>
        <el-button type="success" class="generator-trigger" @click="generatorVisible = true">
          <el-icon><MagicStick /></el-icon>
          AI 生成
        </el-button>
      </div>

      <el-table
        :data="pagedQuestions"
        class="question-table"
        style="width: 100%"
        v-loading="loading"
        :height="tableHeight"
        row-key="id"
      >
        <el-table-column prop="title" label="题目标题" min-width="220" show-overflow-tooltip>
          <template #default="{ row }">
            <div class="title-cell">
              <span>{{ row.title }}</span>
              <el-tag v-if="row.ai_generated" size="small" type="success" effect="plain">AI</el-tag>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="subject" label="科目" width="100" show-overflow-tooltip />
        <el-table-column prop="difficulty" label="难度" width="88">
          <template #default="{ row }">
            <el-tag :type="getDifficultyType(row.difficulty)" effect="plain" size="small">
              {{ getDifficultyText(row.difficulty) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="question_type" label="题型" width="100">
          <template #default="{ row }">
            {{ getQuestionTypeText(row.question_type) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="168" fixed="right">
          <template #default="{ row }">
            <div class="table-actions">
              <el-button type="primary" size="small" @click="startPractice(row.id)">
                练习
              </el-button>
              <el-button size="small" @click="viewDetail(row.id)">
                详情
              </el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>

      <div class="pager-row">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50]"
          :total="questions.length"
          layout="total, sizes, prev, pager, next"
          background
          small
        />
      </div>
    </el-card>

    <el-dialog v-model="detailVisible" title="题目详情" width="680px">
      <div v-if="currentQuestion" class="detail-dialog">
        <div class="detail-head">
          <div>
            <h3>{{ currentQuestion.title }}</h3>
            <p>{{ currentQuestion.content }}</p>
          </div>
          <div class="detail-tags">
            <el-tag v-if="currentQuestion.ai_generated" type="success" effect="plain">AI生成</el-tag>
            <el-tag effect="plain">{{ currentQuestion.subject }}</el-tag>
            <el-tag type="primary" effect="plain">{{ currentQuestion.category || '通用专题' }}</el-tag>
            <el-tag :type="getDifficultyType(currentQuestion.difficulty)" effect="plain">
              {{ getDifficultyText(currentQuestion.difficulty) }}
            </el-tag>
            <el-tag type="info" effect="plain">
              {{ getQuestionTypeText(currentQuestion.question_type) }}
            </el-tag>
          </div>
        </div>

        <div v-if="currentQuestion.options" class="option-preview">
          <div v-for="(option, index) in parseOptions(currentQuestion.options)" :key="index">
            {{ option }}
          </div>
        </div>

        <div class="answer-panel">
          <div>
            <span>{{ isCurrentQuestionSubjective ? '参考要点' : '正确答案' }}</span>
            <strong>{{ currentQuestion.correct_answer }}</strong>
          </div>
          <div>
            <span>解析</span>
            <p>{{ currentQuestion.explanation || '暂无解析' }}</p>
          </div>
        </div>

        <el-button plain class="full-button" @click="addToReview('knowledge_detail')">加入复盘</el-button>

        <el-button type="primary" class="full-button" @click="getAIExplanation" :loading="aiLoading">
          <el-icon><MagicStick /></el-icon>
          获取 AI 详细讲解
        </el-button>

        <div v-if="aiExplanation" class="ai-note text-block markdown-body" v-html="renderMarkdown(aiExplanation)">
        </div>

        <div v-if="aiExplanation" class="followup-entry">
          <el-button type="warning" plain class="full-button" @click="followupVisible = true">
            还有没看懂的地方？继续追问
          </el-button>
          <el-button plain class="full-button" @click="openKnowledgeExploration">查看知识探索树</el-button>
        </div>
      </div>
    </el-dialog>

    <el-dialog v-model="generatorVisible" title="AI 生成习题" width="560px">
      <el-form label-position="top" class="generator-form">
        <el-form-item label="课程 / 科目">
          <el-select v-model="generatorForm.subject" placeholder="请选择科目">
            <el-option v-for="subject in subjects" :key="subject" :label="subject" :value="subject" />
          </el-select>
        </el-form-item>
        <el-form-item label="知识点 / 练习主题">
          <el-input v-model="generatorForm.topic" placeholder="例如：递归、二叉树遍历、极限定义、数据库索引" />
        </el-form-item>
        <div class="generator-grid">
          <el-form-item label="难度">
            <el-select v-model="generatorForm.difficulty">
              <el-option label="简单" value="easy" />
              <el-option label="中等" value="medium" />
              <el-option label="困难" value="hard" />
            </el-select>
          </el-form-item>
          <el-form-item label="题型">
            <el-select v-model="generatorForm.question_type">
              <el-option label="单选题" value="single_choice" />
              <el-option label="多选题" value="multiple_choice" />
              <el-option label="判断题" value="true_false" />
              <el-option label="填空题" value="fill_blank" />
              <el-option label="简答题" value="short_answer" />
            </el-select>
          </el-form-item>
          <el-form-item label="生成数量">
            <el-input-number v-model="generatorForm.count" :min="1" :max="10" />
          </el-form-item>
        </div>
        <el-button type="primary" class="full-button generator-submit" :loading="generatorLoading" @click="generateAIQuestions">
          开始生成并保存到题库
        </el-button>
      </el-form>
    </el-dialog>

    <QuestionFollowupDialog
      v-model="followupVisible"
      :user-id="user.id"
      scenario="question_explain_followup"
      :conversation-key="String(currentQuestion?.id || '')"
      :title="`${currentQuestion?.title || '题目'} · 详细讲解追问`"
      :subject="currentQuestion?.subject || ''"
      :question-id="currentQuestion?.id"
      :question-title="currentQuestion?.title || ''"
      :question-content="currentQuestion?.content || ''"
      :context="followupContext"
      :root-content="aiExplanation || currentQuestion?.explanation || ''"
      :intro-message="followupIntro"
      :segment-options="explanationSegments"
      placeholder="你也可以直接补充自己的问题，比如：能否换一种更简单的讲法？"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import api from '../api'
import QuestionFollowupDialog from '../components/QuestionFollowupDialog.vue'

const props = defineProps({
  embedded: { type: Boolean, default: false }
})

const route = useRoute()
const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const loading = ref(false)
const categoryLoading = ref(false)
const questions = ref([])
const subjects = ref([])
const categories = ref([])
const currentPage = ref(1)
const pageSize = ref(20)
const filters = ref({
  subject: '',
  difficulty: '',
  category: '',
  question_type: ''
})
const totalQuestions = computed(() => categories.value.reduce((sum, item) => sum + (item.total || 0), 0))
const selectedCategoryMeta = computed(() => {
  return categories.value.find(item => item.subject === filters.value.subject) || null
})
const specializationCards = computed(() => selectedCategoryMeta.value?.specializations || [])
const specializationOptions = computed(() => {
  if (filters.value.subject && selectedCategoryMeta.value) {
    return specializationCards.value.map(item => item.name)
  }
  return [...new Set(categories.value.flatMap(item => (item.specializations || []).map(spec => spec.name)))]
})
const visibleCategories = computed(() => categories.value.slice(0, props.embedded ? 12 : 24))
const pagedQuestions = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return questions.value.slice(start, start + pageSize.value)
})
const tableHeight = computed(() => (props.embedded ? 420 : undefined))

const detailVisible = ref(false)
const currentQuestion = ref(null)
const aiExplanation = ref('')
const aiLoading = ref(false)
const followupVisible = ref(false)
const generatorVisible = ref(false)
const generatorLoading = ref(false)
const generatorForm = ref({
  subject: '',
  topic: '',
  difficulty: 'medium',
  question_type: 'single_choice',
  count: 5
})

const explanationSegments = computed(() => splitExplanationSegments(aiExplanation.value))
const isCurrentQuestionSubjective = computed(() => {
  const type = currentQuestion.value?.question_type
  return type === 'short_answer' || type === 'essay'
})
const followupIntro = computed(() => {
  if (!currentQuestion.value) return ''
  return `你可以继续围绕这道题追问我。\n\n- 勾选你在详细讲解里没看懂的部分\n- 或者直接输入你还想问的问题\n- 这道题的追问记录会单独保存，之后还能继续回来追问`
})
const followupContext = computed(() => {
  if (!currentQuestion.value) return ''
  return [
    `题目：${currentQuestion.value.title}`,
    `题干：${currentQuestion.value.content}`,
    `${isCurrentQuestionSubjective.value ? '参考要点' : '正确答案'}：${currentQuestion.value.correct_answer || ''}`,
    `标准解析：${currentQuestion.value.explanation || ''}`,
    `AI详细讲解：${aiExplanation.value || ''}`
  ].filter(Boolean).join('\n')
})

onMounted(async () => {
  if (typeof route.query.subject === 'string' && route.query.subject) {
    filters.value.subject = route.query.subject
  }
  if (typeof route.query.category === 'string' && route.query.category) {
    filters.value.category = route.query.category
  }
  await Promise.all([loadSubjects(), loadCategories()])
  await loadQuestions()
  if (subjects.value.length && !generatorForm.value.subject) {
    generatorForm.value.subject = subjects.value[0]
  }
})

watch(
  () => route.query.subject,
  (subject) => {
    if (typeof subject === 'string' && subject !== filters.value.subject) {
      filters.value.subject = subject
      loadQuestions()
    }
  }
)

watch(() => filters.value.subject, (subject) => {
  if (!subject) {
    filters.value.category = ''
    return
  }
  if (filters.value.category && !specializationOptions.value.includes(filters.value.category)) {
    filters.value.category = ''
  }
})

const loadSubjects = async () => {
  try {
    const data = await api.getSubjects()
    subjects.value = data.subjects || []
    if (!generatorForm.value.subject && subjects.value.length) {
      generatorForm.value.subject = subjects.value[0]
    }
  } catch (error) {
    console.error(error)
  }
}

const loadCategories = async () => {
  categoryLoading.value = true
  try {
    const data = await api.getQuestionCategories()
    categories.value = data.categories || []
  } catch (error) {
    console.error(error)
  } finally {
    categoryLoading.value = false
  }
}

const loadQuestions = async () => {
  loading.value = true
  try {
    const params = { limit: 100 }
    if (filters.value.subject) params.subject = filters.value.subject
    if (filters.value.difficulty) params.difficulty = filters.value.difficulty
    if (filters.value.category) params.category = filters.value.category
    if (filters.value.question_type) params.question_type = filters.value.question_type

    const data = await api.getQuestions(params)
    questions.value = Array.isArray(data) ? data : (data.questions || data.items || [])
    currentPage.value = 1
  } catch (error) {
    console.error(error)
  } finally {
    loading.value = false
  }
}

const onFilterChange = () => {
  loadQuestions()
}

const selectCategory = async (subject) => {
  if (!subject) {
    filters.value.subject = ''
    filters.value.category = ''
    await loadQuestions()
    return
  }
  const nextSubject = filters.value.subject === subject ? '' : subject
  filters.value.subject = nextSubject
  if (!nextSubject) {
    filters.value.category = ''
  } else if (filters.value.category && !specializationOptions.value.includes(filters.value.category)) {
    filters.value.category = ''
  }
  await loadQuestions()
}

const selectSpecialization = async (category) => {
  filters.value.category = filters.value.category === category ? '' : category
  await loadQuestions()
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

const parseOptions = (options) => {
  try {
    return JSON.parse(options)
  } catch {
    return []
  }
}

const startPractice = (id) => {
  router.push(`/practice/${id}`)
}

const viewDetail = async (id) => {
  try {
    currentQuestion.value = await api.getQuestionFull(id)
    aiExplanation.value = ''
    followupVisible.value = false
    detailVisible.value = true
  } catch (error) {
    console.error(error)
  }
}

const getAIExplanation = async () => {
  aiLoading.value = true
  try {
    const data = await api.explainQuestion(currentQuestion.value.id)
    aiExplanation.value = data.explanation
  } catch (error) {
    console.error(error)
    ElMessage.error('AI详细讲解获取失败')
  } finally {
    aiLoading.value = false
  }
}

const openKnowledgeExploration = () => {
  if (currentQuestion.value?.id) router.push(`/knowledge-exploration/${currentQuestion.value.id}`)
}

const addToReview = async (sourceType = 'question') => {
  if (!currentQuestion.value?.id || !user.value.id) return
  try {
    await api.createReviewTask({ user_id: user.value.id, source_type, source_id: String(currentQuestion.value.id) })
    ElMessage.success('已加入复盘')
  } catch {}
}

async function generateAIQuestions() {
  if (!generatorForm.value.subject || !generatorForm.value.topic.trim()) {
    ElMessage.warning('请先选择科目并填写知识点')
    return
  }
  generatorLoading.value = true
  try {
    const result = await api.generateAIQuestions({
      ...generatorForm.value,
      topic: generatorForm.value.topic.trim(),
      user_id: user.value.id
    })
    ElMessage.success(result.message || 'AI习题已生成')
    generatorVisible.value = false
    filters.value.subject = generatorForm.value.subject
    if (!filters.value.category) {
      filters.value.category = ''
    }
    await Promise.all([loadCategories(), loadQuestions()])
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || 'AI习题生成失败')
  } finally {
    generatorLoading.value = false
  }
}

function renderMarkdown(text) {
  return marked.parse(text || '')
}

function splitExplanationSegments(text) {
  const raw = String(text || '').trim()
  if (!raw) return []
  const sections = raw
    .split(/\n{2,}/)
    .map(item => item.replace(/^#{1,6}\s*/gm, '').trim())
    .filter(item => item.length >= 12)
    .slice(0, 8)
  return sections.map(item => ({
    label: item.length > 48 ? `${item.slice(0, 48)}...` : item,
    value: item
  }))
}
</script>

<style scoped>
.question-bank-page.embedded {
  gap: 0;
}

.specialization-panel {
  margin-top: 16px;
}

.specialization-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
  gap: 10px;
}

.category-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 10px;
}

.category-scroll {
  display: flex;
  gap: 8px;
  margin-bottom: 14px;
  overflow-x: auto;
  padding-bottom: 4px;
  scrollbar-width: thin;
}

.category-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
  min-height: 34px;
  padding: 0 12px;
  border-radius: 999px;
  border: 1px solid rgba(84, 88, 96, 0.1);
  background: rgba(255, 255, 255, 0.72);
  color: var(--ink-soft);
  font-size: 0.84rem;
  font-weight: 600;
}

.category-chip em {
  font-style: normal;
  color: var(--ink-faint);
  font-size: 0.76rem;
}

.category-chip.active {
  color: var(--brand-700);
  background: var(--brand-soft);
  border-color: rgba(111, 133, 168, 0.22);
}

.category-item,
.specialization-item {
  display: grid;
  gap: 6px;
  padding: 14px;
  text-align: left;
  color: var(--ink-default);
  background: rgba(255, 255, 255, 0.72);
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: 18px;
  cursor: pointer;
  box-shadow: 0 8px 18px rgba(34, 37, 41, 0.04);
  transition:
    border-color var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-fast) var(--ease-standard);
}

.category-item:hover,
.category-item.active,
.specialization-item:hover,
.specialization-item.active {
  border-color: rgba(111, 133, 168, 0.24);
  box-shadow: 0 12px 22px rgba(34, 37, 41, 0.06);
}

.category-item span,
.specialization-item span {
  color: var(--ink-soft);
  font-size: 13px;
}

.category-item strong,
.specialization-item strong {
  font-size: 22px;
  line-height: 1;
  letter-spacing: -0.03em;
}

.category-item small,
.specialization-item small {
  color: var(--ink-soft);
  line-height: 1.5;
  font-size: 0.75rem;
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 14px;
}

.toolbar .el-select {
  width: 160px;
}

.table-actions {
  display: flex;
  gap: 6px;
}

.title-cell {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
}

.pager-row {
  display: flex;
  justify-content: flex-end;
  margin-top: 14px;
}

.detail-dialog {
  display: grid;
  gap: 18px;
}

.detail-head {
  display: grid;
  gap: 14px;
}

.detail-head h3 {
  margin: 0 0 10px;
  font-size: 20px;
}

.detail-head p {
  margin: 0;
  color: var(--ink-default);
  line-height: 1.8;
}

.detail-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.option-preview {
  display: grid;
  gap: 8px;
}

.option-preview div,
.ai-note,
.answer-panel {
  padding: 16px;
  background: linear-gradient(180deg, rgba(250, 252, 255, 0.92), rgba(244, 247, 253, 0.82));
  border: 1px solid rgba(214, 221, 234, 0.66);
  border-radius: 22px;
}

.answer-panel {
  display: grid;
  gap: 14px;
}

.answer-panel span {
  display: block;
  margin-bottom: 6px;
  color: var(--ink-soft);
  font-size: 13px;
}

.answer-panel p {
  margin: 0;
  line-height: 1.8;
}

.full-button {
  width: 100%;
}

.generator-trigger,
.generator-submit {
  color: #fff;
  border-color: #526f9c;
  background: linear-gradient(145deg, #7896c1, #526f9c);
  box-shadow: 0 10px 20px rgba(82, 111, 156, 0.22);
}

.generator-trigger:hover,
.generator-submit:hover {
  color: #fff;
  border-color: #415f8b;
  background: linear-gradient(145deg, #6e8db9, #415f8b);
}

.followup-entry {
  display: grid;
  gap: 10px;
}

.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3),
.markdown-body :deep(h4) {
  margin-top: 0;
}

.markdown-body :deep(ul),
.markdown-body :deep(ol) {
  padding-left: 20px;
}

.generator-form {
  display: grid;
  gap: 6px;
}

.generator-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.catalog-hero-card {
  background:
    radial-gradient(circle at top right, rgba(160, 189, 255, 0.18), transparent 30%),
    linear-gradient(135deg, rgba(255, 255, 255, 0.94), rgba(240, 245, 255, 0.86));
}

.catalog-filter-card :deep(.el-card__body) {
  padding-top: 20px;
}

.question-table :deep(.el-table__header-wrapper th.el-table__cell) {
  backdrop-filter: blur(10px);
}

@media (max-width: 760px) {
  .generator-grid {
    grid-template-columns: 1fr;
  }
}
</style>
