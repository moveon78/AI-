<template>
  <div class="page-stack">
    <section class="profile-hero">
      <el-card>
        <div class="profile-info">
          <div class="avatar-ring">
            <span>{{ (user.username || '学')[0] }}</span>
          </div>
          <div class="hero-copy">
            <h2>AI 学情诊断</h2>
            <p>通过连续对话补全你的学习画像，后续推荐、路径和辅导都会参考这份画像。</p>
          </div>
          <div class="hero-side">
            <div class="hero-progress">
              <span>画像完整度</span>
              <strong>{{ (completeness * 100).toFixed(0) }}%</strong>
            </div>
            <el-progress :percentage="completeness * 100" :stroke-width="8" :color="'#2563eb'" />
          </div>
        </div>
      </el-card>
    </section>

    <section class="profile-layout">
      <aside class="profile-side">
        <el-card>
          <div class="side-section">
            <h3>学习画像</h3>
            <div class="dim-grid">
              <div
                v-for="item in portraitCards"
                :key="item.label"
                class="dim-item"
                :class="[item.tone, { filled: item.filled }]"
              >
                <div class="dim-icon">
                  <el-icon><component :is="item.icon" /></el-icon>
                </div>
                <span class="dim-label">{{ item.label }}</span>
                <strong>{{ item.value }}</strong>
                <small>{{ item.hint }}</small>
              </div>
            </div>
          </div>
        </el-card>

        <el-card>
          <div class="side-section">
            <h3>画像提炼</h3>
            <div class="metric-row">
              <span>已识别维度</span>
              <strong>{{ resolvedDimensionCount }}/6</strong>
            </div>
            <div class="metric-row">
              <span>累计对话轮次</span>
              <strong>{{ dialogueTurns }}</strong>
            </div>
            <div class="metric-row">
              <span>最近更新</span>
              <strong>{{ lastUpdatedText }}</strong>
            </div>
            <div class="summary-panel">
              <span class="dim-label">系统总结</span>
              <p>{{ diagnosisSummary }}</p>
            </div>
            <div class="next-panel">
              <span class="dim-label">下一步建议</span>
              <div class="tag-wrap">
                <el-tag
                  v-for="item in nextActions"
                  :key="item"
                  type="success"
                  effect="plain"
                >
                  {{ item }}
                </el-tag>
              </div>
            </div>
          </div>
        </el-card>

        <el-card>
          <div class="side-section">
            <h3>诊断线索</h3>
            <div class="metric-row">
              <span>已练习题数</span>
              <strong>{{ stats.total_questions || 0 }}</strong>
            </div>
            <div class="metric-row">
              <span>总体正确率</span>
              <strong>{{ formatPercent(stats.accuracy || 0) }}</strong>
            </div>
            <div class="tag-panel">
              <span class="dim-label">薄弱环节</span>
              <div class="tag-wrap">
                <el-tag
                  v-for="(wp, i) in weakPointList.slice(0, 6)"
                  :key="i"
                  type="danger"
                  effect="plain"
                >
                  {{ wp }}
                </el-tag>
                <span v-if="!weakPointList.length" class="empty-note">先聊聊你的难点，系统会慢慢补全。</span>
              </div>
            </div>
            <div class="tag-panel">
              <span class="dim-label">感兴趣科目</span>
              <div class="tag-wrap">
                <el-tag
                  v-for="(interest, i) in subjectInterestList.slice(0, 6)"
                  :key="i"
                  effect="plain"
                  type="primary"
                >
                  {{ interest }}
                </el-tag>
                <span v-if="!subjectInterestList.length" class="empty-note">你告诉我正在学什么，我会把它记录进画像。</span>
              </div>
            </div>
          </div>
        </el-card>

        <el-card>
          <div class="side-section">
            <h3>推荐切入点</h3>
            <button
              v-for="(prompt, i) in starterPrompts"
              :key="i"
              type="button"
              class="prompt-chip"
              @click="usePrompt(prompt)"
            >
              {{ prompt }}
            </button>
          </div>
        </el-card>
      </aside>

      <section class="chat-section">
        <el-card class="chat-card">
          <div class="chat-topbar">
            <div>
              <strong>连续诊断对话</strong>
              <p>系统会保留最近对话，不会每次都从头开始。</p>
            </div>
            <el-button text type="primary" @click="restartProfile" :loading="loading">
              重新初始化画像
            </el-button>
          </div>

          <div class="chat-messages" ref="msgContainer" @scroll="handleMessageScroll">
            <div
              v-for="(msg, i) in messages"
              :key="i"
              class="chat-msg"
              :class="msg.role"
            >
              <div class="msg-avatar">
                <span v-if="msg.role === 'assistant'">AI</span>
                <span v-else>我</span>
              </div>
              <div class="msg-bubble" v-html="renderMarkdown(msg.content)"></div>
            </div>

            <div v-if="loading" class="chat-msg assistant">
              <div class="msg-avatar"><span>AI</span></div>
              <div class="msg-bubble typing">
                <span class="dot"></span><span class="dot"></span><span class="dot"></span>
              </div>
            </div>
          </div>
          <el-button v-if="!followLatest" text type="primary" size="small" @click="scrollToLatest">回到最新</el-button>

          <div class="chat-input-row">
            <el-input
              v-model="inputMsg"
              placeholder="例如：我最近在学 Python，函数和列表题错得比较多。"
              @keyup.enter="sendMessage"
              :disabled="loading"
              size="large"
              type="textarea"
              :autosize="{ minRows: 1, maxRows: 4 }"
            />
            <el-button type="primary" @click="sendMessage" :loading="loading" size="large">
              发送
            </el-button>
          </div>

          <div v-if="suggestedQuestions.length" class="quick-questions">
            <span class="dim-label">建议继续补充：</span>
            <el-button
              v-for="(q, i) in suggestedQuestions"
              :key="i"
              size="small"
              round
              @click="usePrompt(q)"
            >
              {{ q }}
            </el-button>
          </div>
        </el-card>
      </section>
    </section>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import api from '../api'

const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const messages = ref([])
const inputMsg = ref('')
const loading = ref(false)
const currentProfile = ref(null)
const completeness = ref(0)
const suggestedQuestions = ref([])
const msgContainer = ref(null)
const followLatest = ref(true)
const stats = ref({ total_questions: 0, accuracy: 0 })

const weakPointList = computed(() => normalizeList(currentProfile.value?.weak_points))
const subjectInterestList = computed(() => normalizeList(currentProfile.value?.subject_interests))

const profileSummary = computed(() => ({
  knowledgeBase: formatKnowledgeBase(currentProfile.value?.knowledge_base),
  cognitiveStyle: currentProfile.value?.cognitive_style || '待了解',
  learningPace: currentProfile.value?.learning_pace || '待了解',
  goalOrientation: currentProfile.value?.goal_orientation || '待了解',
}))

const portraitCards = computed(() => [
  {
    label: '知识基础',
    icon: 'Reading',
    tone: 'tone-blue',
    value: profileSummary.value.knowledgeBase,
    hint: '当前掌握层次',
    filled: profileSummary.value.knowledgeBase !== '待了解',
  },
  {
    label: '认知风格',
    icon: 'Compass',
    tone: 'tone-violet',
    value: profileSummary.value.cognitiveStyle,
    hint: '更偏理解还是演练',
    filled: profileSummary.value.cognitiveStyle !== '待了解',
  },
  {
    label: '学习节奏',
    icon: 'Timer',
    tone: 'tone-teal',
    value: profileSummary.value.learningPace,
    hint: '快节奏 or 慢精学',
    filled: profileSummary.value.learningPace !== '待了解',
  },
  {
    label: '学习目标',
    icon: 'Flag',
    tone: 'tone-amber',
    value: profileSummary.value.goalOrientation,
    hint: '提分 / 竞赛 / 项目',
    filled: profileSummary.value.goalOrientation !== '待了解',
  },
  {
    label: '薄弱环节',
    icon: 'Warning',
    tone: 'tone-rose',
    value: weakPointList.value[0] || '待了解',
    hint: weakPointList.value.length > 1 ? `另有 ${weakPointList.value.length - 1} 个待强化点` : '待补充错因',
    filled: weakPointList.value.length > 0,
  },
  {
    label: '兴趣方向',
    icon: 'Star',
    tone: 'tone-sky',
    value: subjectInterestList.value[0] || '待了解',
    hint: subjectInterestList.value.length > 1 ? `另有 ${subjectInterestList.value.length - 1} 个兴趣科目` : '待补充科目兴趣',
    filled: subjectInterestList.value.length > 0,
  },
])

const resolvedDimensionCount = computed(() => portraitCards.value.filter(item => item.filled).length)
const dialogueTurns = computed(() => messages.value.filter(item => item.role === 'user').length)
const lastUpdatedText = computed(() => formatDateTime(currentProfile.value?.updated_at || currentProfile.value?.created_at))
const diagnosisSummary = computed(() => {
  const parts = []
  if (subjectInterestList.value.length) parts.push(`当前更关注 ${subjectInterestList.value.join('、')}`)
  if (weakPointList.value.length) parts.push(`主要薄弱点集中在 ${weakPointList.value.join('、')}`)
  if (profileSummary.value.learningPace !== '待了解') parts.push(`适合采用「${profileSummary.value.learningPace}」节奏推进`)
  if (profileSummary.value.goalOrientation !== '待了解') parts.push(`当前目标偏向「${profileSummary.value.goalOrientation}」`)
  return parts.length
    ? `${parts.join('；')}。`
    : '当前画像还在补全阶段，继续补充你的学习目标、节奏和薄弱点后，系统会生成更稳定的个性化建议。'
})

const nextActions = computed(() => {
  const actions = []
  if (!subjectInterestList.value.length) actions.push('补充正在学习的课程与知识点')
  if (!weakPointList.value.length) actions.push('说明最近最常出错的题型或章节')
  if (stats.value.total_questions < 10) actions.push('先完成一轮基础练习，方便系统建立判断')
  if (profileSummary.value.goalOrientation === '待了解') actions.push('补充学习目标，便于后续路径规划')
  return actions.length
    ? actions.slice(0, 4)
    : ['画像已较完整，可以去学习路径页生成阶段计划', '也可以进入 AI 辅导继续针对难点提问']
})

const starterPrompts = computed(() => {
  const prompts = [
    '我目前主要在学 Python，函数和列表经常出错',
    '我准备考试，想提高做题正确率',
    '我学得比较慢，喜欢先听解释再做题',
  ]
  if (stats.value.total_questions > 0) {
    prompts.unshift('你结合我的做题进度，帮我判断薄弱点')
  }
  return prompts
})

onMounted(async () => {
  await Promise.all([loadProfileAndHistory(), loadStats()])
})

async function loadProfileAndHistory() {
  loading.value = true
  try {
    const res = await api.getProfile(user.value.id)
    if (res.exists && res.profile) {
      currentProfile.value = res.profile
      completeness.value = res.profile.profile_completeness || 0
      messages.value = res.profile.chat_history?.length
        ? res.profile.chat_history.map(normalizeAssistantMessage)
        : [{ role: 'assistant', content: '欢迎回来，我们继续完善你的学习画像。你最近学得最吃力的是哪一块？' }]
      suggestedQuestions.value = inferSuggestedQuestions()
    } else {
      const initRes = await api.initProfile(user.value.id)
      if (initRes.initial_message) {
        messages.value = [{ role: 'assistant', content: normalizeAssistantContent(initRes.initial_message) }]
      }
      suggestedQuestions.value = initRes.next_questions || []
      await loadProfileOnly()
    }
  } catch {
    messages.value = [{ role: 'assistant', content: '你好！我是你的 AI 学情诊断助手。告诉我你正在学什么、哪里最吃力，我会帮你整理学习画像。' }]
    suggestedQuestions.value = inferSuggestedQuestions()
  } finally {
    loading.value = false
    scrollToBottom()
  }
}

async function loadProfileOnly() {
  try {
    const res = await api.getProfile(user.value.id)
    if (res.exists && res.profile) {
      currentProfile.value = res.profile
      completeness.value = res.profile.profile_completeness || 0
    }
  } catch {}
}

async function loadStats() {
  try {
    stats.value = await api.getPracticeStatistics(user.value.id)
  } catch {}
}

async function sendMessage() {
  const msg = inputMsg.value.trim()
  if (!msg || loading.value) return

  messages.value.push({ role: 'user', content: msg })
  inputMsg.value = ''
  suggestedQuestions.value = []
  loading.value = true
  scrollToBottom()

  try {
    const res = await api.profileChat(user.value.id, msg)
    messages.value.push({ role: 'assistant', content: normalizeAssistantContent(res.response || '') })
    suggestedQuestions.value = res.next_questions?.length ? res.next_questions : inferSuggestedQuestions()
    if (res.completeness !== undefined) completeness.value = res.completeness
    await loadProfileOnly()
  } catch {
    messages.value.push({ role: 'assistant', content: '抱歉，这一轮诊断没有成功。你可以换个说法，我继续接着分析。' })
    suggestedQuestions.value = inferSuggestedQuestions()
  } finally {
    loading.value = false
    scrollToBottom()
  }
}

async function restartProfile() {
  loading.value = true
  try {
    const res = await api.initProfile(user.value.id)
    messages.value = res.initial_message ? [{ role: 'assistant', content: normalizeAssistantContent(res.initial_message) }] : []
    suggestedQuestions.value = res.next_questions || []
    await loadProfileOnly()
    ElMessage.success('画像已重新初始化')
  } catch {
    ElMessage.error('初始化失败，请稍后重试')
  } finally {
    loading.value = false
    scrollToBottom()
  }
}

function inferSuggestedQuestions() {
  const prompts = []
  if (!currentProfile.value?.knowledge_base) prompts.push('你现在主要学到哪一章了？')
  if (!weakPointList.value.length) prompts.push('哪类题最容易让你卡住？')
  if (!currentProfile.value?.goal_orientation) prompts.push('你更偏向考试提分、竞赛还是兴趣学习？')
  if (!currentProfile.value?.learning_pace) prompts.push('你喜欢快速刷题还是慢一点吃透？')
  return prompts.slice(0, 3)
}

function usePrompt(prompt) {
  inputMsg.value = prompt
  sendMessage()
}

function scrollToBottom() {
  nextTick(() => {
    if (msgContainer.value && followLatest.value) {
      msgContainer.value.scrollTop = msgContainer.value.scrollHeight
    }
  })
}
function handleMessageScroll() {
  const box = msgContainer.value
  if (box) followLatest.value = box.scrollHeight - box.scrollTop - box.clientHeight <= 72
}
function scrollToLatest() { followLatest.value = true; nextTick(() => { if (msgContainer.value) msgContainer.value.scrollTop = msgContainer.value.scrollHeight }) }

function renderMarkdown(text) {
  if (!text) return ''
  return marked(text)
}

function normalizeAssistantMessage(message) {
  if (!message || message.role !== 'assistant') return message
  return { ...message, content: normalizeAssistantContent(message.content) }
}

function normalizeAssistantContent(content) {
  if (typeof content !== 'string') return content
  const trimmed = content.trim()
  if (!trimmed.startsWith('{')) return content
  try {
    const parsed = JSON.parse(trimmed)
    if (parsed && typeof parsed.response === 'string') return parsed.response
  } catch {}
  return content
}

function formatPercent(value) {
  return `${Number(value || 0).toFixed(1)}%`
}

function formatKnowledgeBase(value) {
  if (!value) return '待了解'
  if (typeof value === 'string') return value
  if (Array.isArray(value)) return value.join('、') || '待了解'
  if (typeof value === 'object') {
    return Object.entries(value).map(([key, val]) => `${key}:${val}`).join('；') || '待了解'
  }
  return String(value)
}

function normalizeList(value) {
  if (!value) return []
  if (Array.isArray(value)) return value.filter(Boolean)
  if (typeof value === 'string') {
    return value
      .split(/[、,，；;]/)
      .map(item => item.trim())
      .filter(Boolean)
  }
  return []
}

function formatDateTime(value) {
  if (!value) return '刚刚'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '刚刚'
  return date.toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}
</script>

<style scoped>
.profile-info {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) 240px;
  gap: 16px;
  align-items: center;
}

.avatar-ring {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: linear-gradient(135deg, #2563eb, #14b8a6);
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 22px;
  font-weight: 800;
}

.hero-copy h2 {
  margin: 0;
  font-size: 22px;
}

.hero-copy p {
  margin: 6px 0 0;
  color: var(--color-muted);
  line-height: 1.7;
}

.hero-side {
  display: grid;
  gap: 8px;
}

.hero-progress {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  color: var(--color-muted);
}

.hero-progress strong {
  color: var(--color-text);
}

.profile-layout {
  display: grid;
  grid-template-columns: 360px minmax(0, 1fr);
  gap: 18px;
}

.profile-side {
  display: grid;
  gap: 14px;
  align-content: start;
}

.side-section h3 {
  margin: 0 0 14px;
}

.dim-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.dim-item {
  position: relative;
  min-height: 112px;
  padding: 12px 12px 14px;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.9), rgba(246, 249, 255, 0.8));
  border: 1px solid rgba(214, 221, 234, 0.66);
  border-radius: 18px;
  overflow: hidden;
}

.dim-item.filled {
  border-color: rgba(174, 193, 224, 0.72);
}

.dim-item::after {
  content: "";
  position: absolute;
  inset: auto -16px -20px auto;
  width: 64px;
  height: 64px;
  border-radius: 50%;
  opacity: 0.5;
  pointer-events: none;
}

.dim-icon {
  display: grid;
  width: 34px;
  height: 34px;
  place-items: center;
  margin-bottom: 10px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.88);
  border: 1px solid rgba(255, 255, 255, 0.88);
}

.tone-blue .dim-icon { color: #3f72df; }
.tone-blue::after { background: radial-gradient(circle, rgba(115, 157, 239, 0.26), transparent 68%); }
.tone-violet .dim-icon { color: #7a63dd; }
.tone-violet::after { background: radial-gradient(circle, rgba(155, 129, 235, 0.24), transparent 68%); }
.tone-teal .dim-icon { color: #1f8f8b; }
.tone-teal::after { background: radial-gradient(circle, rgba(113, 203, 196, 0.24), transparent 68%); }
.tone-amber .dim-icon { color: #c28728; }
.tone-amber::after { background: radial-gradient(circle, rgba(236, 193, 113, 0.24), transparent 68%); }
.tone-rose .dim-icon { color: #d46c7f; }
.tone-rose::after { background: radial-gradient(circle, rgba(235, 144, 165, 0.22), transparent 68%); }
.tone-sky .dim-icon { color: #4b83d9; }
.tone-sky::after { background: radial-gradient(circle, rgba(128, 174, 242, 0.24), transparent 68%); }

.dim-item strong,
.dim-item small,
.dim-label {
  position: relative;
  z-index: 1;
}

.dim-label {
  display: block;
  margin-bottom: 6px;
  color: var(--color-muted);
  font-size: 12px;
}

.dim-item strong {
  display: block;
  line-height: 1.6;
}

.dim-item small {
  display: block;
  margin-top: 6px;
  color: var(--color-muted);
  line-height: 1.6;
}

.metric-row {
  display: flex;
  justify-content: space-between;
  margin-bottom: 10px;
  color: var(--color-muted);
}

.metric-row strong {
  color: var(--color-text);
}

.summary-panel,
.next-panel,
.tag-panel {
  margin-top: 14px;
}

.summary-panel p {
  margin: 0;
  color: #475569;
  line-height: 1.8;
}

.tag-wrap {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.empty-note {
  color: var(--color-muted);
  font-size: 13px;
  line-height: 1.7;
}

.prompt-chip {
  width: 100%;
  margin-top: 8px;
  padding: 12px;
  text-align: left;
  background: #f9fafb;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  cursor: pointer;
  transition: border-color 0.2s ease, background 0.2s ease;
}

.prompt-chip:hover {
  border-color: #93c5fd;
  background: #eff6ff;
}

.chat-card {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 280px);
  min-height: 560px;
}

.chat-topbar {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: center;
  padding: 0 16px 12px;
  border-bottom: 1px solid var(--color-border);
}

.chat-topbar strong {
  display: block;
}

.chat-topbar p {
  margin: 6px 0 0;
  color: var(--color-muted);
  font-size: 13px;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.chat-msg {
  display: flex;
  gap: 10px;
  max-width: 86%;
}

.chat-msg.user {
  align-self: flex-end;
  flex-direction: row-reverse;
}

.msg-avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: #f0f0f0;
  display: grid;
  place-items: center;
  font-size: 12px;
  font-weight: 700;
  color: #666;
  flex-shrink: 0;
}

.chat-msg.assistant .msg-avatar {
  background: #2563eb;
  color: #fff;
}

.msg-bubble {
  padding: 12px 16px;
  border-radius: 12px;
  line-height: 1.8;
  font-size: 14px;
  background: #f3f4f6;
  word-break: break-word;
}

.msg-bubble :deep(p) {
  margin: 0;
}

.chat-msg.user .msg-bubble {
  background: #2563eb;
  color: #fff;
}

.typing {
  display: flex;
  gap: 5px;
  align-items: center;
  padding: 16px 20px !important;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #999;
  animation: bounce 1.4s infinite ease-in-out both;
}

.dot:nth-child(2) {
  animation-delay: 0.16s;
}

.dot:nth-child(3) {
  animation-delay: 0.32s;
}

@keyframes bounce {
  0%,
  80%,
  100% {
    transform: scale(0.6);
    opacity: 0.4;
  }
  40% {
    transform: scale(1);
    opacity: 1;
  }
}

.chat-input-row {
  display: flex;
  gap: 10px;
  padding: 14px 16px;
  border-top: 1px solid var(--color-border);
  align-items: flex-end;
}

.chat-input-row .el-input {
  flex: 1;
}

.quick-questions {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  border-top: 1px solid var(--color-border);
  flex-wrap: wrap;
}

@media (max-width: 1100px) {
  .profile-layout,
  .profile-info {
    grid-template-columns: 1fr;
  }

  .hero-side {
    width: 100%;
  }
}

@media (max-width: 760px) {
  .dim-grid {
    grid-template-columns: 1fr;
  }

  .chat-topbar,
  .chat-input-row {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
