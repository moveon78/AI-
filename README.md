# 智能学习平台

一个基于 `Vue 3 + FastAPI + SQLite + 大模型` 的多身份智能学习平台。当前系统已从单一学生刷题平台扩展为三类工作台：

- 本科生学习工作台
- 研究生论文与专业研究平台
- 教师备课与教学资料生成平台

详细功能说明见：[项目功能详解.md](</E:/desktop_alternative/software/项目功能详解.md>)。

## 当前功能概览

### 本科生端

- 题库练习、做题历史、学习进度
- AI 推荐、AI 学情诊断、AI 辅导
- 资源中心、学习路径、知识图谱、学习评估
- 课程资料导入与知识库检索

### 研究生端

- 研究生首页与研究资源中心
- 论文选题助手
- 开题报告辅助
- 论文结构生成
- 论文表达优化
- 文献速读摘要
- 专业知识图谱、研究学习路径、研究能力评估

### 教师端

- 教师备课首页
- 备课资料生成
- 教案草稿生成
- 课堂导入设计
- 知识点讲解稿
- 随堂练习生成
- 课堂提问生成
- 板书结构生成
- 我的教学资料、课程图谱、教学路径参考

## 新增的重要交互

- 新增三身份开始页 `/start`
- 三端左侧导航支持滚动
- 教师端已补齐登录链路
- 研究生端与教师端新增的生成页都复用了现有资源生成与资源保存能力
- 研究生与教师端当前都不新增复杂独立数据库表，统一复用 `generated_resources`

## 快速开始

### 前置要求

- Python 3.8+
- Node.js 16+
- npm

### 启动后端

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

### 启动前端

```bash
cd frontend
npm install
npm run dev
```

## 访问地址

- 前端：`http://localhost:5173`
- 后端：`http://localhost:8000`
- API 文档：`http://localhost:8000/docs`

## 主要入口

### 通用

- `/start`：三身份入口页
- `/login`：登录注册页

### 本科生

- `/home`
- `/questions`
- `/learning-path`
- `/knowledge-graph`
- `/resources`

### 研究生

- `/graduate/dashboard`
- `/graduate/paper-assistant`
- `/graduate/topic-assistant`
- `/graduate/proposal-assistant`
- `/graduate/structure-generator`
- `/graduate/writing-optimizer`
- `/graduate/literature-summary`

### 教师

- `/teacher/dashboard`
- `/teacher/prep-materials`
- `/teacher/lesson-draft`
- `/teacher/class-intro`
- `/teacher/knowledge-explanation`
- `/teacher/in-class-exercises`
- `/teacher/class-questions`
- `/teacher/blackboard-structure`

## 当前技术栈

- 前端：Vue 3 + Element Plus + Vue Router
- 后端：FastAPI + SQLAlchemy + SQLite
- AI：大模型生成能力

## 当前复用关系

- 研究生论文辅助页：复用现有 `generateResource`
- 教师备课生成页：复用现有 `generateResource`
- 教师与研究生历史记录：复用 `getUserResources` / `getResourceDetail`
- 随堂练习页当前先走统一资源生成链路，后续可进一步切换为题目生成专用链路

## 说明

- 教师端当前不包含学生管理、班级管理、成绩管理、作业批改等后台能力
- 研究生端当前不包含复杂 PDF 上传、文献管理、引用管理工作流
- 后续所有新增用户可见功能，请同步维护 [项目功能详解.md](</E:/desktop_alternative/software/项目功能详解.md>)
