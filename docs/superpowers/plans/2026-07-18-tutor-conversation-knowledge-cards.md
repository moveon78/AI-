# AI 辅导会话知识卡片 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让 AI 辅导把当前会话的完整问答归纳为短知识卡片，并在右侧抽屉中查看、导出和删除这些卡片。

**Architecture:** 新建会话级 `TutorKnowledgeCard`，不复用题目知识树；后端对完整问答生成结构化摘要并按会话隔离。`AITutor.vue` 负责传递当前消息快照、展示会话计数与抽屉，并在浏览器生成当前会话卡片的 Markdown 文件。

**Tech Stack:** FastAPI、SQLAlchemy/SQLite、Vue 3、Element Plus、Node `node:test` 源码契约测试、Python `unittest`。

---

### Task 1: 会话知识卡片数据与 API

**Files:**

- Modify: `backend/database.py`
- Modify: `backend/main.py`
- Create: `backend/tests/test_tutor_knowledge_cards.py`

- [ ] 写入失败测试：创建包含一轮用户问题与一条 AI 回复的卡片，并断言返回摘要、会话键及用户隔离。
- [ ] 运行 `python -m unittest backend.tests.test_tutor_knowledge_cards -v`，确认因会话卡片 API 尚不存在而失败。
- [ ] 增加 `TutorKnowledgeCard` 模型，字段包括用户、会话键、科目、标题、摘要、关键词、原始消息快照和时间戳。
- [ ] 实现创建、列表和删除接口；创建时规范化 `user` / `assistant` 消息、验证问答完整性，并生成不超过 120 字的 AI 摘要及本地回退。
- [ ] 运行 `python -m unittest backend.tests.test_tutor_knowledge_cards backend.tests.test_knowledge_tree_root_messages -v`，确认通过。

### Task 2: 前端 API、会话生成与总览抽屉

**Files:**

- Modify: `frontend/src/api.js`
- Modify: `frontend/src/views/AITutor.vue`
- Create: `frontend/tests/ai-tutor-knowledge-cards.test.mjs`

- [ ] 写入失败源码契约：要求存在会话消息快照、会话卡片 API、右侧抽屉、列表入口和 Markdown 导出函数。
- [ ] 运行 `node --test frontend/tests/ai-tutor-knowledge-cards.test.mjs`，确认新契约先失败。
- [ ] 新增 API 封装和本地状态；将每个助手回答的卡片操作改为提交当前所有已完成消息。
- [ ] 在桌面和移动协同面板增加“知识卡片一览”入口和数量；以 Element Plus 右侧抽屉展示卡片网格、删除操作与空状态。
- [ ] 以浏览器 Blob 导出当前会话的 Markdown，文件包含科目、创建日期、标题、摘要和关键词。
- [ ] 使用会话键和递增请求标记，在切换会话时隔离卡片列表请求。
- [ ] 运行 `node --test frontend/tests/*.test.mjs`，确认通过。

### Task 3: 集成验证

**Files:**

- Verify: `backend/tests/test_tutor_knowledge_cards.py`
- Verify: `frontend/src/views/AITutor.vue`

- [ ] 运行后端会话卡片测试与既有知识树根消息测试。
- [ ] 运行所有前端测试与 `npm --prefix frontend run build`；允许已有 Vite CJS 弃用和大包体积警告，但要求退出码为 0。
- [ ] 用 `git diff --check` 检查补丁空白错误，并提交功能、测试和文档。
