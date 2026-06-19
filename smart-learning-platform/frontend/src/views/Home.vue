<template>
  <div class="page-stack">
    <section class="overview-panel section-card">
      <div class="overview-copy">
        <el-tag type="primary" effect="plain">个性化学习工作台</el-tag>
        <h2>欢迎回来，{{ user.username || '学习者' }}</h2>
        <p>这里汇总你的学习画像、课程知识库、学习路径、资源沉淀与最近评估，方便你直接进入下一步。</p>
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

    <section class="content-grid triple">
      <el-card>
        <template #header>
          <div class="section-title">
            <div>
              <h3>AI 下一步行动</h3>
              <p>根据路径、评估、画像和知识库给出的下一轮建议。</p>
            </div>
          </div>
        </template>

        <div v-if="nextActionItems.length" class="action-list">
          <article v-for="(item, index) in nextActionItems" :key="index" class="action-item">
            <div class="action-index">{{ index + 1 }}</div>
            <div class="action-copy">
              <strong>{{ item.title }}</strong>
              <p>{{ item.desc }}</p>
            </div>
            <el-button size="small" type="primary" plain @click="goAction(item)">
              {{ item.cta }}
            </el-button>
          </article>
        </div>
        <el-empty v-else description="先完成一次学情诊断或做题练习，系统会生成下一步建议" />
      </el-card>

      <el-card>
        <template #header>
          <div class="section-title">
            <div>
              <h3>当前学习主线</h3>
              <p>路径、阶段和最近评估会在这里汇总。</p>
            </div>
          </div>
        </template>

        <div v-if="currentPath" class="snapshot-card">
          <div class="snapshot-top">
            <strong>{{ currentPath.title || '学习路径' }}</strong>
            <el-tag type="success" effect="plain">
              {{ currentStageLabel }}
            </el-tag>
          </div>
          <p>{{ currentPath.description || '系统已根据你的画像和练习情况生成学习路线。' }}</p>
          <div class="snapshot-meta">
            <span>预计 {{ Number(currentPath.total_estimated_hours || 0).toFixed(1) }} 小时</span>
            <span>{{ currentPath.stages?.length || 0 }} 个阶段</span>
          </div>
          <el-progress :percentage="pathProgressPercent" :stroke-width="9" />
          <div class="mini-tags">
            <el-tag
              v-for="topic in currentStageTopics"
              :key="topic"
              size="small"
              effect="plain"
              type="primary"
            >
              {{ topic }}
            </el-tag>
          </div>
          <div class="inline-actions">
            <el-button size="small" type="primary" @click="$router.push('/learning-path')">查看路径</el-button>
            <el-button size="small" @click="$router.push('/resources')">查看资源</el-button>
          </div>
        </div>
        <el-empty v-else description="还没有学习路径，可从 AI 推荐或学习路径页开始生成" />

        <div class="divider"></div>

        <div v-if="latestEvaluation" class="snapshot-card soft">
          <div class="snapshot-top">
            <strong>最近学习评估</strong>
            <span class="score-chip">{{ Number(latestEvaluation.overall_score || 0).toFixed(0) }}</span>
          </div>
          <p>{{ latestEvaluationSummary }}</p>
          <div class="mini-tags">
            <el-tag
              v-for="item in (latestEvaluation.weaknesses_to_address || []).slice(0, 4)"
              :key="item"
              size="small"
              type="danger"
              effect="plain"
            >
              {{ item }}
            </el-tag>
          </div>
        </div>
        <el-empty v-else description="暂无评估报告" :image-size="68" />
      </el-card>

      <el-card>
        <template #header>
          <div class="section-title">
            <div>
              <h3>知识库与资源沉淀</h3>
              <p>证明系统已经具备课程知识库与多模态资源能力。</p>
            </div>
          </div>
        </template>

        <div class="asset-grid">
          <div class="asset-box">
            <span>画像完整度</span>
            <strong>{{ profileCompleteness }}</strong>
            <small>对话式画像持续更新</small>
          </div>
          <div class="asset-box">
            <span>课程资料</span>
            <strong>{{ materialCount }}</strong>
            <small>{{ knowledgeChunkCount }} 个知识片段</small>
          </div>
          <div class="asset-box">
            <span>生成资源</span>
            <strong>{{ resourceCount }}</strong>
            <small>{{ completedResourceCount }} 份已学完</small>
          </div>
          <div class="asset-box">
            <span>覆盖科目</span>
            <strong>{{ coveredSubjectCount }}</strong>
            <small>题库 / 资源 / 资料联动</small>
          </div>
        </div>

        <div class="quick-list compact">
          <button type="button" @click="$router.push('/import')">
            <el-icon><UploadFilled /></el-icon>
            <span>
              <strong>继续导入课程资料</strong>
              <small>补齐一门完整课程的知识库</small>
            </span>
          </button>
          <button type="button" @click="$router.push('/resources')">
            <el-icon><FolderOpened /></el-icon>
            <span>
              <strong>查看生成资源</strong>
              <small>讲义、导图、代码、动画分镜</small>
            </span>
          </button>
          <button type="button" @click="$router.push('/tutor')">
            <el-icon><ChatDotRound /></el-icon>
            <span>
              <strong>进入 AI 辅导</strong>
              <small>结合知识库与画像继续答疑</small>
            </span>
          </button>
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
              <small>题目与课程资料双导入</small>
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
const profile = ref(null)
const currentPath = ref(null)
const latestEvaluation = ref(null)
const materials = ref([])
const resources = ref([])
const latestEvaluationSummary = computed(() => {
  if (!latestEvaluation.value) return ''
  return latestEvaluation.value.specific_feedback
    || latestEvaluation.value.motivational_message
    || '系统已生成最近一次评估。'
})

const subjectEntries = computed(() => Object.entries(stats.value.subject_stats || {}))
const materialCount = computed(() => materials.value.length)
const knowledgeChunkCount = computed(() => materials.value.reduce((sum, item) => sum + Number(item.chunk_count || 0), 0))
const resourceCount = computed(() => resources.value.length)
const completedResourceCount = computed(() => resources.value.filter(item => item.learning_status === 'completed').length)
const coveredSubjectCount = computed(() => {
  const subjectSet = new Set([
    ...Object.keys(stats.value.subject_stats || {}),
    ...materials.value.map(item => item.subject).filter(Boolean),
    ...resources.value.map(item => item.subject).filter(Boolean)
  ])
  return subjectSet.size
})
const profileCompleteness = computed(() => `${Math.round((profile.value?.profile_completeness || 0) * 100)}%`)
const pathProgressPercent = computed(() => {
  if (!currentPath.value?.stages?.length) return 0
  const current = Math.min(currentPath.value.current_stage || 1, currentPath.value.stages.length)
  return Math.round((current / currentPath.value.stages.length) * 100)
})
const currentStageLabel = computed(() => {
  if (!currentPath.value?.stages?.length) return '暂无阶段'
  const index = Math.max((currentPath.value.current_stage || 1) - 1, 0)
  return currentPath.value.stages[index]?.name || `阶段 ${index + 1}`
})
const currentStageTopics = computed(() => {
  if (!currentPath.value?.stages?.length) return []
  const index = Math.max((currentPath.value.current_stage || 1) - 1, 0)
  return (currentPath.value.stages[index]?.topics || []).slice(0, 5)
})

const metrics = computed(() => [
  { label: '总练习题数', value: stats.value.total_questions || 0, icon: 'Reading', class: 'blue' },
  { label: '正确题数', value: stats.value.correct_count || 0, icon: 'Select', class: 'green' },
  { label: '正确率', value: `${Number(stats.value.accuracy || 0).toFixed(1)}%`, icon: 'TrendCharts', class: 'orange' },
  { label: '学习科目', value: subjectEntries.value.length, icon: 'Collection', class: 'red' },
  { label: '知识片段', value: knowledgeChunkCount.value, icon: 'Files', class: 'teal' },
  { label: '生成资源', value: resourceCount.value, icon: 'FolderOpened', class: 'violet' }
])

const nextActionItems = computed(() => {
  const items = []
  if ((profile.value?.profile_completeness || 0) < 0.6) {
    items.push({
      title: '继续补全学习画像',
      desc: '你的学习画像还不够完整，先补充目标、薄弱点和学习节奏，后续推荐会更准。',
      cta: '去诊断',
      action: () => router.push('/profile')
    })
  }
  if (!materialCount.value) {
    items.push({
      title: '导入一门完整课程资料',
      desc: '比赛要求强调课程知识库，建议先沉淀至少一门课程的讲义、笔记或教材摘要。',
      cta: '去导入',
      action: () => router.push('/import')
    })
  }
  if (!currentPath.value) {
    items.push({
      title: '生成个性化学习路径',
      desc: '把画像、做题进度和薄弱点串起来，形成可演示的阶段式路线。',
      cta: '去规划',
      action: () => router.push('/learning-path')
    })
  }
  if (latestEvaluation.value?.weaknesses_to_address?.length) {
    items.push({
      title: '优先复盘最近短板',
      desc: `最近评估提示先处理：${latestEvaluation.value.weaknesses_to_address.slice(0, 2).join('、')}。`,
      cta: '去路径页',
      action: () => router.push('/learning-path')
    })
  }
  if (resources.value.filter(item => item.learning_status === 'in_progress').length) {
    items.push({
      title: '续学正在进行中的资源',
      desc: '你已有未学完的讲义/导图/案例资源，继续推进更容易形成闭环。',
      cta: '去资源',
      action: () => router.push('/resources')
    })
  }
  if (!items.length) {
    items.push({
      title: '开始一轮新的专项练习',
      desc: '当前核心链路已经齐备，可以继续刷题并触发新的资源、评估和路径更新。',
      cta: '去题库',
      action: () => router.push('/questions')
    })
  }
  return items.slice(0, 5)
})

onMounted(async () => {
  await Promise.all([
    loadStatistics(),
    loadProfile(),
    loadPaths(),
    loadEvaluations(),
    loadMaterials(),
    loadResources()
  ])
})

const loadStatistics = async () => {
  try {
    stats.value = await api.getPracticeStatistics(user.value.id)
  } catch (error) {
    console.error(error)
  }
}

const loadProfile = async () => {
  try {
    const data = await api.getProfile(user.value.id)
    if (data.exists) profile.value = data.profile
  } catch (error) {
    console.error(error)
  }
}

const loadPaths = async () => {
  try {
    const data = await api.getPaths(user.value.id)
    currentPath.value = (data.paths || [])[0] || null
  } catch (error) {
    console.error(error)
  }
}

const loadEvaluations = async () => {
  try {
    const data = await api.getEvaluations(user.value.id, { limit: 1 })
    latestEvaluation.value = normalizeEvaluation((data.evaluations || [])[0] || null)
  } catch (error) {
    console.error(error)
  }
}

const loadMaterials = async () => {
  try {
    const data = await api.getMaterials(user.value.id)
    materials.value = data.materials || []
  } catch (error) {
    console.error(error)
  }
}

const loadResources = async () => {
  try {
    const data = await api.getUserResources(user.value.id, { limit: 200 })
    resources.value = data.resources || []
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

function goAction(item) {
  item.action?.()
}

function cleanJsonLikeText(text) {
  return String(text || '')
    .replace(/```json/gi, '')
    .replace(/```/g, '')
    .replace(/[“”]/g, '"')
    .replace(/[‘’]/g, '"')
    .replace(/：/g, ':')
    .trim()
}

function parseJsonLikeText(text) {
  const cleaned = cleanJsonLikeText(text)
  if (!cleaned) return null
  const candidates = [cleaned]
  const match = cleaned.match(/\{[\s\S]*\}/)
  if (match) candidates.unshift(match[0])
  for (const candidate of candidates) {
    try {
      return JSON.parse(candidate)
    } catch {}
  }
  return null
}

function normalizeStringList(value) {
  if (Array.isArray(value)) return value.map(item => String(item).trim()).filter(Boolean)
  if (typeof value === 'string' && value.trim()) {
    return value
      .split(/[\n,;；]/)
      .map(item => item.replace(/^[-*]\s*/, '').trim())
      .filter(Boolean)
  }
  return []
}

function normalizeEvaluation(raw) {
  if (!raw) return null
  let payload = { ...raw }
  const embedded = parseJsonLikeText(raw.report) || parseJsonLikeText(raw.specific_feedback)
  if (embedded && typeof embedded === 'object') {
    payload = { ...payload, ...embedded }
  }
  const specificFeedback = typeof payload.specific_feedback === 'string'
    ? cleanJsonLikeText(payload.specific_feedback)
    : ''
  return {
    ...payload,
    strengths: normalizeStringList(payload.strengths),
    weaknesses_to_address: normalizeStringList(payload.weaknesses_to_address),
    next_focus_recommendations: normalizeStringList(payload.next_focus_recommendations),
    motivational_message: typeof payload.motivational_message === 'string' ? payload.motivational_message.trim() : '',
    specific_feedback: /^[\[{]/.test(specificFeedback) ? '' : specificFeedback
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
  line-height: 1.8;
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

.metric-icon.blue { color: #2563eb; background: #eff6ff; }
.metric-icon.green { color: #16a34a; background: #f0fdf4; }
.metric-icon.orange { color: #d97706; background: #fffbeb; }
.metric-icon.red { color: #dc2626; background: #fef2f2; }
.metric-icon.teal { color: #0f766e; background: #f0fdfa; }
.metric-icon.violet { color: #7c3aed; background: #f5f3ff; }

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

.content-grid.triple {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.action-list {
  display: grid;
  gap: 12px;
}

.action-item {
  display: grid;
  grid-template-columns: 34px minmax(0, 1fr) auto;
  gap: 12px;
  align-items: center;
  padding: 12px;
  background: #f9fafb;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}

.action-index {
  display: grid;
  width: 34px;
  height: 34px;
  place-items: center;
  border-radius: 50%;
  background: #eff6ff;
  color: #2563eb;
  font-weight: 800;
}

.action-copy strong {
  display: block;
}

.action-copy p {
  margin: 6px 0 0;
  color: var(--color-muted);
  line-height: 1.7;
  font-size: 13px;
}

.snapshot-card {
  padding: 14px;
  background: #f9fafb;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}

.snapshot-card.soft {
  background: #f8fafc;
}

.snapshot-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.snapshot-card p {
  margin: 10px 0;
  color: var(--color-muted);
  line-height: 1.7;
}

.snapshot-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 12px;
  color: var(--color-muted);
  font-size: 13px;
}

.mini-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}

.inline-actions {
  display: flex;
  gap: 10px;
  margin-top: 14px;
}

.divider {
  height: 1px;
  margin: 18px 0;
  background: var(--color-border);
}

.score-chip {
  display: inline-flex;
  min-width: 46px;
  justify-content: center;
  padding: 6px 10px;
  color: #1d4ed8;
  background: #dbeafe;
  border-radius: 999px;
  font-weight: 800;
}

.asset-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 16px;
}

.asset-box {
  padding: 14px;
  background: #f9fafb;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}

.asset-box span {
  display: block;
  color: var(--color-muted);
  font-size: 12px;
}

.asset-box strong {
  display: block;
  margin-top: 6px;
  font-size: 24px;
}

.asset-box small {
  display: block;
  margin-top: 6px;
  color: var(--color-muted);
  line-height: 1.6;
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

.quick-list.compact {
  margin-top: 8px;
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

@media (max-width: 1180px) {
  .content-grid.triple {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .overview-panel,
  .overview-actions,
  .action-item,
  .inline-actions {
    align-items: stretch;
    flex-direction: column;
    grid-template-columns: 1fr;
  }

  .asset-grid {
    grid-template-columns: 1fr;
  }
}
</style>
