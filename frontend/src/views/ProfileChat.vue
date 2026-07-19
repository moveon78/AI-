<template>
  <div class="page-stack portrait-page">
    <section class="portrait-hero">
      <div class="portrait-avatar">{{ (user.username || '学')[0] }}</div>
      <div class="hero-copy">
        <span class="eyebrow">对话式学习画像</span>
        <h2>{{ user.username || '学习者' }}的学习画像</h2>
        <p>画像会服务于学习路径、资源、AI 辅导和复盘；已确认的信息不会被一次行为直接改写。</p>
      </div>
      <div class="hero-facts">
        <div><span>当前学习目标</span><strong>{{ goalText }}</strong></div>
        <div><span>画像完整度</span><strong>{{ percent(completeness) }}</strong></div>
        <div><span>最近更新</span><strong>{{ formatDateTime(currentProfile?.updated_at) }}</strong></div>
      </div>
      <el-button type="primary" class="complete-button" @click="openPortraitDialog">继续完善画像</el-button>
    </section>

    <section class="portrait-section">
      <div class="section-heading">
        <div>
          <span class="eyebrow">画像管理</span>
          <h3>已建立的学习画像</h3>
          <p>每项结论都带有判断依据和可信程度，你可以确认或随时修正。</p>
        </div>
        <el-button plain :loading="refreshing" @click="refreshPortrait">根据最新学习记录更新</el-button>
      </div>

      <div class="dimension-grid">
        <article v-for="item in portraitCards" :key="item.key" class="dimension-card">
          <div class="dimension-head">
            <span>{{ item.label }}</span>
            <el-tag :type="item.confirmed ? 'success' : 'info'" effect="plain" size="small">
              {{ item.confirmed ? '已确认' : '待确认' }}
            </el-tag>
          </div>
          <strong class="dimension-value">{{ item.value }}</strong>
          <p class="dimension-evidence">{{ item.evidence || '等待你的回答或学习记录补充依据' }}</p>
          <div class="confidence-row">
            <span>可信程度 {{ percent(item.confidence) }}</span>
            <el-progress :percentage="Math.round(item.confidence * 100)" :show-text="false" :stroke-width="6" />
          </div>
          <div class="dimension-actions">
            <el-button v-if="!item.confirmed && item.value !== '待了解'" link type="primary" @click="confirmDimension(item)">确认</el-button>
            <el-button link type="primary" @click="editDimension(item)">{{ item.confirmed ? '修改' : '填写 / 修改' }}</el-button>
          </div>
        </article>
      </div>
    </section>

    <section class="portrait-bottom">
      <article class="linkage-panel">
        <div class="section-heading compact">
          <div>
            <span class="eyebrow">画像联动</span>
            <h3>让下一步学习更贴合你</h3>
          </div>
        </div>
        <div class="linkage-list">
          <button v-for="item in recommendations" :key="item.label" type="button" @click="router.push(item.path)">
            <strong>{{ item.label }}</strong><span>{{ item.description }}</span><b>›</b>
          </button>
        </div>
      </article>

      <article class="history-panel">
        <div class="section-heading compact">
          <div>
            <span class="eyebrow">更新记录</span>
            <h3>画像依据与历史</h3>
          </div>
        </div>
        <div v-if="portraitHistory.length" class="history-list">
          <div v-for="(item, index) in portraitHistory.slice(0, 5)" :key="`${item.at}-${index}`" class="history-item">
            <span>{{ labelFor(item.dimension) }}</span>
            <p>{{ sourceFor(item.source) }} · {{ item.reason }}</p>
            <small>{{ formatDateTime(item.at) }}{{ item.applied === false ? ' · 已保留为建议，未覆盖已确认结论' : '' }}</small>
          </div>
        </div>
        <p v-else class="empty-inline">完成一次对话或学习活动后，这里会显示画像更新依据。</p>
      </article>
    </section>

    <section class="privacy-section">
      <div>
        <span class="eyebrow">隐私与偏好</span>
        <h3>由你掌控画像数据</h3>
      </div>
      <div class="setting-list">
        <label><span><strong>画像自动更新</strong><small>根据练习、错题、复盘、资源、AI 提问和路径完成情况补充未确认维度。</small></span><el-switch v-model="settings.auto_update" @change="saveSettings" /></label>
        <label><span><strong>个性化推荐</strong><small>允许学习路径、学习资源、AI 辅导和复盘读取画像结论。</small></span><el-switch v-model="settings.personalized_recommendations" @change="saveSettings" /></label>
      </div>
      <div class="privacy-actions">
        <el-button @click="exportPortrait">导出画像数据</el-button>
        <el-button type="danger" plain @click="resetPortrait">重置画像</el-button>
      </div>
    </section>

    <el-drawer v-model="drawerVisible" title="完善学习画像" direction="rtl" size="min(520px, 92vw)" :close-on-click-modal="false">
      <div class="dialog-intro">
        <span class="eyebrow">对话式构建</span>
        <h3>每次只回答一个问题</h3>
        <p>我们会保留对话进度，并把本轮结论写入对应画像维度。</p>
      </div>
      <div class="dialog-progress"><span>已完成 {{ answeredTurns }} 轮</span><span>当前问题</span></div>
      <div class="question-card">{{ activeQuestion }}</div>
      <div v-if="lastDialogue" class="last-dialogue"><small>上一轮反馈</small><p>{{ lastDialogue }}</p></div>
      <el-input v-model="answerInput" type="textarea" :autosize="{ minRows: 4, maxRows: 7 }" :disabled="dialogLoading" placeholder="用自己的话回答即可，也可以补充或修正已有结论。" @keydown.ctrl.enter.prevent="sendPortraitAnswer" />
      <div class="drawer-actions">
        <el-button @click="drawerVisible = false">稍后再答</el-button>
        <el-button type="primary" :loading="dialogLoading" @click="sendPortraitAnswer">提交本题</el-button>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useRouter } from 'vue-router'
import api from '../api'

const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const currentProfile = ref(null)
const drawerVisible = ref(false)
const answerInput = ref('')
const dialogLoading = ref(false)
const refreshing = ref(false)
const suggestedQuestions = ref([])
const settings = ref({ auto_update: true, personalized_recommendations: true })

const dimensionMeta = [
  ['knowledge_base', '知识基础'], ['cognitive_style', '认知风格'], ['learning_pace', '学习节奏'], ['goal_orientation', '学习目标'],
  ['error_tendency', '易错倾向'], ['explanation_preference', '讲解偏好'], ['resource_preference', '资源偏好'], ['study_time', '学习时间'],
]
const dimensions = computed(() => currentProfile.value?.portrait_dimensions || {})
const portraitCards = computed(() => dimensionMeta.map(([key, label]) => {
  const item = dimensions.value[key] || {}
  return { key, label, value: displayValue(item.value), evidence: (item.evidence || []).join('；'), confidence: Number(item.confidence || 0), confirmed: !!item.confirmed }
}))
const completeness = computed(() => Number(currentProfile.value?.profile_completeness || 0))
const goalText = computed(() => displayValue(dimensions.value.goal_orientation?.value))
const portraitHistory = computed(() => currentProfile.value?.portrait_history || [])
const recommendations = computed(() => currentProfile.value?.recommendations || [])
const answeredTurns = computed(() => (currentProfile.value?.chat_history || []).filter(item => item.role === 'user').length)
const activeQuestion = computed(() => suggestedQuestions.value[0] || '你希望在接下来一段时间重点达成什么学习目标？')
const lastDialogue = computed(() => {
  const history = currentProfile.value?.chat_history || []
  return [...history].reverse().find(item => item.role === 'assistant')?.content || ''
})

onMounted(loadPortrait)

async function loadPortrait() {
  try {
    const result = await api.getProfile(user.value.id)
    if (result.exists && result.profile) {
      applyProfile(result.profile)
      suggestedQuestions.value = inferQuestion()
      return
    }
    await initializePortrait()
  } catch {
    ElMessage.error('学习画像加载失败，请稍后重试')
  }
}

async function initializePortrait() {
  const result = await api.initProfile(user.value.id)
  suggestedQuestions.value = (result.next_questions || []).slice(0, 1)
  const profile = await api.getProfile(user.value.id)
  if (profile.profile) applyProfile(profile.profile)
}

function applyProfile(profile) {
  currentProfile.value = profile
  settings.value = { ...settings.value, ...(profile.portrait_settings || {}) }
}

function openPortraitDialog() {
  suggestedQuestions.value = suggestedQuestions.value.length ? suggestedQuestions.value.slice(0, 1) : inferQuestion()
  drawerVisible.value = true
}

async function sendPortraitAnswer() {
  const message = answerInput.value.trim()
  if (!message || dialogLoading.value) return
  dialogLoading.value = true
  try {
    const result = await api.profileChat(user.value.id, message)
    answerInput.value = ''
    if (result.updated_profile) applyProfile(result.updated_profile)
    else await loadPortrait()
    suggestedQuestions.value = (result.next_questions || []).slice(0, 1)
    if (!suggestedQuestions.value.length) suggestedQuestions.value = inferQuestion()
    ElMessage.success('本轮回答已写入学习画像')
  } catch {
    ElMessage.error('本轮画像更新失败，请稍后重试')
  } finally {
    dialogLoading.value = false
  }
}

async function confirmDimension(item) {
  try {
    const result = await api.confirmProfileDimension(user.value.id, item.key)
    applyProfile(result.profile)
    ElMessage.success('已确认，系统会保护这项结论')
  } catch {}
}

async function editDimension(item) {
  try {
    const { value } = await ElMessageBox.prompt(`填写“${item.label}”的当前结论`, '修改学习画像', {
      inputValue: item.value === '待了解' ? '' : item.value,
      inputPlaceholder: '例如：更适合先看示例，再做专项练习',
      confirmButtonText: '保存并确认', cancelButtonText: '取消', inputPattern: /\S/,
      inputErrorMessage: '请输入画像结论',
    })
    const result = await api.updateProfileDimension(user.value.id, item.key, { value, confirmed: true })
    applyProfile(result.profile)
    ElMessage.success('画像已更新并确认')
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.error('保存画像失败')
  }
}

async function refreshPortrait() {
  refreshing.value = true
  try {
    const result = await api.refreshProfile(user.value.id)
    applyProfile(result.profile)
    ElMessage.success('已根据最新学习记录检查画像')
  } catch {} finally { refreshing.value = false }
}

async function saveSettings() {
  try {
    const result = await api.updateProfileSettings(user.value.id, settings.value)
    applyProfile(result.profile)
  } catch { await loadPortrait() }
}

async function exportPortrait() {
  try {
    const result = await api.exportProfile(user.value.id)
    const blob = new Blob([buildPortraitMarkdown(result)], { type: 'text/markdown;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `学习画像-${new Date().toISOString().slice(0, 10)}.md`
    link.click()
    URL.revokeObjectURL(url)
    ElMessage.success('Markdown 画像报告已导出')
  } catch {}
}

function buildPortraitMarkdown(report) {
  const profile = report?.profile || currentProfile.value || {}
  const dimensions = profile.portrait_dimensions || {}
  const history = profile.portrait_history || []
  const portraitSettings = { auto_update: true, personalized_recommendations: true, ...(profile.portrait_settings || {}) }
  const exportedAt = formatDateTime(report?.exported_at || new Date().toISOString())
  const rows = dimensionMeta.map(([key, label]) => {
    const item = dimensions[key] || {}
    return `| ${label} | ${markdownInline(displayValue(item.value))} | ${percent(item.confidence)} | ${item.confirmed ? '已确认' : '待确认'} |`
  })
  const details = dimensionMeta.map(([key, label]) => {
    const item = dimensions[key] || {}
    const evidence = Array.isArray(item.evidence) && item.evidence.length ? item.evidence : ['暂无，等待后续对话或学习记录补充']
    return [
      `### ${label}`,
      `- 当前结论：${markdownText(displayValue(item.value))}`,
      `- 判断依据：${evidence.map(markdownText).join('；')}`,
      `- 可信程度：${percent(item.confidence)}`,
      `- 用户状态：${item.confirmed ? '已确认（自动行为不会直接覆盖）' : '待确认'}`,
    ].join('\n')
  }).join('\n\n')
  const historyLines = history.length
    ? history.map(item => `- **${labelFor(item.dimension)}**｜${sourceFor(item.source)}｜${markdownText(item.reason || '画像更新')}｜${formatDateTime(item.at)}${item.applied === false ? '（已保留为建议，未覆盖已确认结论）' : ''}`).join('\n')
    : '- 暂无更新记录。'

  return [
    '# 学习画像报告',
    '',
    `> 导出时间：${exportedAt}`,
    '',
    '## 基础信息',
    `- 用户：${markdownText(user.value?.username || '学习者')}`,
    `- 当前学习目标：${markdownText(displayValue(dimensions.goal_orientation?.value))}`,
    `- 画像完整度：${percent(profile.profile_completeness)}`,
    `- 最近更新时间：${formatDateTime(profile.updated_at)}`,
    '',
    '## 画像概览',
    '| 维度 | 当前结论 | 可信程度 | 状态 |',
    '| --- | --- | --- | --- |',
    ...rows,
    '',
    '## 维度详情',
    details,
    '',
    '## 更新依据与历史',
    historyLines,
    '',
    '## 隐私与偏好',
    `- 画像自动更新：${portraitSettings.auto_update ? '已开启' : '已关闭'}`,
    `- 个性化推荐：${portraitSettings.personalized_recommendations ? '已开启' : '已关闭'}`,
    '',
    '_本报告由智能刷题学习平台生成，供学习者查看、确认和管理个人学习画像。_',
    '',
  ].join('\n')
}

async function resetPortrait() {
  try {
    await ElMessageBox.confirm('重置会清空当前画像结论与对话进度，但不会删除练习、错题和复盘数据。', '确认重置画像', { type: 'warning', confirmButtonText: '确认重置', cancelButtonText: '取消' })
    const result = await api.resetProfile(user.value.id)
    applyProfile(result.profile)
    suggestedQuestions.value = inferQuestion()
    ElMessage.success('画像已重置，可重新开始对话构建')
  } catch {}
}

function inferQuestion() {
  const missing = portraitCards.value.find(item => item.value === '待了解')
  const questions = {
    knowledge_base: '你目前学习到哪个章节？哪一部分最有把握？', cognitive_style: '遇到新知识时，你更喜欢先看例子、先听讲解，还是先动手尝试？',
    learning_pace: '你希望每天以怎样的节奏学习：短时高频，还是一次集中完成？', goal_orientation: '你希望接下来通过学习重点达成什么目标？',
    error_tendency: '最近哪类题或哪一步最容易让你出错？', explanation_preference: 'AI 讲解时，你更希望看到步骤、生活化例子还是先给结论？',
    resource_preference: '你更愿意用讲义、导图、代码示例、阅读材料还是分步演示学习？', study_time: '你通常在哪个时段学习效率最高？',
  }
  return [questions[missing?.key] || questions.goal_orientation]
}

function displayValue(value) {
  if (!value || value === 'None') return '待了解'
  return String(value)
}
function markdownText(value) { return String(value || '').replace(/[\r\n]+/g, ' ').trim() || '待了解' }
function markdownInline(value) { return markdownText(value).replace(/\|/g, '\\|') }
function percent(value) { return `${Math.round(Number(value || 0) * 100)}%` }
function labelFor(key) { return dimensionMeta.find(item => item[0] === key)?.[1] || (key === 'all' ? '全部画像' : '画像更新') }
function sourceFor(source) {
  return ({ manual: '用户确认', chat: '画像对话', practice: '练习记录', wrong_question: '错题归档', review: '复盘记录', resource: '资源使用', ai_tutor: 'AI 辅导', learning_path: '学习路径', init: '初始画像' })[source] || '系统更新'
}
function formatDateTime(value) {
  if (!value) return '尚未更新'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '刚刚'
  return date.toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
}
</script>

<style scoped>
.portrait-page { gap: 18px; }
.portrait-hero, .portrait-section, .portrait-bottom > article, .privacy-section { background: rgba(255, 255, 255, .88); border: 1px solid rgba(214, 221, 234, .78); border-radius: 24px; box-shadow: 0 12px 32px rgba(70, 85, 115, .06); }
.portrait-hero { display: grid; grid-template-columns: auto minmax(220px, 1fr) minmax(360px, 1.15fr) auto; gap: 20px; align-items: center; padding: 22px 26px; }
.portrait-avatar { display: grid; place-items: center; width: 54px; height: 54px; border-radius: 18px; color: #fff; font-size: 22px; font-weight: 800; background: linear-gradient(135deg, #4f7dc7, #7c9ed2); }
.eyebrow { display: block; color: #5e71d9; font-size: 12px; font-weight: 700; letter-spacing: .04em; }
.hero-copy h2, .section-heading h3, .privacy-section h3 { margin: 4px 0 0; color: #202939; font-size: 22px; }
.hero-copy p, .section-heading p { margin: 7px 0 0; color: #758198; line-height: 1.65; font-size: 14px; }
.hero-facts { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.hero-facts div { padding-left: 14px; border-left: 1px solid #e7eaf1; }
.hero-facts span, .hero-facts strong { display: block; }
.hero-facts span { color: #8791a4; font-size: 12px; }.hero-facts strong { margin-top: 5px; color: #34425a; font-size: 14px; line-height: 1.45; }
.complete-button { white-space: nowrap; }
.portrait-section, .privacy-section { padding: 24px 28px; }
.section-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 18px; margin-bottom: 18px; }.section-heading.compact { margin-bottom: 14px; }
.dimension-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 13px; }
.dimension-card { min-height: 205px; padding: 16px; border: 1px solid #e5eaf3; border-radius: 16px; background: linear-gradient(180deg, #fff, #f9fbff); display: flex; flex-direction: column; }
.dimension-head { display: flex; justify-content: space-between; align-items: center; color: #6d7990; font-size: 13px; }.dimension-value { margin-top: 13px; color: #28364c; font-size: 16px; line-height: 1.55; }
.dimension-evidence { min-height: 39px; margin: 8px 0 auto; color: #8490a3; font-size: 12px; line-height: 1.6; }.confidence-row { display: grid; grid-template-columns: auto 1fr; gap: 8px; align-items: center; margin-top: 13px; color: #8993a5; font-size: 11px; }.dimension-actions { display: flex; justify-content: flex-end; gap: 4px; margin-top: 8px; }
.portrait-bottom { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }.portrait-bottom > article { padding: 22px 24px; }
.linkage-list { display: grid; gap: 8px; }.linkage-list button { display: grid; grid-template-columns: 112px minmax(0, 1fr) auto; gap: 10px; align-items: center; width: 100%; padding: 11px 12px; border: 1px solid #edf0f6; border-radius: 12px; background: #fbfcff; text-align: left; cursor: pointer; }.linkage-list button:hover { border-color: #bbcaff; background: #f4f7ff; }.linkage-list strong { color: #405ad0; font-size: 13px; }.linkage-list span { color: #718098; font-size: 12px; }.linkage-list b { color: #7b8bb1; font-size: 19px; }
.history-list { display: grid; gap: 10px; max-height: 220px; overflow-y: auto; }.history-item { padding-bottom: 10px; border-bottom: 1px solid #eff2f6; }.history-item span { color: #435dca; font-size: 12px; font-weight: 700; }.history-item p { margin: 4px 0; color: #647188; font-size: 13px; line-height: 1.45; }.history-item small, .empty-inline { color: #99a2b2; font-size: 12px; }
.privacy-section { display: grid; grid-template-columns: minmax(200px, .7fr) minmax(320px, 1.3fr) auto; gap: 24px; align-items: center; }.setting-list { display: grid; gap: 12px; }.setting-list label { display: flex; align-items: center; justify-content: space-between; gap: 16px; }.setting-list strong, .setting-list small { display: block; }.setting-list strong { color: #39475c; font-size: 14px; }.setting-list small { margin-top: 4px; color: #8993a4; font-size: 12px; line-height: 1.45; }.privacy-actions { display: flex; flex-direction: column; gap: 9px; white-space: nowrap; }
.dialog-intro h3 { margin: 5px 0; color: #27344a; }.dialog-intro p { margin: 0; color: #758198; line-height: 1.65; }.dialog-progress { display: flex; justify-content: space-between; margin: 24px 0 10px; color: #8290a6; font-size: 13px; }.question-card { padding: 18px; border: 1px solid #dce5ff; border-radius: 16px; background: #f7f9ff; color: #344867; font-size: 16px; line-height: 1.7; }.last-dialogue { margin: 16px 0; padding: 12px; border-left: 3px solid #a9bbf4; background: #fbfcff; }.last-dialogue small { color: #74829a; }.last-dialogue p { margin: 5px 0 0; color: #59677d; line-height: 1.6; font-size: 13px; }.drawer-actions { display: flex; justify-content: flex-end; gap: 10px; margin-top: 16px; }
@media (max-width: 1200px) { .portrait-hero { grid-template-columns: auto 1fr auto; }.hero-facts { grid-column: 2 / -1; }.dimension-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 760px) { .portrait-hero, .portrait-bottom, .privacy-section { grid-template-columns: 1fr; }.hero-facts { grid-column: auto; }.dimension-grid { grid-template-columns: 1fr; }.privacy-actions { flex-direction: row; }.portrait-section, .privacy-section { padding: 20px; }.section-heading { flex-direction: column; }.linkage-list button { grid-template-columns: 92px minmax(0, 1fr) auto; } }
</style>
