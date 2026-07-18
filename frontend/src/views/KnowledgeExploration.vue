<template>
  <div class="exploration-page" v-loading="loading">
    <nav class="focus-nav" aria-label="知识探索操作">
      <el-button text size="small" @click="goBack"><el-icon><ArrowLeft /></el-icon> 返回</el-button>
      <span>{{ question?.title || '知识探索' }}</span>
    </nav>
    <button
      v-if="selectionBranch"
      class="selection-branch-button"
      type="button"
      :style="{ left: `${selectionBranch.x}px`, top: `${selectionBranch.y}px` }"
      @mousedown.prevent
      @click="createSelectedBranch"
    >继续追问</button>

    <el-empty v-if="!loading && !tree" description="还没有深入探索记录，可以从 AI 解答中选择一个知识点开始追问。">
      <el-button type="primary" @click="goBack">返回题目详解</el-button>
    </el-empty>

    <div v-else-if="tree" class="workspace">
      <aside class="tree-column">
        <KnowledgeTreeCanvas
          :cards="tree.cards"
          :selected-id="selectedCardId"
          :collapsed-ids="collapsedIds"
          @select="openCard"
          @toggle="toggleCollapse"
        />
      </aside>

      <section class="card-column">
        <template v-if="card">
          <section v-if="question" class="question-context" aria-label="当前题目">
            <span>题目</span>
            <strong>{{ question?.title }}</strong>
            <p>{{ question?.content }}</p>
          </section>

          <header class="card-head">
            <div>
              <div class="title-line">
                <h3 v-if="!editingTitle">{{ card.title }}</h3>
                <el-input v-else v-model="titleDraft" size="small" @keyup.enter="saveTitle" />
                <el-button circle text size="small" @click="editingTitle ? saveTitle() : startEditTitle()"><el-icon><component :is="editingTitle ? 'Check' : 'EditPen'" /></el-icon></el-button>
              </div>
              <div class="tag-row"><el-tag v-for="keyword in card.keywords || []" :key="keyword" size="small" effect="plain">{{ keyword }}</el-tag></div>
            </div>
            <div class="card-actions">
              <el-button size="small" @click="addCurrentCardToReview">加入复盘</el-button>
              <el-button size="small" :disabled="card.child_count >= 5" @click="createChildFromCard"><el-icon><Plus /></el-icon> 创建分支</el-button>
              <el-button v-if="card.parent_id" size="small" @click="openCard(card.parent_id)"><el-icon><Back /></el-icon> 返回父卡片</el-button>
              <el-button v-if="!isRoot" size="small" type="danger" plain @click="confirmDelete"><el-icon><Delete /></el-icon></el-button>
            </div>
          </header>

          <el-alert v-if="card.child_count >= 5" type="warning" :closable="false" show-icon title="当前节点最多支持 5 个深入方向，请进入已有分支继续提问或删除不需要的分支。" />

          <el-collapse v-model="openSections" class="source-collapse">
            <el-collapse-item name="source">
              <template #title>查看来源内容</template>
              <div class="source-content">{{ card.source_content }}</div>
            </el-collapse-item>
          </el-collapse>

          <div ref="messageBox" class="messages" @scroll="handleMessageScroll">
            <div v-for="message in messages" :key="message.id || message.sequence" class="message-row" :class="message.role">
              <div class="avatar">{{ message.role === 'assistant' ? 'AI' : '我' }}</div>
              <div class="message-body">
                <div class="bubble" @mouseup="captureSelection(message.content)">
                  <div class="markdown-body" v-html="renderMarkdown(message.content)"></div>
                  <div v-if="message.citations?.length" class="citations"><span v-for="citation in message.citations" :key="citation.chunk_id">{{ citation.title }}</span></div>
                </div>
                <div v-if="message.role === 'assistant' && message.status === 'failed'" class="message-actions">
                  <el-button v-if="message.status === 'failed'" text type="primary" size="small" @click="retryMessage(message)">重新生成</el-button>
                </div>
              </div>
            </div>
          </div>
          <el-button v-if="!followLatest" text type="primary" size="small" @click="scrollToLatest">回到最新</el-button>

          <div class="history-scroll-controls" aria-label="聊天记录滚动">
            <span>聊天记录</span>
            <div>
              <el-button text size="small" @click="scrollMessages('top')">顶部</el-button>
              <el-button text size="small" @click="scrollMessages('bottom')">最新</el-button>
            </div>
          </div>

          <div class="composer">
            <el-input v-model="questionInput" type="textarea" :autosize="{ minRows: 2, maxRows: 5 }" :disabled="streaming" placeholder="继续提问…" @keyup.enter.ctrl="sendQuestion()" />
            <div><span></span><el-button type="primary" :loading="streaming" :disabled="!questionInput.trim()" @click="sendQuestion()">继续提问</el-button></div>
          </div>
        </template>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { marked } from 'marked'
import api from '../api'
import KnowledgeTreeCanvas from '../components/knowledge-exploration/KnowledgeTreeCanvas.vue'

const route = useRoute()
const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const question = ref(null)
const tree = ref(null)
const card = ref(null)
const messages = ref([])
const selectedCardId = ref(null)
const collapsedIds = ref([])
const loading = ref(false)
const streaming = ref(false)
const followLatest = ref(true)
const summaryLoading = ref(false)
const showTreeOnly = ref(false)
const questionInput = ref('')
const selectedText = ref('')
const selectionBranch = ref(null)
const openSections = ref([])
const editingTitle = ref(false)
const titleDraft = ref('')
const messageBox = ref(null)

const questionId = computed(() => Number(route.params.questionId))
const isRoot = computed(() => card.value?.id === tree.value?.root_node_id)

onMounted(loadWorkspace)
watch(() => route.params.questionId, loadWorkspace)
watch(() => route.query.card, (id) => { if (id && Number(id) !== selectedCardId.value) openCard(Number(id)) })

async function loadWorkspace() {
  if (!questionId.value || !user.value.id) return
  loading.value = true
  try {
    question.value = await api.getQuestion(questionId.value)
    const result = await api.getKnowledgeTree(questionId.value, user.value.id)
    tree.value = result.tree
    const target = Number(route.query.card) || result.tree?.last_viewed_card_id || result.tree?.root_node_id
    if (target) await openCard(target, false)
  } catch (error) {
    ElMessage.error('知识探索记录加载失败')
  } finally { loading.value = false }
}

async function refreshTree() {
  const result = await api.getKnowledgeTree(questionId.value, user.value.id)
  tree.value = result.tree
}

async function openCard(cardId, syncRoute = true) {
  if (!cardId || !user.value.id) return
  try {
    const [cardResult, messageResult] = await Promise.all([
      api.getKnowledgeCard(cardId, user.value.id),
      api.getKnowledgeCardMessages(cardId, user.value.id)
    ])
    card.value = cardResult.card
    messages.value = messageResult.messages || []
    selectedCardId.value = cardId
    if (syncRoute) router.replace({ query: { ...route.query, card: cardId } })
    await api.updateKnowledgeTreeLastViewed(questionId.value, cardId, user.value.id)
    await refreshTree()
    scrollToBottom()
  } catch (error) { ElMessage.warning('该知识卡片可能已被删除') }
}

function toggleCollapse(cardId) { collapsedIds.value = collapsedIds.value.includes(cardId) ? collapsedIds.value.filter(id => id !== cardId) : [...collapsedIds.value, cardId] }
function renderMarkdown(content) { return marked.parse(content || '') }
function clip(content, length) { const value = String(content || ''); return value.length > length ? `${value.slice(0, length)}…` : value }
function captureSelection(content) {
  const selection = window.getSelection?.().toString().trim()
  selectedText.value = selection && selection.length >= 2 ? selection : content
  if (!selection || selection.length < 2) {
    selectionBranch.value = null
    return
  }
  const currentSelection = window.getSelection?.()
  const range = currentSelection?.rangeCount ? currentSelection.getRangeAt(0) : null
  const rect = range?.getBoundingClientRect()
  if (!rect) return
  selectionBranch.value = {
    text: selection,
    x: Math.min(window.innerWidth - 104, Math.max(12, rect.right - 88)),
    y: Math.max(12, rect.bottom + 8)
  }
}
function scrollMessages(position = 'bottom') {
  nextTick(() => {
    if (!messageBox.value) return
    messageBox.value.scrollTo({
      top: position === 'top' ? 0 : messageBox.value.scrollHeight,
      behavior: 'smooth'
    })
  })
}
function scrollToBottom() { if (followLatest.value) scrollMessages('bottom') }
function handleMessageScroll() {
  const box = messageBox.value
  if (box) followLatest.value = box.scrollHeight - box.scrollTop - box.clientHeight <= 72
}
function scrollToLatest() { followLatest.value = true; scrollMessages('bottom') }

async function sendQuestion(retryText = null) {
  const prompt = (typeof retryText === 'string' ? retryText : questionInput.value).trim()
  if (!prompt || streaming.value || !card.value) return
  messages.value.push({ id: `local-user-${Date.now()}`, role: 'user', content: prompt, status: 'completed' })
  const assistant = { id: `local-ai-${Date.now()}`, role: 'assistant', content: '', citations: [], status: 'completed' }
  messages.value.push(assistant)
  questionInput.value = ''
  streaming.value = true
  scrollToBottom()
  try {
    for await (const chunk of api.knowledgeCardStream(card.value.id, { question: prompt }, user.value.id)) {
      if (chunk.citations) assistant.citations = chunk.citations
      if (chunk.content) assistant.content += chunk.content
      if (chunk.error) { assistant.content = chunk.error; assistant.status = 'failed' }
      scrollToBottom()
    }
    await openCard(card.value.id, false)
  } catch (error) {
    assistant.content = error.message || '发送失败，请重新生成。'
    assistant.status = 'failed'
  } finally { streaming.value = false }
}

function retryMessage(message) {
  const index = messages.value.findIndex(item => item.id === message.id || item.sequence === message.sequence)
  const previous = messages.value[index - 1]
  if (previous?.role === 'user') sendQuestion(previous.content)
}

function goBack() {
  const recordId = typeof route.query.record_id === 'string' ? route.query.record_id : ''
  if (route.query.return_to === 'practice' && recordId && questionId.value) {
    router.push({ name: 'Practice', params: { id: questionId.value }, query: { record_id: recordId } })
    return
  }
  if (window.history.length > 1) router.back()
  else router.push('/practice-center')
}

async function createChild(sourceContent) {
  if (!card.value || card.value.child_count >= 5) { ElMessage.warning('当前节点最多支持 5 个深入方向'); return }
  const source = String(sourceContent || card.value.source_content).trim()
  if (!source) return
  try {
    const result = await api.createKnowledgeCard({ user_id: user.value.id, question_id: questionId.value, parent_id: card.value.id, source_content: source })
    collapsedIds.value = collapsedIds.value.filter(id => id !== card.value.id)
    await refreshTree()
    ElMessage.success('已创建新的深入方向')
    await openCard(result.card.id)
  } catch (error) { ElMessage.warning(error?.response?.data?.detail || '创建分支失败') }
}
function createChildFromCard() { createChild(selectedText.value || card.value?.source_content) }
function createChildFromMessage(message) { createChild(selectedText.value || message.content) }
function createSelectedBranch() {
  const source = selectionBranch.value?.text
  selectionBranch.value = null
  createChild(source)
}
function startEditTitle() { titleDraft.value = card.value?.title || ''; editingTitle.value = true }
async function saveTitle() {
  const title = titleDraft.value.trim()
  if (!title) return
  try { const result = await api.updateKnowledgeCard(card.value.id, { title }, user.value.id); card.value = result.card; editingTitle.value = false; await refreshTree() } catch { ElMessage.warning('标题保存失败') }
}
async function refreshSummary() {
  summaryLoading.value = true
  try { const result = await api.refreshKnowledgeCardSummary(card.value.id, user.value.id); card.value = result.card; await refreshTree(); ElMessage.success('摘要已更新') } catch { ElMessage.warning('摘要更新失败，已保留原内容') } finally { summaryLoading.value = false }
}
async function addCurrentCardToReview() {
  if (!card.value?.id || !user.value.id) return
  try {
    await api.createReviewTask({ user_id: user.value.id, source_type: 'knowledge_card', source_id: String(card.value.id) })
    ElMessage.success('已加入复盘')
  } catch {}
}
async function confirmDelete() {
  const hasChildren = card.value.child_count > 0
  try {
    await ElMessageBox.confirm(hasChildren ? '删除当前卡片将同时删除其下方的所有子分支和对话记录。' : '确定删除当前知识卡片及其对话记录吗？', '删除知识卡片', { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' })
    const result = await api.deleteKnowledgeCard(card.value.id, user.value.id)
    await refreshTree()
    ElMessage.success(`已删除 ${result.deleted_count} 张卡片`)
    await openCard(result.return_card_id)
  } catch (error) { if (error !== 'cancel') ElMessage.warning(error?.response?.data?.detail || '删除失败') }
}
</script>

<style scoped>
.exploration-page { max-width:1440px; margin:0 auto; display:grid; gap:18px; }.exploration-head{display:flex;align-items:flex-start;justify-content:space-between;gap:18px}.exploration-head h2{margin:4px 0 5px;color:var(--ink-strong);font-size:1.55rem}.exploration-head p{margin:0;color:var(--ink-soft)}
.workspace{display:grid;grid-template-columns:minmax(330px,.88fr) minmax(0,1.35fr);min-height:640px;gap:16px}.workspace.tree-only{grid-template-columns:1fr}.tree-column{min-height:560px}.tree-only .tree-column{min-height:680px}.card-column{display:grid;grid-template-rows:auto auto auto minmax(220px,1fr) auto;gap:12px;min-width:0;padding:18px;background:rgba(255,255,255,.68);border:1px solid var(--line-soft);border-radius:20px}.card-head{display:flex;justify-content:space-between;gap:12px}.eyebrow{color:var(--ink-faint);font-size:.72rem;font-weight:700}.title-line{display:flex;align-items:center;gap:4px}.title-line h3{margin:5px 0;font-size:1.2rem;color:var(--ink-strong)}.tag-row{display:flex;gap:6px;flex-wrap:wrap}.card-actions{display:flex;align-items:flex-start;justify-content:flex-end;gap:6px;flex-wrap:wrap}.source-collapse{border:1px solid var(--line-soft);border-radius:12px;padding:0 12px}.source-content{white-space:pre-wrap;line-height:1.75;color:var(--ink-soft);padding-bottom:8px}.messages{display:flex;flex-direction:column;gap:14px;overflow:auto;max-height:450px;padding:4px}.message-row{display:flex;gap:9px;max-width:92%}.message-row.user{align-self:flex-end;flex-direction:row-reverse}.avatar{width:30px;height:30px;flex:0 0 30px;border-radius:50%;display:grid;place-items:center;background:#e9f0ff;color:#4776cf;font-size:10px;font-weight:800}.user .avatar{background:#ece7e1;color:#6e6257}.message-body{min-width:0}.bubble{padding:11px 13px;border:1px solid var(--line-soft);border-radius:13px;background:#fffdf9;line-height:1.75;word-break:break-word}.user .bubble{background:#eff6ff;border-color:#c8dcff}.message-actions{display:flex;justify-content:flex-end}.citations{display:flex;gap:5px;flex-wrap:wrap;margin-top:8px}.citations span{font-size:.68rem;color:#14786a;background:#e9fbf7;padding:2px 6px;border-radius:8px}.composer{display:grid;gap:8px;padding-top:10px;border-top:1px solid var(--line-soft)}.composer>div{display:flex;align-items:center;justify-content:space-between;color:var(--ink-faint);font-size:.72rem}
@media(max-width:980px){.workspace{grid-template-columns:1fr}.tree-column{min-height:360px}.tree-only .tree-column{min-height:560px}.card-actions{max-width:230px}.messages{max-height:380px}}@media(max-width:640px){.exploration-head,.card-head{flex-direction:column}.exploration-head>button{width:100%}.workspace{min-height:0}.card-column{padding:14px}.card-actions{max-width:none;justify-content:flex-start}.tree-column{min-height:320px}}

/* 专注模式：由路由跳过全局侧栏，仅保留轻量返回入口。 */
.exploration-page { min-height:100vh; max-width:none; box-sizing:border-box; margin:0; padding:14px 18px 18px; gap:12px; background:var(--page-bg, #f6f3ee); }
.focus-nav { display:flex; align-items:center; gap:10px; min-height:32px; color:var(--ink-soft); font-size:.85rem; font-weight:650; }
.focus-nav span { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.workspace { grid-template-columns:minmax(0,1fr) minmax(0,1fr); height:calc(100vh - 76px); min-height:0; gap:12px; }
.tree-column { display:flex; min-height:0; }
.tree-column :deep(.tree-panel) { height:100%; flex:1 1 auto; min-height:0; }
.card-column { display:flex; flex-direction:column; min-height:0; overflow:hidden; gap:10px; padding:16px; border-radius:18px; }
.question-context{display:flex;align-items:center;gap:9px;min-height:42px;padding:8px 12px;border:1px solid var(--line-soft);border-radius:12px;background:rgba(255,253,249,.76);line-height:1.45}.question-context span{flex:0 0 auto;color:var(--ink-faint);font-size:.72rem;font-weight:700}.question-context strong{flex:0 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--ink-strong);font-size:.9rem}.question-context p{min-width:0;flex:1;margin:0;color:var(--ink-soft);font-size:.82rem;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.title-line h3 { margin:3px 0; font-size:1.12rem; }
.messages { flex:1 1 0; min-height:0; max-height:none; overflow-y:auto; overscroll-behavior:contain; gap:12px; }
.history-scroll-controls{display:flex;align-items:center;justify-content:space-between;min-height:24px;padding:0 2px;color:var(--ink-faint);font-size:.72rem}.history-scroll-controls>div{display:flex;gap:2px}.history-scroll-controls :deep(.el-button){padding:2px 6px;min-height:22px;color:#5274a7}
.message-row { max-width:88%; }
.composer { gap:7px; padding-top:9px; }
@media(max-width:980px){.exploration-page{padding:12px}.workspace{grid-template-columns:1fr;height:auto;min-height:0}.tree-column{min-height:330px}.card-column{min-height:560px}.messages{max-height:380px}}@media(max-width:640px){.card-head{flex-direction:column}.card-column{padding:13px}.tree-column{min-height:300px}}
.selection-branch-button{position:fixed;z-index:3000;border:0;border-radius:999px;padding:8px 13px;background:#4d78bd;color:#fff;font:600 .78rem/1 inherit;box-shadow:0 8px 20px rgba(55,87,139,.25);cursor:pointer}.selection-branch-button:hover{background:#3d67a9}
</style>
