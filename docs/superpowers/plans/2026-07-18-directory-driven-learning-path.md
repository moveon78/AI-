# 目录驱动学习路径 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (- [ ]) syntax for tracking.

**Goal:** 为每个自建题库目录提供独立、可编辑且由真实练习进度驱动的学习路径，同时让父目录只展示递归汇总大纲。

**Architecture:** 在现有 LearningPath 上增加目录归属字段，阶段和任务继续保存在兼容旧数据的 JSON 中。后端从当前目录的真实题目、练习、错题、复盘和已有学情诊断构造快照；Spark 仅产生未完成阶段建议，服务端计算进度并保护已完成阶段。前端以目录选择和纵向时间线展示子目录路线，父目录只展示子目录汇总。

**Tech Stack:** Vue 3、Element Plus、FastAPI、SQLAlchemy、SQLite、现有讯飞 Spark X2 ai_client、Python unittest、Node node:test。

---

## 文件结构

- 修改：backend/database.py — learning_paths.question_bank_id 模型字段与 SQLite 轻量迁移。
- 创建：backend/learning_path_service.py — 目录权限、递归汇总、路径快照、阶段规范化及已完成阶段保护。
- 修改：backend/main.py — 目录路径 CRUD/重新评估 API，复用服务层和现有 Spark 客户端。
- 修改：backend/agents/path_agent.py — 请求严格 JSON 阶段/任务建议，接收目录数据快照。
- 创建：backend/tests/test_directory_learning_path.py — 用户隔离、父目录汇总、重新评估和任务编辑回归测试。
- 修改：frontend/src/api.js — 路径目录参数、任务/阶段编辑请求与扩展的响应规范化。
- 修改：frontend/src/views/LearningPath.vue — 低干扰目录路线界面、父目录大纲、折叠详情与任务操作。
- 创建：frontend/tests/learning-path-directory.test.mjs — 页面与 API 静态回归契约。

### Task 1: 数据模型与目录范围服务

**Files:**
- Modify: backend/database.py:388-403, _run_lightweight_migrations
- Create: backend/learning_path_service.py
- Test: backend/tests/test_directory_learning_path.py

- [ ] **Step 1: Write the failing test**

~~~python
def test_parent_outline_recursively_sums_descendant_question_progress(self):
    outline = build_directory_outline(self.db, self.user.id, self.parent.id)
    self.assertTrue(outline["is_parent_outline"])
    self.assertEqual(outline["summary"]["question_count"], 2)
    self.assertEqual(outline["summary"]["practiced_count"], 1)

def test_merge_reevaluation_keeps_completed_stage_exactly(self):
    stages = merge_unfinished_stages(
        [{"id": "done", "status": "completed", "name": "已完成", "tasks": []}],
        [{"name": "新的未完成阶段", "tasks": []}],
    )
    self.assertEqual(stages[0]["id"], "done")
    self.assertEqual(stages[1]["status"], "active")
~~~

- [ ] **Step 2: Run test to verify it fails**

Run: python -m unittest backend.tests.test_directory_learning_path -v

Expected: FAIL，提示 learning_path_service 或目标函数尚未定义。

- [ ] **Step 3: Write minimal implementation**

在 LearningPath 中加入：

~~~python
question_bank_id = Column(Integer, ForeignKey("question_banks.id"), nullable=True, index=True)
~~~

在 _run_lightweight_migrations() 中加入：

~~~python
if "learning_paths" in inspector.get_table_names():
    path_columns = {column["name"] for column in inspector.get_columns("learning_paths")}
    with engine.begin() as connection:
        if "question_bank_id" not in path_columns:
            connection.execute(text("ALTER TABLE learning_paths ADD COLUMN question_bank_id INTEGER"))
~~~

创建服务层，最小接口为：

~~~python
def get_owned_directory(db, user_id, directory_id):
    node = db.query(QuestionBank).filter(
        QuestionBank.id == directory_id,
        QuestionBank.user_id == user_id,
        QuestionBank.deleted_at.is_(None),
    ).first()
    if not node:
        raise HTTPException(status_code=404, detail="题库目录不存在或无权访问")
    return node

def merge_unfinished_stages(existing_stages, generated_stages):
    completed = [stage for stage in existing_stages if stage.get("status") == "completed"]
    pending = [normalize_stage(stage, index + len(completed) + 1) for index, stage in enumerate(generated_stages)]
    if pending:
        pending[0]["status"] = "active"
    return [*completed, *pending]
~~~

build_directory_outline() 递归收集后代 ID，再查询未删除题目和当前用户 PracticeRecord，返回 question_count、practiced_count、accuracy、children 与 is_parent_outline。子目录快照只包含直属题目；父目录只含递归汇总。

- [ ] **Step 4: Run test to verify it passes**

Run: python -m unittest backend.tests.test_directory_learning_path -v

Expected: PASS，父目录统计不包含其他用户题目，已完成阶段保持不变。

- [ ] **Step 5: Commit**

~~~powershell
git add backend/database.py backend/learning_path_service.py backend/tests/test_directory_learning_path.py
git commit -m "feat: add directory scoped learning path service"
~~~

### Task 2: 目录路径生成、读取与编辑接口

**Files:**
- Modify: backend/main.py:430-520, 3150-3250
- Modify: backend/agents/path_agent.py
- Test: backend/tests/test_directory_learning_path.py

- [ ] **Step 1: Write the failing test**

~~~python
def test_plan_path_sends_current_directory_snapshot_to_spark(self):
    main.ai_client.chat = AsyncMock(return_value='{"title":"树路线","stages":[{"name":"遍历","goals":["练习"],"recommended_question_count":6,"tasks":[]}]}')
    result = asyncio.run(main.plan_path(
        {"user_id": self.user.id, "directory_id": self.child.id, "reevaluate": False}, self.db
    ))
    self.assertEqual(result["directory_id"], self.child.id)
    self.assertIn("目录学习数据", main.ai_client.chat.await_args.args[1])

def test_task_mutation_rejects_other_users_path(self):
    with self.assertRaises(HTTPException) as raised:
        main.update_learning_path_task(
            self.path.id, "stage_1", "task_1", {"user_id": self.other.id, "completed": True}, self.db
        )
    self.assertEqual(raised.exception.status_code, 404)
~~~

- [ ] **Step 2: Run test to verify it fails**

Run: python -m unittest backend.tests.test_directory_learning_path.DirectoryLearningPathTests.test_plan_path_sends_current_directory_snapshot_to_spark backend.tests.test_directory_learning_path.DirectoryLearningPathTests.test_task_mutation_rejects_other_users_path -v

Expected: FAIL，接口尚不接受 directory_id 或任务写接口不存在。

- [ ] **Step 3: Write minimal implementation**

扩展 PathAgent 的严格 JSON 阶段字段：

~~~json
{"name":"阶段名称","goals":["核心目标"],"topics":["知识点"],"resources":["资源"],"prerequisites":["前提"],"estimated_hours":1,"recommended_question_count":6,"completion_criteria":{"min_questions":6,"min_accuracy":0.7},"tasks":[{"title":"任务名称","topic":"知识点","target_count":6}]}
~~~

POST /api/path/plan 验证 directory_id，调用 build_directory_snapshot()；reevaluate=true 时调用 merge_unfinished_stages(existing.stages, generated.stages)。增加：

~~~python
@app.get("/api/path/plan/{user_id}")
def get_directory_learning_path(user_id: int, directory_id: int, db: Session = Depends(get_db)):
    return serialize_directory_path_or_outline(db, user_id, directory_id)

@app.patch("/api/path/plan/{path_id}/stages/reorder")
def reorder_learning_path_stages(path_id: int, body: dict, db: Session = Depends(get_db)):
    return persist_reordered_unfinished_stages(db, path_id, body)

@app.post("/api/path/plan/{path_id}/stages/{stage_id}/tasks")
def create_learning_path_task(path_id: int, stage_id: str, body: dict, db: Session = Depends(get_db)):
    return persist_new_task(db, path_id, stage_id, body)

@app.patch("/api/path/plan/{path_id}/stages/{stage_id}/tasks/{task_id}")
def update_learning_path_task(path_id: int, stage_id: str, task_id: str, body: dict, db: Session = Depends(get_db)):
    return persist_task_update(db, path_id, stage_id, task_id, body)

@app.delete("/api/path/plan/{path_id}/stages/{stage_id}/tasks/{task_id}")
def delete_learning_path_task(path_id: int, stage_id: str, task_id: str, user_id: int, db: Session = Depends(get_db)):
    return persist_task_delete(db, path_id, stage_id, task_id, user_id)
~~~

每个写接口先按 path.id + user_id 查询，再更新 JSON 后 db.commit()；阶段重排只重排非 completed 阶段，已完成阶段始终保留在前部。

- [ ] **Step 4: Run test to verify it passes**

Run: python -m unittest backend.tests.test_directory_learning_path backend.tests.test_learning_analytics -v

Expected: PASS，Spark 调用只从现有 ai_client.chat 发起，目录边界与用户隔离均通过。

- [ ] **Step 5: Commit**

~~~powershell
git add backend/main.py backend/agents/path_agent.py backend/tests/test_directory_learning_path.py
git commit -m "feat: add directory learning path APIs"
~~~

### Task 3: 前端 API 与低干扰目录路线页面

**Files:**
- Modify: frontend/src/api.js:58-105, 296-305
- Modify: frontend/src/views/LearningPath.vue
- Create: frontend/tests/learning-path-directory.test.mjs

- [ ] **Step 1: Write the failing test**

~~~javascript
test('学习路径以题库目录为边界，父目录只有汇总，子目录显示时间线', () => {
  const source = readSource('../src/views/LearningPath.vue')
  assert.match(source, /当前题库路径/)
  assert.match(source, /父目录总览/)
  assert.match(source, /继续当前练习/)
  assert.match(source, /展开知识点、资源与完成依据/)
  assert.match(source, /完成条件/)
})

test('学习路径 API 支持目录范围与任务编辑', () => {
  const source = readSource('../src/api.js')
  assert.match(source, /getDirectoryLearningPath/)
  assert.match(source, /reorderLearningPathStages/)
  assert.match(source, /updateLearningPathTask/)
})
~~~

- [ ] **Step 2: Run test to verify it fails**

Run: node --test frontend/tests/learning-path-directory.test.mjs

Expected: FAIL，未找到目录路径文案或 API 方法。

- [ ] **Step 3: Write minimal implementation**

在 api.js 增加：

~~~javascript
getDirectoryLearningPath: async (userId, directoryId) => normalizeLearningPath(
  await api.get('/path/plan/' + userId, { params: { directory_id: directoryId } })
),
reorderLearningPathStages: (pathId, data) => api.patch('/path/plan/' + pathId + '/stages/reorder', data),
createLearningPathTask: (pathId, stageId, data) => api.post('/path/plan/' + pathId + '/stages/' + stageId + '/tasks', data),
updateLearningPathTask: (pathId, stageId, taskId, data) => api.patch('/path/plan/' + pathId + '/stages/' + stageId + '/tasks/' + taskId, data),
deleteLearningPathTask: (pathId, stageId, taskId, userId) => api.delete('/path/plan/' + pathId + '/stages/' + stageId + '/tasks/' + taskId, { params: { user_id: userId } }),
~~~

normalizeLearningStage() 必须保留 id、status、recommended_question_count、completion_criteria、tasks，同时继续支持旧 stage/name/goals 结构。

LearningPath.vue 新增 selectedDirectoryId、directoryPath、isParentOutline。未生成时仅渲染路径、三个目标字段与“生成当前题库路线”；父目录仅渲染子目录紧凑列表；子目录渲染纵向时间线与右侧摘要。资源、知识点、前提使用 el-collapse 默认收起。阶段排序、增删任务、任务完成放入“管理路线”抽屉，不与“继续当前练习”并列。

~~~javascript
function continueCurrentPractice() {
  const task = currentStage.value?.tasks?.find(item => !item.completed)
  router.push({
    path: '/practice-center',
    query: { tab: 'bank', bank_id: selectedDirectoryId.value, topic: task?.topic || '' }
  })
}
~~~

- [ ] **Step 4: Run test to verify it passes**

Run: node --test frontend/tests/learning-path-directory.test.mjs frontend/tests/learning-analytics.test.mjs

Expected: PASS。

- [ ] **Step 5: Build**

Run: npm run build

Expected: Vite build 成功；既有 chunk-size warning 可接受。

- [ ] **Step 6: Commit**

~~~powershell
git add frontend/src/api.js frontend/src/views/LearningPath.vue frontend/tests/learning-path-directory.test.mjs
git commit -m "feat: redesign learning path around question bank progress"
~~~

### Task 4: 全量验证与交付

**Files:**
- Modify: 如验证暴露的最小修复文件
- Test: backend/tests/test_directory_learning_path.py, frontend/tests/learning-path-directory.test.mjs

- [ ] **Step 1: Run backend regressions**

Run: python -m unittest backend.tests.test_directory_learning_path backend.tests.test_learning_analytics backend.tests.test_question_bank_tree backend.tests.test_xfyun_service -v

Expected: PASS；允许既有 Pydantic/UTC 弃用警告，但不得出现断言失败。

- [ ] **Step 2: Run frontend regressions and production build**

Run: node --test frontend/tests/learning-path-directory.test.mjs frontend/tests/learning-analytics.test.mjs frontend/tests/knowledge-question-context.test.mjs; npm run build

Expected: Node 测试全部 PASS，构建完成。

- [ ] **Step 3: Check final diff**

Run: git diff --check; git status --short

Expected: 无空白错误；只包含本功能的预期源码与测试修改。

- [ ] **Step 4: Commit verified follow-up fixes**

~~~powershell
git add backend/database.py backend/learning_path_service.py backend/main.py backend/agents/path_agent.py backend/tests/test_directory_learning_path.py frontend/src/api.js frontend/src/views/LearningPath.vue frontend/tests/learning-path-directory.test.mjs
git commit -m "fix: stabilize directory learning path flow"
~~~

最终报告明确列出：目录范围规则、父/子目录行为、AI 仅调整未完成阶段的保护方式、编辑能力、验证命令和结果。
