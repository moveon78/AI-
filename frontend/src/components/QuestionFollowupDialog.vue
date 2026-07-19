<template>
  <el-dialog v-model="visible" :title="title" width="760px" top="5vh" destroy-on-close @open="handleOpen">
    <div class="followup-shell">
      <div v-if="segmentOptions.length" class="segment-panel">
        <span class="panel-label">勾选还没看懂的部分</span>
        <el-checkbox-group v-model="selectedSegments" class="segment-list">
          <el-checkbox
            v-for="item in segmentOptions"
            :key="item.value"
            :label="item.value"
            class="segment-item"
          >
            {{ item.label }}
          </el-checkbox>
        </el-checkbox-group>
      </div>

      <div class="messages" ref="messageContainer">
        <div v-for="(msg, index) in messages" :key="index" class="message-row" :class="msg.role">
          <div class="avatar">{{ msg.role === 'assistant' ? 'AI' : '我' }}</div>
          <div class="bubble">
            <div v-html="renderMarkdown(msg.content)"></div>
            <div v-if="msg.citations?.length" class="citation-strip">
              <strong>引用资料</strong>
              <span
                v-for="cite in msg.citations"
                :key="`${cite.chunk_id}-${index}`"
                class="citation-chip"
              >
                {{ cite.title }} / {{ cite.chapter || '未分章' }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <div class="composer">
        <el-input
          v-model="questionInput"
          type="textarea"
          :autosize="{ minRows: 2, maxRows: 5 }"
          :placeholder="placeholder"
          :disabled="streaming"
          @keyup.enter="sendMessage"
        />
        <div class="composer-actions">
          <el-button @click="resetConversation" :disabled="streaming">重置本题追问</el-button>
          <el-button type="primary" @click="sendMessage" :loading="streaming" :disabled="!canSend">
            继续追问
          </el-button>
        </div>
      </div>
    </div>
  </el-dialog>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import api from '../api'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  userId: { type: Number, required: true },
  scenario: { type: String, required: true },
  conversationKey: { type: String, required: true },
  title: { type: String, default: '题目追问' },
  subject: { type: String, default: '' },
  context: { type: String, default: '' },
  introMessage: { type: String, default: '' },
  segmentOptions: { type: Array, default: () => [] },
  placeholder: { type: String, default: '输入你想继续问的问题' }
})

const emit = defineEmits(['update:modelValue'])

const visible = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value)
})

const messages = ref([])
const questionInput = ref('')
const selectedSegments = ref([])
const streaming = ref(false)
const initialized = ref(false)
const messageContainer = ref(null)

const canSend = computed(() => {
  return !!questionInput.value.trim() || selectedSegments.value.length > 0
})

watch(visible, (opened) => {
  if (opened) handleOpen()
})

watch(() => `${props.scenario}:${props.conversationKey}`, () => {
  initialized.value = false
  messages.value = []
  questionInput.value = ''
  selectedSegments.value = []
})

async function handleOpen() {
  if (initialized.value) {
    scrollToBottom()
    return
  }
  await loadConversation()
  initialized.value = true
}

async function loadConversation() {
  try {
    const res = await api.getConversation(props.userId, {
      scenario: props.scenario,
      conversation_key: props.conversationKey
    })
    if (res.exists && res.conversation?.messages?.length) {
      messages.value = res.conversation.messages
      scrollToBottom()
      return
    }
  } catch {}

  messages.value = props.introMessage ? [{ role: 'assistant', content: props.introMessage }] : []
  await persistInitialMessages()
  scrollToBottom()
}

async function persistInitialMessages() {
  try {
    await api.ensureConversation(props.userId, {
      scenario: props.scenario,
      conversation_key: props.conversationKey,
      title: props.title,
      subject: props.subject || null,
      context_summary: props.context || '',
      initial_messages: messages.value
    })
  } catch {}
}

function buildUserPrompt() {
  const parts = []
  if (selectedSegments.value.length) {
    parts.push(`我没有看懂这些部分：\n${selectedSegments.value.map(item => `- ${item}`).join('\n')}`)
  }
  if (questionInput.value.trim()) {
    parts.push(`我还想继续问：${questionInput.value.trim()}`)
  }
  return parts.join('\n\n').trim()
}

async function sendMessage() {
  const prompt = buildUserPrompt()
  if (!prompt || streaming.value) return

  messages.value.push({ role: 'user', content: prompt })
  const aiMsgIndex = messages.value.length
  messages.value.push({ role: 'assistant', content: '', citations: [] })
  questionInput.value = ''
  selectedSegments.value = []
  streaming.value = true
  scrollToBottom()

  try {
    for await (const chunk of api.tutorStreamFetch({
      question: prompt,
      context: props.context,
      user_id: props.userId,
      subject: props.subject,
      scenario: props.scenario,
      conversation_key: props.conversationKey,
      title: props.title,
      history: messages.value.slice(0, -1).map(item => ({
        role: item.role,
        content: item.content,
        citations: item.citations || []
      }))
    })) {
      if (chunk.citations && messages.value[aiMsgIndex]) {
        messages.value[aiMsgIndex].citations = chunk.citations
      }
      if (chunk.content && messages.value[aiMsgIndex]) {
        messages.value[aiMsgIndex].content += chunk.content
      }
      scrollToBottom()
    }
  } catch {
    if (messages.value[aiMsgIndex]) {
      messages.value[aiMsgIndex].content = '抱歉，这轮追问没有成功。你可以换个说法，我继续帮你拆解。'
    }
    ElMessage.error('追问失败，请稍后重试')
  } finally {
    streaming.value = false
  }
}

async function resetConversation() {
  messages.value = props.introMessage ? [{ role: 'assistant', content: props.introMessage }] : []
  questionInput.value = ''
  selectedSegments.value = []
  try {
    await api.clearConversationHistory(props.userId, {
      scenario: props.scenario,
      conversation_key: props.conversationKey
    })
    await persistInitialMessages()
    ElMessage.success('本题追问历史已重置')
  } catch {
    ElMessage.warning('重置失败，请稍后再试')
  }
  scrollToBottom()
}

function renderMarkdown(content) {
  return marked.parse(content || '')
}

function scrollToBottom() {
  nextTick(() => {
    if (messageContainer.value) {
      messageContainer.value.scrollTop = messageContainer.value.scrollHeight
    }
  })
}
</script>

<style scoped>
.followup-shell {
  display: grid;
  gap: 14px;
}

.segment-panel {
  padding: 14px;
  background: var(--surface-muted);
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}

.panel-label {
  display: block;
  margin-bottom: 10px;
  color: var(--color-muted);
  font-size: 13px;
}

.segment-list {
  display: grid;
  gap: 8px;
}

.segment-item {
  margin-right: 0;
}

.messages {
  max-height: 420px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding-right: 4px;
}

.message-row {
  display: flex;
  gap: 10px;
  max-width: 92%;
}

.message-row.user {
  align-self: flex-end;
  flex-direction: row-reverse;
}

.avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  flex-shrink: 0;
  background: #eef2ff;
  color: var(--brand-600);
  font-size: 11px;
  font-weight: 700;
}

.message-row.user .avatar {
  background: #e5e7eb;
  color: #4b5563;
}

.bubble {
  padding: 12px 14px;
  line-height: 1.8;
  border-radius: 12px;
  border: 1px solid var(--color-border);
  background: #ffffff;
  word-break: break-word;
}

.message-row.user .bubble {
  background: var(--brand-600);
  color: #fff;
  border-color: var(--brand-600);
}

.bubble :deep(pre) {
  background: #1e1e2e;
  color: #cdd6f4;
  padding: 12px;
  border-radius: 8px;
  overflow-x: auto;
  margin: 8px 0;
}

.citation-strip {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid rgba(148, 163, 184, 0.35);
}

.citation-strip strong {
  width: 100%;
  color: var(--brand-600);
  font-size: 12px;
}

.citation-chip {
  padding: 4px 8px;
  border-radius: 6px;
  border: 1px solid rgba(var(--brand-rgb), 0.22);
  background: var(--brand-soft);
  color: var(--brand-700);
  font-size: 12px;
}

.composer {
  display: grid;
  gap: 10px;
}

.composer-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

@media (max-width: 760px) {
  .composer-actions {
    flex-direction: column;
  }
}
</style>
