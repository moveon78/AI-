# 智能学习平台 - 快速访问指南

## 当前访问地址

### 本地

- 前端：`http://localhost:5173`
- 后端：`http://localhost:8000`
- API 文档：`http://localhost:8000/docs`

### 公网

- 前端：`http://118.190.207.62:5173`
- 后端：`http://118.190.207.62:8000`
- API 文档：`http://118.190.207.62:8000/docs`

## 当前进入方式

### 1. 统一入口

先访问：

- `http://localhost:5173/start`

该页面支持选择三类平台身份：

- 本科生学习工作台
- 研究生论文与专业研究平台
- 教师备课与教学资料生成平台

### 2. 登录逻辑

- 本科生：未登录会先进入登录/引导，再进入 `/home`
- 研究生：未登录会先进入登录/引导，再进入 `/graduate/dashboard`
- 教师：未登录会先进入教师登录，再进入 `/teacher/dashboard`

说明：

- 教师端不经过学生引导页
- 直接访问三端工作台路由时，若未登录，也会被自动重定向到登录页

## 当前推荐访问顺序

### 本科生体验

1. 进入 `/start`
2. 选择“本科生学习工作台”
3. 登录或注册
4. 进入 `/home`
5. 继续体验题库、学习路径、知识图谱、资源中心、AI 辅导

### 研究生体验

1. 进入 `/start`
2. 选择“研究生专业学习工作台”
3. 登录或注册
4. 进入 `/graduate/dashboard`
5. 从“论文辅助”进入以下页面：
   - `/graduate/topic-assistant`
   - `/graduate/proposal-assistant`
   - `/graduate/structure-generator`
   - `/graduate/writing-optimizer`
   - `/graduate/literature-summary`

### 教师体验

1. 进入 `/start`
2. 选择“教师备课与教学资料生成平台”
3. 登录或注册
4. 进入 `/teacher/dashboard`
5. 从首页进入以下页面：
   - `/teacher/prep-materials`
   - `/teacher/lesson-draft`
   - `/teacher/class-intro`
   - `/teacher/knowledge-explanation`
   - `/teacher/in-class-exercises`
   - `/teacher/class-questions`
   - `/teacher/blackboard-structure`

## 当前功能亮点

### 本科生端

- 题库练习、做题历史、学习进度
- AI 推荐、AI 学情诊断、AI 辅导
- 资源中心、学习路径、知识图谱、学习评估

### 研究生端

- 论文选题助手
- 开题报告辅助
- 论文结构生成
- 论文表达优化
- 文献速读摘要
- 研究资源沉淀

### 教师端

- 备课资料生成
- 教案草稿生成
- 课堂导入设计
- 知识点讲解稿
- 随堂练习生成
- 课堂提问生成
- 板书结构生成
- 我的教学资料

## 当前交互说明

- 三端左侧导航支持滚动，可访问底部菜单
- 研究生端“论文辅助”总入口已优化为功能卡片式展示
- 研究生端与教师端的生成页均采用三栏布局：
  - 左侧输入区
  - 中间结果区
  - 右侧保存与历史区

## 说明文档

完整功能说明请查看：

- [项目功能详解.md](</E:/desktop_alternative/software/项目功能详解.md>)

## 注意事项

- 教师端当前不包含学生管理、班级管理、成绩管理、作业批改功能
- 研究生端当前不包含复杂 PDF 上传、文献管理、引用管理能力
- 教师端与研究生端新增生成功能均复用了现有资源生成与保存能力，没有新增独立复杂表结构
