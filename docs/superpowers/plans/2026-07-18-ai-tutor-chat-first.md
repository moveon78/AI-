# AI 辅导聊天优先布局 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (\`- [ ]\`) syntax for tracking.

**Goal:** 将 AI 辅导改为聊天优先的双栏布局，同时保留现有讯飞流式会话与学习辅助能力。

**Architecture:** 继续使用 \`AITutor.vue\` 的会话状态和 \`api.tutorStreamFetch\`。同页把三栏卡片重组为紧凑标题栏、独立滚动的聊天主体和可折叠上下文侧栏；每条助手消息使用已有内容作为复盘/知识卡片来源。

**Tech Stack:** Vue 3 Composition API、Element Plus、Vite、Node 内置测试、现有 FastAPI/讯飞 Spark X2 接口。

---

### Task 1: 为聊天优先的页面契约编写来源测试

**Files:**
- Create: \`frontend/tests/ai-tutor-chat-first.test.mjs\`
- Modify: none

- [ ] **Step 1: 写出失败测试**

\`\`\`js
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

const source = readFileSync(new URL('../src/views/AITutor.vue', import.meta.url), 'utf8')

test('AI 辅导以聊天主体和可折叠上下文呈现', () => {
  assert.match(source, /class="tutor-titlebar section-card"/)
  assert.match(source, /class="tutor-workspace"/)
  assert.match(source, /class="tutor-context-panel"/)
  assert.match(source, /v-model="contextOpen"/)
  assert.match(source, /class="chat-scroll-area"/)
})

test('空会话才显示建议，助手消息保留必要操作', () => {
  assert.match(source, /v-if="!hasUserMessages"/)
  assert.match(source, /copyMessage\(msg\)/)
  assert.match(source, /regenerateMessage\(index\)/)
  assert.match(source, /createKnowledgeCardFromMessage\(msg\)/)
  assert.match(source, /addMessageToReview\(msg\)/)
})
\`\`\`

- [ ] **Step 2: 运行测试确认失败**

Run: \`node --test tests/ai-tutor-chat-first.test.mjs\`（工作目录 \`frontend\`）

Expected: FAIL，因为新布局与操作函数尚不存在。

- [ ] **Step 3: 提交测试基线**

Run: \`git add frontend/tests/ai-tutor-chat-first.test.mjs && git commit -m "test: describe chat-first tutor experience"\`

### Task 2: 重组 AI 辅导模板为聊天主体与上下文侧栏

**Files:**
- Modify: \`frontend/src/views/AITutor.vue:1-203\`
- Test: \`frontend/tests/ai-tutor-chat-first.test.mjs\`

- [ ] **Step 1: 用紧凑标题栏替换大型介绍区**

\`\`\`vue
<section class="tutor-titlebar section-card">
  <div><span class="eyebrow">AI 辅导</span><h2>AI 辅导</h2></div>
  <el-select v-model="selectedSubject" class="titlebar-subject" placeholder="当前科目" clearable>
    <el-option v-for="subject in subjects" :key="subject" :label="subject" :value="subject" />
  </el-select>
  <el-button plain @click="newConversation" :disabled="streaming">新建对话</el-button>
  <el-button class="context-trigger" plain @click="contextOpen = true">上下文</el-button>
</section>
\`\`\`

删除总练习、正确率、介绍大卡片；保留现有 \`selectedSubject\`。

- [ ] **Step 2: 用工作区替换旧三栏**

\`\`\`vue
<section class="tutor-workspace" :class="{ 'context-collapsed': !contextOpen }">
  <section class="section-card tutor-chat-card"><div ref="msgContainer" class="chat-scroll-area" /></section>
  <aside class="section-card tutor-context-panel" :class="{ open: contextOpen }"><el-collapse /></aside>
</section>
\`\`\`

消息承载区命名为 \`chat-scroll-area\`。建议提问移动到该区，仅由 \`v-if="!hasUserMessages"\` 控制。输入区保留在聊天卡片末尾，不能放入滚动区。

- [ ] **Step 3: 合并上下文信息**

在 \`tutor-context-panel\` 保留 \`contextNote\` 输入框，并用 \`el-collapse\` 展示学习路径、当前阶段、关联知识点；复用 \`openLearningPlan\`、\`openKnowledgeGraph\`、\`relatedPathLabel\`、\`relatedStageLabel\`、\`relatedTopics\`。

- [ ] **Step 4: 运行测试**

Run: \`node --test tests/ai-tutor-chat-first.test.mjs\`（\`frontend\`）

Expected: 布局断言通过；操作函数断言仍失败。

### Task 3: 添加每条 AI 消息的快捷追问与操作

**Files:**
- Modify: \`frontend/src/views/AITutor.vue:190-470\`
- Test: \`frontend/tests/ai-tutor-chat-first.test.mjs\`

- [ ] **Step 1: 添加界面派生状态**

\`\`\`js
const contextOpen = ref(localStorage.getItem('aiTutorContextOpen') !== 'false')
const hasUserMessages = computed(() => messages.value.some((msg) => msg.role === 'user'))
const messageFollowups = computed(() => followUpTags.value.slice(0, 3))
\`\`\`

监视 \`contextOpen\` 并写入 \`localStorage\`；首次默认展开。

- [ ] **Step 2: 在非流式助手消息下添加操作条**

\`\`\`vue
<template v-if="msg.role === 'assistant' && msg.content && !msg.streaming">
  <div class="message-followups"><button v-for="prompt in messageFollowups" :key="prompt" @click="applyPrompt(prompt)">{{ prompt }}</button></div>
  <div class="message-actions">
    <button @click="copyMessage(msg)">复制</button><button @click="regenerateMessage(index)">重新生成</button>
    <button @click="focusMessageForFollowup(msg)">深入追问</button><button @click="addMessageToReview(msg)">加入复盘</button>
    <button @click="createKnowledgeCardFromMessage(msg)">生成知识卡片</button>
  </div>
</template>
\`\`\`

- [ ] **Step 3: 实现操作并复用既有接口**

\`\`\`js
async function copyMessage(message) { await navigator.clipboard.writeText(message.content) }
function regenerateMessage(index) {
  const question = messages.value.slice(0, index).reverse().find((item) => item.role === 'user')
  if (!question || streaming.value) return
  sendTutorMessage(question.content, { regenerateAt: index })
}
function focusMessageForFollowup(message) { inputMsg.value = \`请继续深入解释：\n\${message.content}\` }
async function addMessageToReview(message) { await api.createReviewTask({ user_id: user.value.id, source_type: 'knowledge_detail', source_id: \`tutor:\${message.id || message.content.slice(0, 80)}\` }) }
\`\`\`

知识卡片仅在路由有 \`question_id\` 时调用：

\`\`\`js
await api.createKnowledgeCard({ user_id: user.value.id, question_id: Number(route.query.question_id), source_content: message.content, root_messages: messages.value })
\`\`\`

没有 \`question_id\` 时显示“请先在题目解析中打开知识探索树”，不得伪造题目 ID。

- [ ] **Step 4: 抽取流式发送函数**

增加 \`sendTutorMessage(message, { regenerateAt = null })\`：普通发送推入 user 消息；重新生成只替换对应 assistant 消息；两条路径复用 \`api.tutorStreamFetch\`、原上下文拼接、错误处理和自动滚动。

- [ ] **Step 5: 运行测试**

Run: \`node --test tests/ai-tutor-chat-first.test.mjs\`（\`frontend\`）

Expected: PASS。

### Task 4: 添加固定输入框、滚动与响应式样式

**Files:**
- Modify: \`frontend/src/views/AITutor.vue:480-1100\`
- Test: \`frontend/tests/ai-tutor-chat-first.test.mjs\`

- [ ] **Step 1: 替换旧三栏样式**

\`\`\`css
.tutor-workspace { display:grid; grid-template-columns:minmax(0, 1fr) minmax(280px, 24%); gap:20px; min-height:calc(100vh - 190px); }
.tutor-chat-card { min-height:0; height:calc(100vh - 190px); display:flex; flex-direction:column; overflow:hidden; }
.chat-scroll-area { flex:1; min-height:0; overflow-y:auto; padding:24px clamp(18px, 4vw, 56px); }
.chat-input-shell { flex:0 0 auto; border-top:1px solid var(--line-soft); background:var(--surface); }
.tutor-context-panel { min-height:0; overflow-y:auto; }
\`\`\`

- [ ] **Step 2: 添加移动端抽屉规则**

\`\`\`css
@media (max-width: 900px) {
  .tutor-workspace { display:block; }
  .tutor-chat-card { height:calc(100vh - 160px); }
  .tutor-context-panel { position:fixed; inset:0 0 0 auto; width:min(88vw, 360px); transform:translateX(105%); z-index:30; transition:transform .2s ease; }
  .tutor-context-panel.open { transform:translateX(0); }
}
\`\`\`

- [ ] **Step 3: 运行验证**

Run: \`node --test tests/ai-tutor-chat-first.test.mjs && npm run build\`（\`frontend\`）

Expected: 测试通过，Vite build 成功。

- [ ] **Step 4: 提交实现**

Run: \`git add frontend/src/views/AITutor.vue frontend/tests/ai-tutor-chat-first.test.mjs && git commit -m "feat: make AI tutor chat-first"\`

### Task 5: 手工验证既有链路

**Files:**
- Modify: none

- [ ] **Step 1: 启动应用并打开 \`/tutor\`**

Run: \`uvicorn main:app --host 0.0.0.0 --port 8000\`（\`backend\`）和 \`npm run dev\`（\`frontend\`）。

- [ ] **Step 2: 验证核心流程**

空会话显示建议；发送后建议隐藏；聊天记录独立滚动、输入区固定；流式回答完成后可复制、重新生成、深入追问和加入复盘。

- [ ] **Step 3: 验证上下文与移动端**

确认科目和补充上下文仍传给现有流式接口；桌面收起状态刷新后保留；窄屏由“上下文”按钮打开抽屉且聊天保持单列。

## 自检

- 规格的标题栏、聊天主宽度、可折叠上下文、空状态建议、回复操作、固定输入和移动抽屉分别由任务 2–4 覆盖。
- 讯飞服务与会话持久化由任务 3 复用 \`api.tutorStreamFetch\`，不新增模型、路由或数据表。
