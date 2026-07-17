# 讯飞智能知识库全链路重构设计

## 背景

当前工具页把资料上传、题目导入、检索和历史记录集中在 `MaterialImport.vue`，后端依赖本地 PDF 文本提取、固定字符切片和关键词打分。它不能处理扫描件语义、向量召回、知识关系，也无法让资源中心、题库、知识图谱、学习路径和 AI 辅导共享统一的文档来源。

本次重构停止扩展旧工作流，建立独立、可恢复、可追溯的讯飞知识处理流水线。旧表与旧数据保留，不做破坏性删除；新页面和新接口不再向旧资料工作流写入数据。

## 目标

- 用户可上传 `pdf`、`doc`、`docx`、`ppt`、`pptx`、`txt`、`md`、`xls`、`xlsx`、`csv` 和常见图片。
- 充分使用星火知识库 API 的上传、自动 OCR、总结、切分、向量化、分块、混合检索、重排、文档问答和远端删除能力。
- 使用 Spark X2 对文档进行结构化教学分析，生成学习资料、练习题和知识图谱。
- 生成结果直接进入现有资源中心、练习中心、知识图谱、学习路径和 AI 辅导。
- 所有内容保留文档、分块和讯飞文件 ID 级别的引用来源。
- 处理任务可查看进度、失败原因和用量，可从失败阶段安全重试。
- 密钥只从 `backend/.env` 读取，接口和日志不得返回密钥。

## 非目标

- 不训练或微调模型。
- 不引入 Celery、Redis、外部向量数据库或新的独立部署服务。
- 不迁移或删除旧 `course_materials`、`knowledge_chunks` 和 `import_records` 数据。
- 不在第一版提供浏览器录入或修改密钥的功能。
- 不为每次打开页面重新生成资料或图谱。

## 讯飞能力分工

### 星火知识库 API

- 为每个用户和科目维护一个远端知识库。
- 文件上传使用 `parseType=AUTO`、`needSummary=true` 和分步处理。
- 轮询文件状态；部署环境后续可启用带签名校验的回调。
- 获取总结、切分内容并发起向量化。
- 检索使用向量检索、全文检索和重排组合。
- 文档内即时问答使用知识库 SSE 问答接口。
- 删除本地文档时同步删除远端文件或解除知识库关联。

### Spark X2

- 模型为 `spark-x`，通过 X2 HTTP 接口调用。
- 普通抽取任务关闭深度思考并限制输出长度。
- 知识关系、学习路径建议和最终图谱使用自动或开启深度思考。
- 结构化任务使用 Function Call 约束输出 schema，不依赖从自由文本中猜测 JSON。
- 每次调用记录输入、输出和总 token，不保存密钥或完整敏感请求。

## 总体架构

```text
KnowledgeWorkspace.vue
  -> /api/knowledge/documents
  -> KnowledgePipeline
       -> XfyunChatDocClient
       -> XfyunSparkClient
       -> KnowledgeRepository
       -> IntegrationPublisher

IntegrationPublisher
  -> GeneratedResource / ResourceHub
  -> Question / PracticeCenter
  -> KnowledgeNode + KnowledgeEdge / KnowledgeGraph
  -> KnowledgeRetriever / AITutor + LearningPath
```

后端新增独立 `backend/knowledge/` 包，外部 API、任务编排、持久化和下游发布分开。`main.py` 只负责装配路由和应用生命周期，不承载流水线实现。

## 核心组件

### `XfyunSettings`

从环境变量读取并校验：

- `XFYUN_CHATDOC_APP_ID`
- `XFYUN_CHATDOC_SECRET`
- `XFYUN_CHATDOC_BASE_URL`
- `XFYUN_SPARK_API_PASSWORD`
- `XFYUN_SPARK_BASE_URL`
- `XFYUN_SPARK_MODEL`

状态接口只返回各能力是否配置、模型名和连通状态。

### `XfyunChatDocClient`

负责签名、超时、重试、文件上传、状态查询、总结、切分、向量化、分块、知识库管理、混合检索、SSE 问答和删除。客户端把讯飞错误码转换为稳定的领域异常。

### `XfyunSparkClient`

负责 X2 非流式结构化生成和流式问答，支持思考模式、Function Call、最大输出限制和用量提取。它取代当前硬编码的 Moonshot 客户端，现有 Agent 继续通过统一 AI 客户端接口调用。

### `KnowledgePipeline`

负责幂等执行状态机、阶段重试、并发限制和恢复未完成任务。每个阶段只产生一种明确结果，避免页面、路由或 Agent 直接编排外部 API。

### `KnowledgeRetriever`

统一替换现有关键词检索。它按用户、科目、文档和阶段构造讯飞混合检索请求，返回标准引用对象。AI 辅导、资源生成和路径规划不直接依赖讯飞响应格式。

### `IntegrationPublisher`

以事务方式发布生成结果：讲义和导图进入资源中心；练习题进入题库；节点和关系进入知识图谱；文档概要和知识点可作为路径规划上下文。重复执行使用来源键去重。

## 数据模型

### `knowledge_repositories`

- 用户 ID、科目、讯飞 repo ID、状态、创建和更新时间。
- 用户与科目组合唯一。

### `knowledge_documents`

- 用户 ID、repository ID、讯飞 file ID、文件哈希、原文件名、标题、科目、格式和大小。
- 处理状态、摘要、难度、学习目标、标签、错误信息和 token 用量。
- 用户、科目和文件哈希组合用于幂等上传。

### `knowledge_jobs`

- 文档 ID、当前阶段、进度、状态、尝试次数、可重试标记、错误码和错误摘要。
- 阶段检查点、启动、完成和更新时间。

### `knowledge_document_chunks`

- 新工作流使用独立新表，不复用旧 `knowledge_chunks` 表语义。
- 文档 ID、讯飞分块索引、正文、章节、摘要、知识点、关键词和顺序。
- 记录远端分块身份，便于引用和删除。

### `knowledge_nodes` 与 `knowledge_edges`

- 节点保存概念名、类型、解释、难度、重要度和来源分块。
- 边保存先修、包含、相关、对比、应用等关系及置信度。
- 文档内节点用规范化名称去重；跨文档聚合保留各自来源。

### 现有表扩展

- `generated_resources` 增加来源文档和来源知识点字段，继续使用现有 citations 和 workflow ID。
- `questions` 增加可空的拥有者用户和来源文档字段；系统公共题保持为空。
- 现有接口保持兼容，新增字段均为可空字段。

## 处理状态机

```text
queued
  -> uploading
  -> parsing
  -> summarizing
  -> chunking
  -> vectorizing
  -> analyzing
  -> generating_resources
  -> generating_graph
  -> publishing
  -> ready
```

讯飞状态映射到本地状态，但本地状态不暴露讯飞实现细节。任何阶段可进入 `failed`；重试从最后成功检查点继续。服务启动时扫描 `running` 和可重试 `failed` 任务并恢复，不重新上传已有 file ID。

## 文档处理流程

1. 前端校验格式和 20 MB 上限后上传到后端。
2. 后端计算 SHA-256；重复文件返回现有文档和任务。
3. 获取或创建用户科目对应的讯飞知识库。
4. 上传文件并保存 file ID，轮询直到完成解析和切分。
5. 读取讯飞摘要与分块，必要时调用自定义切分并重新向量化。
6. Spark X2 从摘要和代表性分块生成文档教学分析。
7. Spark X2 生成讲义、练习题和图谱结构；每类结果独立保存检查点。
8. 发布到现有业务表并标记文档 `ready`。
9. 页面通过轮询任务接口显示进度；未来可平滑改成 SSE 推送。

## 检索与下游衔接

- AI 辅导：问题先进入混合检索，命中片段与引用交给 TutoringAgent，回答展示来源。
- 资源中心：自动生成结果直接出现；再次生成时复用同一检索器和引用格式。
- 练习中心：文档生成题只对上传用户可见，公共题逻辑保持不变。
- 知识图谱：页面读取后端节点和边，不再只根据前端路径临时拼图；掌握度继续叠加练习数据。
- 学习路径：PathAgent 接收文档概要、知识点和先修关系，不接收整份原文。
- 工具页文档问答：使用 ChatDoc SSE 直接限定在所选文档或知识库内回答。

## 后端接口

- `GET /api/integrations/xfyun/status`
- `POST /api/integrations/xfyun/check`
- `POST /api/knowledge/documents`
- `GET /api/knowledge/users/{user_id}/documents`
- `GET /api/knowledge/documents/detail/{document_id}`
- `DELETE /api/knowledge/documents/{document_id}`
- `GET /api/knowledge/jobs/{job_id}`
- `POST /api/knowledge/jobs/{job_id}/retry`
- `POST /api/knowledge/search`
- `POST /api/knowledge/chat/stream`
- `GET /api/knowledge/users/{user_id}/graph`
- `POST /api/knowledge/documents/{document_id}/regenerate`

所有用户资源接口都校验用户归属。密钥状态接口不返回凭据、凭据长度或可用于推断凭据的内容。

## 前端设计

`ResourceManager.vue` 改为加载新的 `KnowledgeWorkspace.vue`。旧 `MaterialImport.vue` 退出路由，不再继续扩展。

页面包含：

- 上传区：文件、科目、可选标题和处理策略。
- 任务区：实时阶段、进度、失败原因、重试和 token 用量。
- 文档库：摘要、知识点数量、资源数量、图谱节点数量和处理状态。
- 文档详情：概要、分块、生成资源、练习题、图谱和引用。
- 文档问答：只围绕选中文档或科目知识库提问。

资源中心、练习中心和知识图谱沿用现有视觉壳层，只更换数据来源和导航联动。

## 错误处理与成本控制

- 外部请求超时采用指数退避，最多三次；鉴权和配额错误不盲目重试。
- 后端知识任务并发上限为 2，单文档内按阶段串行。
- X2 普通抽取使用 `thinking=disabled`，复杂图谱使用 `auto`。
- 每个生成调用设置明确 `max_tokens`，记录 `usage.total_tokens`。
- 文件哈希、Prompt 版本和任务产物共同构成缓存键。
- 连通失败不会回退到旧本地关键词工作流，页面明确显示服务不可用。
- 删除先标记本地 `deleting`，远端成功后事务删除本地产物；远端失败可重试。
- 日志过滤 Authorization、secret、signature、文件原文和用户隐私内容。

## 安全与配置

- `backend/.env` 已被 Git 忽略；仓库只提交 `.env.example`。
- 删除当前源码中的硬编码 Moonshot Key，并要求从环境变量读取所有模型凭据。
- 状态接口只返回布尔配置状态、模型名和脱敏的最近检查结果。
- 上传文件只保留处理所需内容；删除文档时同步清理远端文件、本地缓存和派生产物。

## 测试策略

- 单元测试：讯飞签名、错误映射、状态转换、幂等键、结构化响应校验、发布去重和用户隔离。
- 流水线测试：使用 Fake ChatDoc/Spark 客户端执行成功、超时、配额不足、解析失败和阶段恢复。
- API 测试：上传、进度、重试、详情、搜索、删除和图谱接口。
- 前端测试：任务状态映射、上传校验、错误恢复和下游导航。
- Live smoke test：仅显式设置开关时调用真实讯飞 API，使用小文件并报告 token；普通测试不消耗额度。
- 完整验证：后端测试、前端 Node 测试、根测试和 Vite 生产构建。

## 迁移与发布

1. 新增表和可空字段，不删除旧表。
2. 新增讯飞客户端、任务编排和测试，先保持旧页面可用。
3. 接通资源、题库、图谱、辅导和路径后切换 `/resources/manage`。
4. 隐藏旧上传入口并保留旧数据只读。
5. 实际上传固定小文档完成端到端验收。
6. 稳定后再决定是否编写旧资料迁移工具。

## 验收标准

- 真实 PDF 或 DOCX 上传后可看到完整阶段进度，并在服务重启后继续处理。
- 扫描 PDF 可通过 AUTO/OCR 路径完成解析。
- 文档完成后，资源中心出现引用该文档的讲义，练习中心出现用户私有题目。
- 知识图谱展示后端节点、关系和来源，点击节点能进入辅导、资源或练习。
- AI 辅导能通过讯飞混合检索引用上传资料，并展示来源片段。
- 重复上传不会产生重复远端文件、资源、题目或图谱。
- 删除文档会清理远端文件及本地派生内容，不影响其他用户和公共题。
- 所有自动化测试和前端生产构建通过；真实 smoke test 显示成功错误码与 token 用量。
