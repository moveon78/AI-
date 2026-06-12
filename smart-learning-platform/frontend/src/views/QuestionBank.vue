<template>
  <div class="page-stack">
    <el-card>
      <div class="section-title">
        <div>
          <h2>题库分类</h2>
          <p>按科目归档题目，点击分类可快速筛选。</p>
        </div>
        <el-tag effect="plain">共 {{ totalQuestions }} 题</el-tag>
      </div>

      <div class="category-grid" v-loading="categoryLoading">
        <button
          v-for="category in categories"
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
            <p>按更具体的专业方向继续筛选题目。</p>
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
            <small>简单 {{ item.easy }} / 中等 {{ item.medium }} / 困难 {{ item.hard }}</small>
          </button>
        </div>
      </div>
    </el-card>

    <el-card>
      <div class="toolbar">
        <el-select v-model="filters.subject" placeholder="选择科目" clearable @change="loadQuestions">
          <el-option
            v-for="subject in subjects"
            :key="subject"
            :label="subject"
            :value="subject"
          />
        </el-select>

        <el-select v-model="filters.difficulty" placeholder="选择难度" clearable @change="loadQuestions">
          <el-option label="简单" value="easy" />
          <el-option label="中等" value="medium" />
          <el-option label="困难" value="hard" />
        </el-select>

        <el-select v-model="filters.category" placeholder="选择专业方向" clearable @change="loadQuestions">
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
      </div>

      <el-table :data="questions" style="width: 100%" v-loading="loading">
        <el-table-column prop="id" label="ID" width="72" />
        <el-table-column prop="title" label="题目标题" min-width="220" show-overflow-tooltip />
        <el-table-column prop="subject" label="科目" width="110">
          <template #default="{ row }">
            <el-tag effect="plain">{{ row.subject }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="category" label="专业方向" min-width="150" show-overflow-tooltip>
          <template #default="{ row }">
            <el-tag type="primary" effect="plain">{{ row.category || '通用专题' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="difficulty" label="难度" width="100">
          <template #default="{ row }">
            <el-tag :type="getDifficultyType(row.difficulty)" effect="plain">
              {{ getDifficultyText(row.difficulty) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="question_type" label="题型" width="120">
          <template #default="{ row }">
            {{ getQuestionTypeText(row.question_type) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="210" fixed="right">
          <template #default="{ row }">
            <div class="table-actions">
              <el-button type="primary" size="small" @click="startPractice(row.id)">
                <el-icon><VideoPlay /></el-icon>
                练习
              </el-button>
              <el-button size="small" @click="viewDetail(row.id)">
                <el-icon><View /></el-icon>
                详情
              </el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="detailVisible" title="题目详情" width="680px">
      <div v-if="currentQuestion" class="detail-dialog">
        <div class="detail-head">
          <div>
            <h3>{{ currentQuestion.title }}</h3>
            <p>{{ currentQuestion.content }}</p>
          </div>
          <div class="detail-tags">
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
            <span>正确答案</span>
            <strong>{{ currentQuestion.correct_answer }}</strong>
          </div>
          <div>
            <span>解析</span>
            <p>{{ currentQuestion.explanation || '暂无解析' }}</p>
          </div>
        </div>

        <el-button type="primary" class="full-button" @click="getAIExplanation" :loading="aiLoading">
          <el-icon><MagicStick /></el-icon>
          获取 AI 详细讲解
        </el-button>

        <div v-if="aiExplanation" class="ai-note text-block">
          {{ aiExplanation }}
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'

const router = useRouter()
const loading = ref(false)
const categoryLoading = ref(false)
const questions = ref([])
const subjects = ref([])
const categories = ref([])
const filters = ref({
  subject: '',
  difficulty: '',
  category: ''
})
const totalQuestions = computed(() => categories.value.reduce((sum, item) => sum + item.total, 0))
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

const detailVisible = ref(false)
const currentQuestion = ref(null)
const aiExplanation = ref('')
const aiLoading = ref(false)

onMounted(async () => {
  await loadSubjects()
  await loadCategories()
  await loadQuestions()
})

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
    subjects.value = data.subjects
  } catch (error) {
    console.error(error)
  }
}

const loadCategories = async () => {
  categoryLoading.value = true
  try {
    const data = await api.getQuestionCategories()
    categories.value = data.categories
  } catch (error) {
    console.error(error)
  } finally {
    categoryLoading.value = false
  }
}

const loadQuestions = async () => {
  loading.value = true
  try {
    const params = { limit: 1000 }
    if (filters.value.subject) params.subject = filters.value.subject
    if (filters.value.difficulty) params.difficulty = filters.value.difficulty
    if (filters.value.category) params.category = filters.value.category

    questions.value = await api.getQuestions(params)
  } catch (error) {
    console.error(error)
  } finally {
    loading.value = false
  }
}

const selectCategory = async (subject) => {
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
    fill_blank: '填空题',
    essay: '问答题'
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
  } finally {
    aiLoading.value = false
  }
}
</script>

<style scoped>
.specialization-panel {
  margin-top: 18px;
}

.specialization-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
  gap: 12px;
}

.category-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
  gap: 12px;
}

.category-item,
.specialization-item {
  display: grid;
  gap: 8px;
  padding: 14px;
  text-align: left;
  color: var(--color-text);
  background: #ffffff;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  cursor: pointer;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.category-item {
  min-height: 112px;
}

.category-item:hover,
.category-item.active,
.specialization-item:hover,
.specialization-item.active {
  border-color: var(--color-primary);
  box-shadow: 0 10px 24px rgba(37, 99, 235, 0.12);
}

.category-item span,
.specialization-item span {
  color: var(--color-muted);
  font-size: 13px;
}

.category-item strong,
.specialization-item strong {
  font-size: 28px;
}

.category-item small,
.specialization-item small {
  color: var(--color-muted);
  line-height: 1.6;
}

.toolbar .el-select {
  width: 200px;
}

.table-actions {
  display: flex;
  gap: 8px;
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
  color: #374151;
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
  padding: 14px;
  background: #f9fafb;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}

.answer-panel {
  display: grid;
  gap: 14px;
}

.answer-panel span {
  display: block;
  margin-bottom: 6px;
  color: var(--color-muted);
  font-size: 13px;
}

.answer-panel p {
  margin: 0;
  line-height: 1.8;
}

.full-button {
  width: 100%;
}
</style>
