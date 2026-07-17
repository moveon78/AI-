# 智能刷题学习平台

一个基于Vue 3和Python FastAPI的智能学习平台，统一接入科大讯飞 Spark X2 与 ChatDoc，提供AI驱动的答案解析和个性化学习推荐。

详细功能说明见：`项目功能详解.md`

## 功能特点

### 核心功能
- **用户系统**：注册、登录、个人信息管理
- **题库管理**：多科目、多难度、多题型的题库系统
- **智能练习**：实时答题、计时、自动判分
- **AI分析**：每道题提交后获得AI详细分析和讲解
- **学习进度**：实时跟踪各科目学习情况和正确率
- **个性化推荐**：基于学习数据的AI智能推荐
- **知识图谱**：按课程/专题生成 3D 知识球体，显示知识点与掌握状态
- **资源与路径联动**：支持从推荐页、知识图谱节点直接生成专属学习资源和学习路径，并把生成结果回写到图谱节点状态；命中阶段可一键定位到路径中的具体阶段，还会显示最近一次沉淀记录
- **练习历史**：完整的答题记录和回顾

### 技术特点
- 前端：Vue 3 + Element Plus + Vue Router
- 后端：Python FastAPI + SQLAlchemy + SQLite
- AI集成：科大讯飞 Spark X2 API 与 ChatDoc 文档知识库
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

## 数据库

使用SQLite数据库，包含以下表：
- users - 用户表
- questions - 题目表
- practice_records - 练习记录表
- learning_progress - 学习进度表

## AI集成

本项目统一集成科大讯飞 Spark X2 与 ChatDoc，提供：
- 答题后的智能分析和讲解
- 基于学习数据的个性化推荐
- 题目的详细解析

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

可以在 `backend/ai_service.py` 中修改AI提示词，以获得不同风格的分析和推荐。

## 注意事项

1. 本项目使用的AI API密钥已内置，仅供演示使用
2. 生产环境请使用环境变量管理敏感信息
3. 建议使用HTTPS部署以保护用户数据
4. 定期备份数据库文件

## 许可证

MIT License

## 联系方式

如有问题或建议，欢迎提Issue或PR。
