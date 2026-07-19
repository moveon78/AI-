# 近期更新与未提交代码概览

> 快照时间：2026-07-18
> 当前分支：`after_examination`
> 最近提交：`05e5432b docs: plan global subject switching`
> 本文以当前 Git 工作树和实际代码为准，重点记录**尚未提交**的改造；它不是提交记录，也不代表这些文件已经进入 Git 历史。

## 一页摘要

这轮更新不是单点修补，而是同时重做了 AI 模型路由、资料处理、学习路径、阶段掌握证据、讲义资源、练习题生成和前端信息架构。

- 受跟踪但已修改：53 个文件，约 `+11,573 / -7,389` 行。
- 未跟踪：93 个文件（包含本文），其中后端 46 个、前端 40 个、文档 5 个、根测试 1 个、临时输出 1 个。
- AI 已从“Lite 默认、X2 手动选择”调整为**智能混合路由**：低风险任务优先 Lite，事实密集、数学推理、复杂结构和掌握度判定使用 X2。
- 知识工坊已形成完整资料流水线：上传、解析、识别科目、索引、生成资料/题目、构建图谱、检索问答、失败续跑。
- 学习路径不再只看阅读进度，而是使用诊断、出门题、阶段测验和延迟复测形成掌握证据链。
- 讲义从原始 JSON/干巴条目改为可阅读的 Markdown 教学文档，并提供兼容旧数据的前端规范化渲染。
- 当前工作树包含完整的后端、前端和回归测试，但尚未拆分提交。

## 1. Lite / X2 智能混合与稳定性

### 真实模型能力适配

- Lite 按约 8K 输入、4K 输出预算压缩上下文和批量产物。
- 自动折叠 Lite 不原生支持的 `system` 角色，统一处理空响应、限流、超时、断流和 SSE 心跳。
- 结构化输出采用紧凑契约、校验反馈和有限重试，不再把一次不合规 JSON 直接作为业务结果。
- 单并发排队、超时上限和可重试错误分类用于避免请求长期卡住。
- 新增 `backend/scripts/probe_lite_contracts.py`，可以用真实接口持续验证 Lite 的结构化输出边界，而不是凭经验猜测。

### 成本感知路由

核心策略位于 `backend/agents/model_policy.py` 和 `backend/knowledge/clients/spark_router.py`：

| 场景 | 默认模型 | 原因 |
| --- | --- | --- |
| 用户画像、普通规划、低风险统计描述 | Lite | 结构较短、事实风险较低 |
| 学习路径骨架与常规建议 | Lite 优先 | 节省 X2，用契约校验兜底 |
| 数学计算、证明、定义辨析、代码和错误诊断 | X2 | 推理和事实正确性要求更高 |
| 讲义事实骨架、题目、掌握度测验、答案解析 | X2 | 结果直接影响学习和评分 |
| 深度安全/事实复核、复杂知识图谱 | X2 | 不允许 Lite 的不确定结果直接放行 |

高风险任务直接选择 X2，不采用“Lite 生成后再让 X2 全量重写”的双倍消耗方式。生成结果会记录 `generation_source`、`source_agent` 等来源元数据，便于前端展示和后续排查。

## 2. 知识工坊与 ChatDoc 资料流水线

新增 `backend/knowledge/` 模块和 `frontend/src/views/KnowledgeWorkspace.vue`，将原来的单次上传扩展为可恢复的资料处理工作流。

### 后端能力

- 资料接收、AUTO/TEXT/OCR 解析、摘要、知识分段、向量化和混合检索。
- 自动识别科目，允许用户确认后再继续后续阶段。
- 建立用户私有知识库、课程资料、题目、资源和知识图谱之间的来源关系。
- 支持资源发布、引用检索、跨资料搜索和带资料上下文的问答。
- 处理任务保存阶段检查点；供应商错误或暂时性错误可以从失败阶段续跑。
- ChatDoc 知识库使用用户隔离命名，遇到远端重名错误时自动追加随机后缀重试一次，避免不同账号相互冲突。

### 前端能力

- 文档上传、资料库、处理时间线、科目确认、文档详情和资料问答组件。
- 失败状态明确显示“从断点重试”，不再只有错误文本而没有操作入口。
- “智能混合”作为推荐处理方式；旧的本地模型选择会自动迁移。
- 资料处理完成后可进入资源中心、知识图谱、练习和 AI 辅导。

## 3. 学习路径生成与上下文一致性

- 创建路径时的学习目标会真实进入提示词和生成策略，而不是只改变单选框外观。
- 新增 `PathGenerationProgress.vue`，展示读取画像、分析练习、规划路径、保存切换等阶段及失败原因。
- 修复“保存并切换”阶段持有 SQLite 事务再等待外部 AI 导致的 500；外部生成在事务释放后执行。
- 阶段讲义改为顺序生成，规避真实 X2 并发调用超时。
- 失败后能够保留已经完成的阶段并从断点继续。
- 全局“当前学科”和“当前路径”使用独立状态，不再把“学科”错误显示成“路径名称”。
- 占位标题 `路径名称` 会自动修复为“{学科}学习路径”。
- 新增学科、路径、阶段资源上下文工具，处理快速切换时的竞态和跨页面状态同步。

## 4. 阶段掌握证据链

新增 `backend/mastery.py`、`backend/mastery_service.py`、前端掌握度组件和一组数据库模型。核心原则是：**阅读不是掌握，内容数量也不是学习证据。**

状态被明确拆分为：

1. 已阅读：仅表示讲义阅读完成。
2. 已理解：通过讲义出门题。
3. 初步掌握：通过阶段测验。
4. 稳定掌握：在 3 天或 7 天后的延迟复测中再次通过。

具体规则包括：

- 每阶段绑定 2–4 个稳定知识目标和关键前置目标。
- 诊断题决定是否可以跳过已掌握内容。
- 出门题首次失败会更换题组，再次失败会生成补救讲义，并设置自动补救上限。
- 阶段测验同时检查总正确率与关键目标正确率。
- 所有题目显式绑定路径、阶段和知识目标；正确答案在提交前不返回前端。
- AI 无法生成足量合格题目时返回可重试错误，不用伪造的本地题目制造“已掌握”证据。

## 5. 讲义、资源与题目质量

### 讲义和资源

- `resource_agent.py` 先获取受约束的事实骨架，再由确定性模板渲染为 Markdown。
- 标准讲义包含导学问题、直觉解释、学习目标、核心定义与适用条件、方法步骤、完整示例、检查点、自测、常见误区和总结。
- 模型失败时生成可读的安全骨架，不把半截 JSON 或内部结构直接显示给用户。
- `resourceHelpers.mjs` 可解包代码围栏、原始 JSON、截断内容和旧版资源格式。
- `ResourceDetailDialog.vue` 为标题、表格、列表、引用、代码和练习提供专门排版，并显示模型来源和复核状态。

### 练习题和答案解析

- AI 出题必须绑定已导入资料或知识分段；没有来源上下文时返回 `409 question_source_required`。
- 事实型题目默认使用 X2，并通过结构契约、选项/答案归一化和两轮补足拒绝无效题目。
- 文档流水线生成的题目保持用户私有和来源可追溯。
- 答案解析优先使用 X2；供应商不可用时返回明确、有限的确定性兜底结果。

## 6. Agent 与 API 防卡死改造

- Profile Agent：白名单字段、结构校验和保守回退，防止画像污染。
- Path Agent：紧凑路径契约、合法阶段校验和非占位回退。
- Evaluator Agent：得分和强弱项来自真实练习历史，LLM 只生成叙述，避免凭空评价。
- Safety Agent：事实型深度复核失败时关闭放行，不让 Lite 的模糊判断充当权威审核。
- Tutor Agent：普通规划可用 Lite，计算/证明/代码/事实纠错自动选择 X2。
- `ai_service.py`：统一请求上限、错误归一化、有限重试和回退。
- 辅导 SSE：增加心跳、空闲超时、错误事件序列化、历史上下文、引用和实际模型报告。

## 7. 前端结构与使用体验

本轮修改覆盖应用框架和大部分核心页面：

- 重做 `AppLayout.vue` 的主导航、当前学科、当前路径和用户区域。
- 新增 Landing、Setup 和新的知识工坊页面。
- 调整首页、学习计划、路径、资源中心、AI 辅导、知识图谱、练习中心、学习分析和个人画像。
- 将资源提升为主要导航能力，减少重复入口和页面职责重叠。
- 新增资料处理、掌握度评估、资源卡片/详情/生成抽屉等组件。
- 统一主题与玻璃质感样式，并补充桌面端和移动端响应式行为。
- 对学科快速切换、异步请求竞态、阶段访问限制、模型显示和流式辅导进行前端状态保护。

## 8. 数据库与兼容性变化

`backend/database.py` 增加或扩展了以下数据域：

- 当前学科、当前路径和学习上下文。
- 文档、处理任务、知识库、知识分段和供应商状态。
- 知识图谱节点/边、资料引用和资源来源。
- 阶段目标、资源绑定、题目绑定、测验尝试、逐题答案和目标掌握状态。
- 资源生成来源、Agent 来源和复核信息。

开发环境使用 SQLite 自愈式兼容迁移。部署或复用现有 `learning_platform.db` 前仍应先备份数据库；数据库文件和真实 `.env` 都不应提交。

## 9. 开发、配置与验证

### 开发命令

根目录已增加统一脚本：

```powershell
npm install
npm run install:frontend
npm run dev
```

`npm run dev` 会并行启动 FastAPI 和 Vite；Vite 代理到本地后端。

### 讯飞配置

复制 `backend/.env.example` 为 `backend/.env`。智能混合需要同时配置 Lite 和 X2；ChatDoc 能力另需配置知识库凭据。不要提交真实密钥。

### 当前验证快照

本轮代码在写入本文前最近一次完整验证结果：

- 后端：`169 passed, 1 skipped`
- 前端 Node 测试：`69 passed`
- 根目录开发流程测试：`2 passed`
- 前端生产构建：成功，只有 Vite 大分块警告

复验命令：

```powershell
cd C:\smart-learning-platform\backend
$env:PYTHONPATH='.'
pytest -q

cd C:\smart-learning-platform\frontend
node --test tests/*.test.mjs
npm run build

cd C:\smart-learning-platform
npm test
```

## 10. 未提交文件清单

### 已跟踪但已修改（53 个）

| 区域 | 主要文件 |
| --- | --- |
| 文档 | `README.md`、`ACCESS_GUIDE.md`、`项目启动与使用手册.md` |
| Agent / AI | `backend/agents/*.py`、`backend/ai_service.py` |
| 后端 API / 数据 | `backend/main.py`、`database.py`、`schemas.py`、`requirements.txt` |
| 前端框架 | `App.vue`、`api.js`、`router/index.js`、`AppLayout.vue`、主题样式 |
| 前端页面 | Home、LearningPath、LearningPlan、AITutor、ResourceHub、KnowledgeGraph、Practice、Analytics、Login、MaterialImport 等 |
| 前端组件 | KnowledgeSphere、WorkflowVisualizer、QuestionFollowupDialog、onboarding 组件 |
| 工程配置 | 根 `package.json` / `package-lock.json`、`frontend/vite.config.js`、`frontend/index.html` |

完整列表可随时用下面的命令获得，避免本文随后续修改失真：

```powershell
git diff --name-status
git diff --stat
```

### 新增但未跟踪（93 个，包含本文）

- 后端 46 个：`.env.example`、Agent 契约/模型策略、`knowledge/`、掌握度服务、Lite 探针和 22 个测试文件等。
- 前端 40 个：路径进度、知识工坊、掌握度、资源组件、上下文 composable、11 个工具模块、3 个页面和 13 个测试文件。
- 文档 5 个：本文，以及资源模型、出门题和阶段资源一致性的 4 个 plan/spec。
- 根测试 1 个：`tests/dev-workflow.test.mjs`。
- 临时输出 1 个：`tmp_out.txt`，属于调试产物，**建议不要提交**。

查看逐文件清单：

```powershell
git ls-files --others --exclude-standard
```

## 11. 提交前注意事项

- 不要提交 `backend/.env`、API 密钥、SQLite 数据库、`__pycache__`、构建目录或 `tmp_out.txt`。
- `.env.example` 只能保留空值或无敏感信息的示例值。
- 这是跨后端、前端、数据库和文档的大型工作树，不建议一次性形成一个不可审查的提交。
- 生产部署前应在真实 Lite、X2、ChatDoc 凭据下分别做上传续跑、路径生成、讲义生成、题目生成和辅导流式响应的烟雾测试。
- 现存非阻断项：SQLAlchemy/Pydantic/FastAPI 弃用警告，以及 Vite 大分块警告。

建议按以下顺序拆分提交：

1. `feat(ai): add Lite/X2 hybrid routing and provider hardening`
2. `feat(knowledge): add checkpointed ChatDoc knowledge workspace`
3. `feat(learning): add mastery evidence and reliable path generation`
4. `feat(resources): add grounded rich lectures and question generation`
5. `feat(frontend): refresh navigation, contexts and learning workflows`
6. `test/docs: add regression coverage and operation documentation`

## 12. 快速审查入口

```powershell
cd C:\smart-learning-platform
git status --short
git diff --stat
git diff -- backend/agents backend/knowledge backend/mastery.py backend/mastery_service.py
git diff -- frontend/src/components frontend/src/views frontend/src/utils
```

如果本文与当前代码出现差异，以 `git status`、`git diff` 和实际测试结果为准，并更新顶部快照日期与统计数字。
