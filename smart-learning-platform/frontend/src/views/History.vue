<template>
  <div class="page-stack">
    <el-card>
      <div class="section-title">
        <div>
          <h2>答题记录</h2>
          <p>按时间回看每次练习结果和 AI 分析</p>
        </div>
        <el-button type="primary" @click="$router.push('/questions')">
          <el-icon><Reading /></el-icon>
          继续练习
        </el-button>
      </div>

      <el-table :data="records" v-loading="loading" style="width: 100%">
        <el-table-column label="题目" min-width="220" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.question?.title || '题目已删除' }}
          </template>
        </el-table-column>
        <el-table-column label="科目" width="110">
          <template #default="{ row }">
            <el-tag v-if="row.question" effect="plain">{{ row.question.subject }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="user_answer" label="我的答案" width="120" show-overflow-tooltip />
        <el-table-column label="结果" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_correct ? 'success' : 'danger'" effect="plain">
              {{ row.is_correct ? '正确' : '错误' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="用时" width="100">
          <template #default="{ row }">
            {{ formatTime(row.time_spent) }}
          </template>
        </el-table-column>
        <el-table-column label="练习时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="130" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="viewAnalysis(row)">
              <el-icon><View /></el-icon>
              分析
            </el-button>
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
          {{ currentRecord.ai_analysis || '暂无 AI 分析' }}
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import api from '../api'

const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const loading = ref(false)
const records = ref([])
const analysisVisible = ref(false)
const currentRecord = ref(null)

onMounted(async () => {
  await loadHistory()
})

const loadHistory = async () => {
  loading.value = true
  try {
    const data = await api.getPracticeHistory(user.value.id)
    records.value = data.records
  } catch (error) {
    console.error(error)
  } finally {
    loading.value = false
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
</script>

<style scoped>
.analysis-dialog {
  display: grid;
  gap: 16px;
}

.record-summary {
  padding: 16px;
  background: #f9fafb;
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
  background: #ffffff;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}
</style>

