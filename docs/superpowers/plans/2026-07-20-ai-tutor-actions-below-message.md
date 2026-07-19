# AI 辅导回答操作区布局 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 AI 回答操作按钮显示在对应回答气泡的下方，避免挤压正文宽度。

**Architecture:** 保持 `.chat-msg` 只负责头像与回答内容的横向布局；新增 `.assistant-message-content` 纵向容器，顺序承载 `.msg-bubble` 与 `.assistant-message-actions`。按钮操作函数、文案和禁用逻辑完全复用现有实现。

**Tech Stack:** Vue 3 单文件组件、scoped CSS、Node 内置测试运行器。

---

### Task 1: AI 回答操作区回归契约

**Files:**
- Modify: `tests/tutor-history-and-graph-annotation-ui.test.mjs`
- Modify: `frontend/src/views/AITutor.vue:183-203`
- Modify: `frontend/src/views/AITutor.vue:1389-1418`

- [ ] **Step 1: 写出失败的静态布局测试**

在 `tests/tutor-history-and-graph-annotation-ui.test.mjs` 增加：

```js
test('AI tutor places completed-answer actions below the answer bubble', () => {
  assert.match(tutorSource, /class="assistant-message-content"/)
  assert.match(
    tutorSource,
    /<div class="assistant-message-content">[\\s\\S]*?<div class="msg-bubble"[\\s\\S]*?<div v-if="msg\.role === 'assistant' && !msg\.streaming" class="assistant-message-actions"/
  )
  assert.match(tutorSource, /\.assistant-message-content\s*\{[\\s\\S]*?flex-direction:\s*column/)
})
```

- [ ] **Step 2: 验证测试因缺少内容容器而失败**

Run: `node --test tests/tutor-history-and-graph-annotation-ui.test.mjs`

Expected: 新测试失败，指出 `assistant-message-content` 不存在。

- [ ] **Step 3: 以最小 DOM 与 CSS 修改实现纵向回答内容容器**

将 AI 消息的气泡与操作区包裹为：

```vue
<div class="assistant-message-content">
  <div class="msg-bubble" :class="{ streaming: msg.streaming }">...</div>
  <div v-if="msg.role === 'assistant' && !msg.streaming" class="assistant-message-actions" aria-label="回答操作">...</div>
</div>
```

并增加：

```css
.assistant-message-content {
  display: flex;
  min-width: 0;
  flex: 1;
  flex-direction: column;
  align-items: flex-start;
}

.assistant-message-content .msg-bubble {
  max-width: 100%;
}
```

保留既有 `.assistant-message-actions` 的换行设置与所有按钮事件。

- [ ] **Step 4: 验证新布局契约通过**

Run: `node --test tests/tutor-history-and-graph-annotation-ui.test.mjs`

Expected: 所有测试通过，新增测试确认操作组位于回答气泡之后且内容容器纵向布局。

- [ ] **Step 5: 运行受影响的前端 UI 回归与生产构建**

Run: `node --test tests/tutor-history-and-graph-annotation-ui.test.mjs tests/resource-context-ui.test.mjs; npm --prefix frontend run build`

Expected: 两组静态测试全部通过，Vite 构建以退出码 0 完成；既有的 CJS 与包体积警告可保留。

- [ ] **Step 6: 保持变更未提交**

Run: `git status --short; git diff --check`

Expected: 仅出现已有未提交迁移改动及本任务的三处文件变更；不执行 `git add`、`git commit` 或推送。
