# 学习资源状态驱动工作台 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将学习资源页改为基于当前学习状态生成、学习与恢复五类资源的紧凑工作台。

**Architecture:** 后端扩展 `GeneratedResource` 的持久化元数据，提供可信的资源上下文 API，并在生成时合并路径、薄弱点、错题、复盘、会话、ChatDoc 和本地资料引用。前端重写 `ResourceHub.vue`，用一个生成工作台和按状态切换的资源列表承载五类资源的类型化详情操作。

**Tech Stack:** Vue 3、Element Plus、FastAPI、SQLAlchemy/SQLite、讯飞 Spark X2、ChatDoc、Mermaid、Node `node:test`、Python `unittest`。

---

### Task 1: 资源学习上下文与持久化扩展

**Files:**

- Modify: `backend/database.py`
- Modify: `backend/main.py`
- Modify: `frontend/src/api.js`
- Create: `backend/tests/test_resource_workbench.py`

- [ ] 写失败测试：为测试用户建立学习路径、错题、复盘任务和 AI 辅导会话，断言资源上下文返回建议科目、阶段、薄弱点、错题、复盘与最近对话摘要。
- [ ] 运行 `python -m unittest tests.test_resource_workbench -v`，确认因缺失资源上下文和元数据字段而失败。
- [ ] 为 `GeneratedResource` 增加生成参数、关联知识点、生成原因、路径、收藏与交互状态；补充 SQLite 轻量迁移。
- [ ] 实现资源上下文查询、统一资源序列化，并让生成、列表、详情、进度接口保存并返回完整元数据。
- [ ] 运行目标后端测试，确认创建、恢复、用户隔离和进度状态通过。

### Task 2: 五类资源的状态驱动生成

**Files:**

- Modify: `backend/agents/resource_agent.py`
- Modify: `backend/main.py`
- Test: `backend/tests/test_resource_workbench.py`

- [ ] 写失败测试：请求动画资源后断言内容与元数据明确标识为动画演示方案；请求代码资源后断言 Spark 输入包含最小可运行、注释、运行说明、输入输出和常见错误约束。
- [ ] 运行新增测试，确认当前通用提示词无法满足类型约束。
- [ ] 增加五类资源的类型说明与特定生成指令；生成端读取服务器学习上下文、优先 ChatDoc、保存来源引用、目标时长和推荐原因。
- [ ] 运行目标后端测试，确认 Spark/ChatDoc 降级与持久化保持可用。

### Task 3: 紧凑资源工作台与类型化学习操作

**Files:**

- Modify: `frontend/src/views/ResourceHub.vue`
- Create: `frontend/tests/resource-workbench.test.mjs`

- [ ] 写失败源码契约：要求存在紧凑生成工作台、上下文加载、文档/导图/代码/阅读/动画五类、进行中/已完成切换、简短空状态、来源查看、收藏和动画演示方案控件。
- [ ] 运行 `node --test frontend/tests/resource-workbench.test.mjs`，确认旧大介绍区、统计卡片和“打开工具区”界面不符合新契约。
- [ ] 重写资源页：删除大介绍和统计布局，加载服务器资源上下文并填充生成选择；卡片仅显示规定字段。
- [ ] 实现各类型详情操作及进度、收藏、交互状态保存；保留现有的资源详情、Markdown 渲染、Mermaid、引用和复盘集成。
- [ ] 运行前端资源页契约测试与全部前端测试。

### Task 4: 集成验证

**Files:**

- Verify: `backend/tests/test_resource_workbench.py`
- Verify: `frontend/tests/resource-workbench.test.mjs`

- [ ] 运行 `python -m unittest discover -s backend/tests -v`。
- [ ] 运行 `node --test frontend/tests/*.test.mjs`。
- [ ] 运行 `npm --prefix frontend run build` 与 `git diff --check`。
- [ ] 提交资源工作台、测试和文档。
