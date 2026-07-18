<template>
  <aside class="chat-panel">
    <header class="chat-head">
      <div>
        <h3>资料问答</h3>
        <span>{{ statusHint }}</span>
      </div>
    </header>

    <div class="chat-body">
      <div v-if="!document" class="chat-empty">
        {{ emptyHint }}
      </div>
      <template v-else>
        <div v-if="!messages.length" class="chat-empty soft">
          针对这份资料提问，回答仅基于当前文档内容。
        </div>
        <article
          v-for="(message, index) in messages"
          :key="index"
          :class="['message', message.role]"
        >
          <p>{{ message.content }}</p>
          <div v-if="message.citations?.length" class="chat-citations">
            <span
              v-for="citation in message.citations"
              :key="`${citation.document_id}-${citation.chunk_index}`"
            >
              分段 {{ citation.chunk_index }}
            </span>
          </div>
        </article>
      </template>
    </div>

    <form class="chat-input" @submit.prevent="send">
      <el-input
        v-model="input"
        type="textarea"
        :rows="2"
        resize="none"
        :disabled="!document || streaming"
        placeholder="针对这份资料提问…（Ctrl+Enter 发送）"
        @keydown.ctrl.enter="send"
      />
      <button
        type="submit"
        class="btn-primary send-btn"
        :disabled="!document || !input.trim() || streaming"
      >
        {{ streaming ? '回答中…' : '发送' }}
      </button>
    </form>
  </aside>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import api from '../../api'

const props = defineProps({
  document: { type: Object, default: null },
  userId: Number
})

const input = ref('')
const streaming = ref(false)
const messages = ref([])

const statusHint = computed(() => {
  if (!props.document) return '选择就绪资料后可提问'
  return '回答仅基于已选资料'
})

const emptyHint = computed(() => {
  return '资料处理完成后，即可在此追问。'
})

watch(
  () => props.document?.id,
  () => {
    messages.value = []
  }
)

async function send() {
  const content = input.value.trim()
  if (!content || !props.document || streaming.value) return
  messages.value.push({ role: 'user', content })
  const assistant = { role: 'assistant', content: '', citations: [] }
  messages.value.push(assistant)
  input.value = ''
  streaming.value = true
  try {
    const history = messages.value
      .filter((item) => item.content)
      .slice(-8)
      .map(({ role, content: c }) => ({ role, content: c }))
    for await (const event of api.streamKnowledgeChat({
      user_id: props.userId,
      document_ids: [props.document.id],
      messages: history
    })) {
      if (event.type === 'content') assistant.content += event.content
      if (event.type === 'citations') assistant.citations = event.citations || []
      if (event.type === 'error') throw new Error(event.message)
    }
  } catch (error) {
    assistant.content ||= '暂时无法回答，请稍后再试。'
    ElMessage.error(error.message || '知识问答失败')
  } finally {
    streaming.value = false
  }
}
</script>

<style scoped>
.chat-panel {
  min-width: 0;
  min-height: 0;
  height: 100%;
  display: grid;
  grid-template-rows: auto minmax(160px, 1fr) auto;
  gap: 0;
}

.chat-head h3 {
  margin: 0 0 3px;
  font-size: 0.88rem;
}

.chat-head span {
  color: var(--ink-faint);
  font-size: 0.68rem;
}

.chat-body {
  display: flex;
  flex-direction: column;
  gap: 8px;
  overflow: auto;
  padding: 12px 0;
  min-height: 0;
}

.chat-empty {
  margin: auto;
  color: var(--ink-faint);
  font-size: 0.76rem;
  text-align: center;
  line-height: 1.6;
  padding: 12px;
}

.chat-empty.soft {
  margin: 0 auto auto;
}

.message {
  max-width: 94%;
  padding: 9px 11px;
  border-radius: var(--radius-sm);
  background: var(--surface-muted);
}

.message.user {
  align-self: flex-end;
  background: var(--brand-600);
  color: white;
}

.message p {
  margin: 0;
  font-size: 0.76rem;
  line-height: 1.65;
  white-space: pre-wrap;
}

.chat-citations {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 8px;
}

.chat-citations span {
  padding: 2px 6px;
  border-radius: 4px;
  background: var(--accent-soft);
  color: var(--accent-600);
  font-size: 0.62rem;
}

.chat-input {
  display: grid;
  gap: 8px;
}

.send-btn {
  justify-self: end;
  min-height: 34px;
  padding: 0 14px;
  font-size: 0.76rem;
}
</style>
