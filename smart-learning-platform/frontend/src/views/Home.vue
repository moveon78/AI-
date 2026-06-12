<template>
  <div class="page-stack">
    <section class="overview-panel section-card">
      <div class="overview-copy">
        <el-tag type="primary" effect="plain">今日学习工作台</el-tag>
        <h2>欢迎回来，{{ user.username || '学习者' }}</h2>
        <p>从题库、进度和 AI 推荐中快速找到下一步练习方向。</p>
      </div>
      <div class="overview-actions">
        <el-button type="primary" @click="$router.push('/questions')">
          <el-icon><Reading /></el-icon>
          浏览题库
        </el-button>
        <el-button @click="startRandomPractice">
          <el-icon><VideoPlay /></el-icon>
          随机练习
        </el-button>
      </div>
    </section>

    <section class="metric-grid">
      <el-card v-for="metric in metrics" :key="metric.label" class="metric-card">
        <div class="metric-icon" :class="metric.class">
          <el-icon><component :is="metric.icon" /></el-icon>
        </div>
        <div>
          <div class="metric-value">{{ metric.value }}</div>
          <div class="metric-label">{{ metric.label }}</div>
        </div>
      </el-card>
    </section>

    <section class="content-grid">
      <el-card>
        <template #header>
          <div class="section-title">
            <div>
              <h3>各科目学习情况</h3>
              <p>根据历史练习记录统计正确率</p>
            </div>
            <el-button text type="primary" @click="$router.push('/progress')">
              查看进度
            </el-button>
          </div>
        </template>

        <div v-if="subjectEntries.length > 0" class="subject-list">
          <div v-for="[subject, stat] in subjectEntries" :key="subject" class="subject-row">
            <div class="subject-row-head">
              <span>{{ subject }}</span>
              <strong>{{ Number(stat.accuracy || 0).toFixed(1) }}%</strong>
            </div>
            <el-progress
              :percentage="Number(stat.accuracy || 0)"
              :color="getProgressColor(Number(stat.accuracy || 0))"
              :stroke-width="10"
            />
            <p>已练习 {{ stat.total }} 题，正确 {{ stat.correct }} 题</p>
          </div>
        </div>
        <el-empty v-else description="暂无学习数据，先去题库完成一次练习吧" />
      </el-card>

      <el-card>
        <template #header>
          <div class="section-title">
            <div>
              <h3>快速开始</h3>
              <p>常用学习入口</p>
            </div>
          </div>
        </template>

        <div class="quick-list">
          <button type="button" @click="$router.push('/questions')">
            <el-icon><Reading /></el-icon>
            <span>
              <strong>题库练习</strong>
              <small>筛选科目与难度</small>
            </span>
          </button>
          <button type="button" @click="$router.push('/profile')">
            <el-icon><UserFilled /></el-icon>
            <span>
              <strong>学情诊断</strong>
              <small>AI对话构建学习画像</small>
            </span>
          </button>
          <button type="button" @click="$router.push('/tutor')">
            <el-icon><ChatDotRound /></el-icon>
            <span>
              <strong>AI 辅导</strong>
              <small>即时多模态答疑</small>
            </span>
          </button>
          <button type="button" @click="$router.push('/learning-path')">
            <el-icon><Guide /></el-icon>
            <span>
              <strong>学习路径</strong>
              <small>AI规划的个性化路线</small>
            </span>
          </button>
          <button type="button" @click="$router.push('/resources')">
            <el-icon><FolderOpened /></el-icon>
            <span>
              <strong>资源中心</strong>
              <small>多智能体生成资源</small>
            </span>
          </button>
          <button type="button" @click="$router.push('/import')">
            <el-icon><UploadFilled /></el-icon>
            <span>
              <strong>资料导入</strong>
              <small>批量导入题目(JSON/CSV)</small>
            </span>
          </button>
          <button type="button" @click="$router.push('/recommendations')">
            <el-icon><MagicStick /></el-icon>
            <span>
              <strong>AI 推荐</strong>
              <small>生成个性化建议</small>
            </span>
          </button>
          <button type="button" @click="$router.push('/history')">
            <el-icon><Clock /></el-icon>
            <span>
              <strong>复盘历史</strong>
              <small>查看答案与分析</small>
            </span>
          </button>
        </div>
      </el-card>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'

const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const stats = ref({
  total_questions: 0,
  correct_count: 0,
  accuracy: 0,
  subject_stats: {}
})

const subjectEntries = computed(() => Object.entries(stats.value.subject_stats || {}))
const metrics = computed(() => [
  { label: '总练习题数', value: stats.value.total_questions || 0, icon: 'Reading', class: 'blue' },
  { label: '正确题数', value: stats.value.correct_count || 0, icon: 'Select', class: 'green' },
  { label: '正确率', value: `${Number(stats.value.accuracy || 0).toFixed(1)}%`, icon: 'TrendCharts', class: 'orange' },
  { label: '学习科目', value: subjectEntries.value.length, icon: 'Collection', class: 'red' }
])

onMounted(async () => {
  await loadStatistics()
})

const loadStatistics = async () => {
  try {
    stats.value = await api.getPracticeStatistics(user.value.id)
  } catch (error) {
    console.error(error)
  }
}

const getProgressColor = (percentage) => {
  if (percentage >= 80) return '#16a34a'
  if (percentage >= 60) return '#d97706'
  return '#dc2626'
}

const startRandomPractice = async () => {
  try {
    const data = await api.getQuestions({ limit: 1 })
    if (data.length > 0) {
      router.push(`/practice/${data[0].id}`)
    } else {
      ElMessage.warning('暂无题目')
    }
  } catch (error) {
    console.error(error)
  }
}
</script>

<style scoped>
.overview-panel {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 22px;
}

.overview-copy h2 {
  margin: 12px 0 8px;
  font-size: 26px;
}

.overview-copy p {
  margin: 0;
  color: var(--color-muted);
}

.overview-actions {
  display: flex;
  gap: 10px;
}

.metric-card :deep(.el-card__body) {
  display: flex;
  align-items: center;
  gap: 14px;
}

.metric-icon {
  display: grid;
  width: 48px;
  height: 48px;
  flex: 0 0 auto;
  place-items: center;
  border-radius: var(--radius);
  font-size: 22px;
}

.metric-icon.blue {
  color: #2563eb;
  background: #eff6ff;
}

.metric-icon.green {
  color: #16a34a;
  background: #f0fdf4;
}

.metric-icon.orange {
  color: #d97706;
  background: #fffbeb;
}

.metric-icon.red {
  color: #dc2626;
  background: #fef2f2;
}

.metric-value {
  font-size: 28px;
  font-weight: 800;
  line-height: 1;
}

.metric-label {
  margin-top: 8px;
  color: var(--color-muted);
  font-size: 13px;
}

.subject-list {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.subject-row-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 8px;
  font-weight: 700;
}

.subject-row p {
  margin: 8px 0 0;
  color: var(--color-muted);
  font-size: 13px;
}

.quick-list {
  display: grid;
  gap: 12px;
}

.quick-list button {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 14px;
  text-align: left;
  color: var(--color-text);
  cursor: pointer;
  background: #f9fafb;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}

.quick-list button:hover {
  border-color: var(--color-primary);
}

.quick-list .el-icon {
  color: var(--color-primary);
  font-size: 22px;
}

.quick-list span {
  display: grid;
  gap: 4px;
}

.quick-list small {
  color: var(--color-muted);
}

@media (max-width: 760px) {
  .overview-panel,
  .overview-actions {
    align-items: stretch;
    flex-direction: column;
  }
}
</style>

