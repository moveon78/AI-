import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

const source = readFileSync(new URL('../src/views/AITutor.vue', import.meta.url), 'utf8')

test('AI 辅导标题栏保留科目、新建对话和上下文开关', () => {
  const titlebar = source.match(/<section class="tutor-titlebar section-card">[\s\S]*?<\/section>/)?.[0]

  assert.ok(titlebar, '应存在紧凑标题栏')
  assert.match(titlebar, /AI 辅导/)
  assert.match(titlebar, /v-model="selectedSubject"/)
  assert.match(titlebar, /@click="newConversation"/)
  assert.match(titlebar, /<button\b[^>]*@click="toggleContext"[^>]*>\s*上下文\s*<\/button>/)
  assert.doesNotMatch(source, /总练习/)
  assert.doesNotMatch(source, /正确率/)
  assert.doesNotMatch(source, /tutor-hero/)
})

test('上下文开关函数和面板可见性绑定一致', () => {
  assert.match(
    source,
    /const collaborationPanelVisible\s*=\s*computed\(\(\)\s*=>\s*contextOpen\.value\s*&&\s*\(hasCollaborationContent\.value\s*\|\|\s*manualCollaborationOpen\.value\)\)/
  )
  assert.match(
    source,
    /function toggleContext\(\)\s*\{[\s\S]*?if\s*\(streaming\.value\)[\s\S]*?if\s*\(collaborationPanelVisible\.value\)\s*\{[\s\S]*?manualCollaborationOpen\.value\s*=\s*false[\s\S]*?\}\s*else\s*\{[\s\S]*?manualCollaborationOpen\.value\s*=\s*true/
  )
  assert.match(
    source,
    /<aside\b(?=[^>]*v-if="collaborationPanelVisible\s*&&\s*!isMobile")[^>]*class="tutor-context-panel section-card"/
  )
})

test('工作区提供固定聊天容器、独立滚动区和固定输入区', () => {
  assert.match(
    source,
    /\.tutor-chat-card\s*\{(?=[^}]*height\s*:\s*calc\(100vh\s*-\s*[^)]+\))(?=[^}]*display\s*:\s*flex)(?=[^}]*flex-direction\s*:\s*column)[^}]*\}/s
  )
  assert.match(
    source,
    /\.chat-scroll-area\s*\{(?=[^}]*flex\s*:\s*1\s*;)(?=[^}]*min-height\s*:\s*0)(?=[^}]*overflow-y\s*:\s*auto)[^}]*\}/s
  )
  assert.match(
    source,
    /<div\b(?=[^>]*ref="msgContainer")(?=[^>]*class="chat-scroll-area")[^>]*>(?:(?!class="chat-input-shell")[\s\S])*?<\/div>\s*<div\b[^>]*class="chat-input-shell"/
  )
})

test('建议提问只在空会话时以最多四项显示', () => {
  assert.match(
    source,
    /v-if="!hasUserMessages"[^>]*>[\s\S]*?class="suggestion-list"[\s\S]*?suggestedPrompts\.slice\(0,\s*4\)[\s\S]*?@click="applyPrompt\(prompt\)"/
  )
  assert.match(
    source,
    /const hasUserMessages\s*=\s*computed\(\(\)\s*=>\s*messages\.value\.some\(\s*\(?\w+\)?\s*=>\s*\w+\.role\s*===\s*'user'\s*\)\s*\)/
  )
  assert.match(
    source,
    /function applyPrompt\(prompt\)\s*\{[\s\S]*?inputMsg\.value\s*=\s*prompt[\s\S]*?sendMessage\(\)[\s\S]*?\}/
  )
})

test('消息循环中的助手回复就近提供必要操作', () => {
  const messageLoop = source.match(/<div v-for="\(msg, index\) in messages"[^>]*class="chat-row"[^>]*>[\s\S]*?<\/div>\s*<\/div>/)?.[0] || ''
  const assistantMessageBlock = messageLoop.match(/<template v-if="msg\.role === 'assistant'[\s\S]*?<\/template>/)?.[0] || ''

  assert.match(messageLoop, /<div v-for="\(msg, index\) in messages"/)
  assert.match(assistantMessageBlock, /<button\b/)
  assert.match(assistantMessageBlock, /@click="copyMessage\(msg\)"/)
  assert.match(assistantMessageBlock, /@click="regenerateMessage\(index\)"/)
  assert.match(assistantMessageBlock, /@click="focusMessageForFollowup\(msg\)"/)
  assert.match(assistantMessageBlock, /@click="addMessageToReview\(msg\)"/)
  assert.match(assistantMessageBlock, /@click="createKnowledgeCardFromMessage\(msg\)"/)
  assert.match(assistantMessageBlock, /复制/)
  assert.match(assistantMessageBlock, /重新生成/)
  assert.match(assistantMessageBlock, /深入追问/)
  assert.match(assistantMessageBlock, /加入复盘/)
  assert.match(assistantMessageBlock, /生成知识卡片/)
})
