# 智能刷题学习平台 - 快速访问指南

## 系统已成功启动！

### 访问地址

**前端页面（主要访问地址）：**
- 本地访问: http://localhost:5173
- 公网访问: http://118.190.207.62:5173

**后端API：**
- 本地访问: http://localhost:8000
- 公网访问: http://118.190.207.62:8000
- API文档: http://118.190.207.62:8000/docs

### 快速开始

1. 打开浏览器访问: **http://118.190.207.62:5173**

2. 注册新账号：
   - 点击"注册"标签
   - 输入用户名、邮箱和密码
   - 点击注册按钮

3. 登录系统：
   - 使用刚注册的用户名和密码登录

4. 开始使用：
   - 首页：查看学习统计和快速开始
   - 题库：浏览所有题目，按科目和难度筛选
   - 练习：开始答题，获得AI实时分析
   - 历史：查看所有练习记录
   - 进度：查看各科目学习进度
   - AI推荐：获取个性化学习建议

### 系统特色功能

1. **AI智能分析**
   - 每道题提交后立即获得AI详细分析
   - 包含答案解析、知识点讲解、解题技巧

2. **个性化推荐**
   - 基于学习数据的AI智能推荐
   - 识别薄弱知识点
   - 提供针对性学习建议

3. **学习进度跟踪**
   - 实时统计各科目正确率
   - 可视化学习进度
   - 历史记录完整保存

### 示例题目

系统已预置以下科目的题目：
- Python编程
- 数学
- 英语
- 物理
- 化学

### 技术栈

- 前端：Vue 3 + Element Plus
- 后端：Python FastAPI
- AI：讯飞 Spark Lite（默认生成）/ X2（可选）+ 讯飞 ChatDoc（文档解析、向量检索与问答）
- 数据库：SQLite

### 服务管理

查看后端日志：
```bash
tail -f /root/test2/smart-learning-platform/backend/backend.log
```

查看前端日志：
```bash
tail -f /root/test2/smart-learning-platform/frontend/frontend.log
```

停止服务：
```bash
# 查找进程
ps aux | grep uvicorn
ps aux | grep vite

# 停止进程
kill <PID>
```

重启服务：
```bash
cd /root/test2/smart-learning-platform
./start.sh
```

### 注意事项

1. 确保服务器防火墙开放了5173和8000端口
2. 首次使用需要注册账号
3. AI分析功能需要网络连接到月之暗面API
4. 数据库文件位于: backend/learning_platform.db

### 问题排查

如果无法访问，请检查：
1. 服务是否正常运行: `ps aux | grep uvicorn`
2. 端口是否被占用: `netstat -tlnp | grep 5173`
3. 防火墙设置: `firewall-cmd --list-ports`

---

**祝您学习愉快！**
