<template>
  <div class="page-stack home-page">
    <section class="home-hero section-card">
      <div class="home-hero-grid" :class="{ 'is-empty': !currentPath }">
        <article class="featured-course-card" :class="{ 'is-empty': !currentPath }">
          <div class="featured-header">
            <div>
              <span class="section-kicker">{{ guidedIntake?.label || '继续学习' }}</span>
              <h2 class="featured-title">{{ featuredTitle }}</h2>
              <p class="featured-description">{{ featuredDescription }}</p>
            </div>
            <span class="progress-badge">{{ currentPath ? `${pathProgressPercent}% 已推进` : '等待生成路径' }}</span>
          </div>

          <div class="featured-body">
            <div class="featured-meta">
              <div class="meta-pill">
                <span>当前阶段</span>
                <strong>{{ currentStageLabel }}</strong>
              </div>
              <div class="meta-pill">
                <span>预计时长</span>
                <strong>{{ currentPath ? `${Number(currentPath.total_estimated_hours || 0).toFixed(1)}h` : '待生成' }}</strong>
              </div>
              <div class="meta-pill">
                <span>当前目标</span>
                <strong>{{ guidedIntake?.label || '系统进阶' }}</strong>
              </div>
            </div>

            <div v-if="!currentPath" class="featured-actions featured-actions-inline">
              <el-button type="primary" size="large" @click="goPrimaryAction">
                <el-icon><VideoPlay /></el-icon>
                {{ primaryActionLabel }}
              </el-button>
              <el-button size="large" @click="$router.push('/learning-plan')">
                查看完整学习规划
              </el-button>
            </div>

            <div class="featured-overview">
              <div class="overview-board">
                <span class="overview-label">{{ currentPath ? '本轮主线' : '开始前的三步' }}</span>
                <div class="overview-list">
                  <article v-for="module in featuredModules" :key="module.key" class="module-card">
                    <span class="module-badge">{{ module.badge }}</span>
                    <strong>{{ module.title }}</strong>
                    <p>{{ module.description }}</p>
                  </article>
                </div>
              </div>

              <div class="overview-spotlight">
                <span class="spotlight-label">{{ currentPath ? '继续理由' : '路径会如何工作' }}</span>
                <h3>{{ currentPath ? currentStageLabel : '先收束目标，再生成一条学习主线。' }}</h3>
                <p>{{ spotlightCopy }}</p>
                <div class="spotlight-tags">
                  <span v-for="tag in spotlightTags" :key="tag">{{ tag }}</span>
                </div>
              </div>
            </div>
          </div>

          <div v-if="currentPath" class="featured-actions">
            <el-button type="primary" size="large" @click="goPrimaryAction">
              <el-icon><VideoPlay /></el-icon>
              {{ primaryActionLabel }}
            </el-button>
            <el-button size="large" @click="$router.push('/learning-plan')">
              查看完整学习规划
            </el-button>
          </div>
        </article>

        <aside class="hero-side">
          <article class="mentor-card">
            <div class="mentor-top">
              <div>
                <span class="section-kicker">学习陪伴</span>
                <strong>{{ mentorTitle }}</strong>
                <p>{{ mentorDescription }}</p>
              </div>
            </div>
            <div class="mentor-stats">
              <div>
                <span>题目练习</span>
                <strong>{{ stats.total_questions || 0 }}</strong>
              </div>
              <div>
                <span>资源沉淀</span>
                <strong>{{ resourceCount }}</strong>
              </div>
            </div>
          </article>

          <article class="focus-card">
            <span class="section-kicker">今日重心</span>
            <strong>{{ focusSummary.title }}</strong>
            <p>{{ focusSummary.text }}</p>
            <div class="focus-tags">
              <span v-for="tag in focusSummary.tags" :key="tag">{{ tag }}</span>
            </div>
          </article>
        </aside>
      </div>
    </section>

    <section class="learning-strip">
      <div class="section-title compact">
        <div>
          <h3>路径模块</h3>
          <p>像课程卡一样浏览你当前学习主线中的重点模块。</p>
        </div>
      </div>

      <div class="module-strip">
        <button
          v-for="card in pathModuleCards"
          :key="card.key"
          type="button"
          class="pathway-card"
          :class="card.state"
          @click="$router.push('/learning-plan')"
        >
          <span class="module-step">{{ card.step }}</span>
          <strong>{{ card.title }}</strong>
          <p>{{ card.description }}</p>
          <small>{{ card.meta }}</small>
        </button>
      </div>
    </section>

    <section class="bento-grid home-bento-grid">
      <article class="section-card grouped-card bento-span-7">
        <div class="section-title compact">
          <div>
            <h3>AI 下一步建议</h3>
            <p>把下一步动作压缩成最值得现在去做的几个方向。</p>
          </div>
        </div>
        <div class="action-list">
          <article v-for="(item, index) in nextActionItems" :key="item.title" class="action-item">
            <span class="action-index">{{ index + 1 }}</span>
            <div class="action-copy">
              <strong>{{ item.title }}</strong>
              <p>{{ item.desc }}</p>
            </div>
            <el-button size="small" type="primary" plain @click="goAction(item)">{{ item.cta }}</el-button>
          </article>
        </div>
      </article>

      <article class="section-card grouped-card bento-span-5">
        <div class="section-title compact">
          <div>
            <h3>学习状态</h3>
            <p>把关键数据压缩成更容易浏览的次级状态卡。</p>
          </div>
        </div>
        <div class="status-grid">
          <div v-for="metric in metrics" :key="metric.label" class="status-tile">
            <div class="status-icon" :class="metric.class">
              <el-icon><component :is="metric.icon" /></el-icon>
            </div>
            <div>
              <span>{{ metric.label }}</span>
              <strong>{{ metric.value }}</strong>
            </div>
          </div>
        </div>
      </article>
    </section>

    <section class="bento-grid home-secondary-grid">
      <article class="section-card grouped-card bento-span-7">
        <div class="section-title compact">
          <div>
            <h3>学习资料与资源</h3>
            <p>把知识库、资源和画像沉淀收进同一组内容面板。</p>
          </div>
        </div>
        <div class="resource-grid">
          <div class="resource-tile">
            <span>画像完整度</span>
            <strong>{{ profileCompleteness }}</strong>
            <small>持续影响路径和推荐排序</small>
          </div>
          <div class="resource-tile">
            <span>课程资料</span>
            <strong>{{ materialCount }}</strong>
            <small>{{ knowledgeChunkCount }} 个知识片段</small>
          </div>
          <div class="resource-tile">
            <span>学习资源</span>
            <strong>{{ resourceCount }}</strong>
            <small>{{ completedResourceCount }} 份已完成</small>
          </div>
          <div class="resource-tile">
            <span>覆盖科目</span>
            <strong>{{ coveredSubjectCount }}</strong>
            <small>题库、路径与资源联动</small>
          </div>
        </div>

        <div class="entry-group">
          <button type="button" class="entry-card" @click="$router.push('/resources')">
            <strong>查看生成资源</strong>
            <small>继续学习讲义、导图和案例资源</small>
          </button>
          <button type="button" class="entry-card" @click="$router.push('/resources/manage')">
            <strong>补齐课程资料</strong>
            <small>导入更多课程内容，让路径更完整</small>
          </button>
          <button type="button" class="entry-card" @click="$router.push('/profile')">
            <strong>继续补全画像</strong>
            <small>让推荐和路径更贴近你的真实状态</small>
          </button>
        </div>
      </article>

      <article class="section-card grouped-card bento-span-5">
        <div class="section-title compact">
          <div>
            <h3>学科进展与常用入口</h3>
            <p>把进度浏览和高频入口拆成两组，避免抢主课程卡的注意力。</p>
          </div>
        </div>

        <div v-if="subjectEntries.length > 0" class="subject-list">
          <div v-for="[subject, stat] in subjectEntries" :key="subject" class="subject-row">
            <div class="subject-row-head">
              <span>{{ subject }}</span>
              <strong>{{ Number(stat.accuracy || 0).toFixed(1) }}%</strong>
            </div>
            <el-progress
              :percentage="Number(stat.accuracy || 0)"
              :color="getProgressColor(Number(stat.accuracy || 0))"
              :stroke-width="8"
            />
            <p>已练习 {{ stat.total }} 题，正确 {{ stat.correct }} 题</p>
          </div>
        </div>
        <el-empty v-else description="暂无学习数据，先完成一轮练习吧" :image-size="70" />

        <div class="quick-links">
          <button type="button" @click="$router.push('/practice-center')">
            <strong>进入练习中心</strong>
            <small>按科目和难度继续做题</small>
          </button>
          <button type="button" @click="$router.push('/tutor')">
            <strong>AI 辅导</strong>
            <small>围绕当前知识点继续答疑</small>
          </button>
          <button type="button" @click="$router.push('/learning-plan')">
            <strong>查看学习规划</strong>
            <small>切到路径与知识结构视角继续推进</small>
          </button>
          <button type="button" @click="$router.push({ path: '/practice-center', query: { tab: 'history' } })">
            <strong>复盘历史</strong>
            <small>查看练习记录和错误分析</small>
          </button>
        </div>
      </article>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'
import { GUIDED_STORAGE_KEY } from '../config/onboarding'

const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const guidedIntake = ref(JSON.parse(localStorage.getItem(GUIDED_STORAGE_KEY) || 'null'))
const stats = ref({
  total_questions: 0,
  correct_count: 0,
  accuracy: 0,
  subject_stats: {}
})
const profile = ref(null)
const paths = ref([])
const currentPath = ref(null)
const latestEvaluation = ref(null)
const materials = ref([])
const resources = ref([])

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
const currentStageIndex = computed(() => Math.max((currentPath.value?.current_stage || 1) - 1, 0))
const currentStage = computed(() => currentPath.value?.stages?.[currentStageIndex.value] || null)
const currentStageLabel = computed(() => {
  if (!currentPath.value?.stages?.length) return '还未开始'
  return currentStage.value?.name || `阶段 ${currentStageIndex.value + 1}`
})
const latestEvaluationSummary = computed(() => {
  if (!latestEvaluation.value) return ''
  return latestEvaluation.value.specific_feedback
    || latestEvaluation.value.motivational_message
    || '系统已生成最近一次评估。'
})

const featuredTitle = computed(() => currentPath.value?.title || guidedIntake.value?.homeTitle || '让学习主线先跑起来')
const featuredDescription = computed(() => {
  if (currentStage.value?.goals?.length) {
    return currentStage.value.goals[0]
  }
  if (currentPath.value?.description) {
    return currentPath.value.description
  }
  return guidedIntake.value?.homeDescription || '从课程、练习与资源中继续推进你的学习主线。'
})
const mentorTitle = computed(() => currentStage.value?.topics?.[0] || '我会帮你收束下一步')
const mentorDescription = computed(() => latestEvaluationSummary.value || '先把最值得做的内容放到前面，不必自己在所有功能里来回找入口。')
const spotlightCopy = computed(() => {
  if (currentPath.value) {
    return currentStage.value?.topics?.slice(0, 3).join(' · ')
      || currentPath.value.description
      || '围绕当前阶段的目标、主题和资源继续推进。'
  }
  return '画像、课程资料和第一轮练习会一起决定首页的主 CTA、推荐顺序和后续课程分组。'
})
const spotlightTags = computed(() => {
  if (currentPath.value) {
    const tags = [
      ...(currentStage.value?.topics || []),
      ...(currentStage.value?.resources || [])
    ].filter(Boolean)
    return tags.slice(0, 4).length ? tags.slice(0, 4) : ['阶段任务', '模块推进', '练习联动']
  }
  return ['学习画像', '课程资料', '练习反馈', '路径排序']
})

const primaryActionLabel = computed(() => {
  if (currentPath.value?.stages?.length) return '继续当前主线'
  const route = guidedIntake.value?.route
  if (route === '/tutor') return '进入 AI 辅导'
  if (route === '/practice-center') return '进入练习中心'
  return '生成学习路径'
})

const featuredModules = computed(() => {
  const stages = currentPath.value?.stages || []
  if (!stages.length) {
    return [
      { key: 'seed-1', badge: '学习画像', title: '补全你的学习画像', description: '让系统先理解你的目标、节奏与薄弱点。' },
      { key: 'seed-2', badge: '学习路径', title: '生成第一条学习主线', description: '把目标、资源和练习串成一条明确路线。' },
      { key: 'seed-3', badge: '练习入口', title: '开始第一轮练习', description: '做出第一批反馈后，首页推荐会更准确。' }
    ]
  }

  return stages.slice(0, 3).map((stage, index) => ({
    key: `${stage.name || 'stage'}-${index}`,
    badge: index === currentStageIndex.value ? '进行中' : index < currentStageIndex.value ? '已完成' : '下一步',
    title: stage.name || `阶段 ${index + 1}`,
    description: stage.topics?.slice(0, 2).join(' · ') || stage.goals?.[0] || '继续推进这一阶段的学习任务。'
  }))
})

const pathModuleCards = computed(() => {
  const stages = currentPath.value?.stages || []
  if (!stages.length) {
    return [
      { key: 'empty-1', step: '01', title: '等待路径生成', description: '先根据画像与练习数据生成你的课程主线。', meta: '点击后去学习路径页', state: 'upcoming' }
    ]
  }

  return stages.slice(0, 5).map((stage, index) => ({
    key: `${stage.name || 'module'}-${index}`,
    step: String(index + 1).padStart(2, '0'),
    title: stage.name || `阶段 ${index + 1}`,
    description: stage.goals?.[0] || stage.topics?.slice(0, 2).join(' · ') || '继续学习当前模块。',
    meta: `${stage.estimated_hours || 0}h · ${(stage.topics || []).length} 个知识点`,
    state: index === currentStageIndex.value ? 'current' : index < currentStageIndex.value ? 'done' : 'upcoming'
  }))
})

const focusSummary = computed(() => {
  if (latestEvaluation.value?.weaknesses_to_address?.length) {
    return {
      title: '优先补齐最近短板',
      text: latestEvaluation.value.weaknesses_to_address.slice(0, 2).join('、'),
      tags: latestEvaluation.value.next_focus_recommendations?.slice(0, 3) || []
    }
  }

  return {
    title: currentStageLabel.value,
    text: currentStage.value?.goals?.[0] || guidedIntake.value?.homeDescription || '继续围绕主线推进，不被分散入口打断。',
    tags: currentStage.value?.topics?.slice(0, 3) || ['学习路径', '练习推进', '资源联动']
  }
})

const metrics = computed(() => [
  { label: '总练习题数', value: stats.value.total_questions || 0, icon: 'Reading', class: 'teal' },
  { label: '正确率', value: `${Number(stats.value.accuracy || 0).toFixed(1)}%`, icon: 'TrendCharts', class: 'orange' },
  { label: '学习科目', value: subjectEntries.value.length, icon: 'Collection', class: 'sage' },
  { label: '生成资源', value: resourceCount.value, icon: 'FolderOpened', class: 'violet' }
])

const nextActionItems = computed(() => {
  const items = []
  if ((profile.value?.profile_completeness || 0) < 0.6) {
    items.push({
      title: '继续补全学习画像',
      desc: '画像还不够完整，先补充目标、节奏与薄弱点，后续推荐会更稳定。',
      cta: '去诊断',
      action: () => router.push('/profile')
    })
  }
  if (!materialCount.value) {
    items.push({
      title: '导入一门完整课程资料',
      desc: '先补课程资料，学习路径和资源推荐才会更像真正的课程产品。',
      cta: '去导入',
      action: () => router.push('/resources/manage')
    })
  }
  if (!currentPath.value) {
    items.push({
      title: '生成个性化学习路径',
      desc: '把画像、做题进度和资源沉淀收束成一条学习主线。',
      cta: '去规划',
      action: () => router.push('/learning-plan')
    })
  }
  if (latestEvaluation.value?.weaknesses_to_address?.length) {
    items.push({
      title: '先解决最近评估中的短板',
      desc: latestEvaluation.value.weaknesses_to_address.slice(0, 2).join('、'),
      cta: '看路径',
      action: () => router.push('/learning-plan')
    })
  }
  if (resources.value.some((item) => item.learning_status === 'in_progress')) {
    items.push({
      title: '继续正在学习中的资源',
      desc: '把已开始的讲义、导图和案例资源推进完，更容易形成闭环。',
      cta: '去资源',
      action: () => router.push('/resources')
    })
  }
  if (!items.length) {
    items.push({
      title: '开始一轮新的专项练习',
      desc: '当前核心链路已经齐备，继续练习会触发新的推荐与评估。',
      cta: '去题库',
      action: () => router.push('/practice-center')
    })
  }
  return items.slice(0, 4)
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

function goPrimaryAction() {
  if (currentPath.value?.stages?.length) {
    router.push('/learning-plan')
    return
  }
  router.push(guidedIntake.value?.route || '/learning-plan')
}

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
    paths.value = data.paths || []
    currentPath.value = paths.value[0] || null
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
  if (percentage >= 80) return '#4c8b67'
  if (percentage >= 60) return '#b88d4b'
  return '#d07176'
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
  if (Array.isArray(value)) return value.map((item) => String(item).trim()).filter(Boolean)
  if (typeof value === 'string' && value.trim()) {
    return value
      .split(/[\n,;；]/)
      .map((item) => item.replace(/^[-*]\s*/, '').trim())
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
.home-page {
  gap: 24px;
}

.home-hero {
  padding: 34px;
}

.home-hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.18fr) minmax(300px, 0.82fr);
  gap: 18px;
  align-items: stretch;
}

.featured-course-card,
.mentor-card,
.focus-card,
.grouped-card {
  border: 1px solid rgba(210, 220, 215, 0.74);
}

.featured-course-card {
  display: grid;
  gap: 22px;
  padding: 32px;
  border-radius: 36px;
  background:
    radial-gradient(circle at top right, rgba(203, 212, 227, 0.72), transparent 28%),
    linear-gradient(180deg, rgba(255, 253, 250, 0.98), rgba(245, 239, 232, 0.94));
  box-shadow: 0 24px 48px rgba(34, 37, 41, 0.06);
}

.featured-course-card.is-empty {
  gap: 20px;
}

.featured-header {
  display: flex;
  justify-content: space-between;
  gap: 18px;
  align-items: flex-start;
}

.section-kicker {
  display: inline-flex;
  color: var(--brand-700);
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.featured-header h2 {
  margin: 10px 0 10px;
  font-size: clamp(2rem, 1.7rem + 0.8vw, 3rem);
  line-height: 1.05;
  letter-spacing: -0.045em;
}

.featured-header p {
  max-width: 46ch;
  margin: 0;
  color: var(--ink-soft);
  font-size: 1.02rem;
  line-height: 1.78;
}

.progress-badge {
  display: inline-flex;
  flex: 0 0 auto;
  align-items: center;
  min-height: 38px;
  padding: 0 14px;
  color: var(--ink-strong);
  background: rgba(255, 255, 255, 0.86);
  border: 1px solid rgba(111, 133, 168, 0.16);
  border-radius: 999px;
  font-size: 0.85rem;
  font-weight: 700;
  box-shadow: 0 10px 24px rgba(34, 37, 41, 0.04);
}

.featured-meta {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.featured-body {
  display: grid;
  gap: 18px;
}

.featured-overview {
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(240px, 0.9fr);
  gap: 14px;
}

.overview-board,
.overview-spotlight {
  padding: 20px;
  border: 1px solid rgba(33, 36, 42, 0.07);
  border-radius: 28px;
  background: rgba(255, 255, 255, 0.72);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.92);
}

.overview-label,
.spotlight-label {
  display: inline-flex;
  color: var(--ink-faint);
  font-size: 0.74rem;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.overview-list {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  margin-top: 14px;
}

.overview-list .module-card {
  box-shadow: none;
  min-height: 100%;
}

.overview-spotlight {
  display: grid;
  align-content: center;
  gap: 12px;
  background:
    radial-gradient(circle at top right, rgba(202, 212, 228, 0.72), transparent 30%),
    linear-gradient(180deg, rgba(250, 246, 241, 0.94), rgba(242, 236, 229, 0.92));
}

.overview-spotlight h3 {
  margin: 0;
  font-size: 1.4rem;
  line-height: 1.2;
}

.overview-spotlight p {
  margin: 0;
  color: var(--ink-soft);
  line-height: 1.78;
}

.spotlight-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.spotlight-tags span {
  display: inline-flex;
  min-height: 30px;
  align-items: center;
  padding: 0 12px;
  color: var(--ink-default);
  background: rgba(255, 255, 255, 0.82);
  border: 1px solid rgba(111, 133, 168, 0.1);
  border-radius: 999px;
  font-size: 0.82rem;
}

.meta-pill,
.module-card,
.focus-card,
.mentor-card,
.status-tile,
.resource-tile,
.entry-card,
.pathway-card,
.action-item,
.subject-row,
.quick-links button {
  background: rgba(255, 255, 255, 0.84);
  border-radius: 26px;
  box-shadow: 0 12px 28px rgba(34, 37, 41, 0.04);
}

.meta-pill {
  padding: 14px 16px;
  border: 1px solid rgba(33, 36, 42, 0.06);
}

.meta-pill span,
.status-tile span,
.resource-tile span {
  display: block;
  color: var(--ink-faint);
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.meta-pill strong,
.resource-tile strong,
.status-tile strong {
  display: block;
  margin-top: 8px;
  color: var(--ink-strong);
  font-size: 1.08rem;
}

.featured-modules {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.module-card {
  display: grid;
  gap: 8px;
  padding: 18px;
  border: 1px solid rgba(33, 36, 42, 0.06);
}

.module-badge {
  display: inline-flex;
  width: fit-content;
  min-height: 28px;
  align-items: center;
  padding: 0 10px;
  color: var(--brand-700);
  background: rgba(111, 133, 168, 0.1);
  border-radius: 999px;
  font-size: 0.76rem;
  font-weight: 700;
}

.module-card strong,
.pathway-card strong,
.entry-card strong,
.action-copy strong,
.mentor-card strong,
.focus-card strong {
  color: var(--ink-strong);
  font-size: 1rem;
}

.module-card p,
.focus-card p,
.mentor-card p,
.entry-card small,
.resource-tile small,
.pathway-card p,
.pathway-card small,
.subject-row p,
.quick-links small,
.action-copy p {
  margin: 0;
  color: var(--ink-soft);
  line-height: 1.68;
}

.featured-actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.featured-actions-inline {
  margin-top: -2px;
}

.hero-side {
  display: grid;
  gap: 16px;
}

.mentor-card,
.focus-card,
.grouped-card {
  padding: 26px;
}

.mentor-top {
  display: grid;
  gap: 12px;
}

.mentor-stats {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-top: 18px;
}

.mentor-stats div {
  padding: 14px;
  background: rgba(247, 243, 238, 0.92);
  border-radius: 18px;
}

.mentor-stats span {
  color: var(--ink-faint);
  font-size: 0.74rem;
}

.mentor-stats strong {
  display: block;
  margin-top: 6px;
  font-size: 1.1rem;
}

.focus-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 14px;
}

.focus-tags span {
  display: inline-flex;
  min-height: 30px;
  align-items: center;
  padding: 0 12px;
  color: var(--ink-default);
  background: rgba(245, 240, 234, 0.96);
  border-radius: 999px;
  font-size: 0.82rem;
}

.learning-strip {
  display: grid;
  gap: 14px;
}

.module-strip {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 12px;
}

.pathway-card {
  display: grid;
  gap: 10px;
  padding: 18px;
  text-align: left;
  border: 1px solid rgba(33, 36, 42, 0.06);
  transition:
    transform var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-base) var(--ease-premium),
    border-color var(--motion-fast) var(--ease-standard);
}

.pathway-card:hover,
.entry-card:hover,
.quick-links button:hover {
  transform: translateY(-2px);
  border-color: rgba(111, 133, 168, 0.2);
  box-shadow: 0 18px 34px rgba(34, 37, 41, 0.07);
}

.pathway-card.current {
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(237, 241, 247, 0.94));
}

.pathway-card.done {
  background: linear-gradient(180deg, rgba(249, 246, 242, 0.98), rgba(241, 236, 231, 0.94));
}

.module-step {
  color: var(--brand-700);
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.14em;
}

.home-bento-grid,
.home-secondary-grid {
  gap: 18px;
}

.action-list,
.status-grid,
.resource-grid,
.quick-links {
  display: grid;
  gap: 12px;
}

.action-item {
  display: grid;
  grid-template-columns: 30px minmax(0, 1fr) auto;
  gap: 12px;
  align-items: center;
  padding: 14px;
  border: 1px solid rgba(33, 36, 42, 0.06);
}

.action-index {
  display: grid;
  width: 30px;
  height: 30px;
  place-items: center;
  color: var(--brand-700);
  background: rgba(111, 133, 168, 0.12);
  border-radius: 50%;
  font-size: 0.82rem;
  font-weight: 700;
}

.status-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.status-tile {
  display: flex;
  gap: 12px;
  align-items: center;
  padding: 16px;
  border: 1px solid rgba(33, 36, 42, 0.06);
}

.status-icon {
  display: grid;
  width: 50px;
  height: 50px;
  place-items: center;
  border-radius: 18px;
  font-size: 1.3rem;
}

.status-icon.teal {
  color: #607d67;
  background: rgba(226, 236, 228, 0.96);
}

.status-icon.orange {
  color: #aa8252;
  background: rgba(245, 235, 219, 0.96);
}

.status-icon.sage {
  color: #6f85a8;
  background: rgba(231, 237, 246, 0.96);
}

.status-icon.violet {
  color: #8b7863;
  background: rgba(241, 234, 226, 0.96);
}

.resource-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.resource-tile {
  padding: 18px;
  border: 1px solid rgba(33, 36, 42, 0.06);
}

.entry-group,
.subject-list {
  display: grid;
  gap: 12px;
  margin-top: 16px;
}

.entry-card,
.quick-links button {
  display: grid;
  gap: 6px;
  width: 100%;
  padding: 16px 18px;
  text-align: left;
  border: 1px solid rgba(33, 36, 42, 0.06);
  transition:
    transform var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-base) var(--ease-premium),
    border-color var(--motion-fast) var(--ease-standard);
}

.subject-row {
  padding: 16px;
  border: 1px solid rgba(33, 36, 42, 0.06);
}

.subject-row-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 8px;
}

.subject-row-head strong {
  color: var(--ink-strong);
}

.quick-links {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  margin-top: 18px;
}

@media (max-width: 1180px) {
  .home-hero-grid,
  .home-bento-grid,
  .home-secondary-grid {
    grid-template-columns: 1fr;
  }

  .featured-overview {
    grid-template-columns: 1fr;
  }

  .overview-list {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .module-strip {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 900px) {
  .featured-meta,
  .resource-grid,
  .status-grid,
  .quick-links,
  .module-strip {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .overview-list {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

}

@media (max-width: 760px) {
  .home-hero {
    padding: 18px;
  }

  .featured-course-card,
  .mentor-card,
  .focus-card,
  .grouped-card {
    padding: 18px;
  }

  .featured-header,
  .featured-actions,
  .action-item {
    grid-template-columns: 1fr;
    flex-direction: column;
  }

  .featured-meta,
  .overview-list,
  .resource-grid,
  .status-grid,
  .quick-links,
  .module-strip,
  .mentor-stats {
    grid-template-columns: 1fr;
  }

  .featured-actions :deep(.el-button),
  .action-item :deep(.el-button) {
    width: 100%;
  }
}
</style>
