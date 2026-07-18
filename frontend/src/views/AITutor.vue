<template>
  <div class="page-stack tutor-page">
    <!-- A. Hero -->
    <section class="section-card tutor-hero">
      <div v-if="linkedHint" class="linked-banner">
        <span class="status-pill info">来源</span>
        <span>{{ linkedHint }}</span>
      </div>

      <div class="hero-main">
        <div class="hero-copy">
          <div class="hero-title-row">
            <h2>辅导</h2>
            <span class="status-pill" :class="streaming ? 'warning' : 'success'">
              {{ streaming ? '回答中' : '空闲' }}
            </span>
            <span class="status-pill info">{{ tutorModeLabel }}</span>
          </div>
          <p class="hero-summary">{{ heroSummary }}</p>
        </div>
        <div class="hero-actions">
          <label class="model-picker">
            <span>对话模型</span>
            <el-select
              v-model="selectedSparkModel"
              size="small"
              placeholder="选择模型"
              :disabled="streaming || modelStatusLoading"
              @change="saveModelPreference"
            >
              <el-option
                v-for="model in modelOptions"
                :key="model.id"
                :value="model.id"
                :label="`${model.label}${model.recommended ? ' · 推荐' : ''}${model.configured ? '' : ' · 未配置'}`"
                :disabled="!model.configured"
              />
            </el-select>
          </label>
          <button type="button" class="btn-secondary" @click="openLearningPlan">查看路径</button>
          <button type="button" class="btn-text" @click="openKnowledgeGraph">知识图谱</button>
          <button
            type="button"
            class="btn-text"
            :disabled="streaming || messages.length <= 1"
            @click="clearConversation"
          >
            清空对话
          </button>
        </div>
      </div>
      <MetricStrip :items="summaryMetrics" />
    </section>

    <!-- B. Context + Chat -->
    <section class="tutor-layout">
      <aside class="context-panel section-card">
        <div class="panel-block">
          <h3>学习上下文</h3>
          <el-select v-model="selectedSubject" placeholder="科目" clearable class="field-full">
            <el-option v-for="subject in subjects" :key="subject" :label="subject" :value="subject" />
          </el-select>
          <el-input
            v-model="contextNote"
            type="textarea"
            :rows="3"
            placeholder="题干、卡点或补充说明"
            class="field-full"
          />
        </div>

        <div class="panel-block">
          <h3>关联学习</h3>
          <div class="related-list">
            <div class="related-row">
              <span>当前路径</span>
              <strong>{{ relatedPathLabel }}</strong>
            </div>
            <div class="related-row">
              <span>当前阶段</span>
              <strong>{{ relatedStageLabel }}</strong>
            </div>
            <div class="related-row">
              <span>关联主题</span>
              <div v-if="relatedTopics.length" class="tag-wrap">
                <span v-for="topic in relatedTopics" :key="topic" class="topic-tag">{{ topic }}</span>
              </div>
              <strong v-else class="faint">从学习页进入可自动带入</strong>
            </div>
          </div>
          <div class="soft-links">
            <button type="button" class="soft-link" @click="openLearningPlan">
              <strong>查看学习路径</strong>
              <span>回到阶段路线继续学</span>
            </button>
            <button type="button" class="soft-link" @click="openKnowledgeGraph">
              <strong>查看知识图谱</strong>
              <span>看主题之间的关联</span>
            </button>
          </div>
        </div>

        <div class="panel-block">
          <h3>快捷提问</h3>
          <div class="suggestion-list">
            <button
              v-for="(prompt, index) in suggestedPrompts"
              :key="'p' + index"
              type="button"
              class="prompt-chip"
              :disabled="streaming"
              @click="applyPrompt(prompt)"
            >
              {{ prompt }}
            </button>
          </div>
        </div>

        <div class="panel-block">
          <h3>推荐追问</h3>
          <div class="tag-wrap">
            <button
              v-for="tag in followUpTags"
              :key="tag"
              type="button"
              class="follow-tag"
              :disabled="streaming"
              @click="applyPrompt(tag)"
            >
              {{ tag }}
            </button>
          </div>
        </div>
      </aside>

      <section class="section-card chat-card">
        <div class="chat-topbar">
          <div>
            <strong>辅导对话</strong>
            <p>围绕当前科目与阶段提问，回答会带上你的练习与画像上下文。</p>
          </div>
          <div class="chat-topbar-actions">
            <button
              type="button"
              class="btn-text"
              :disabled="!latestAssistantMessage"
              @click="copyLatestAnswer"
            >
              复制回答
            </button>
            <button
              type="button"
              class="btn-text"
              :disabled="streaming || messages.length <= 1"
              @click="clearConversation"
            >
              清空
            </button>
          </div>
        </div>

        <div class="chat-messages" ref="msgContainer">
          <div v-if="messages.length === 1" class="chat-empty">
            输入问题，或点左侧快捷提问开始
          </div>

          <div
            v-for="(msg, index) in messages"
            :key="index"
            class="chat-msg"
            :class="msg.role"
          >
            <div class="msg-avatar">
              <span v-if="msg.role === 'assistant'">AI</span>
              <span v-else>我</span>
            </div>

            <div class="msg-bubble" :class="{ streaming: msg.streaming }">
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
              <span v-if="msg.streaming" class="cursor-blink" aria-hidden="true">|</span>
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
            type="textarea"
            :autosize="{ minRows: 2, maxRows: 5 }"
            placeholder="例如：递归为什么一定要有终止条件？能不能结合 Python 举一个例子？"
            :disabled="streaming"
            @keydown.enter.exact.prevent="sendMessage"
          />
          <el-button
            type="primary"
            size="large"
            :loading="loading || streaming"
            :disabled="!selectedSparkModel || modelStatusLoading"
            @click="sendMessage"
          >
            {{ streaming ? '生成中…' : '发送' }}
          </el-button>
        </div>
        <p class="helper-copy">Enter 发送 · Shift+Enter 换行</p>

        <div v-if="retryPrompt" class="retry-banner">
          <div>
            <strong>AI 服务暂时繁忙，请稍后重试。</strong>
            <p>你可以先补充上下文，服务恢复后再继续提问。</p>
          </div>
          <button type="button" class="btn-secondary" @click="retryLastPrompt">重新尝试</button>
        </div>
      </section>
    </section>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import api from '../api'
import MetricStrip from '../components/ui/MetricStrip.vue'
import {
  knowledgeModelPreferenceKey,
  resolveKnowledgeModel
} from '../utils/knowledgeModels.mjs'
import { resolveTutorModel, withTutorModel } from '../utils/tutorModels.mjs'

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
const linkedDocument = ref(null)
const modelStatus = ref(null)
const modelStatusLoading = ref(true)
const selectedSparkModel = ref('')

const latestAssistantMessage = computed(() => [...messages.value].reverse().find((msg) => msg.role === 'assistant' && msg.content))
const tutorModeLabel = computed(() => ((stats.value.total_questions || 0) > 0 ? '进度联动' : '推荐起步'))
const modelOptions = computed(() => {
  const models = modelStatus.value?.spark_models || []
  const configured = new Set(models.filter(item => item?.configured).map(item => item.id))
  if (configured.has('lite') && configured.has('spark-x')) {
    return [
      {
        id: 'hybrid',
        label: '智能混合',
        configured: true,
        recommended: true,
        description: '普通整理使用 Lite，事实密集问题自动升级 X2'
      },
      ...models.map(item => ({ ...item, recommended: false }))
    ]
  }
  return models
})
const linkedHint = computed(() => {
  if (!route.query.source) return ''
  if (route.query.source === 'knowledge-search') return '你是从知识库检索结果跳转过来的，当前上下文已自动带入相关课程片段。'
  if (route.query.source === 'material') return '你是从课程资料页跳转过来的，当前辅导会优先围绕该课程资料展开。'
  if (route.query.source === 'knowledge-document') return '当前辅导已绑定 AI 知识工坊中的资料，检索与引用会限定在这份文档。'
  return '当前辅导上下文已根据上一个模块自动带入。'
})
const followUpTags = computed(() => ['再讲慢一点', '举一个例子', '换一种说法', '给我练习题', '检查我的理解'])
const pathContext = ref({ title: '', stage: '', topic: '', topics: [] })

const relatedPathLabel = computed(() => pathContext.value.title || (selectedSubject.value ? `${selectedSubject.value} 学习路径` : '尚未绑定路径'))
const relatedStageLabel = computed(() => pathContext.value.stage || (selectedSubject.value ? `${selectedSubject.value} · 待选择阶段` : '从学习页进入可自动带入'))
const relatedTopics = computed(() => {
  if (pathContext.value.topics?.length) return pathContext.value.topics
  if (pathContext.value.topic) return [pathContext.value.topic]
  return []
})

const heroSummary = computed(() => {
  const parts = []
  if (selectedSubject.value) parts.push(`科目 ${selectedSubject.value}`)
  if (pathContext.value.stage) parts.push(`阶段「${pathContext.value.stage}」`)
  if (pathContext.value.topic) parts.push(`主题 ${pathContext.value.topic}`)
  if (parts.length) return `当前围绕 ${parts.join(' · ')} 展开辅导，可直接提问或补充题干。`
  return '直接提问或粘贴题目。可先选择科目并填写上下文，回答会更贴合你的进度。'
})

const summaryMetrics = computed(() => [
  { label: '练习', value: stats.value.total_questions || 0, unit: '题' },
  { label: '正确率', value: Number(stats.value.accuracy || 0).toFixed(0), unit: '%' },
  { label: '画像', value: Math.round((profile.value?.profile_completeness || 0) * 100), unit: '%' },
  { label: '模式', value: tutorModeLabel.value, unit: '' },
])

const suggestedPrompts = computed(() => {
  const prompts = [
    '请把这个概念讲得更通俗一点',
    '帮我拆解成 3 个步骤来理解',
    '给我一个最小可运行的例子'
  ]
  const topic = pathContext.value.topic || relatedTopics.value[0]
  if (topic) {
    prompts.unshift(`请讲解「${topic}」的核心要点和常见误区`)
  } else if (selectedSubject.value === 'Python') {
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
  if (typeof route.query.stage_name === 'string' && route.query.stage_name) {
    pathContext.value.stage = route.query.stage_name
  }
  if (typeof route.query.topic === 'string' && route.query.topic) {
    pathContext.value.topic = route.query.topic
  }
  if (typeof route.query.path_title === 'string' && route.query.path_title) {
    pathContext.value.title = route.query.path_title
  }
  if (route.query.document_id && user.value.id) {
    try {
      linkedDocument.value = await api.getKnowledgeDocument(Number(route.query.document_id), user.value.id)
      if (!selectedSubject.value) selectedSubject.value = linkedDocument.value.subject || ''
      if (!contextNote.value) contextNote.value = `已绑定资料：${linkedDocument.value.file_name}\n资料概要：${linkedDocument.value.summary || '正在整理'}`
    } catch {}
  }
  await Promise.all([
    loadSubjects(),
    loadStats(),
    loadProfile(),
    loadConversation(),
    loadPathContext(),
    loadTutorModels()
  ])
  if (!contextNote.value && (pathContext.value.stage || pathContext.value.topic)) {
    contextNote.value = [
      selectedSubject.value ? `科目：${selectedSubject.value}` : '',
      pathContext.value.stage ? `阶段：${pathContext.value.stage}` : '',
      pathContext.value.topic ? `主题：${pathContext.value.topic}` : ''
    ].filter(Boolean).join('；')
  }
})

async function loadTutorModels() {
  modelStatusLoading.value = true
  try {
    modelStatus.value = await api.getXfyunStatus()
    const preferenceKey = knowledgeModelPreferenceKey(user.value.id)
    selectedSparkModel.value = resolveTutorModel(
      modelStatus.value,
      localStorage.getItem(preferenceKey) || ''
    )
    if (selectedSparkModel.value) {
      localStorage.setItem(preferenceKey, selectedSparkModel.value)
    }
  } catch (error) {
    console.error(error)
    modelStatus.value = null
    selectedSparkModel.value = ''
    ElMessage.error('模型状态加载失败，暂时无法开始辅导')
  } finally {
    modelStatusLoading.value = false
  }
}

function saveModelPreference(model) {
  const resolved = resolveKnowledgeModel(modelStatus.value || {}, model)
  selectedSparkModel.value = resolved
  if (resolved) {
    localStorage.setItem(knowledgeModelPreferenceKey(user.value.id), resolved)
  }
}

async function loadPathContext() {
  try {
    const data = await api.getPaths(user.value.id)
    const paths = data.paths || []
    if (!paths.length) return
    const subject = selectedSubject.value
    const path = (subject && paths.find((p) => p.subject === subject)) || paths[0]
    if (!path) return
    if (!pathContext.value.title) pathContext.value.title = path.title || `${path.subject} 学习路径`
    if (!selectedSubject.value && path.subject) selectedSubject.value = path.subject
    const idx = Math.max((path.current_stage || 1) - 1, 0)
    const stage = path.stages?.[idx]
    if (stage) {
      if (!pathContext.value.stage) pathContext.value.stage = stage.name || ''
      if (!pathContext.value.topics.length) pathContext.value.topics = (stage.topics || []).slice(0, 4)
      if (!pathContext.value.topic && stage.topics?.[0]) pathContext.value.topic = stage.topics[0]
    }
  } catch (error) {
    console.error(error)
  }
}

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
    content: '直接提问或粘贴题目。'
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
  if (!selectedSparkModel.value) {
    ElMessage.error('请先选择已配置的对话模型')
    return
  }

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

    for await (const chunk of api.tutorStreamFetch(withTutorModel({
      question: msg,
      context: contextParts.join('\n'),
      profile: profileData,
      user_id: user.value.id,
      subject: selectedSubject.value,
      document_ids: linkedDocument.value?.id ? [linkedDocument.value.id] : [],
      scenario: 'tutor',
      title: 'AI 智能辅导',
      history: messages.value.filter(item => !item.streaming).map(item => ({
        role: item.role,
        content: item.content,
        citations: item.citations || [],
        workflow_id: item.workflow_id || null
      }))
    }, selectedSparkModel.value))) {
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
      const current = messages.value[aiMsgIndex]
      const retryable = Boolean(e?.retryable) || /繁忙|超时|中断|重新尝试/.test(String(e?.message || ''))
      if (retryable) {
        current.content = current.content.trim()
          ? `${current.content}\n\n> 已有回答因连接中断未能完整生成，请点击下方按钮重新尝试。`
          : String(e?.message || 'AI 服务暂时繁忙，请稍后重试。')
        retryPrompt.value = msg
      } else {
        current.content = String(e?.message || '抱歉，辅导服务暂时不可用。你可以调整问题后再试。')
      }
      current.streaming = false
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
  router.push({
    path: '/learn',
    query: {
      subject: selectedSubject.value || '',
      stage_name: pathContext.value.stage || ''
    }
  })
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
.tutor-hero {
  display: grid;
  gap: 16px;
}

.linked-banner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: var(--radius-md);
  background: var(--brand-tint);
  border: 1px solid var(--line-soft);
  color: var(--ink-default);
  font-size: 13px;
  line-height: 1.55;
}

.hero-main {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 16px;
  align-items: start;
}

.hero-title-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.hero-copy h2 {
  margin: 0;
  font-size: 1.35rem;
  letter-spacing: -0.02em;
  color: var(--ink-strong);
}

.hero-summary {
  margin: 8px 0 0;
  color: var(--color-muted);
  line-height: 1.7;
  max-width: 62ch;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: flex-end;
  align-items: center;
}

.model-picker {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  color: var(--color-muted);
  font-size: 13px;
  white-space: nowrap;
}

.model-picker :deep(.el-select) {
  width: 150px;
}

.tutor-layout {
  display: grid;
  grid-template-columns: minmax(260px, 300px) minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}

.context-panel {
  display: grid;
  gap: 18px;
  align-content: start;
}

.panel-block h3 {
  margin: 0 0 10px;
  font-size: 1rem;
  color: var(--ink-strong);
}

.field-full {
  width: 100%;
  margin-bottom: 10px;
}

.field-full:last-child {
  margin-bottom: 0;
}

.related-list {
  display: grid;
  gap: 12px;
}

.related-row span {
  display: block;
  color: var(--color-muted);
  font-size: 12px;
  margin-bottom: 4px;
}

.related-row strong {
  display: block;
  color: var(--ink-default);
  font-size: 13px;
  line-height: 1.55;
  word-break: break-word;
}

.related-row strong.faint {
  color: var(--ink-faint);
  font-weight: 500;
}

.tag-wrap {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.topic-tag {
  display: inline-flex;
  align-items: center;
  min-height: 26px;
  padding: 0 10px;
  border-radius: var(--radius-pill);
  background: var(--brand-soft);
  color: var(--brand-700);
  font-size: 12px;
}

.soft-links {
  display: grid;
  gap: 8px;
  margin-top: 12px;
}

.soft-link {
  display: grid;
  gap: 2px;
  width: 100%;
  padding: 10px 12px;
  text-align: left;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  background: var(--surface-muted);
  cursor: pointer;
  font: inherit;
  transition: border-color 0.16s ease, background 0.16s ease;
}

.soft-link:hover {
  border-color: var(--line-strong);
  background: var(--brand-tint);
}

.soft-link strong {
  color: var(--ink-strong);
  font-size: 13px;
}

.soft-link span {
  color: var(--color-muted);
  font-size: 12px;
}

.suggestion-list {
  display: grid;
  gap: 8px;
}

.prompt-chip {
  width: 100%;
  padding: 11px 12px;
  text-align: left;
  background: var(--surface-muted);
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  cursor: pointer;
  color: var(--ink-default);
  font: inherit;
  font-size: 13px;
  line-height: 1.5;
  transition: border-color 0.16s ease, background 0.16s ease;
}

.prompt-chip:hover:not(:disabled) {
  border-color: var(--line-strong);
  background: var(--brand-tint);
}

.prompt-chip:disabled,
.follow-tag:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.follow-tag {
  display: inline-flex;
  align-items: center;
  min-height: 28px;
  padding: 0 12px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-pill);
  background: var(--surface-muted);
  color: var(--ink-soft);
  font: inherit;
  font-size: 12px;
  cursor: pointer;
  transition: border-color 0.16s ease, background 0.16s ease, color 0.16s ease;
}

.follow-tag:hover:not(:disabled) {
  color: var(--ink-strong);
  border-color: var(--line-strong);
  background: var(--brand-tint);
}

.chat-card {
  display: flex;
  flex-direction: column;
  height: min(70vh, calc(100vh - 280px));
  min-height: 520px;
  padding: 0 !important;
  overflow: hidden;
}

.chat-topbar {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: center;
  padding: 16px 18px 12px;
  border-bottom: 1px solid var(--color-border);
}

.chat-topbar strong {
  display: block;
  color: var(--ink-strong);
}

.chat-topbar p {
  margin: 4px 0 0;
  color: var(--color-muted);
  font-size: 13px;
  line-height: 1.55;
}

.chat-topbar-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  flex-shrink: 0;
}

.chat-messages {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 16px 18px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.chat-empty {
  align-self: center;
  margin: 24px 0;
  padding: 10px 16px;
  color: var(--color-muted);
  font-size: 13px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-pill);
  background: var(--surface-muted);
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
  background: var(--surface-tint);
  display: grid;
  place-items: center;
  font-size: 12px;
  font-weight: 700;
  color: #666;
  flex-shrink: 0;
}

.chat-msg.assistant .msg-avatar {
  background: var(--brand-600);
  color: #fff;
}

.msg-bubble {
  padding: 12px 16px;
  border-radius: 12px;
  line-height: 1.8;
  font-size: 14px;
  background: var(--surface-muted);
  word-break: break-word;
  color: var(--ink-default);
}

.msg-bubble :deep(p) {
  margin: 0;
}

.msg-bubble :deep(p + p) {
  margin-top: 0.6em;
}

.msg-bubble :deep(pre) {
  padding: 12px;
  color: #cdd6f4;
  background: #1e1e2e;
  border-radius: 8px;
  overflow-x: auto;
  margin: 0.6em 0 0;
}

.msg-bubble :deep(code) {
  font-family: var(--font-mono);
  font-size: 0.9em;
}

.chat-msg.user .msg-bubble {
  background: var(--brand-600);
  color: #fff;
}

.citation-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid var(--line-soft);
}

.citation-strip strong {
  width: 100%;
  color: var(--ink-soft);
  font-size: 12px;
}

.citation-chip {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  color: var(--brand-700);
  font-size: 12px;
  line-height: 1.45;
  word-break: break-word;
  border: 1px solid var(--line-default);
  border-radius: var(--radius-pill);
  background: var(--brand-soft);
}

.cursor-blink {
  color: var(--brand-700);
  opacity: 0.65;
  margin-left: 2px;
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
  animation: thinkingPulse 1.2s ease-in-out infinite;
}

.dot:nth-child(2) { animation-delay: 0.12s; }
.dot:nth-child(3) { animation-delay: 0.24s; }

@keyframes thinkingPulse {
  0%, 100% { opacity: 0.35; transform: scale(0.85); }
  50% { opacity: 1; transform: scale(1); }
}

.chat-input-row {
  display: flex;
  gap: 10px;
  padding: 14px 16px 0;
  border-top: 1px solid var(--color-border);
  align-items: flex-end;
}

.chat-input-row .el-input {
  flex: 1;
}

.helper-copy {
  margin: 8px 16px 12px;
  color: var(--color-muted);
  font-size: 12px;
}

.retry-banner {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  margin: 0 16px 14px;
  padding: 12px 14px;
  border: 1px solid var(--line-default);
  border-radius: var(--radius-md);
  background: var(--warning-soft);
}

.retry-banner strong {
  display: block;
  color: var(--ink-strong);
  font-size: 13px;
}

.retry-banner p {
  margin: 4px 0 0;
  color: var(--color-muted);
  font-size: 12px;
  line-height: 1.55;
}

@media (max-width: 1100px) {
  .hero-main {
    grid-template-columns: 1fr;
  }

  .hero-actions {
    justify-content: flex-start;
  }

  .tutor-layout {
    grid-template-columns: 1fr;
  }

  .chat-card {
    order: -1;
    height: min(62vh, calc(100vh - 260px));
    min-height: 440px;
  }
}

@media (max-width: 760px) {
  .chat-topbar,
  .chat-input-row,
  .retry-banner {
    flex-direction: column;
    align-items: stretch;
  }

  .chat-msg {
    max-width: 94%;
  }

  .hero-actions .btn-secondary,
  .hero-actions .btn-text {
    flex: 1 1 auto;
  }
}

@media (prefers-reduced-motion: reduce) {
  .dot {
    animation: none;
  }
}
</style>
