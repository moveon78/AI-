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
              <div class="dim-item" :class="{ filled: profileSummary.knowledgeBase }">
                <span class="dim-label">知识基础</span>
                <strong>{{ profileSummary.knowledgeBase }}</strong>
              </div>
              <div class="dim-item" :class="{ filled: profileSummary.cognitiveStyle }">
                <span class="dim-label">认知风格</span>
                <strong>{{ profileSummary.cognitiveStyle }}</strong>
              </div>
              <div class="dim-item" :class="{ filled: profileSummary.learningPace }">
                <span class="dim-label">学习节奏</span>
                <strong>{{ profileSummary.learningPace }}</strong>
              </div>
              <div class="dim-item" :class="{ filled: profileSummary.goalOrientation }">
                <span class="dim-label">学习目标</span>
                <strong>{{ profileSummary.goalOrientation }}</strong>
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
                  v-for="(wp, i) in (currentProfile?.weak_points || []).slice(0, 6)"
                  :key="i"
                  type="danger"
                  effect="plain"
                >
                  {{ wp }}
                </el-tag>
                <span v-if="!(currentProfile?.weak_points || []).length" class="empty-note">先聊聊你的难点，系统会慢慢补全。</span>
              </div>
            </div>
            <div class="tag-panel">
              <span class="dim-label">感兴趣科目</span>
              <div class="tag-wrap">
                <el-tag
                  v-for="(interest, i) in (currentProfile?.subject_interests || []).slice(0, 6)"
                  :key="i"
                  effect="plain"
                  type="primary"
                >
                  {{ interest }}
                </el-tag>
                <span v-if="!(currentProfile?.subject_interests || []).length" class="empty-note">你告诉我正在学什么，我会把它记录进画像。</span>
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

          <div class="chat-messages" ref="msgContainer">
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
const stats = ref({ total_questions: 0, accuracy: 0 })

const profileSummary = computed(() => ({
  knowledgeBase: formatKnowledgeBase(currentProfile.value?.knowledge_base),
  cognitiveStyle: currentProfile.value?.cognitive_style || '待了解',
  learningPace: currentProfile.value?.learning_pace || '待了解',
  goalOrientation: currentProfile.value?.goal_orientation || '待了解',
}))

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
        ? res.profile.chat_history
        : [{ role: 'assistant', content: '欢迎回来，我们继续完善你的学习画像。你最近学得最吃力的是哪一块？' }]
      suggestedQuestions.value = inferSuggestedQuestions()
    } else {
      const initRes = await api.initProfile(user.value.id)
      if (initRes.initial_message) {
        messages.value = [{ role: 'assistant', content: initRes.initial_message }]
      }
      suggestedQuestions.value = initRes.next_questions || []
      await loadProfileOnly()
    }
  } catch (e) {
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
    messages.value.push({ role: 'assistant', content: res.response || '' })
    suggestedQuestions.value = res.next_questions?.length ? res.next_questions : inferSuggestedQuestions()
    if (res.completeness !== undefined) completeness.value = res.completeness
    await loadProfileOnly()
  } catch (e) {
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
    messages.value = res.initial_message ? [{ role: 'assistant', content: res.initial_message }] : []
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
  if (!currentProfile.value?.weak_points?.length) prompts.push('哪类题最容易让你卡住？')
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
    if (msgContainer.value) {
      msgContainer.value.scrollTop = msgContainer.value.scrollHeight
    }
  })
}

function renderMarkdown(text) {
  if (!text) return ''
  return marked(text)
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
  grid-template-columns: 320px minmax(0, 1fr);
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
  min-height: 92px;
  padding: 12px;
  background: #f9fafb;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}

.dim-item.filled {
  background: #eff6ff;
  border-color: #bfdbfe;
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

.metric-row {
  display: flex;
  justify-content: space-between;
  margin-bottom: 10px;
  color: var(--color-muted);
}

.metric-row strong {
  color: var(--color-text);
}

.tag-panel {
  margin-top: 14px;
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

.dot:nth-child(2) { animation-delay: 0.16s; }
.dot:nth-child(3) { animation-delay: 0.32s; }

@keyframes bounce {
  0%, 80%, 100% { transform: scale(0.6); opacity: 0.4; }
  40% { transform: scale(1); opacity: 1; }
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
