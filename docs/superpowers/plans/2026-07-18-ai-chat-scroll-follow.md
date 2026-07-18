# AI 聊天智能跟随滚动 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让所有 AI 流式聊天在用户阅读历史时不强制滚到底部。

**Architecture:** 每个现有聊天组件本地维护 `followLatest`，由滚动容器距底部 72px 的阈值更新。流式追加只在 `followLatest` 为真时滚动；否则显示回到最新按钮。

**Tech Stack:** Vue 3、Element Plus、Node 源码契约测试。

---

### Task 1: 统一四个聊天窗口的滚动交互

**Files:**
- Modify: `frontend/src/views/AITutor.vue`
- Modify: `frontend/src/views/KnowledgeExploration.vue`
- Modify: `frontend/src/components/QuestionFollowupDialog.vue`
- Modify: `frontend/src/views/ProfileChat.vue`
- Create: `frontend/tests/ai-chat-scroll-follow.test.mjs`

- [ ] 写入失败契约：四个文件均包含 `followLatest`、滚动事件、72px 底部判断和“回到最新”按钮。
- [ ] 将每处 `scrollToBottom` 改为仅在跟随状态时执行，并让回到最新按钮恢复跟随状态。
- [ ] 运行 `node --test frontend/tests/*.test.mjs` 与 `npm --prefix frontend run build`。
- [ ] 提交实现。
