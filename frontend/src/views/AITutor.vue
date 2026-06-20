<template>
  <div class="page-stack tutor-page">
    <section class="tutor-hero section-card">
      <div v-if="linkedHint" class="linked-banner">
        <el-tag type="primary" effect="plain">联动入口</el-tag>
        <span>{{ linkedHint }}</span>
      </div>

      <div class="tutor-hero-main">
        <div class="tutor-hero-icon">
          <el-icon><MagicStick /></el-icon>
        </div>

        <div class="tutor-hero-copy">
          <h2>AI 智能辅导</h2>
          <p>把题目、概念或困惑直接丢给我，我会结合你的学习画像和当前上下文，给出分步骤讲解。</p>
        </div>

        <div class="tutor-hero-stats">
          <article>
            <span>总练习</span>
            <strong>{{ stats.total_questions || 0 }}</strong>
          </article>
          <article>
            <span>正确率</span>
            <strong>{{ formatPercent(stats.accuracy || 0) }}</strong>
          </article>
        </div>
      </div>
    </section>

    <section class="tutor-layout">
      <aside class="tutor-left">
        <section class="section-card tutor-side-card">
          <h3>辅导上下文</h3>
          <el-select v-model="selectedSubject" placeholder="当前科目" clearable>
            <el-option v-for="subject in subjects" :key="subject" :label="subject" :value="subject" />
          </el-select>
          <el-input
            v-model="contextNote"
            type="textarea"
            :rows="4"
            placeholder="补充上下文，例如：我在做递归题，卡在终止条件；或者贴出你正在看的题干。"
          />
          <p class="helper-copy">上下文越明确，AI 讲解越贴近你的问题。</p>
        </section>

        <section class="section-card tutor-side-card">
          <h3>建议提问</h3>
          <div class="suggestion-list">
            <button
              v-for="(prompt, index) in suggestedPrompts"
              :key="index"
              type="button"
              class="suggestion-chip"
              @click="applyPrompt(prompt)"
            >
              {{ prompt }}
            </button>
          </div>
        </section>

        <section class="section-card tutor-side-card">
          <h3>最近状态</h3>
          <div class="status-list">
            <div class="status-row">
              <span>画像完整度</span>
              <strong>{{ profileCompleteness }}</strong>
            </div>
            <div class="status-row">
              <span>科目数</span>
              <strong>{{ subjects.length }}</strong>
            </div>
            <div class="status-row">
              <span>当前模式</span>
              <strong>{{ streaming ? '流式讲解中' : '等待提问' }}</strong>
            </div>
            <div class="status-row">
              <span>辅导模式</span>
              <strong>{{ tutorModeLabel }}</strong>
            </div>
          </div>
        </section>
      </aside>

      <section class="section-card tutor-chat-card">
        <div class="chat-head">
          <div>
            <h3>即时辅导对话</h3>
            <p>提问越具体，讲解会越贴近你的当前重点。</p>
          </div>
          <div class="chat-head-actions">
            <button type="button" @click="copyLatestAnswer" :disabled="!latestAssistantMessage">复制最近回答</button>
            <button type="button" @click="clearConversation" :disabled="streaming || messages.length <= 1">清空对话</button>
          </div>
        </div>

        <div class="chat-messages" ref="msgContainer">
          <div v-if="messages.length === 1" class="chat-empty">
            从左侧选择一个建议问题，或在下方输入你的问题。
          </div>

          <div v-for="(msg, index) in messages" :key="index" class="chat-row" :class="msg.role">
            <div class="chat-avatar">
              <span v-if="msg.role === 'assistant'">AI</span>
              <span v-else>我</span>
            </div>

            <div class="chat-bubble" :class="{ user: msg.role === 'user', streaming: msg.streaming }">
              <div v-html="renderContent(msg.content)"></div>
              <div v-if="msg.citations?.length" class="citation-strip">
                <strong>引用资料</strong>
                <span
                  v-for="cite in msg.citations"
                  :key="cite.chunk_id"
                  class="citation-chip"
                >
                  {{ cite.title }} / {{ cite.chapter || '未分章' }}
                </span>
              </div>
              <div v-if="msg.streaming" class="cursor-blink">|</div>
            </div>
          </div>

          <div v-if="loading && !streaming" class="chat-row">
            <div class="chat-avatar">AI</div>
            <div class="chat-bubble thinking">
              <span class="dot"></span><span class="dot"></span><span class="dot"></span>
            </div>
          </div>
        </div>

        <div class="chat-input-shell">
          <div class="chat-input-box">
            <el-input
              v-model="inputMsg"
              type="textarea"
              :autosize="{ minRows: 2, maxRows: 5 }"
              placeholder="例如：递归为什么一定要有终止条件？能不能结合 Python 举一个例子？"
              :disabled="streaming"
              @keyup.enter="sendMessage"
            />
            <el-button type="primary" @click="sendMessage" :loading="loading || streaming">
              {{ streaming ? '生成中...' : '发送' }}
            </el-button>
          </div>
          <p class="helper-copy">按 Enter 发送，Shift+Enter 换行</p>
        </div>

        <div v-if="retryPrompt" class="retry-banner">
          <div>
            <strong>AI 服务暂时繁忙，请稍后重试。</strong>
            <p>你可以先填写学习情况，系统会在服务恢复后继续生成画像。</p>
          </div>
          <el-button type="primary" plain @click="retryLastPrompt">重新尝试</el-button>
        </div>
      </section>

      <aside class="tutor-right">
        <section class="section-card tutor-side-card">
          <h3>当前重点</h3>
          <div class="focus-dot-row">
            <i></i>
            <strong>真正理解</strong>
          </div>
          <p class="helper-copy">AI 会优先用更适合理解概念的方式解释问题。</p>
        </section>

        <section class="section-card tutor-side-card">
          <h3>推荐追问</h3>
          <div class="tag-cloud">
            <button v-for="tag in followUpTags" :key="tag" type="button" class="follow-tag" @click="applyPrompt(tag)">
              {{ tag }}
            </button>
          </div>
        </section>

        <section class="section-card tutor-side-card">
          <h3>关联学习</h3>
          <div class="related-block">
            <div>
              <span>当前路径</span>
              <strong>{{ relatedPathLabel }}</strong>
            </div>
            <div>
              <span>当前阶段</span>
              <strong>{{ relatedStageLabel }}</strong>
            </div>
            <div>
              <span>关联主题</span>
              <div class="tag-cloud compact">
                <span v-for="topic in relatedTopics" :key="topic" class="topic-tag">{{ topic }}</span>
              </div>
            </div>
          </div>
          <div class="quick-actions">
            <button type="button" @click="openLearningPlan">查看学习路径</button>
            <button type="button" @click="openKnowledgeGraph">查看知识图谱</button>
          </div>
        </section>
      </aside>
    </section>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import api from '../api'

const route = useRoute()
const router = useRouter()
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

const latestAssistantMessage = computed(() => [...messages.value].reverse().find((msg) => msg.role === 'assistant' && msg.content))
const profileCompleteness = computed(() => `${Math.round((profile.value?.profile_completeness || 0) * 100)}%`)
const tutorModeLabel = computed(() => ((stats.value.total_questions || 0) > 0 ? '进度联动' : '推荐起步'))
const linkedHint = computed(() => {
  if (!route.query.source) return ''
  if (route.query.source === 'knowledge-search') return '你是从知识库检索结果跳转过来的，当前上下文已自动带入相关课程片段。'
  if (route.query.source === 'material') return '你是从课程资料页跳转过来的，当前辅导会优先围绕该课程资料展开。'
  return '当前辅导上下文已根据上一个模块自动带入。'
})
const followUpTags = computed(() => ['再讲慢一点', '举一个例子', '换一种说法', '给我练习题', '检查我的理解'])
const relatedPathLabel = computed(() => `${selectedSubject.value || 'Python'} 编程学习路径`)
const relatedStageLabel = computed(() => {
  if (selectedSubject.value) return `${selectedSubject.value} 当前阶段`
  return '函数与模块'
})
const relatedTopics = computed(() => {
  if (selectedSubject.value === '数学') return ['函数', '公式', '推导', '例题']
  if (selectedSubject.value === '数据结构') return ['递归', '树', '遍历', '复杂度']
  return ['递归', '循环', '函数', '模块']
})

const suggestedPrompts = computed(() => {
  const prompts = [
    '请把这个概念讲得更通俗一点',
    '帮我拆解成 3 个步骤来理解',
    '给我一个最小可运行的例子'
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
  if (typeof route.query.subject === 'string' && route.query.subject) selectedSubject.value = route.query.subject
  if (typeof route.query.context === 'string' && route.query.context) contextNote.value = route.query.context
  if (typeof route.query.prompt === 'string' && route.query.prompt) inputMsg.value = route.query.prompt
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
    if (res.exists) profile.value = res.profile
  } catch {}
}

async function loadConversation() {
  try {
    const res = await api.getConversation(user.value.id, { scenario: 'tutor' })
    if (res.exists && res.conversation?.messages?.length) {
      messages.value = res.conversation.messages
      if (res.conversation.subject && !selectedSubject.value) selectedSubject.value = res.conversation.subject
      if (res.conversation.context_summary) contextNote.value = res.conversation.context_summary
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

    if (messages.value[aiMsgIndex]) messages.value[aiMsgIndex].streaming = false
    if (currentWorkflowId.value) await loadWorkflow(currentWorkflowId.value)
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

function openLearningPlan() {
  router.push('/learning-plan')
}

function openKnowledgeGraph() {
  router.push({
    path: '/knowledge-graph',
    query: {
      subject: selectedSubject.value || '',
      topic: relatedTopics.value[0] || ''
    }
  })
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
  gap: 24px;
}

.tutor-hero,
.tutor-layout {
  animation: fadeUp var(--motion-slow) var(--ease-premium);
}

.tutor-hero,
.tutor-side-card,
.tutor-chat-card {
  padding: 24px;
}

.tutor-hero-main {
  display: grid;
  grid-template-columns: 48px minmax(0, 1fr) auto;
  gap: 20px;
  align-items: center;
}

.tutor-hero-icon {
  display: grid;
  width: 44px;
  height: 44px;
  place-items: center;
  color: var(--brand-700);
  background: rgba(238, 242, 255, 0.92);
  border: 1px solid rgba(208, 219, 255, 0.92);
  border-radius: 18px;
}

.tutor-hero-copy h2 {
  margin: 0;
  font-size: clamp(2rem, 1.74rem + 0.56vw, 2.65rem);
  line-height: 1.12;
  letter-spacing: -0.05em;
}

.tutor-hero-copy p {
  margin: 8px 0 0;
  max-width: 40ch;
  color: var(--ink-soft);
  line-height: 1.74;
}

.tutor-hero-stats {
  display: grid;
  grid-template-columns: repeat(2, minmax(96px, 1fr));
  gap: 12px;
}

.tutor-hero-stats article {
  padding: 14px 18px;
  text-align: center;
  border: 1px solid rgba(228, 234, 255, 0.92);
  border-radius: 18px;
  background: rgba(248, 249, 255, 0.92);
}

.tutor-hero-stats span {
  display: block;
  color: var(--ink-faint);
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.tutor-hero-stats strong {
  display: block;
  margin-top: 8px;
  color: var(--ink-strong);
  font-size: 1.5rem;
}

.tutor-layout {
  display: grid;
  grid-template-columns: 252px minmax(0, 1fr) 220px;
  gap: 20px;
  align-items: start;
}

.tutor-left,
.tutor-right {
  display: grid;
  gap: 16px;
}

.tutor-side-card h3,
.chat-head h3 {
  margin: 0;
  color: var(--ink-strong);
  font-size: 0.95rem;
}

.helper-copy,
.chat-head p {
  color: var(--ink-soft);
  font-size: 0.78rem;
  line-height: 1.68;
}

.helper-copy {
  margin: 10px 0 0;
}

.suggestion-list,
.status-list,
.tag-cloud,
.related-block,
.quick-actions {
  display: grid;
  gap: 10px;
}

.suggestion-chip,
.follow-tag,
.quick-actions button {
  appearance: none;
  text-align: left;
  outline: none;
  transition:
    transform var(--motion-fast) var(--ease-standard),
    border-color var(--motion-fast) var(--ease-standard),
    background var(--motion-fast) var(--ease-standard);
}

.suggestion-chip {
  padding: 12px 14px;
  color: var(--ink-default);
  font-size: 0.8rem;
  line-height: 1.6;
  word-break: break-word;
  border: 1px solid rgba(228, 234, 255, 0.92);
  border-radius: 16px;
  background: rgba(248, 249, 255, 0.92);
}

.suggestion-chip:hover {
  transform: translateY(-1px);
  color: var(--brand-700);
  border-color: rgba(196, 207, 255, 0.92);
  background: rgba(238, 242, 255, 0.96);
}

.status-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  color: var(--ink-soft);
  font-size: 0.8rem;
}

.status-row strong {
  color: var(--ink-strong);
  font-weight: 600;
}

.tutor-chat-card {
  display: flex;
  flex-direction: column;
  min-height: 640px;
  overflow: hidden;
}

.chat-head {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
  padding-bottom: 18px;
  border-bottom: 1px solid rgba(84, 88, 96, 0.08);
}

.chat-head p {
  margin: 6px 0 0;
}

.chat-head-actions {
  display: flex;
  gap: 8px;
}

.chat-head-actions button {
  appearance: none;
  color: var(--ink-soft);
  font-size: 0.76rem;
  outline: none;
  border: none;
  background: transparent;
}

.chat-head-actions button:disabled {
  opacity: 0.42;
}

.chat-messages {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 18px;
  min-height: 0;
  padding: 24px 0;
  overflow-y: auto;
}

.chat-empty {
  align-self: center;
  padding: 12px 20px;
  color: var(--ink-soft);
  font-size: 0.8rem;
  border: 1px solid rgba(228, 234, 255, 0.92);
  border-radius: 999px;
  background: rgba(248, 249, 255, 0.92);
}

.chat-row {
  display: flex;
  gap: 12px;
  align-items: flex-start;
}

.chat-row.user {
  flex-direction: row-reverse;
}

.chat-avatar {
  display: grid;
  width: 34px;
  height: 34px;
  place-items: center;
  color: var(--brand-700);
  font-size: 0.76rem;
  font-weight: 700;
  border-radius: 14px;
  background: rgba(238, 242, 255, 0.92);
  border: 1px solid rgba(208, 219, 255, 0.92);
  flex-shrink: 0;
}

.chat-row.user .chat-avatar {
  color: #fff;
  background: linear-gradient(145deg, var(--brand-600), var(--brand-500));
  border-color: transparent;
}

.chat-bubble {
  max-width: 78%;
  padding: 14px 16px;
  color: var(--ink-default);
  font-size: 0.86rem;
  line-height: 1.82;
  border: 1px solid rgba(228, 234, 255, 0.92);
  border-radius: 18px 18px 18px 8px;
  background: rgba(248, 249, 255, 0.92);
}

.chat-bubble.user {
  color: #fff;
  border-color: transparent;
  border-radius: 18px 18px 8px 18px;
  background: linear-gradient(145deg, var(--brand-600), var(--brand-500));
}

.chat-bubble.thinking {
  display: flex;
  align-items: center;
  gap: 6px;
}

.chat-bubble :deep(pre) {
  padding: 12px;
  color: #cdd6f4;
  background: #1e1e2e;
  border-radius: 8px;
  overflow-x: auto;
}

.citation-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid rgba(148, 163, 184, 0.35);
}

.citation-strip strong {
  width: 100%;
  color: var(--brand-700);
  font-size: 0.76rem;
}

.citation-chip {
  display: inline-flex;
  align-items: center;
  padding: 5px 8px;
  color: var(--brand-700);
  font-size: 0.74rem;
  line-height: 1.45;
  word-break: break-word;
  border: 1px solid rgba(196, 207, 255, 0.92);
  border-radius: 999px;
  background: rgba(238, 242, 255, 0.96);
}

.cursor-blink {
  color: var(--brand-700);
  animation: blink 0.8s infinite;
}

.chat-input-shell {
  padding-top: 18px;
  border-top: 1px solid rgba(84, 88, 96, 0.08);
}

.chat-input-box {
  display: flex;
  gap: 12px;
  align-items: flex-end;
  padding: 12px 14px;
  border: 1px solid rgba(228, 234, 255, 0.92);
  border-radius: 18px;
  background: rgba(248, 249, 255, 0.92);
}

.chat-input-box :deep(.el-textarea) {
  flex: 1;
}

.retry-banner {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid rgba(84, 88, 96, 0.08);
}

.retry-banner strong {
  display: block;
  color: var(--ink-strong);
}

.retry-banner p {
  margin: 4px 0 0;
  color: var(--ink-soft);
  font-size: 0.76rem;
  line-height: 1.64;
}

.focus-dot-row {
  display: flex;
  gap: 8px;
  align-items: center;
  margin-top: 10px;
}

.focus-dot-row i {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--brand-600);
}

.focus-dot-row strong {
  color: var(--ink-strong);
  font-size: 0.9rem;
}

.tag-cloud {
  display: flex;
  flex-wrap: wrap;
  margin-top: 12px;
}

.follow-tag,
.topic-tag {
  display: inline-flex;
  align-items: center;
  min-height: 28px;
  padding: 0 12px;
  color: var(--ink-soft);
  font-size: 0.76rem;
  border-radius: 999px;
}

.follow-tag {
  border: 1px solid rgba(84, 88, 96, 0.08);
  background: rgba(245, 244, 240, 0.96);
  outline: none;
}

.follow-tag:hover {
  color: var(--brand-700);
  border-color: rgba(196, 207, 255, 0.92);
  background: rgba(238, 242, 255, 0.96);
}

.related-block {
  margin-top: 12px;
}

.related-block span {
  display: block;
  color: var(--ink-faint);
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.04em;
}

.related-block strong {
  display: block;
  margin-top: 6px;
  color: var(--ink-default);
  font-size: 0.82rem;
  line-height: 1.66;
  word-break: break-word;
}

.tag-cloud.compact {
  gap: 8px;
  margin-top: 10px;
}

.topic-tag {
  color: var(--brand-700);
  background: rgba(238, 242, 255, 0.92);
}

.quick-actions {
  margin-top: 14px;
}

.quick-actions button {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding: 10px 12px;
  color: var(--ink-soft);
  font-size: 0.78rem;
  line-height: 1.5;
  border: 1px solid rgba(228, 234, 255, 0.92);
  border-radius: 14px;
  background: rgba(248, 249, 255, 0.92);
}

.suggestion-chip:focus-visible,
.follow-tag:focus-visible,
.quick-actions button:focus-visible,
.chat-head-actions button:focus-visible {
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.16);
}

.quick-actions button:hover {
  color: var(--brand-700);
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--brand-600);
  animation: bounce 1.4s infinite ease-in-out both;
}

.dot:nth-child(2) { animation-delay: 0.16s; }
.dot:nth-child(3) { animation-delay: 0.32s; }

.tutor-hero,
.tutor-layout {
  animation: none;
}

.suggestion-chip,
.follow-tag,
.quick-actions button,
.chat-head-actions button {
  transition:
    background-color 0.16s ease,
    border-color 0.16s ease,
    color 0.16s ease,
    box-shadow 0.16s ease,
    transform 0.16s ease;
}

.suggestion-chip:hover,
.follow-tag:hover,
.quick-actions button:hover {
  transform: translateY(-0.5px);
}

.cursor-blink {
  animation: none;
  opacity: 0.6;
}

.dot {
  animation: thinkingPulse 1.2s ease-in-out infinite;
}

.dot:nth-child(2) {
  animation-delay: 0.12s;
}

.dot:nth-child(3) {
  animation-delay: 0.24s;
}

@keyframes blink {
  50% { opacity: 0; }
}

@keyframes bounce {
  0%, 80%, 100% { transform: scale(0.6); opacity: 0.4; }
  40% { transform: scale(1); opacity: 1; }
}

@keyframes thinkingPulse {
  0%, 100% {
    opacity: 0.35;
    transform: scale(0.85);
  }

  50% {
    opacity: 1;
    transform: scale(1);
  }
}

@keyframes fadeUp {
  from {
    opacity: 0;
    transform: translateY(14px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@media (prefers-reduced-motion: reduce) {
  .tutor-hero,
  .tutor-layout,
  .suggestion-chip,
  .follow-tag,
  .quick-actions button {
    animation: none;
    transition: none;
  }
}

@media (max-width: 1220px) {
  .tutor-layout {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .tutor-hero,
  .tutor-side-card,
  .tutor-chat-card {
    padding: 20px;
  }

  .tutor-hero-main,
  .chat-head,
  .chat-input-box,
  .retry-banner {
    grid-template-columns: 1fr;
    flex-direction: column;
    align-items: stretch;
  }

  .tutor-hero-stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .chat-head-actions {
    flex-wrap: wrap;
  }

  .chat-bubble {
    max-width: 100%;
  }
}
</style>
