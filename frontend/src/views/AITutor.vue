<template>
  <div class="page-stack tutor-page">
    <section class="tutor-hero">
      <el-card class="tutor-hero-card">
        <div v-if="linkedHint" class="linked-banner">
          <el-tag type="primary" effect="plain">联动入口</el-tag>
          <span>{{ linkedHint }}</span>
        </div>
        <div class="tutor-info">
          <div class="tutor-icon"><el-icon><MagicStick /></el-icon></div>
          <div class="hero-copy">
            <h2>AI 智能辅导</h2>
            <p>把题目、概念或困惑直接丢给我；我会结合你的学习画像和当前上下文，给出分步骤讲解。</p>
          </div>
          <div class="hero-metrics">
            <div>
              <span>总练习</span>
              <strong>{{ stats.total_questions || 0 }}</strong>
            </div>
            <div>
              <span>正确率</span>
              <strong>{{ formatPercent(stats.accuracy || 0) }}</strong>
            </div>
          </div>
        </div>
      </el-card>
    </section>

    <section class="tutor-layout">
      <aside class="tutor-side">
        <el-card class="side-panel-card">
          <div class="side-section">
            <h3>辅导上下文</h3>
            <el-select v-model="selectedSubject" placeholder="当前科目" clearable>
              <el-option v-for="subject in subjects" :key="subject" :label="subject" :value="subject" />
            </el-select>
            <el-input
              v-model="contextNote"
              type="textarea"
              :rows="5"
              placeholder="补充上下文，例如：我在做递归题，卡在终止条件；或者贴出你正在看的题干。"
            />
          </div>
        </el-card>

        <el-card class="side-panel-card">
          <div class="side-section">
            <h3>建议提问</h3>
            <button
              v-for="(prompt, i) in suggestedPrompts"
              :key="i"
              type="button"
              class="prompt-chip"
              @click="applyPrompt(prompt)"
            >
              {{ prompt }}
            </button>
          </div>
        </el-card>

        <el-card class="side-panel-card">
          <div class="side-section">
            <h3>最近状态</h3>
            <div class="metric-row">
              <span>画像完整度</span>
              <strong>{{ profileCompleteness }}</strong>
            </div>
            <div class="metric-row">
              <span>科目数</span>
              <strong>{{ subjects.length }}</strong>
            </div>
            <div class="metric-row">
              <span>当前模式</span>
              <strong>{{ streaming ? '流式讲解中' : '等待提问' }}</strong>
            </div>
            <div class="metric-row">
              <span>辅导模式</span>
              <strong>{{ tutorModeLabel }}</strong>
            </div>
          </div>
        </el-card>
      </aside>

      <section class="chat-section">
        <el-card class="chat-card">
          <div class="chat-topbar">
            <div>
              <strong>即时辅导对话</strong>
              <p>提问越具体，讲解会越贴近你的当前难点。</p>
            </div>
            <div class="topbar-actions">
              <el-button text @click="copyLatestAnswer" :disabled="!latestAssistantMessage">
                复制最近回答
              </el-button>
              <el-button text @click="clearConversation" :disabled="streaming || messages.length <= 1">
                清空对话
              </el-button>
            </div>
          </div>

          <div class="chat-messages" ref="msgContainer">
            <div v-for="(msg, i) in messages" :key="i" class="chat-msg" :class="msg.role">
              <div class="msg-avatar">
                <span v-if="msg.role === 'assistant'">AI</span>
                <span v-else>我</span>
              </div>
              <div class="msg-bubble" :class="{ streaming: msg.streaming }">
                <div v-html="renderContent(msg.content)"></div>
                <div v-if="msg.citations?.length" class="citation-strip">
                  <strong>引用资料</strong>
                  <button
                    v-for="cite in msg.citations"
                    :key="cite.chunk_id"
                    type="button"
                    class="citation-chip"
                  >
                    {{ cite.title }} / {{ cite.chapter || '未分章' }}
                  </button>
                </div>
                <div v-if="msg.streaming" class="cursor-blink">|</div>
              </div>
            </div>

            <div v-if="loading && !streaming" class="chat-msg assistant">
              <div class="msg-avatar"><span>AI</span></div>
              <div class="msg-bubble typing">
                <span class="dot"></span><span class="dot"></span><span class="dot"></span>
              </div>
            </div>
          </div>

          <div class="chat-input-row">
            <el-input
              v-model="inputMsg"
              placeholder="例如：递归为什么一定要有终止条件？能不能结合 Python 举一个例子？"
              @keyup.enter="sendMessage"
              :disabled="streaming"
              size="large"
              type="textarea"
              :autosize="{ minRows: 1, maxRows: 5 }"
            />
            <el-button type="primary" @click="sendMessage" :loading="loading || streaming" size="large">
              {{ streaming ? '生成中...' : '发送' }}
            </el-button>
          </div>

          <div v-if="retryPrompt" class="retry-banner">
            <div>
              <strong>AI 服务暂时繁忙，请稍后重试。</strong>
              <p>你可以先填写学习情况，系统会在服务恢复后继续生成画像。</p>
            </div>
            <el-button type="primary" plain @click="retryLastPrompt">
              重新尝试
            </el-button>
          </div>
        </el-card>

        <el-card class="workflow-card">
          <div class="workflow-card-head">
            <div>
              <strong>本次多角色协同</strong>
              <p>{{ workflowSummary }}</p>
            </div>
            <div class="workflow-meta">
              <el-tag effect="plain">{{ tutorModeLabel }}</el-tag>
              <el-tag v-if="currentWorkflowId" type="primary" effect="plain">已记录流程</el-tag>
            </div>
          </div>

          <WorkflowVisualizer
            :logs="currentWorkflowLogs"
            :preview-steps="workflowPreviewSteps"
            headline="AI 辅导协同链路"
            :caption="workflowCaption"
            compact
          />
        </el-card>
      </section>
    </section>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import api from '../api'
import WorkflowVisualizer from '../components/WorkflowVisualizer.vue'

const route = useRoute()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const messages = ref([])
const inputMsg = ref('')
const loading = ref(false)
const streaming = ref(false)
const msgContainer = ref(null)
const selectedSubject = ref('')
const contextNote = ref('')
const stats = ref({ total_questions: 0, accuracy: 0 })
const subjects = ref([])
const profile = ref(null)
const currentWorkflowId = ref('')
const currentWorkflowLogs = ref([])
const retryPrompt = ref('')

const latestAssistantMessage = computed(() => {
  return [...messages.value].reverse().find((msg) => msg.role === 'assistant' && msg.content)
})

const profileCompleteness = computed(() => {
  return `${Math.round((profile.value?.profile_completeness || 0) * 100)}%`
})
const tutorModeLabel = computed(() => ((stats.value.total_questions || 0) > 0 ? '进度联动' : '推荐起步'))
const linkedHint = computed(() => {
  if (!route.query.source) return ''
  if (route.query.source === 'knowledge-search') return '你是从知识库检索结果跳转过来的，当前上下文已自动带入相关课程片段。'
  if (route.query.source === 'material') return '你是从课程资料页跳转过来的，当前辅导会优先围绕该课程资料展开。'
  return '当前辅导上下文已根据上一个模块自动带入。'
})
const workflowPreviewSteps = computed(() => ([
  {
    title: '画像分析',
    desc: (stats.value.total_questions || 0) > 0
      ? '读取做题量、正确率和当前上下文，判断优先补弱方向和讲解深浅'
      : '暂无做题数据时，先用默认入门路线决定讲解顺序'
  },
  {
    title: '资料检索',
    desc: '从课程资料、章节片段和关键词中检索可引用依据'
  },
  {
    title: '智能辅导',
    desc: '把概念拆成步骤、例子和下一步动作，输出贴合进度的回答'
  },
  {
    title: '安全校验',
    desc: '对讲解结果进行最终复核，确认表达清晰且可直接展示'
  }
]))
const workflowSummary = computed(() => {
  if (currentWorkflowLogs.value.length) {
    return `当前回答已经串联 ${currentWorkflowLogs.value.length} 个步骤，并引用了 ${latestAssistantMessage.value?.citations?.length || 0} 条资料依据。`
  }
  return (stats.value.total_questions || 0) > 0
    ? '提问后会先读取你的做题进度，再决定检索哪些资料、怎么讲更适合你。'
    : '你还没开始做题时，系统会先走推荐起步路线，再补充更适合入门的讲解方式。'
})
const workflowCaption = computed(() => {
  if (currentWorkflowLogs.value.length) {
    return '这次回答已经把画像分析、知识检索、讲解生成和结果复核串成一条可见链路。'
  }
  return '发送问题后，这里会展示本次辅导由哪些角色接力完成。'
})

const suggestedPrompts = computed(() => {
  const prompts = [
    '请把这个概念讲得更通俗一点',
    '帮我拆解成 3 个步骤来理解',
    '给我一个最小可运行的例子',
  ]
  if (selectedSubject.value === 'Python') {
    prompts.unshift('Python 里的列表推导式和 for 循环有什么区别？')
  } else if (selectedSubject.value === '数学') {
    prompts.unshift('这道题应该先看条件还是先套公式？')
  } else if (selectedSubject.value === '数据结构') {
    prompts.unshift('二叉树遍历怎么快速区分前中后序？')
  }
  if ((stats.value.total_questions || 0) === 0) {
    prompts.push('我还没开始做题，先帮我规划一个入门顺序')
  }
  return prompts.slice(0, 5)
})

onMounted(async () => {
  if (typeof route.query.subject === 'string' && route.query.subject) {
    selectedSubject.value = route.query.subject
  }
  if (typeof route.query.context === 'string' && route.query.context) {
    contextNote.value = route.query.context
  }
  if (typeof route.query.prompt === 'string' && route.query.prompt) {
    inputMsg.value = route.query.prompt
  }
  await Promise.all([loadSubjects(), loadStats(), loadProfile(), loadConversation()])
})

async function loadSubjects() {
  try {
    const data = await api.getSubjects()
    subjects.value = data.subjects || []
    if (!selectedSubject.value && subjects.value.length) selectedSubject.value = subjects.value[0]
  } catch {}
}

async function loadStats() {
  try {
    stats.value = await api.getPracticeStatistics(user.value.id)
  } catch {}
}

async function loadProfile() {
  try {
    const res = await api.getProfile(user.value.id)
    if (res.exists) {
      profile.value = res.profile
    }
  } catch {}
}

async function loadConversation() {
  try {
    const res = await api.getConversation(user.value.id, { scenario: 'tutor' })
    if (res.exists && res.conversation?.messages?.length) {
      messages.value = res.conversation.messages
      if (res.conversation.subject && !selectedSubject.value) {
        selectedSubject.value = res.conversation.subject
      }
      if (res.conversation.context_summary) {
        contextNote.value = res.conversation.context_summary
      }
      const workflowId = res.conversation.extra?.workflow_id
      if (workflowId) {
        currentWorkflowId.value = workflowId
        await loadWorkflow(workflowId)
      }
      scrollToBottom()
      return
    }
  } catch {}

  const initialMessages = [{
    role: 'assistant',
    content: '你好，我是你的 AI 学习导师。你可以直接问概念、贴题目、要代码示例，或者告诉我你卡住的步骤。'
  }]
  messages.value = initialMessages
  try {
    await api.ensureConversation(user.value.id, {
      scenario: 'tutor',
      title: 'AI 智能辅导',
      subject: selectedSubject.value || null,
      context_summary: contextNote.value || '',
      initial_messages: initialMessages
    })
  } catch {}
}

async function sendMessage() {
  const msg = inputMsg.value.trim()
  if (!msg || streaming.value) return

  messages.value.push({ role: 'user', content: msg })
  inputMsg.value = ''
  scrollToBottom()

  const aiMsgIndex = messages.value.length
  messages.value.push({ role: 'assistant', content: '', citations: [], workflow_id: '', streaming: true })
  streaming.value = true
  currentWorkflowId.value = ''
  currentWorkflowLogs.value = []
  retryPrompt.value = ''

  try {
    let profileData = null
    try {
      const p = await api.getProfile(user.value.id)
      if (p.exists) profileData = p.profile
    } catch {}

    const contextParts = []
    if (selectedSubject.value) contextParts.push(`当前科目：${selectedSubject.value}`)
    if (contextNote.value.trim()) contextParts.push(`补充上下文：${contextNote.value.trim()}`)
    if ((stats.value.total_questions || 0) > 0) {
      contextParts.push(`历史练习：共 ${stats.value.total_questions} 题，正确率 ${formatPercent(stats.value.accuracy || 0)}`)
    }

    for await (const chunk of api.tutorStreamFetch({
      question: msg,
      context: contextParts.join('\n'),
      profile: profileData,
      user_id: user.value.id,
      subject: selectedSubject.value,
      scenario: 'tutor',
      title: 'AI 智能辅导',
      history: messages.value.filter(item => !item.streaming).map(item => ({
        role: item.role,
        content: item.content,
        citations: item.citations || [],
        workflow_id: item.workflow_id || null
      }))
    })) {
      if (chunk.workflow_id && messages.value[aiMsgIndex]) {
        messages.value[aiMsgIndex].workflow_id = chunk.workflow_id
        currentWorkflowId.value = chunk.workflow_id
      }
      if (chunk.citations && messages.value[aiMsgIndex]) {
        messages.value[aiMsgIndex].citations = chunk.citations
      }
      if (messages.value[aiMsgIndex]) {
        messages.value[aiMsgIndex].content += chunk.content || ''
      }
      scrollToBottom()
    }

    if (messages.value[aiMsgIndex]) {
      messages.value[aiMsgIndex].streaming = false
    }
    if (currentWorkflowId.value) {
      await loadWorkflow(currentWorkflowId.value)
    }
  } catch (e) {
    if (messages.value[aiMsgIndex]) {
      if (String(e?.message || '').includes('AI 服务暂时繁忙')) {
        messages.value[aiMsgIndex].content = 'AI 服务暂时繁忙，请稍后重试。\n\n你可以先填写学习情况，系统会在服务恢复后继续生成画像。'
        retryPrompt.value = msg
      } else {
        messages.value[aiMsgIndex].content = '抱歉，辅导服务暂时不可用。你可以稍后重试，或者把问题拆短一些再发给我。'
      }
      messages.value[aiMsgIndex].streaming = false
    }
  } finally {
    streaming.value = false
  }
}

function retryLastPrompt() {
  if (!retryPrompt.value || streaming.value) return
  inputMsg.value = retryPrompt.value
  retryPrompt.value = ''
  sendMessage()
}

function applyPrompt(prompt) {
  inputMsg.value = prompt
  sendMessage()
}

function clearConversation() {
  const initialMessages = [{
    role: 'assistant',
    content: '我们重新开始这轮辅导吧。你可以直接贴题目，或者告诉我你卡在哪一步。'
  }]
  messages.value = initialMessages
  currentWorkflowId.value = ''
  currentWorkflowLogs.value = []
  api.clearConversationHistory(user.value.id, { scenario: 'tutor' }).catch(() => {})
  api.ensureConversation(user.value.id, {
    scenario: 'tutor',
    title: 'AI 智能辅导',
    subject: selectedSubject.value || null,
    context_summary: contextNote.value || '',
    initial_messages: initialMessages
  }).catch(() => {})
}

async function loadWorkflow(workflowId) {
  if (!workflowId) return
  try {
    const data = await api.getWorkflowLogs(workflowId, user.value.id)
    currentWorkflowLogs.value = data.logs || []
  } catch {
    currentWorkflowLogs.value = []
  }
}

async function copyLatestAnswer() {
  if (!latestAssistantMessage.value?.content) return
  try {
    await navigator.clipboard.writeText(latestAssistantMessage.value.content)
    ElMessage.success('已复制最近一条回答')
  } catch {
    ElMessage.warning('复制失败，请手动选择内容')
  }
}

function scrollToBottom() {
  nextTick(() => {
    if (msgContainer.value) msgContainer.value.scrollTop = msgContainer.value.scrollHeight
  })
}

function renderContent(text) {
  if (!text) return ''
  return marked(text)
}

function formatPercent(value) {
  return `${Number(value || 0).toFixed(1)}%`
}
</script>

<style scoped>
.tutor-page {
  gap: 22px;
}

.tutor-hero-card,
.side-panel-card,
.chat-card,
.workflow-card {
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.92), rgba(246, 249, 255, 0.82)),
    rgba(255, 255, 255, 0.7);
}

.tutor-hero-card :deep(.el-card__body) {
  display: grid;
  gap: 16px;
}

.linked-banner {
  background: rgba(233, 241, 255, 0.88);
  border-color: rgba(124, 156, 214, 0.28);
  color: #31548f;
}

.tutor-info {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  gap: 14px;
  align-items: center;
}

.tutor-icon {
  width: 52px;
  height: 52px;
  background: linear-gradient(145deg, #79a7ff, #92c5ff 55%, #d7ebff);
  border-radius: 18px;
  display: grid;
  place-items: center;
  color: #16325c;
  font-size: 24px;
  box-shadow: 0 8px 20px rgba(112, 149, 214, 0.12);
}

.hero-copy h2 {
  margin: 0;
  font-size: 28px;
  letter-spacing: -0.03em;
}

.hero-copy p {
  margin: 6px 0 0;
  color: var(--color-text-soft);
  line-height: 1.7;
  max-width: 62ch;
}

.hero-metrics {
  display: grid;
  grid-template-columns: repeat(2, minmax(110px, 1fr));
  gap: 10px;
}

.hero-metrics div {
  padding: 14px 16px;
  background: rgba(255, 255, 255, 0.72);
  border: 1px solid rgba(138, 160, 197, 0.2);
  border-radius: 20px;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.7);
}

.hero-metrics span {
  display: block;
  color: var(--color-text-soft);
  font-size: 12px;
}

.hero-metrics strong {
  display: block;
  margin-top: 6px;
  font-size: 22px;
}

.tutor-layout {
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr);
  gap: 18px;
}

.tutor-side {
  display: grid;
  gap: 14px;
  align-content: start;
}

.side-section {
  display: grid;
  gap: 12px;
}

.side-section h3 {
  margin: 0;
  font-size: 16px;
  letter-spacing: -0.02em;
}

.metric-row {
  display: flex;
  justify-content: space-between;
  color: var(--color-muted);
}

.metric-row strong {
  color: var(--color-text);
}

.prompt-chip {
  width: 100%;
  padding: 13px 14px;
  text-align: left;
  background: rgba(255, 255, 255, 0.76);
  border: 1px solid rgba(138, 160, 197, 0.18);
  border-radius: 18px;
  cursor: pointer;
  transition: transform var(--motion-fast) var(--ease-standard), border-color var(--motion-fast) var(--ease-standard), background var(--motion-fast) var(--ease-standard), box-shadow var(--motion-fast) var(--ease-standard);
}

.prompt-chip:hover {
  transform: translateY(-1px);
  border-color: rgba(105, 144, 215, 0.34);
  background: rgba(241, 246, 255, 0.96);
  box-shadow: 0 16px 30px rgba(136, 162, 210, 0.16);
}

.chat-section {
  display: grid;
  gap: 18px;
}

.chat-card {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 280px);
  min-height: 560px;
}

.workflow-card-head {
  display: flex;
  justify-content: space-between;
  gap: 14px;
  align-items: flex-start;
  margin-bottom: 16px;
}

.workflow-card-head strong {
  display: block;
}

.workflow-card-head p {
  margin: 6px 0 0;
  color: var(--color-text-soft);
  line-height: 1.7;
}

.workflow-meta {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.chat-topbar {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: center;
  padding: 0 16px 12px;
  border-bottom: 1px solid rgba(138, 160, 197, 0.16);
}

.chat-topbar strong {
  display: block;
}

.chat-topbar p {
  margin: 6px 0 0;
  color: var(--color-text-soft);
  font-size: 13px;
}

.topbar-actions {
  display: flex;
  gap: 8px;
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
  max-width: 88%;
}

.chat-msg.user {
  align-self: flex-end;
  flex-direction: row-reverse;
}

.msg-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: rgba(232, 238, 248, 0.92);
  display: grid;
  place-items: center;
  font-size: 11px;
  font-weight: 700;
  color: #5b6e8d;
  flex-shrink: 0;
}

.chat-msg.assistant .msg-avatar {
  background: linear-gradient(145deg, #79a7ff, #c9e2ff);
  color: #18345d;
}

.msg-bubble {
  padding: 14px 16px;
  border-radius: 20px;
  line-height: 1.8;
  font-size: 14px;
  background: rgba(255, 255, 255, 0.78);
  border: 1px solid rgba(138, 160, 197, 0.14);
  box-shadow: 0 4px 14px rgba(132, 154, 193, 0.05);
  word-break: break-word;
}

.chat-msg.user .msg-bubble {
  background: linear-gradient(145deg, #6f9fff, #4f83e6);
  color: #f7fbff;
  border-color: transparent;
}

.msg-bubble :deep(pre) {
  background: #1e1e2e;
  color: #cdd6f4;
  padding: 12px;
  border-radius: 8px;
  overflow-x: auto;
  margin: 8px 0;
}

.msg-bubble :deep(code) {
  font-family: 'Fira Code', monospace;
  font-size: 13px;
}

.citation-strip {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid rgba(148, 163, 184, 0.35);
}

.citation-strip strong {
  width: 100%;
  color: #31548f;
  font-size: 12px;
}

.citation-chip {
  padding: 5px 8px;
  border: 1px solid rgba(123, 152, 203, 0.24);
  border-radius: 999px;
  background: rgba(242, 246, 255, 0.96);
  color: #365889;
  font-size: 12px;
  text-align: left;
}

.cursor-blink {
  display: inline;
  color: #4f83e6;
  animation: blink 0.8s infinite;
  font-weight: bold;
}

@keyframes blink { 50% { opacity: 0; } }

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
  background: #7a92b8;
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
  border-top: 1px solid rgba(138, 160, 197, 0.16);
  align-items: flex-end;
}

.chat-input-row .el-input {
  flex: 1;
}

.retry-banner {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  padding: 12px 16px 16px;
  border-top: 1px solid rgba(138, 160, 197, 0.16);
}

.retry-banner strong {
  display: block;
  color: var(--color-text);
}

.retry-banner p {
  margin: 4px 0 0;
  color: var(--color-text-soft);
  font-size: 12px;
  line-height: 1.6;
}

@media (max-width: 1100px) {
  .tutor-layout,
  .tutor-info {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .tutor-icon {
    margin-bottom: 6px;
  }

  .hero-metrics {
    width: 100%;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .chat-topbar,
  .chat-input-row,
  .retry-banner,
  .topbar-actions,
  .workflow-card-head {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
