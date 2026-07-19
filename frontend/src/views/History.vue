<template>
  <div class="page-stack history-page" :class="{ embedded }">
    <el-card>
      <div class="section-title">
        <div>
          <h2>答题记录</h2>
          <p v-if="!embedded">按时间回看每次练习结果和 AI 分析</p>
        </div>
        <el-button v-if="!embedded" type="primary" @click="$router.push('/practice-center')">
          <el-icon><Reading /></el-icon>
          继续练习
        </el-button>
      </div>

      <el-table
        :data="records"
        v-loading="loading"
        style="width: 100%"
        :height="embedded ? 420 : undefined"
        row-key="id"
      >
        <el-table-column label="题目" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.question?.title || '题目已删除' }}
          </template>
        </el-table-column>
        <el-table-column label="科目" width="100" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.question?.subject || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="结果" width="88">
          <template #default="{ row }">
            <el-tag :type="row.is_correct ? 'success' : 'danger'" effect="plain" size="small">
              {{ row.is_correct ? '正确' : '错误' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="用时" width="88">
          <template #default="{ row }">
            {{ formatTime(row.time_spent) }}
          </template>
        </el-table-column>
        <el-table-column label="时间" width="150" show-overflow-tooltip>
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <div class="history-actions">
              <el-button size="small" @click="viewAnalysis(row)">分析</el-button>
              <el-button size="small" type="primary" plain @click="openFollowup(row)">追问</el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="analysisVisible" title="AI 答题分析" width="660px">
      <div v-if="currentRecord" class="analysis-dialog">
        <div class="record-summary">
          <h3>{{ currentRecord.question?.title || '题目已删除' }}</h3>
          <div class="record-meta">
            <span>我的答案：{{ currentRecord.user_answer }}</span>
            <el-tag :type="currentRecord.is_correct ? 'success' : 'danger'" effect="plain">
              {{ currentRecord.is_correct ? '正确' : '错误' }}
            </el-tag>
          </div>
        </div>

        <div class="analysis-box text-block">
          <div class="markdown-body" v-html="renderMarkdown(currentRecord.ai_analysis || '暂无 AI 分析')"></div>
        </div>
        <el-button type="primary" class="full-button" @click="openFollowup(currentRecord)">
          继续追问这道题
        </el-button>
      </div>
    </el-dialog>

    <QuestionFollowupDialog
      v-model="followupVisible"
      :user-id="user.id"
      scenario="practice_followup"
      :conversation-key="String(currentRecord?.id || selectedFollowupRecord?.id || '')"
      :title="`${selectedFollowupRecord?.question?.title || '题目'} · 练习历史追问`"
      :subject="selectedFollowupRecord?.question?.subject || ''"
      :context="followupContext"
      :intro-message="followupIntro"
      :segment-options="followupSegments"
      placeholder="例如：我为什么会在这一步想错？能不能再给我一个对比例子？"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { marked } from 'marked'
import api from '../api'
import QuestionFollowupDialog from '../components/QuestionFollowupDialog.vue'

defineProps({
  embedded: { type: Boolean, default: false }
})

const route = useRoute()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const loading = ref(false)
const records = ref([])
const analysisVisible = ref(false)
const currentRecord = ref(null)
const selectedFollowupRecord = ref(null)
const followupVisible = ref(false)

const followupSegments = computed(() => splitAnalysisSegments(selectedFollowupRecord.value?.ai_analysis || ''))
const followupIntro = computed(() => {
  if (!selectedFollowupRecord.value?.question) return ''
  return `这是你之前做过的一道题，我们可以继续复盘。\n\n你可以勾选 AI 分析里还没看懂的地方，或者直接输入你想继续追问的问题。`
})
const followupContext = computed(() => {
  const record = selectedFollowupRecord.value
  if (!record?.question) return ''
  return [
    `题目：${record.question.title}`,
    `题干：${record.question.content || ''}`,
    `我的答案：${record.user_answer || ''}`,
    `正确答案：${record.question.correct_answer || ''}`,
    `标准解析：${record.question.explanation || ''}`,
    `AI分析：${record.ai_analysis || ''}`,
    `作答结果：${record.is_correct ? '正确' : '错误'}`
  ].filter(Boolean).join('\n')
})

onMounted(async () => {
  await loadHistory()
  openRecordFromQuery()
})

watch(
  () => route.query.record_id,
  () => {
    openRecordFromQuery()
  }
)

const loadHistory = async () => {
  loading.value = true
  try {
    const data = await api.getPracticeHistory(user.value.id, { limit: 30 })
    records.value = data.records || []
  } catch (error) {
    console.error(error)
  } finally {
    loading.value = false
  }
}

function openRecordFromQuery() {
  const recordId = typeof route.query.record_id === 'string' ? route.query.record_id : ''
  if (!recordId || !records.value.length) return
  const match = records.value.find((item) => String(item.id) === recordId)
  if (!match) return
  if (match.is_correct) {
    viewAnalysis(match)
  } else {
    openFollowup(match)
  }
}

const formatTime = (seconds) => {
  const mins = Math.floor(seconds / 60)
  const secs = seconds % 60
  return `${mins}分${secs}秒`
}

const formatDate = (dateStr) => {
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

const viewAnalysis = (record) => {
  currentRecord.value = record
  analysisVisible.value = true
}

function openFollowup(record) {
  selectedFollowupRecord.value = record
  followupVisible.value = true
}

function renderMarkdown(content) {
  return marked.parse(content || '')
}

function splitAnalysisSegments(text) {
  return String(text || '')
    .split(/\n{2,}/)
    .map(item => item.replace(/^#{1,6}\s*/gm, '').trim())
    .filter(item => item.length >= 12)
    .slice(0, 8)
    .map(item => ({
      label: item.length > 48 ? `${item.slice(0, 48)}...` : item,
      value: item
    }))
}
</script>

<style scoped>
.history-actions {
  display: flex;
  gap: 8px;
}

.analysis-dialog {
  display: grid;
  gap: 16px;
}

.record-summary {
  padding: 16px;
  background: var(--surface-muted);
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}

.record-summary h3 {
  margin: 0 0 12px;
}

.record-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  color: var(--color-muted);
}

.analysis-box {
  padding: 16px;
  background: var(--surface-strong);
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}

.full-button {
  width: 100%;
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
</style>
