# 智能刷题学习平台

一个基于 Vue 3 和 Python FastAPI 的智能学习平台，集成讯飞星火 X2 与星火知识库，提供资料解析、知识检索、学习资源、知识图谱、答案解析和个性化学习推荐。

> 当前工作区的近期改造、未提交代码、验证结果和提交建议见：[README_RECENT_CHANGES.md](./README_RECENT_CHANGES.md)

详细功能说明见：`项目功能详解.md`

## 功能特点

### 核心功能
- **用户系统**：注册、登录、个人信息管理
- **题库管理**：多科目、多难度、多题型的题库系统
- **智能练习**：实时答题、计时、自动判分
- **AI分析**：每道题提交后获得AI详细分析和讲解
- **学习进度**：实时跟踪各科目学习情况和正确率
- **阶段掌握证据链**：通过阶段诊断、讲义出门题、阶段测验和延迟复测区分“已阅读、已理解、初步掌握、稳定掌握”，阅读百分比不会直接完成阶段
- **个性化推荐**：基于学习数据的AI智能推荐
- **知识图谱**：按课程/专题生成 3D 知识球体，显示知识点与掌握状态
- **资源与路径联动**：支持从推荐页、知识图谱节点直接生成专属学习资源和学习路径，并把生成结果回写到图谱节点状态；命中阶段可一键定位到路径中的具体阶段，还会显示最近一次沉淀记录
- **练习历史**：完整的答题记录和回顾

### 技术特点
- 前端：Vue 3 + Element Plus + Vue Router
- 后端：Python FastAPI + SQLAlchemy + SQLite
- AI 集成：讯飞星火知识库 ChatDoc API + Spark Lite / Spark X2-Flash 智能混合 HTTP API（保留 X2 手动档）
- 响应式设计，支持多设备访问

## 快速开始

### 前置要求
- Python 3.8+
- Node.js 16+
- npm 或 yarn

### 一键启动

```bash
cd smart-learning-platform
chmod +x start.sh
./start.sh
```

### 手动启动

#### 启动后端
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

#### 启动前端
```bash
cd frontend
npm install
npm run dev
```

## 访问地址

- **前端页面**: http://localhost:5173
- **后端API**: http://localhost:8000
- **API文档**: http://localhost:8000/docs

如果在服务器上部署，请使用服务器IP地址访问：
- 前端: http://YOUR_SERVER_IP:5173
- 后端: http://YOUR_SERVER_IP:8000

## 使用说明

1. **注册账号**：首次使用需要注册账号
2. **浏览题库**：查看各科目题目，可按科目和难度筛选
3. **开始练习**：选择题目开始答题，系统会计时
4. **提交答案**：提交后立即获得AI智能分析
5. **查看进度**：在学习进度页面查看各科目掌握情况
6. **获取推荐**：在AI推荐页面获取个性化学习建议
7. **查看知识图谱**：在知识图谱页面查看课程节点、知识点和掌握状态
8. **联动生成资源/路径**：可从知识图谱节点一键跳转并生成对应资源或专项路径

### 阶段学习与掌握判定

- 每阶段包含 2–4 个稳定知识目标，并显式标记关键前置目标。
- 阶段诊断为每个目标提供概念题和应用题；两题全对且信心为中或高时，可跳过对应讲义。
- 未通过诊断的目标按需生成讲义。讲义阅读到 100% 只记录为“已阅读”，通过 3 道出门题中的至少 2 道后才记录为“已理解”。
- 出门题首次失败会更换题组复测；再次失败会生成补救讲义，每阶段最多自动补充两份。
- 阶段测验为 8–12 题，总正确率至少 80%，关键目标至少答对 2/3。通过后记为“初步掌握”。
- 得分 80%–89% 的阶段在 3 天后复测，90% 及以上在 7 天后复测；3–5 道延迟复测通过后升级为“稳定掌握”。
- 所有掌握判断均由后端评分。题目显式绑定路径、阶段和知识目标，提交前不向前端返回正确答案。

## 项目结构

```
smart-learning-platform/
├── backend/                 # 后端代码
│   ├── main.py             # FastAPI主应用
│   ├── database.py         # 数据库模型
│   ├── schemas.py          # Pydantic模型
│   ├── ai_service.py       # AI服务集成
│   └── requirements.txt    # Python依赖
├── frontend/               # 前端代码
│   ├── src/
│   │   ├── views/         # 页面组件
│   │   ├── router/        # 路由配置
│   │   ├── api.js         # API接口
│   │   ├── App.vue        # 根组件
│   │   └── main.js        # 入口文件
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── start.sh               # 启动脚本
└── README.md             # 说明文档
```

## API接口

### 用户相关
- POST /api/register - 用户注册
- POST /api/login - 用户登录
- GET /api/users/{user_id} - 获取用户信息

### 题目相关
- GET /api/questions - 获取题目列表
- GET /api/questions/{id} - 获取单个题目
- GET /api/questions/{id}/full - 获取题目完整信息（含答案）
- GET /api/subjects - 获取所有科目

### 练习相关
- POST /api/practice/submit - 提交答案
- GET /api/practice/history/{user_id} - 获取练习历史
- GET /api/practice/statistics/{user_id} - 获取练习统计

### AI功能
- POST /api/recommendations/{user_id} - 获取AI学习推荐
- GET /api/explain/{question_id} - 获取题目AI讲解

### 阶段掌握相关
- GET /api/path/{path_id}/stage/{stage_index}/progress - 获取知识目标状态、证据、软门槛和下一步行动
- POST /api/path/{path_id}/stage/{stage_index}/assessment/start - 开始诊断、出门题、阶段测验或延迟复测
- POST /api/assessment/{attempt_id}/submit - 幂等提交测验并由后端评分
- GET /api/reviews/due - 查询已到期的延迟复测

## 数据库

使用SQLite数据库，包含以下表：
- users - 用户表
- questions - 题目表
- practice_records - 练习记录表
- learning_progress - 学习进度表
- stage_objectives / stage_resource_bindings / stage_question_bindings - 阶段知识目标及显式资源、题目绑定
- stage_assessment_attempts / stage_assessment_answers - 测验尝试及逐题证据
- objective_mastery - 各知识目标的掌握状态、证据与复测时间

## AI集成

项目将两类讯飞能力分工使用：

- 星火知识库 ChatDoc：上传、AUTO/TEXT/OCR 解析、摘要、分段、向量化、混合检索、引用和文档问答。
- Spark Lite：用户画像、常规规划、路径骨架和低风险结构化任务，优先控制调用成本。
- Spark X2：讲义事实骨架、题目与掌握度测验、答案解析、数学/证明/代码纠错、复杂知识图谱和深度事实复核。
- 智能混合（推荐）：后端按任务风险自动选择一次合适的模型；轻量整理使用 Lite，事实与复杂结构任务使用 X2-Flash，并在瞬时失败时相互降级重试；X2 仍可手动选择。

Lite 适配会自动折叠其不支持的 `system` 角色、按约 8K 输入预算压缩长上下文、按 4K 输出预算限制批量产物，并为结构契约校验、单并发排队、有限重试、空响应、SSE 心跳和断流错误提供统一处理。

### 讯飞配置

复制 `backend/.env.example` 为 `backend/.env`，只填写本地密钥文件，禁止将真实值提交到 Git：

```dotenv
XFYUN_CHATDOC_APP_ID=
XFYUN_CHATDOC_SECRET=
XFYUN_CHATDOC_BASE_URL=https://chatdoc.xfyun.cn
XFYUN_SPARK_LITE_API_PASSWORD=
XFYUN_SPARK_LITE_BASE_URL=https://spark-api-open.xf-yun.com/v1
XFYUN_SPARK_DEFAULT_MODEL=lite

# X2-Flash 默认关闭；填写专用密码，或显式允许复用 X2 密码
XFYUN_SPARK_X2_FLASH_API_PASSWORD=
XFYUN_SPARK_X2_FLASH_ENABLED=false
XFYUN_SPARK_X2_FLASH_BASE_URL=https://spark-api-open.xf-yun.com/agent/v1

# 智能混合推荐配置；事实密集和高风险任务会自动使用 X2
XFYUN_SPARK_API_PASSWORD=
XFYUN_SPARK_BASE_URL=https://spark-api-open.xf-yun.com/x2
```

启动后可通过 `GET /api/integrations/xfyun/status` 查看两类能力是否配置完成。该接口只返回布尔状态与模型名，不会返回凭据。

### 知识工坊处理规则

- 格式：TXT、Markdown、DOC/DOCX、PDF、XLS/XLSX、CSV、JPG/JPEG、PNG、BMP、PPT/PPTX。
- 导入：无需预选科目，最多可一次选择 10 份文件；每份资料独立上传和处理，单个失败不阻断同批其他文件。
- 分类：Spark 根据解析后的正文、章节、术语和题型识别科目，文件名只作为弱提示。置信度不低于 82% 且领先第二候选至少 15% 时自动归类，否则暂停在“待确认科目”。
- 新科目：已有科目会复用稳定分类码和别名；列表外科目确认后自动创建确定性的 `subject_<hash>` 分类码，同名和常见别名不会重复建类。
- 调整：待确认资料可直接选择候选或输入新科目；已完成资料也能修改科目，远端 ChatDoc 先加入新知识库、再移出旧知识库，失败时保留原归属。
- 限制：单文件不超过 20MB；ChatDoc 官方限制同时要求不超过 100 万字符。
- 并发：后台固定两个知识处理 worker；Lite 模型请求在共享适配器中单并发排队，避免触发 `10007/11202/11203`，短暂网络或流控错误最多自动重试三次。
- 模型能力：Lite 不发送深度思考、Function Call 或原生 system 角色；结构化任务使用官方 JSON 模式并在字段/类型不合格时自动修复重试。
- 删除：先删除讯飞远端文件与向量，成功后才软删除本地记录；远端失败时本地数据保持不变。
- 计量：ChatDoc 文档页数/解析用量与 Spark token 是两套独立额度；页面只展示 Spark token 累计。

科目目录可通过 `GET /api/knowledge/subject-categories` 查询；待确认资料使用 `POST /api/knowledge/documents/{document_id}/confirm-subject`，已完成资料使用 `PATCH /api/knowledge/documents/{document_id}/subject` 调整归属。

正常测试不会调用真实接口。需要主动消耗极少量额度验证时，在 `backend` 目录运行：

```powershell
$env:RUN_XFYUN_LIVE='1'
python -m pytest tests/test_xfyun_live.py -q -s
Remove-Item Env:RUN_XFYUN_LIVE
```

## 开发说明

### 添加新题目

可以通过API或直接在数据库中添加题目：

```python
# 示例：通过API添加题目
POST /api/questions
{
  "title": "题目标题",
  "content": "题目内容",
  "question_type": "single_choice",
  "difficulty": "medium",
  "subject": "数学",
  "options": "[\"A. 选项1\", \"B. 选项2\"]",
  "correct_answer": "A",
  "explanation": "答案解析"
}
```

### 自定义AI提示词

可以在 `backend/ai_service.py` 和 `backend/knowledge/pipeline.py` 中调整教育提示词与结构化输出 schema。

## 注意事项

1. 项目不内置任何 AI 密钥，统一从 `backend/.env` 或部署环境变量读取
2. 生产环境必须使用密钥管理服务或受控环境变量管理敏感信息
3. 建议使用HTTPS部署以保护用户数据
4. 定期备份数据库文件

## 许可证

MIT License

## 联系方式

如有问题或建议，欢迎提Issue或PR。
