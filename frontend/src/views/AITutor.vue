<template>
  <div class="page-stack tutor-page">
    <section class="tutor-titlebar section-card">
      <div class="titlebar-brand">
        <span class="titlebar-mark">AI</span>
        <h2>AI 辅导</h2>
      </div>
      <div class="titlebar-actions">
        <el-select v-model="selectedSubject" :disabled="streaming" size="small" placeholder="当前科目" class="subject-select">
          <el-option v-for="subject in subjects" :key="subject" :label="subject" :value="subject" />
        </el-select>
        <button type="button" @click="newConversation" :disabled="streaming">新建对话</button>
        <button type="button" @click="openHistory" :disabled="streaming">历史</button>
        <button type="button" @click="toggleContext" :disabled="streaming">上下文</button>
      </div>
    </section>

    <el-drawer v-model="historyOpen" direction="ltr" title="历史对话" size="min(88vw, 340px)">
      <p class="history-caption">最近对话</p>
      <el-empty v-if="!conversationList.length" description="暂无历史对话" />
      <div v-else class="history-list">
        <button v-for="item in conversationList" :key="item.id" type="button" class="history-item" :class="{ active: (item.conversation_key || '') === activeConversationKey }" :disabled="streaming" @click="openConversation(item.conversation_key)">
          <div class="history-item-top"><strong>{{ item.title }}</strong><time>{{ formatConversationTime(item.updated_at) }}</time></div>
          <span class="history-subject">{{ item.subject || '通用辅导' }}</span>
          <p>{{ item.preview || '尚未开始提问' }}</p>
        </button>
      </div>
    </el-drawer>

    <el-drawer v-model="knowledgeCardsOpen" direction="rtl" size="min(92vw, 420px)" class="knowledge-card-drawer">
      <template #header>
        <div class="knowledge-card-drawer-head">
          <div>
            <p class="eyebrow">当前会话</p>
            <h3>知识卡片总览</h3>
          </div>
          <span>{{ knowledgeCards.length }} 张</span>
        </div>
      </template>
      <div class="knowledge-card-drawer-body">
        <div class="knowledge-card-drawer-actions">
          <p>卡片会依据本轮全部问答和 AI 回复生成简短概括。</p>
          <button type="button" :disabled="!knowledgeCards.length || knowledgeCardsLoading" @click="exportKnowledgeCards">导出 Markdown</button>
        </div>
        <el-skeleton v-if="knowledgeCardsLoading" :rows="5" animated />
        <el-empty v-else-if="!knowledgeCards.length" description="暂无知识卡片，完成问答后可在回答下方生成" />
        <div v-else class="knowledge-card-list">
          <article v-for="card in knowledgeCards" :key="card.id" class="knowledge-card-item">
            <div class="knowledge-card-item-head">
              <div>
                <span>{{ card.subject || selectedSubject || 'AI 辅导' }}</span>
                <h4>{{ card.title }}</h4>
              </div>
              <button type="button" :disabled="deletingKnowledgeCardId === card.id" @click="deleteTutorKnowledgeCard(card)">删除</button>
            </div>
            <p>{{ card.summary }}</p>
            <div class="knowledge-card-item-foot">
              <div class="tag-cloud compact">
                <span v-for="keyword in card.keywords" :key="keyword" class="topic-tag">{{ keyword }}</span>
              </div>
              <time>{{ formatKnowledgeCardTime(card.created_at) }}</time>
            </div>
          </article>
        </div>
      </div>
    </el-drawer>

    <section class="tutor-workspace" :class="{ 'without-collaboration': !collaborationPanelVisible }">
      <section class="section-card tutor-chat-card">
        <div class="chat-head">
          <div>
            <p class="eyebrow">当前对话</p>
            <h3>把困惑说具体一点</h3>
          </div>
          <span v-if="linkedHint" class="linked-hint">{{ linkedHint }}</span>
        </div>

        <div ref="msgContainer" class="chat-scroll-area" @scroll="handleChatScroll">
          <div v-if="!hasUserMessages" class="chat-empty">
            <p>从一个问题开始，我会结合当前学习上下文一步步陪你梳理。</p>
            <div class="suggestion-list">
              <button
                v-for="(prompt, index) in suggestedPrompts.slice(0, 4)"
                :key="index"
                type="button"
                class="suggestion-chip"
                @click="applyPrompt(prompt)"
              >
                {{ prompt }}
              </button>
            </div>
          </div>

          <div v-for="(msg, index) in messages" :key="index" class="chat-row" :class="msg.role">
            <div class="chat-avatar">
              <span v-if="msg.role === 'assistant'">AI</span>
              <span v-else>我</span>
            </div>

            <div class="chat-message">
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
                <span v-if="msg.streaming" class="cursor-blink">|</span>
              </div>

              <template v-if="msg.role === 'assistant' && !msg.streaming">
                <div v-if="collaborationActions.length" class="message-actions assistant-actions">
                  <button v-for="action in collaborationActions" :key="action.key" type="button" :disabled="streaming" @click="action.run">{{ action.label }}</button>
                </div>
                <div class="message-actions" aria-label="回答操作">
                  <button type="button" @click="copyMessage(msg)">复制</button>
                  <button type="button" @click="regenerateMessage(index)">重新生成</button>
                  <button type="button" @click="focusMessageForFollowup(msg)">深入追问</button>
                  <button type="button" @click="addMessageToReview(msg)">加入复盘</button>
                  <button type="button" :disabled="streaming || creatingKnowledgeCard" @click="createKnowledgeCardFromMessage(msg)">{{ creatingKnowledgeCard ? '归纳中...' : '生成知识卡片' }}</button>
                </div>
                <div class="followup-list" aria-label="快捷追问">
                  <button
                    v-for="prompt in messageFollowups(msg).slice(0, 4)"
                    :key="prompt"
                    type="button"
                    @click="focusMessageForFollowup(msg, prompt)"
                  >
                    {{ prompt }}
                  </button>
                </div>
              </template>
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
          <div v-if="tutorAttachments.length" class="tutor-attachments">
            <span v-for="attachment in tutorAttachments" :key="attachment.id" class="attachment-chip">
              {{ attachment.file_name }} · {{ attachmentStatus(attachment.status) }}
              <button type="button" :disabled="streaming" @click="removeTutorAttachment(attachment)">移除</button>
            </span>
          </div>
          <div class="chat-input-box">
            <el-input
              v-model="inputMsg"
              type="textarea"
              :autosize="{ minRows: 2, maxRows: 5 }"
              placeholder="例如：递归为什么一定要有终止条件？能不能结合 Python 举一个例子？"
              :disabled="streaming"
              @keyup.enter="sendMessage"
            />
            <input ref="attachmentInput" class="attachment-input" hidden type="file" accept=".png,.jpg,.jpeg,.webp,.pdf,.docx,.pptx,.md,.markdown,.txt" :disabled="streaming || uploadingAttachment || tutorAttachments.length >= 3" @change="uploadTutorAttachment" />
            <button type="button" class="attachment-trigger" :disabled="streaming || uploadingAttachment || tutorAttachments.length >= 3" @click="attachmentInput?.click()">
              <span class="attachment-trigger-icon">＋</span>
              <span>{{ uploadingAttachment ? '上传中…' : '添加附件' }}</span>
              <small>{{ tutorAttachments.length }}/3</small>
            </button>
            <el-button type="primary" @click="sendMessage" :loading="loading || streaming">
              {{ streaming ? '生成中...' : '发送' }}
            </el-button>
          </div>
          <p class="helper-copy">支持图片、PDF、Word、PPT、Markdown、文本 · 单个不超过 8MB · 按 Enter 发送，Shift+Enter 换行</p>
        </div>

        <div v-if="retryPrompt" class="retry-banner">
          <div>
            <strong>AI 服务暂时繁忙，请稍后重试。</strong>
            <p>你可以先填写学习情况，系统会在服务恢复后继续生成画像。</p>
          </div>
          <el-button type="primary" plain @click="retryLastPrompt">重新尝试</el-button>
        </div>
      </section>

      <aside v-if="collaborationPanelVisible && !isMobile" class="tutor-context-panel section-card">
        <div class="context-panel-head">
          <div>
            <p class="eyebrow">学习协同</p>
            <h3>围绕当前进度继续</h3>
          </div>
          <button type="button" class="context-close" :disabled="streaming" @click="toggleContext">收起</button>
        </div>
        <button v-if="!followLatest" type="button" class="latest-message-button" @click="scrollToLatest">回到最新</button>
        <el-input
          v-model="contextNote"
          type="textarea"
          :rows="4"
          placeholder="补充题目、卡点或当前目标…"
          :disabled="streaming"
        />
        <p class="helper-copy">上下文越明确，AI 讲解越贴近你的问题。</p>

        <section class="knowledge-card-overview" aria-label="知识卡片一览">
          <div>
            <span>知识卡片一览</span>
            <strong>{{ knowledgeCards.length }} 张</strong>
          </div>
          <button type="button" :disabled="streaming" @click="openKnowledgeCards">查看总览</button>
        </section>

        <div v-if="collaborationActions.length" class="collaboration-actions">
          <button v-for="action in collaborationActions" :key="action.key" type="button" :disabled="streaming" @click="action.run">
            {{ action.label }}
          </button>
        </div>

        <el-collapse class="context-collapse">
          <el-collapse-item v-if="relatedPathLabel" title="学习路径" name="path">
            <strong>{{ relatedPathLabel }}</strong>
            <button type="button" class="context-link" :disabled="streaming" @click="openLearningPlan">跳转学习路径</button>
          </el-collapse-item>
          <el-collapse-item v-if="relatedStageLabel" title="当前阶段" name="stage">
            <strong>{{ relatedStageLabel }}</strong>
            <p>围绕这一阶段继续提问，回答会更连贯。</p>
          </el-collapse-item>
          <el-collapse-item v-if="relatedTopics.length" title="知识点" name="topics">
            <div class="tag-cloud compact">
              <span v-for="topic in relatedTopics" :key="topic" class="topic-tag">{{ topic }}</span>
            </div>
            <button type="button" class="context-link" :disabled="streaming" @click="openKnowledgeGraph">跳转知识图谱</button>
          </el-collapse-item>
        </el-collapse>
      </aside>

      <el-drawer v-if="collaborationPanelVisible && isMobile" v-model="contextOpen" direction="rtl" :with-header="false" size="min(90vw, 360px)" class="context-drawer" @close="closeContext">
        <div class="drawer-context-content">
          <div class="context-panel-head">
            <div>
              <p class="eyebrow">学习协同</p>
              <h3>围绕当前进度继续</h3>
            </div>
            <button type="button" class="context-close" :disabled="streaming" @click="toggleContext">关闭</button>
          </div>
          <el-input
            v-model="contextNote"
            type="textarea"
            :rows="4"
            placeholder="补充题目、卡点或当前目标…"
            :disabled="streaming"
          />
          <p class="helper-copy">上下文越明确，AI 讲解越贴近你的问题。</p>
          <section class="knowledge-card-overview" aria-label="知识卡片一览">
            <div>
              <span>知识卡片一览</span>
              <strong>{{ knowledgeCards.length }} 张</strong>
            </div>
            <button type="button" :disabled="streaming" @click="openKnowledgeCards">查看总览</button>
          </section>
          <div v-if="collaborationActions.length" class="collaboration-actions">
            <button v-for="action in collaborationActions" :key="action.key" type="button" :disabled="streaming" @click="action.run">
              {{ action.label }}
            </button>
          </div>
          <el-collapse class="context-collapse">
            <el-collapse-item v-if="relatedPathLabel" title="学习路径" name="mobile-path">
              <strong>{{ relatedPathLabel }}</strong>
              <button type="button" class="context-link" :disabled="streaming" @click="openLearningPlan">跳转学习路径</button>
            </el-collapse-item>
            <el-collapse-item v-if="relatedStageLabel" title="当前阶段" name="mobile-stage">
              <strong>{{ relatedStageLabel }}</strong>
              <p>围绕这一阶段继续提问，回答会更连贯。</p>
            </el-collapse-item>
            <el-collapse-item v-if="relatedTopics.length" title="知识点" name="mobile-topics">
              <div class="tag-cloud compact">
                <span v-for="topic in relatedTopics" :key="topic" class="topic-tag">{{ topic }}</span>
              </div>
              <button type="button" class="context-link" :disabled="streaming" @click="openKnowledgeGraph">跳转知识图谱</button>
            </el-collapse-item>
          </el-collapse>
        </div>
      </el-drawer>
    </section>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { marked } from 'marked'
import api from '../api'

const route = useRoute()
const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const messages = ref([])
const inputMsg = ref('')
const followupSource = ref('')
const loading = ref(false)
const streaming = ref(false)
const streamRequestId = ref(0)
const isMobile = ref(false)
const msgContainer = ref(null)
const selectedSubject = ref('')
const contextNote = ref('')
const contextOpen = ref(localStorage.getItem('tutorContextOpen') !== 'false')
const manualCollaborationOpen = ref(false)
const historyOpen = ref(false)
const activeConversationKey = ref(localStorage.getItem('activeTutorConversationKey') || '')
const conversationList = ref([])
const knowledgeCards = ref([])
const knowledgeCardsOpen = ref(false)
const knowledgeCardsLoading = ref(false)
const creatingKnowledgeCard = ref(false)
const deletingKnowledgeCardId = ref(null)
const knowledgeCardsRequestId = ref(0)
const subjects = ref([])
const retryPrompt = ref('')
const followLatest = ref(true)
const learningSnapshot = ref({ analytics: null, diagnosis: null, reviews: [], wrongQuestions: [], path: null, ready: false })
const snapshotSubjectReady = ref(false)
const learningSnapshotRequestId = ref(0)
const tutorAttachments = ref([])
const uploadingAttachment = ref(false)
const attachmentInput = ref(null)

const hasUserMessages = computed(() => messages.value.some((msg) => msg.role === 'user'))
const linkedHint = computed(() => {
  if (!route.query.source) return ''
  if (route.query.source === 'knowledge-search') return '你是从知识库检索结果跳转过来的，当前上下文已自动带入相关课程片段。'
  if (route.query.source === 'material') return '你是从课程资料页跳转过来的，当前辅导会优先围绕该课程资料展开。'
  return '当前辅导上下文已根据上一个模块自动带入。'
})
const activeLearningStage = computed(() => firstActiveStage(learningSnapshot.value.path))
const currentDirectoryId = computed(() => {
  const rawDirectoryId = route.query.bank_id || route.query.directory_id
  const directoryId = Number(rawDirectoryId)
  return Number.isInteger(directoryId) && directoryId > 0 ? directoryId : null
})
const relatedPathLabel = computed(() => activeLearningStage.value && currentDirectoryId.value ? learningSnapshot.value.path?.title || '' : '')
const relatedStageLabel = computed(() => activeLearningStage.value?.name || '')
const relatedTopics = computed(() => {
  const stageTopics = activeLearningStage.value?.topics || []
  const weakTopic = firstWeakTopic(learningSnapshot.value)
  return [...new Set([...stageTopics, weakTopic].filter(Boolean))].slice(0, 4)
})
const suggestedPrompts = computed(() => buildSuggestedPrompts(learningSnapshot.value))
const collaborationActions = computed(() => [
  { key: 'practice', label: '开始专项练习', show: Boolean(firstWeakTopic(learningSnapshot.value)), run: openPracticeCenter },
  { key: 'review', label: '查看今日复盘', show: learningSnapshot.value.reviews.length > 0, run: openReviewCenter },
  { key: 'path', label: '查看当前路径', show: Boolean(activeLearningStage.value && currentDirectoryId.value), run: openLearningPlan },
  { key: 'analytics', label: '查看学情分析', show: Boolean(learningSnapshot.value.analytics || learningSnapshot.value.diagnosis), run: openLearningAnalytics },
  { key: 'graph', label: '打开知识图谱', show: relatedTopics.value.length > 0, run: openKnowledgeGraph }
].filter((action) => action.show).slice(0, 3))
const hasCollaborationContent = computed(() => Boolean(
  contextNote.value.trim()
  || hasUserMessages.value
  || collaborationActions.value.length
  || relatedTopics.value.length
  || activeLearningStage.value
))
const collaborationPanelVisible = computed(() => contextOpen.value && (hasCollaborationContent.value || manualCollaborationOpen.value))

watch(contextOpen, (isOpen) => {
  localStorage.setItem('tutorContextOpen', String(isOpen))
})

watch(selectedSubject, () => {
  if (snapshotSubjectReady.value) loadLearningSnapshot()
})

onMounted(async () => {
  updateMobileState()
  window.addEventListener('resize', updateMobileState)
  if (typeof route.query.subject === 'string' && route.query.subject) selectedSubject.value = route.query.subject
  if (typeof route.query.context === 'string' && route.query.context) contextNote.value = route.query.context
  if (typeof route.query.prompt === 'string' && route.query.prompt) inputMsg.value = route.query.prompt
  await Promise.all([loadSubjects(), loadConversation(), loadConversationList(), loadTutorKnowledgeCards()])
  snapshotSubjectReady.value = true
  await loadLearningSnapshot()
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', updateMobileState)
})

function updateMobileState() {
  isMobile.value = window.matchMedia('(max-width: 900px)').matches
}

async function loadSubjects() {
  try {
    const data = await api.getSubjects()
    subjects.value = data.subjects || []
    if (!selectedSubject.value && subjects.value.length) selectedSubject.value = subjects.value[0]
  } catch {}
}

async function loadLearningSnapshot() {
  const requestId = ++learningSnapshotRequestId.value
  if (!user.value.id) {
    if (requestId === learningSnapshotRequestId.value) {
      learningSnapshot.value = { analytics: null, diagnosis: null, reviews: [], wrongQuestions: [], path: null, ready: true }
    }
    return
  }

  const directoryId = currentDirectoryId.value
  const [analytics, diagnosis, reviews, wrongQuestions, path] = await Promise.allSettled([
    api.getLearningAnalytics(user.value.id, { dimension: 'subject', range_key: '30d' }),
    api.getLearningDiagnosis(user.value.id, { dimension: 'subject', range_key: '30d' }),
    api.getReviewTasks(user.value.id, 'today'),
    api.getWrongQuestions(user.value.id, { subject: selectedSubject.value || undefined }),
    directoryId ? api.getDirectoryLearningPath(user.value.id, directoryId) : Promise.resolve(null)
  ])

  if (requestId !== learningSnapshotRequestId.value) return
  learningSnapshot.value = {
    analytics: analytics.status === 'fulfilled' ? analytics.value : null,
    diagnosis: diagnosis.status === 'fulfilled' ? diagnosis.value : null,
    reviews: reviews.status === 'fulfilled' ? reviews.value?.tasks || [] : [],
    wrongQuestions: wrongQuestions.status === 'fulfilled' ? wrongQuestions.value?.items || [] : [],
    path: path.status === 'fulfilled' ? path.value : null,
    ready: true
  }
}

function isCurrentSubject(item) {
  const currentSubject = selectedSubject.value.trim()
  const itemSubject = String(item?.subject || item?.name || '').trim()
  return !currentSubject || !itemSubject || itemSubject === currentSubject
}

function topicFrom(item) {
  if (typeof item === 'string') return item.trim()
  if (!item || typeof item !== 'object') return ''
  return String(item.topic || item.name || item.title || item.text || '').trim()
}

function firstMatchingTopic(items = []) {
  return items
    .filter(isCurrentSubject)
    .map(topicFrom)
    .find(Boolean) || ''
}

function firstWeakTopic(snapshot) {
  const analytics = snapshot.analytics || {}
  const diagnosis = snapshot.diagnosis?.diagnosis || {}
  const rowWithLowestAccuracy = [...(analytics.rows || [])]
    .filter(isCurrentSubject)
    .sort((left, right) => Number(left.accuracy ?? 100) - Number(right.accuracy ?? 100))

  return firstMatchingTopic(analytics.weak_points)
    || firstMatchingTopic(diagnosis.weak_points)
    || firstMatchingTopic(diagnosis.recommendations)
    || firstMatchingTopic(rowWithLowestAccuracy)
}

function firstRecentErrorTopic(snapshot) {
  const archived = (snapshot.wrongQuestions || []).find(isCurrentSubject)
  if (archived?.knowledge_point) return archived.knowledge_point
  const weakPoints = snapshot.analytics?.weak_points || []
  return weakPoints
    .filter(isCurrentSubject)
    .sort((left, right) => Number(right.wrong_count || 0) - Number(left.wrong_count || 0))
    .map(topicFrom)
    .find(Boolean) || firstWeakTopic(snapshot)
}

function firstActiveStage(path) {
  const stages = path?.stages || []
  if (!stages.length) return null
  return stages.find((stage) => stage.status === 'active')
    || stages[Math.max(Number(path.current_stage || 1) - 1, 0)]
    || null
}

function stageFocus(stage) {
  if (!stage) return ''
  return topicFrom(stage.tasks?.find((task) => !task.completed))
    || topicFrom(stage.tasks?.[0])
    || stage.topics?.find(Boolean)
    || stage.name
    || ''
}

function firstReviewTask(snapshot) {
  return (snapshot.reviews || []).find(isCurrentSubject) || null
}

function buildSuggestedPrompts(snapshot) {
  const prompts = []
  const subject = selectedSubject.value || '当前科目'
  const weakTopic = firstWeakTopic(snapshot)
  const errorTopic = firstRecentErrorTopic(snapshot)
  const activeStage = firstActiveStage(snapshot.path)
  const reviewTask = firstReviewTask(snapshot)

  if (weakTopic) {
    prompts.push(`请把「${weakTopic}」的核心概念讲清楚，并说明最容易混淆的地方`)
    prompts.push(`请检查我是否真正理解「${weakTopic}」，用两道小问题自测`)
  } else {
    prompts.push(`请解释${subject}当前最重要的核心概念`)
    prompts.push(`请检查我是否真正理解${subject}的关键概念`)
  }

  if (errorTopic) prompts.push(`分析我在「${errorTopic}」错题中可能的常见原因，并告诉我如何避免`)

  if (activeStage) {
    const focus = stageFocus(activeStage) || activeStage.name
    prompts.push(`结合当前阶段「${activeStage.name || '学习路径'}」的「${focus}」，给我下一步学习和专项练习建议`)
  } else if (reviewTask) {
    prompts.push(`针对今天待复盘的「${topicFrom(reviewTask)}」，帮我梳理复盘重点`)
  } else {
    prompts.push(`为${weakTopic || subject}安排一组由浅入深的专项练习`)
  }

  return [...new Set(prompts.filter(Boolean))].slice(0, 4)
}

function messageFollowups(message) {
  const topic = relatedTopics.value[0] || firstWeakTopic(learningSnapshot.value) || selectedSubject.value || '刚才的内容'
  const answerPrompts = message?.content
    ? [
        `请结合刚才的回答，用一个例子检查我是否理解「${topic}」`,
        `把刚才关于「${topic}」的要点整理成三道自测题`
      ]
    : []
  return [...new Set([...answerPrompts, ...buildSuggestedPrompts(learningSnapshot.value)])]
}

async function loadConversation() {
  try {
    const res = await api.getConversation(user.value.id, { scenario: 'tutor', conversation_key: activeConversationKey.value || undefined })
    if (res.exists && res.conversation?.messages?.length) {
      messages.value = res.conversation.messages
      if (res.conversation.subject && !selectedSubject.value) selectedSubject.value = res.conversation.subject
      if (res.conversation.context_summary) contextNote.value = res.conversation.context_summary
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
      conversation_key: activeConversationKey.value || null,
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

  inputMsg.value = ''
  await sendTutorMessage(msg)
  followupSource.value = ''
}

async function sendTutorMessage(msg, assistantIndex = null) {
  const streamRequestToken = ++streamRequestId.value
  const conversationKeySnapshot = activeConversationKey.value
  const subjectSnapshot = selectedSubject.value
  const contextNoteSnapshot = contextNote.value
  const followupSourceSnapshot = followupSource.value
  let aiMsgIndex = assistantIndex
  if (aiMsgIndex === null) {
    messages.value.push({ role: 'user', content: msg })
    aiMsgIndex = messages.value.length
    messages.value.push({ role: 'assistant', content: '', citations: [], workflow_id: '', streaming: true })
  }
  const messagesSnapshot = messages.value
  const assistantMessage = messagesSnapshot[aiMsgIndex]
  if (!assistantMessage) return

  streaming.value = true
  retryPrompt.value = ''
  void persistConversation({
    conversationKey: conversationKeySnapshot,
    subject: subjectSnapshot,
    context_summary: contextNoteSnapshot,
    messageList: messagesSnapshot
  })
  scrollToBottom()

  try {
    const contextParts = []
    if (subjectSnapshot) contextParts.push(`当前科目：${subjectSnapshot}`)
    if (contextNoteSnapshot.trim()) contextParts.push(`补充上下文：${contextNoteSnapshot.trim()}`)
    if (followupSourceSnapshot) contextParts.push(`本次追问针对以下 AI 回答：\n${followupSourceSnapshot.slice(0, 3000)}`)

    for await (const chunk of api.tutorStreamFetch({
      question: msg,
      context: contextParts.join('\n'),
      user_id: user.value.id,
      subject: subjectSnapshot,
      scenario: 'tutor',
      title: 'AI 智能辅导',
      attachment_ids: tutorAttachments.value.map(item => item.id),
      history: messagesSnapshot.filter(item => !item.streaming).map(item => ({
        role: item.role,
        content: item.content,
        citations: item.citations || [],
        workflow_id: item.workflow_id || null
      }))
    })) {
      if (!isCurrentStream(streamRequestToken, conversationKeySnapshot) || messages.value !== messagesSnapshot) break
      if (chunk.workflow_id) {
        assistantMessage.workflow_id = chunk.workflow_id
      }
      if (chunk.citations) {
        assistantMessage.citations = chunk.citations
      }
      assistantMessage.content += chunk.content || ''
      scrollToBottom()
    }

    if (isCurrentStream(streamRequestToken, conversationKeySnapshot) && messages.value === messagesSnapshot) assistantMessage.streaming = false
  } catch (e) {
    if (isCurrentStream(streamRequestToken, conversationKeySnapshot) && messages.value === messagesSnapshot) {
      if (String(e?.message || '').includes('AI 服务暂时繁忙')) {
        assistantMessage.content = 'AI 服务暂时繁忙，请稍后重试。\n\n你可以先填写学习情况，系统会在服务恢复后继续生成画像。'
        retryPrompt.value = msg
      } else {
        assistantMessage.content = '抱歉，辅导服务暂时不可用。你可以稍后重试，或者把问题拆短一些再发给我。'
      }
      assistantMessage.streaming = false
    }
  } finally {
    if (!isCurrentStream(streamRequestToken, conversationKeySnapshot) || messages.value !== messagesSnapshot) return
    streaming.value = false
    await persistConversation({
      conversationKey: conversationKeySnapshot,
      subject: subjectSnapshot,
      context_summary: contextNoteSnapshot,
      messageList: messagesSnapshot
    })
    if (!isCurrentStream(streamRequestToken, conversationKeySnapshot) || messages.value !== messagesSnapshot) return
    loadLearningSnapshot()
  }
}

async function uploadTutorAttachment(event) {
  const file = event.target.files?.[0]
  if (!file || !user.value.id) return
  if (tutorAttachments.value.length >= 3) { ElMessage.warning('每次辅导最多添加 3 个附件'); return }
  uploadingAttachment.value = true
  try {
    const attachment = await api.uploadTutorAttachment(file, user.value.id, selectedSubject.value)
    tutorAttachments.value.push(attachment)
    if (attachment.status === 'failed') ElMessage.warning(attachment.error_message || '附件解析失败')
    else if (attachment.status === 'ocr_unavailable') ElMessage.warning(attachment.error_message || '图片暂无法识别文字')
    else ElMessage.success('附件已上传，将按问题检索相关内容')
  } catch (error) { ElMessage.warning(error?.response?.data?.detail || '附件上传失败') }
  finally { uploadingAttachment.value = false; if (attachmentInput.value) attachmentInput.value.value = '' }
}

async function removeTutorAttachment(attachment) {
  try { await api.deleteTutorAttachment(attachment.id, user.value.id); tutorAttachments.value = tutorAttachments.value.filter(item => item.id !== attachment.id) } catch { ElMessage.warning('附件移除失败') }
}

function attachmentStatus(status) {
  return ({ processing: '解析中', ready: '可引用', uploaded: 'ChatDoc 处理中', failed: '解析失败', ocr_unavailable: '图片待 OCR' })[status] || status
}

function isCurrentStream(requestToken, conversationKey) {
  return requestToken === streamRequestId.value && conversationKey === activeConversationKey.value
}

async function persistConversation({
  conversationKey = activeConversationKey.value,
  subject = selectedSubject.value,
  context_summary = contextNote.value,
  messageList = messages.value
} = {}) {
  if (!user.value.id) return
  const savedMessages = messageList
    .filter(item => !item.streaming)
    .map(item => ({
      role: item.role,
      content: item.content || '',
      citations: item.citations || [],
      workflow_id: item.workflow_id || null
    }))
  try {
    await api.ensureConversation(user.value.id, {
      scenario: 'tutor',
      conversation_key: conversationKey || null,
      title: 'AI 智能辅导',
      subject: subject || null,
      context_summary: context_summary || '',
      messages: savedMessages
    })
    await loadConversationList()
  } catch {}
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

function toggleContext() {
  if (streaming.value) {
    ElMessage.warning('AI 正在生成回答，请完成后再调整上下文')
    return
  }
  if (collaborationPanelVisible.value) {
    contextOpen.value = false
    manualCollaborationOpen.value = false
  } else {
    contextOpen.value = true
    manualCollaborationOpen.value = true
  }
}

function closeContext() {
  contextOpen.value = false
  manualCollaborationOpen.value = false
}

async function newConversation() {
  if (streaming.value) {
    ElMessage.warning('AI 正在生成回答，请完成后再新建对话')
    return
  }
  activeConversationKey.value = `tutor_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`
  localStorage.setItem('activeTutorConversationKey', activeConversationKey.value)
  knowledgeCardsRequestId.value++
  knowledgeCards.value = []
  knowledgeCardsOpen.value = false
  messages.value = [{ role: 'assistant', content: '你好，我是你的 AI 学习导师。你可以直接问概念、贴题目或告诉我卡住的步骤。' }]
  inputMsg.value = ''
  retryPrompt.value = ''
  await persistConversation()
  historyOpen.value = true
}

async function openHistory() {
  if (streaming.value) {
    ElMessage.warning('AI 正在生成回答，请完成后再查看历史')
    return
  }
  await loadConversationList()
  historyOpen.value = true
}

async function loadConversationList() {
  if (!user.value.id) return
  try { conversationList.value = (await api.getConversationList(user.value.id, { scenario: 'tutor' })).conversations || [] } catch {}
}

async function openConversation(conversationKey) {
  if (streaming.value) {
    ElMessage.warning('AI 正在生成回答，请完成后再切换历史对话')
    return
  }
  activeConversationKey.value = conversationKey || ''
  if (activeConversationKey.value) localStorage.setItem('activeTutorConversationKey', activeConversationKey.value)
  else localStorage.removeItem('activeTutorConversationKey')
  historyOpen.value = false
  await loadConversation()
  await loadTutorKnowledgeCards()
}

function formatConversationTime(value) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  const diff = Date.now() - date.getTime()
  if (diff < 60 * 1000) return '刚刚'
  if (diff < 60 * 60 * 1000) return `${Math.floor(diff / 60000)} 分钟前`
  if (diff < 24 * 60 * 60 * 1000) return `${Math.floor(diff / 3600000)} 小时前`
  return `${date.getMonth() + 1}/${date.getDate()}`
}

async function copyMessage(message) {
  if (!message?.content) return
  try {
    await navigator.clipboard.writeText(message.content)
    ElMessage.success('已复制回答')
  } catch {
    ElMessage.warning('复制失败，请手动选择内容')
  }
}

async function regenerateMessage(index) {
  if (streaming.value || messages.value[index]?.role !== 'assistant') return
  const userMessage = messages.value.slice(0, index).reverse().find((message) => message.role === 'user')
  if (!userMessage) {
    ElMessage.warning('未找到对应的问题，无法重新生成')
    return
  }

  messages.value.splice(index, 1, { role: 'assistant', content: '', citations: [], workflow_id: '', streaming: true })
  await sendTutorMessage(userMessage.content, index)
}

function focusMessageForFollowup(message, prompt = '') {
  if (!message?.content) return
  followupSource.value = message.content
  inputMsg.value = prompt
  if (!prompt) ElMessage.info('已关联这条回答，请直接输入你的追问')
}

async function addMessageToReview(message) {
  if (!message?.content || !user.value.id) return
  try {
    await api.createReviewTask({
      user_id: user.value.id,
      source_type: 'tutor',
      source_id: `tutor:${selectedSubject.value}:${message.content.slice(0, 80)}`
    })
    ElMessage.success('已加入复盘')
  } catch (error) {
    ElMessage.warning(error?.response?.data?.detail || '加入复盘失败，请稍后再试')
  }
}

async function loadTutorKnowledgeCards(conversationKey = activeConversationKey.value) {
  const requestId = ++knowledgeCardsRequestId.value
  const conversationKeySnapshot = conversationKey || ''
  if (!user.value.id) {
    if (requestId === knowledgeCardsRequestId.value && conversationKeySnapshot === activeConversationKey.value) knowledgeCards.value = []
    return
  }

  knowledgeCardsLoading.value = true
  try {
    const result = await api.getTutorKnowledgeCards(user.value.id, {
      conversation_key: conversationKeySnapshot || undefined
    })
    if (requestId !== knowledgeCardsRequestId.value || conversationKeySnapshot !== activeConversationKey.value) return
    knowledgeCards.value = result.cards || []
  } catch {
    if (requestId !== knowledgeCardsRequestId.value || conversationKeySnapshot !== activeConversationKey.value) return
    knowledgeCards.value = []
  } finally {
    if (requestId === knowledgeCardsRequestId.value && conversationKeySnapshot === activeConversationKey.value) {
      knowledgeCardsLoading.value = false
    }
  }
}

async function openKnowledgeCards() {
  knowledgeCardsOpen.value = true
  await loadTutorKnowledgeCards()
}

async function createKnowledgeCardFromMessage(message) {
  if (!message?.content || streaming.value || creatingKnowledgeCard.value) return
  if (!user.value.id) {
    ElMessage.warning('请先登录后再生成知识卡片')
    return
  }

  const sourceMessages = messages.value
    .filter(item => !item.streaming)
    .map(item => ({
      role: item.role,
      content: item.content || ''
    }))
  if (!sourceMessages.some(item => item.role === 'user') || !sourceMessages.some(item => item.role === 'assistant')) {
    ElMessage.warning('请先完成至少一轮问答后再生成知识卡片')
    return
  }

  const conversationKeySnapshot = activeConversationKey.value
  creatingKnowledgeCard.value = true

  try {
    const result = await api.createTutorKnowledgeCard({
      user_id: user.value.id,
      conversation_key: conversationKeySnapshot || null,
      subject: selectedSubject.value || null,
      messages: sourceMessages
    })
    if (conversationKeySnapshot === activeConversationKey.value) {
      knowledgeCards.value = [result.card, ...knowledgeCards.value.filter(card => card.id !== result.card.id)]
    }
    ElMessage.success('已根据本轮完整问答生成知识卡片')
  } catch (error) {
    ElMessage.warning(error?.response?.data?.detail || '创建知识卡片失败，请稍后再试')
  } finally {
    creatingKnowledgeCard.value = false
  }
}

async function deleteTutorKnowledgeCard(card) {
  if (!card?.id || !user.value.id || deletingKnowledgeCardId.value) return
  try {
    await ElMessageBox.confirm('删除后将无法恢复这张知识卡片，确定继续吗？', '删除知识卡片', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消'
    })
    deletingKnowledgeCardId.value = card.id
    await api.deleteTutorKnowledgeCard(card.id, user.value.id)
    knowledgeCards.value = knowledgeCards.value.filter(item => item.id !== card.id)
    ElMessage.success('知识卡片已删除')
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.warning(error?.response?.data?.detail || '删除知识卡片失败，请稍后再试')
  } finally {
    deletingKnowledgeCardId.value = null
  }
}

function exportKnowledgeCards() {
  if (!knowledgeCards.value.length) {
    ElMessage.warning('请先生成知识卡片后再导出')
    return
  }
  const subjectLabel = selectedSubject.value || knowledgeCards.value[0]?.subject || 'AI 辅导'
  const markdown = [
    `# ${subjectLabel} · 本轮知识卡片`,
    '',
    `导出时间：${new Date().toLocaleString('zh-CN')}`,
    '',
    ...knowledgeCards.value.flatMap((card, index) => [
      `## ${index + 1}. ${card.title}`,
      '',
      card.summary,
      '',
      `关键词：${(card.keywords || []).join('、') || '暂无'}`,
      `生成时间：${formatKnowledgeCardTime(card.created_at)}`,
      ''
    ])
  ].join('\n')
  const blob = new Blob([markdown], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `AI辅导知识卡片-${new Date().toISOString().slice(0, 10)}.md`
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
  ElMessage.success('知识卡片已导出为 Markdown')
}

function formatKnowledgeCardTime(value) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
}

function clearConversation() {
  const initialMessages = [{
    role: 'assistant',
    content: '我们重新开始这轮辅导吧。你可以直接贴题目，或者告诉我你卡在哪一步。'
  }]
  messages.value = initialMessages
  retryPrompt.value = ''
  api.clearConversationHistory(user.value.id, { scenario: 'tutor', conversation_key: activeConversationKey.value || undefined }).catch(() => {})
  api.ensureConversation(user.value.id, {
    scenario: 'tutor',
    conversation_key: activeConversationKey.value || null,
    conversation_key: activeConversationKey.value || null,
    title: 'AI 智能辅导',
    subject: selectedSubject.value || null,
    context_summary: contextNote.value || '',
    initial_messages: initialMessages
  }).catch(() => {})
  loadConversationList()
}

function openPracticeCenter() {
  router.push({
    path: '/practice-center',
    query: {
      subject: selectedSubject.value || undefined,
      category: firstWeakTopic(learningSnapshot.value) || undefined
    }
  })
}

function openReviewCenter() {
  router.push({ path: '/practice-center', query: { tab: 'history' } })
}

function openLearningPlan() {
  if (!activeLearningStage.value || !currentDirectoryId.value) {
    ElMessage.warning('当前没有可跳转的学习路径')
    return
  }
  router.push({ path: '/learning-plan', query: { bank_id: currentDirectoryId.value } })
}

function openLearningAnalytics() {
  router.push('/analytics')
}

function openKnowledgeGraph() {
  router.push('/knowledge-graph')
}

function scrollToBottom() {
  nextTick(() => {
    if (msgContainer.value && followLatest.value) msgContainer.value.scrollTop = msgContainer.value.scrollHeight
  })
}

function handleChatScroll() {
  const box = msgContainer.value
  if (!box) return
  followLatest.value = box.scrollHeight - box.scrollTop - box.clientHeight <= 72
}

function scrollToLatest() {
  followLatest.value = true
  nextTick(() => { if (msgContainer.value) msgContainer.value.scrollTop = msgContainer.value.scrollHeight })
}

function renderContent(text) {
  if (!text) return ''
  return marked(text)
}

</script>

<style scoped>
.tutor-page {
  gap: 24px;
}
.tutor-attachments { display:flex; flex-wrap:wrap; gap:6px; margin:0 0 8px; }
.attachment-chip { display:inline-flex; align-items:center; gap:6px; max-width:100%; padding:5px 8px; border:1px solid var(--line-soft); border-radius:8px; color:var(--ink-soft); font-size:.78rem; background:#fff; }
.attachment-chip button { border:0; background:transparent; color:var(--brand-700); padding:0; }
.attachment-trigger { display:inline-flex; align-items:center; gap:6px; min-height:40px; padding:0 10px; border:1px solid #cdd9ef; border-radius:12px; color:var(--brand-700); background:#f7f9ff; font-size:.8rem; font-weight:650; white-space:nowrap; transition:background var(--motion-fast) var(--ease-standard), border-color var(--motion-fast) var(--ease-standard); }
.attachment-trigger:hover:not(:disabled) { border-color:#9fb6e5; background:#edf3ff; }
.attachment-trigger:disabled { opacity:.55; cursor:not-allowed; }
.attachment-trigger-icon { display:grid; width:18px; height:18px; place-items:center; border-radius:6px; color:#fff; background:var(--brand-600); font-size:1rem; line-height:1; }
.attachment-trigger small { padding-left:5px; border-left:1px solid #cdd9ef; color:var(--ink-faint); font-weight:600; }

.tutor-side-card,
.tutor-chat-card {
  padding: 24px;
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

.latest-message-button { align-self:center; margin:6px 0 0; padding:6px 11px; border:1px solid #c8d9f5; border-radius:999px; color:var(--brand-700); background:#fff; font-size:.76rem; cursor:pointer; }

.history-caption { margin: 0 0 12px; color: var(--ink-faint); font-size: .78rem; font-weight: 700; letter-spacing: .08em; }
.history-list { display: grid; gap: 8px; max-height: calc(100vh - 150px); overflow-y: auto; padding-right: 4px; }
.history-item { position: relative; display: grid; gap: 7px; width: 100%; padding: 13px 14px 13px 16px; text-align: left; color: var(--ink-default); border: 1px solid rgba(84,88,96,.10); border-radius: 14px; background: rgba(248,249,255,.7); cursor: pointer; }
.history-item::before { position: absolute; top: 12px; bottom: 12px; left: 0; width: 3px; border-radius: 0 4px 4px 0; background: transparent; content: ''; }
.history-item:hover, .history-item.active { border-color: rgba(153,185,235,.75); background: rgba(238,244,255,.9); }
.history-item.active::before { background: var(--brand-600); }
.history-item-top { display: flex; gap: 8px; align-items: center; justify-content: space-between; min-width: 0; }
.history-item-top strong { overflow: hidden; color: var(--ink-strong); font-size: .86rem; text-overflow: ellipsis; white-space: nowrap; }
.history-item-top time { flex: 0 0 auto; color: var(--ink-faint); font-size: .7rem; }
.history-subject { width: fit-content; max-width: 100%; padding: 3px 7px; overflow: hidden; color: var(--brand-700); font-size: .7rem; text-overflow: ellipsis; white-space: nowrap; border-radius: 999px; background: rgba(222,235,255,.72); }
.history-item p { display: -webkit-box; margin: 0; overflow: hidden; color: var(--ink-soft); font-size: .76rem; line-height: 1.55; -webkit-box-orient: vertical; -webkit-line-clamp: 2; }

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
  .tutor-side-card,
  .tutor-chat-card {
    padding: 20px;
  }

  .chat-head,
  .chat-input-box,
  .retry-banner {
    grid-template-columns: 1fr;
    flex-direction: column;
    align-items: stretch;
  }

  .chat-head-actions {
    flex-wrap: wrap;
  }

  .chat-bubble {
    max-width: 100%;
  }
}

/* Chat-first workspace */
.tutor-page {
  gap: 14px;
}

.tutor-titlebar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 12px 16px;
  border: 1px solid rgba(219, 225, 239, 0.92);
  background: rgba(255, 255, 255, 0.94);
}

.titlebar-brand,
.titlebar-actions,
.message-actions,
.followup-list {
  display: flex;
  align-items: center;
}

.titlebar-brand {
  gap: 9px;
  min-width: 0;
}

.titlebar-mark {
  display: grid;
  width: 28px;
  height: 28px;
  place-items: center;
  color: var(--brand-700);
  font-size: 0.68rem;
  font-weight: 800;
  letter-spacing: -0.04em;
  border: 1px solid rgba(196, 207, 255, 0.92);
  border-radius: 9px;
  background: rgba(238, 242, 255, 0.96);
}

.titlebar-brand h2,
.context-panel-head h3 {
  margin: 0;
  color: var(--ink-strong);
  font-size: 0.96rem;
}

.titlebar-actions {
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
}

.subject-select {
  width: 132px;
}

.titlebar-actions button,
.context-close,
.message-actions button,
.followup-list button,
.context-link {
  appearance: none;
  border: 1px solid rgba(213, 221, 239, 0.96);
  outline: none;
  transition: background-color 0.16s ease, border-color 0.16s ease, color 0.16s ease;
}

.titlebar-actions button,
.context-close {
  padding: 6px 10px;
  color: var(--ink-soft);
  font-size: 0.76rem;
  border-radius: 8px;
  background: #fff;
}

.titlebar-actions button:last-child {
  color: var(--brand-700);
  border-color: rgba(196, 207, 255, 0.96);
  background: rgba(238, 242, 255, 0.84);
}

.tutor-workspace {
  display: grid;
  grid-template-columns: minmax(0, 3.15fr) minmax(248px, 1fr);
  gap: 14px;
  align-items: start;
}

@media (min-width: 901px) {
  .tutor-workspace.without-collaboration {
    grid-template-columns: minmax(0, 1fr);
  }
}

.tutor-chat-card {
  height: calc(100vh - 154px);
  min-height: 520px;
  padding: 18px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  border: 1px solid rgba(219, 225, 239, 0.92);
  background: rgba(255, 255, 255, 0.95);
}

.chat-head {
  align-items: center;
  padding: 0 2px 14px;
}

.chat-head h3 {
  margin-top: 3px;
  font-size: 1rem;
}

.eyebrow {
  margin: 0;
  color: var(--ink-faint);
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.08em;
}

.linked-hint {
  max-width: 40ch;
  color: var(--ink-soft);
  font-size: 0.72rem;
  line-height: 1.5;
  text-align: right;
}

.chat-scroll-area {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 18px;
  min-height: 0;
  padding: 20px 4px;
  overflow-y: auto;
  overscroll-behavior: contain;
}

.chat-empty {
  align-self: center;
  width: min(100%, 520px);
  margin: auto;
  padding: 18px;
  text-align: center;
  border: 1px solid rgba(219, 225, 239, 0.92);
  border-radius: 14px;
  background: rgba(251, 250, 247, 0.9);
}

.chat-empty p {
  margin: 0 0 14px;
  color: var(--ink-soft);
  font-size: 0.8rem;
  line-height: 1.7;
}

.chat-empty .suggestion-list {
  gap: 8px;
  text-align: left;
}

.chat-empty .suggestion-chip {
  padding: 10px 12px;
  border-radius: 10px;
  background: #fff;
}

.chat-message {
  display: grid;
  min-width: 0;
}

.chat-row.user .chat-message {
  justify-items: end;
}

.chat-bubble {
  max-width: min(78%, 680px);
}

.message-actions,
.followup-list {
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 7px;
}

.message-actions button,
.followup-list button {
  padding: 4px 7px;
  color: var(--ink-faint);
  font-size: 0.7rem;
  line-height: 1.35;
  border-radius: 7px;
  background: transparent;
}

.message-actions button:hover,
.followup-list button:hover,
.context-link:hover,
.titlebar-actions button:hover,
.context-close:hover {
  color: var(--brand-700);
  border-color: rgba(172, 191, 246, 0.96);
  background: rgba(238, 242, 255, 0.72);
}

.followup-list {
  margin-top: 6px;
}

.followup-list button {
  color: var(--brand-700);
  border-color: rgba(205, 216, 250, 0.9);
  background: rgba(246, 248, 255, 0.92);
}

.chat-input-shell {
  flex: 0 0 auto;
  padding: 14px 2px 0;
  background: rgba(255, 255, 255, 0.98);
}

.chat-input-box {
  border-radius: 12px;
  background: rgba(249, 249, 250, 0.96);
}

.tutor-context-panel {
  display: grid;
  gap: 14px;
  max-height: calc(100vh - 154px);
  padding: 18px;
  overflow-y: auto;
  border: 1px solid rgba(219, 225, 239, 0.92);
  background: rgba(255, 255, 255, 0.95);
}

.context-panel-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.context-panel-head h3 {
  margin-top: 4px;
  line-height: 1.45;
}

.context-collapse {
  margin-top: 2px;
}

.context-collapse :deep(.el-collapse-item__header) {
  color: var(--ink-default);
  font-size: 0.8rem;
  font-weight: 650;
}

.context-collapse :deep(.el-collapse-item__content) {
  padding-bottom: 12px;
  color: var(--ink-soft);
  font-size: 0.76rem;
  line-height: 1.64;
}

.context-collapse strong {
  display: block;
  color: var(--ink-default);
}

.context-collapse p {
  margin: 6px 0 0;
}

.context-link {
  display: inline-flex;
  margin-top: 9px;
  padding: 5px 8px;
  color: var(--brand-700);
  font-size: 0.72rem;
  border-radius: 7px;
  background: rgba(246, 248, 255, 0.92);
}

.collaboration-actions {
  display: grid;
  gap: 8px;
}

.collaboration-actions button {
  width: 100%;
  padding: 9px 10px;
  color: var(--brand-700);
  font-size: 0.76rem;
  text-align: left;
  border: 1px solid rgba(205, 216, 250, 0.9);
  border-radius: 8px;
  background: rgba(246, 248, 255, 0.92);
  cursor: pointer;
}

.collaboration-actions button:hover {
  border-color: rgba(172, 191, 246, 0.96);
  background: rgba(238, 242, 255, 0.84);
}

.context-drawer {
  display: none;
}

.drawer-context-content {
  display: grid;
  gap: 14px;
  padding: 20px;
}

.knowledge-card-overview {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 11px 12px;
  border: 1px solid rgba(196, 207, 255, 0.92);
  border-radius: 10px;
  background: rgba(246, 248, 255, 0.92);
}

.knowledge-card-overview div {
  display: grid;
  gap: 3px;
}

.knowledge-card-overview span {
  color: var(--ink-soft);
  font-size: 0.75rem;
}

.knowledge-card-overview strong {
  color: var(--ink-strong);
  font-size: 0.82rem;
}

.knowledge-card-overview button,
.knowledge-card-drawer-actions button,
.knowledge-card-item-head button {
  appearance: none;
  padding: 6px 9px;
  color: var(--brand-700);
  font-size: 0.72rem;
  border: 1px solid rgba(172, 191, 246, 0.96);
  border-radius: 7px;
  background: #fff;
  cursor: pointer;
}

.knowledge-card-overview button:disabled,
.knowledge-card-drawer-actions button:disabled,
.knowledge-card-item-head button:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

.knowledge-card-drawer-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  gap: 12px;
}

.knowledge-card-drawer-head h3 {
  margin: 3px 0 0;
  color: var(--ink-strong);
  font-size: 1rem;
}

.knowledge-card-drawer-head > span {
  padding: 4px 8px;
  color: var(--brand-700);
  font-size: 0.72rem;
  border-radius: 999px;
  background: rgba(238, 242, 255, 0.92);
}

.knowledge-card-drawer-body,
.knowledge-card-list {
  display: grid;
  gap: 12px;
}

.knowledge-card-drawer-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid rgba(84, 88, 96, 0.08);
}

.knowledge-card-drawer-actions p {
  margin: 0;
  color: var(--ink-soft);
  font-size: 0.76rem;
  line-height: 1.6;
}

.knowledge-card-item {
  padding: 14px;
  border: 1px solid rgba(219, 225, 239, 0.92);
  border-radius: 12px;
  background: rgba(251, 250, 247, 0.82);
}

.knowledge-card-item-head,
.knowledge-card-item-foot {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
}

.knowledge-card-item-head span,
.knowledge-card-item-foot time {
  color: var(--ink-faint);
  font-size: 0.7rem;
}

.knowledge-card-item-head h4 {
  margin: 5px 0 0;
  color: var(--ink-strong);
  font-size: 0.9rem;
  line-height: 1.45;
}

.knowledge-card-item-head button {
  flex: 0 0 auto;
  color: #a74343;
  border-color: rgba(225, 169, 169, 0.9);
}

.knowledge-card-item > p {
  margin: 12px 0;
  color: var(--ink-default);
  font-size: 0.8rem;
  line-height: 1.7;
  white-space: pre-wrap;
}

.knowledge-card-item-foot {
  align-items: center;
}

.knowledge-card-item-foot .tag-cloud {
  margin: 0;
}

@media (max-width: 900px) {
  .tutor-workspace {
    grid-template-columns: 1fr;
  }

  .tutor-context-panel {
    display: none !important;
  }

  .context-drawer {
    display: block;
  }
}

@media (max-width: 640px) {
  .tutor-page {
    gap: 10px;
  }

  .tutor-titlebar {
    align-items: flex-start;
    flex-direction: column;
  }

  .titlebar-actions {
    justify-content: flex-start;
    width: 100%;
  }

  .subject-select {
    flex: 1 1 128px;
  }

  .tutor-chat-card {
    height: calc(100vh - 174px);
    min-height: 460px;
    padding: 14px;
  }

  .chat-head {
    align-items: flex-start;
  }

  .linked-hint {
    display: none;
  }

  .chat-scroll-area {
    padding: 16px 0;
  }

  .chat-row {
    gap: 8px;
  }

  .chat-avatar {
    width: 30px;
    height: 30px;
    border-radius: 11px;
  }

  .chat-bubble {
    max-width: 100%;
    padding: 11px 12px;
  }
}
</style>
