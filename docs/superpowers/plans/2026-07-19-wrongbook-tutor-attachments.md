# 错题归档、辅导闭环与附件问答 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在现有练习中心与 AI 辅导中完成用户隔离的错题归档、跨模块学习闭环和附件检索问答。

**Architecture:** 错题以 `(user_id, question_id)` 唯一记录复用已有判分和复盘任务；辅导上下文由同一学习快照和错题记录聚合；附件存为用户课程资料，文档优先进入 ChatDoc 与本地分片检索，图片转换为可检索文本后只传递相关片段。

**Tech Stack:** Vue 3、FastAPI、SQLAlchemy/SQLite、讯飞 Spark X2、ChatDoc、现有课程知识库。

---

### Task 1: 错题模型与提交同步

**Files:**
- Modify: `backend/database.py`
- Modify: `backend/main.py`
- Test: `backend/tests/test_wrong_question_archive.py`

- [ ] 先编写失败测试，覆盖错答创建、同题累计、答对转为待巩固及用户隔离。
- [ ] 在数据库增加唯一的 `WrongQuestion` 记录和轻量迁移；在 `submit_practice` 判分后调用归档同步函数。
- [ ] 提供列表、筛选、移出、AI 错因分析接口，复用 `_ensure_review_task` 与 `grade_question`。
- [ ] 运行 `python -m unittest tests.test_wrong_question_archive`，预期通过。

### Task 2: 练习中心错题入口

**Files:**
- Create: `frontend/src/views/WrongQuestions.vue`
- Modify: `frontend/src/views/PracticeCenter.vue`
- Modify: `frontend/src/api.js`
- Test: `frontend/tests/wrong-question-archive.test.mjs`

- [ ] 先编写失败前端契约测试，覆盖筛选项和必要操作。
- [ ] 在现有练习中心新增“错题库”标签，卡片展示归档信息，并复用练习、解析、复盘和知识探索跳转。
- [ ] 运行前端测试，预期通过。

### Task 3: 辅导学习快照与可执行协同

**Files:**
- Modify: `backend/main.py`
- Modify: `frontend/src/views/AITutor.vue`
- Modify: `frontend/src/api.js`
- Test: `backend/tests/test_tutor_context.py`, `frontend/tests/ai-tutor*.mjs`

- [ ] 先编写失败测试，覆盖快照包含错题、薄弱点、路径阶段和关联主题。
- [ ] 将快照写入既有辅导上下文面板，回答后呈现最多三项现有模块操作。
- [ ] 运行相关测试，预期通过。

### Task 4: 辅导附件上传与检索

**Files:**
- Modify: `backend/database.py`
- Modify: `backend/main.py`
- Modify: `frontend/src/views/AITutor.vue`
- Modify: `frontend/src/api.js`
- Test: `backend/tests/test_tutor_attachments.py`, `frontend/tests/ai-tutor*.mjs`

- [ ] 先编写失败测试，覆盖用户隔离、类型/数量/大小校验、文档分片引用和失败状态。
- [ ] 建立附件记录；PDF/Word/PPT/Markdown/文本优先按课程资料解析并上传 ChatDoc，图片提取文本；流式问答按附件 ID 检索相关分片并返回文件引用。
- [ ] 在现有输入区加入上传、预览、移除、状态展示与发送绑定。
- [ ] 执行后端全量、前端全量和生产构建。
