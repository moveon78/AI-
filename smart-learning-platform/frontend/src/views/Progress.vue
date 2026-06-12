<template>
  <div class="page-stack">
    <el-card v-loading="loading">
      <div class="section-title">
        <div>
          <h2>各科目学习进度</h2>
          <p>正确率、练习量和薄弱知识点集中展示</p>
        </div>
        <el-button type="primary" @click="$router.push('/questions')">
          <el-icon><VideoPlay /></el-icon>
          开始练习
        </el-button>
      </div>

      <div v-if="progresses.length > 0" class="progress-grid">
        <article v-for="progress in progresses" :key="progress.id" class="progress-card">
          <div class="progress-head">
            <h3>{{ progress.subject }}</h3>
            <strong>{{ (progress.accuracy_rate * 100).toFixed(1) }}%</strong>
          </div>

          <el-progress
            :percentage="progress.accuracy_rate * 100"
            :color="getProgressColor(progress.accuracy_rate * 100)"
            :stroke-width="10"
          />

          <div class="progress-stats">
            <div>
              <span>总题数</span>
              <strong>{{ progress.total_questions }}</strong>
            </div>
            <div>
              <span>正确数</span>
              <strong>{{ progress.correct_count }}</strong>
            </div>
          </div>

          <div v-if="progress.weak_points" class="weak-points">
            <span>薄弱知识点</span>
            <div>
              <el-tag
                v-for="(point, index) in parseWeakPoints(progress.weak_points)"
                :key="index"
                type="danger"
                effect="plain"
              >
                {{ point }}
              </el-tag>
            </div>
          </div>

          <p class="updated-at">更新时间：{{ formatDate(progress.updated_at) }}</p>
        </article>
      </div>

      <el-empty v-else description="暂无学习数据，快去练习吧" />
    </el-card>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import api from '../api'

const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const loading = ref(false)
const progresses = ref([])

onMounted(async () => {
  await loadProgress()
})

const loadProgress = async () => {
  loading.value = true
  try {
    progresses.value = await api.getLearningProgress(user.value.id)
  } catch (error) {
    console.error(error)
  } finally {
    loading.value = false
  }
}

const getProgressColor = (percentage) => {
  if (percentage >= 80) return '#16a34a'
  if (percentage >= 60) return '#d97706'
  return '#dc2626'
}

const parseWeakPoints = (points) => {
  try {
    const parsed = JSON.parse(points)
    return parsed.slice(0, 5)
  } catch {
    return []
  }
}

const formatDate = (dateStr) => {
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}
</script>

<style scoped>
.progress-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.progress-card {
  display: grid;
  gap: 16px;
  padding: 18px;
  background: #ffffff;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}

.progress-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.progress-head h3 {
  margin: 0;
  font-size: 18px;
}

.progress-head strong {
  color: var(--color-primary);
  font-size: 24px;
}

.progress-stats {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.progress-stats div {
  padding: 12px;
  background: #f9fafb;
  border-radius: var(--radius);
}

.progress-stats span,
.weak-points > span {
  display: block;
  margin-bottom: 6px;
  color: var(--color-muted);
  font-size: 13px;
}

.progress-stats strong {
  font-size: 20px;
}

.weak-points div {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.updated-at {
  margin: 0;
  color: var(--color-muted);
  font-size: 12px;
}

@media (max-width: 760px) {
  .progress-grid {
    grid-template-columns: 1fr;
  }
}
</style>

