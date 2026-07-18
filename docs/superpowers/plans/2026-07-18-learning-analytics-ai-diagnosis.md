# 学习分析 AI 学情诊断 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在现有学习分析页中提供按科目或自建题库路径、按时间范围查看的主趋势图和明细，并生成可保存、可执行的讯飞 Spark 学情诊断。

**Architecture:** 后端新增确定性的学习分析聚合器，所有统计和权限判断在该层完成；诊断接口只把聚合后的数据快照发送到现有 `ai_client.chat()`。诊断结果以独立模型保存，前端在 `LearningAnalytics.vue` 内加载统计、请求诊断并把建议跳转到现有题库/复盘流程。

**Tech Stack:** Vue 3、Element Plus、FastAPI、SQLAlchemy、SQLite、讯飞 Spark X2 (`XFYunService`)。

---

### Task 1: 保存诊断快照并提供确定性聚合

**Files:**
- Modify: `backend/database.py`
- Create: `backend/learning_analytics.py`
- Create: `backend/tests/test_learning_analytics.py`

- [ ] **Step 1: 写入聚合器的失败测试**

```python
def test_analytics_scope_groups_owned_records_by_subject_and_bank_path(db, seeded_user):
    result = build_learning_analytics(db, seeded_user.id, dimension="bank_path", range_key="7d")
    assert result["summary"]["total_practiced"] == 2
    assert result["rows"][0]["path"] == "我的题库 / 算法 / 二叉树"
    assert result["rows"][0]["accuracy"] == 50.0

def test_analytics_never_includes_another_users_record(db, seeded_user, other_user):
    result = build_learning_analytics(db, seeded_user.id, dimension="subject", range_key="all")
    assert result["summary"]["total_practiced"] == 2
    assert all(row["name"] != "其他用户科目" for row in result["rows"])

def test_analytics_marks_fewer_than_five_attempts_as_data_limited(db, seeded_user):
    result = build_learning_analytics(db, seeded_user.id, dimension="subject", range_key="all")
    assert result["data_limited"] is True
```

- [ ] **Step 2: 运行测试并确认失败**

Run: `cd backend; python -m unittest tests.test_learning_analytics -v`

Expected: FAIL because `learning_analytics` and `build_learning_analytics` do not exist.

- [ ] **Step 3: 新增诊断保存模型与迁移**

```python
class LearningDiagnosis(Base):
    __tablename__ = "learning_diagnoses"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    dimension = Column(String, nullable=False)       # subject / bank_path
    range_key = Column(String, nullable=False)       # 7d / 30d / all
    data_snapshot = Column(Text, nullable=False)     # deterministic aggregate JSON
    diagnosis = Column(Text, nullable=False)         # validated AI result JSON
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
```

在 `_run_lightweight_migrations()` 中保留 `Base.metadata.create_all()` 的新表创建能力；不修改已有练习、复盘或题库记录。

- [ ] **Step 4: 实现 `backend/learning_analytics.py`**

导出 `build_learning_analytics(db, user_id, dimension, range_key)`，并执行：

```python
RANGE_STARTS = {"7d": timedelta(days=7), "30d": timedelta(days=30), "all": None}

def build_learning_analytics(db, user_id, dimension="subject", range_key="7d"):
    # 仅查询 PracticeRecord.user_id == user_id，join Question。
    # 仅接受 subject / bank_path 和 7d / 30d / all，非法值抛 ValueError。
    # 按维度生成 rows：name、path、total_practiced、correct_count、accuracy、
    # average_duration_seconds、wrong_count、last_practiced_at、progress。
    # 同时汇总题型表现、知识点/分类错误、复盘统计与按日 trend。
    # custom bank path 通过 QuestionBank.parent_id 逐级回溯且必须属于该 user_id。
    return {"filters": ..., "summary": ..., "trend": ..., "rows": ...,
            "weak_points": ..., "review": ..., "data_limited": ...}
```

学习进度使用真实的已练题数和当前分组下有效题目总数计算；没有可用总数时返回 `None`，前端显示“—”。

- [ ] **Step 5: 运行聚合器测试并确认通过**

Run: `cd backend; python -m unittest tests.test_learning_analytics -v`

Expected: PASS, including范围过滤、用户隔离、正确率、路径与低数据标记。

### Task 2: 新增分析与讯飞诊断 API

**Files:**
- Modify: `backend/main.py`
- Modify: `backend/tests/test_learning_analytics.py`

- [ ] **Step 1: 写入 API 与 Spark 失败测试**

```python
def test_diagnosis_reuses_latest_saved_result_for_same_scope(db, seeded_user):
    response = get_learning_diagnosis(seeded_user.id, "subject", "7d", False, db)
    assert response["cached"] is True
    assert response["diagnosis"]["overview"]

def test_regenerate_diagnosis_sends_only_aggregate_snapshot_to_spark(db, seeded_user):
    main.ai_client.chat = AsyncMock(return_value=json.dumps(VALID_DIAGNOSIS, ensure_ascii=False))
    response = asyncio.run(generate_learning_diagnosis(seeded_user.id, payload, db))
    prompt = main.ai_client.chat.await_args.args[1]
    assert "data_snapshot" in prompt
    assert "学生原始答案" not in prompt
    assert response["diagnosis"]["weak_points"] == VALID_DIAGNOSIS["weak_points"]

def test_diagnosis_rejects_cross_user_access(db, seeded_user, other_user):
    with self.assertRaises(HTTPException) as ctx:
        get_learning_diagnosis(other_user.id, "subject", "7d", False, db)
    self.assertEqual(ctx.exception.status_code, 404)
```

- [ ] **Step 2: 运行测试并确认失败**

Run: `cd backend; python -m unittest tests.test_learning_analytics -v`

Expected: FAIL because diagnosis endpoints do not exist.

- [ ] **Step 3: 在 `backend/main.py` 中注册 API**

```python
@app.get("/api/learning-analytics/{user_id}")
def get_learning_analytics(user_id: int, dimension: str = "subject", range_key: str = "7d", db: Session = Depends(get_db)):
    return build_learning_analytics(db, user_id, dimension, range_key)

@app.get("/api/learning-diagnoses/{user_id}")
def get_learning_diagnosis(user_id: int, dimension: str = "subject", range_key: str = "7d", db: Session = Depends(get_db)):
    # 返回同一用户和筛选范围最近一条保存记录；无记录时返回 null diagnosis。

@app.post("/api/learning-diagnoses/{user_id}")
async def generate_learning_diagnosis(user_id: int, payload: dict, db: Session = Depends(get_db)):
    # 先调用 build_learning_analytics，再 JSON 序列化为唯一模型上下文。
    # 调用 ai_client.chat，解析 JSON，限制 weak_points 至 3 条，
    # 建议只允许快照中存在的 subject/topic/question_bank_id/question_id。
    # 保存 LearningDiagnosis 后返回 diagnosis、snapshot、created_at、data_limited。
```

系统提示要求模型只返回 `overview`、`weak_points`、`reasons`、`recommendations`；每条 recommendation 包含 `action`（`practice` 或 `review`）、`subject`、`topic`、`question_bank_id`、`recommended_count`、`review_question_ids` 和 `text`。模型异常时响应 503，不覆盖已有记录。

- [ ] **Step 4: 运行 API 测试并确认通过**

Run: `cd backend; python -m unittest tests.test_learning_analytics tests.test_xfyun_service -v`

Expected: PASS; `ai_client.chat` 为唯一新模型调用点，且使用已有讯飞服务。

### Task 3: 连接前端 API 与学习分析页面

**Files:**
- Modify: `frontend/src/api.js`
- Modify: `frontend/src/views/LearningAnalytics.vue`
- Modify: `frontend/tests/learning-analytics.test.mjs`

- [ ] **Step 1: 写入页面静态回归检查并确认失败**

```javascript
test('学习分析提供维度和时间筛选、主图及紧凑列表', () => {
  const source = readSource('../src/views/LearningAnalytics.vue')
  assert.match(source, /按科目/)
  assert.match(source, /按自建题库路径/)
  assert.match(source, /近 7 天/)
  assert.match(source, /主趋势图|analytics-chart/)
  assert.match(source, /专项练习/)
})

test('AI 学情诊断按当前筛选生成并保留四部分结果', () => {
  const source = readSource('../src/views/LearningAnalytics.vue')
  assert.match(source, /generateLearningDiagnosis/)
  assert.match(source, /当前学习状态/)
  assert.match(source, /主要薄弱点/)
  assert.match(source, /薄弱原因/)
  assert.match(source, /下一步建议/)
})
```

- [ ] **Step 2: 运行检查并确认失败**

Run: `node --test frontend/tests/learning-analytics.test.mjs`

Expected: FAIL because current page only contains `MetricStrip` and `Progress`.

- [ ] **Step 3: 为 `frontend/src/api.js` 添加统一 API 方法**

```javascript
getLearningAnalytics: (userId, params) => api.get(`/learning-analytics/${userId}`, { params }),
getLearningDiagnosis: (userId, params) => api.get(`/learning-diagnoses/${userId}`, { params }),
generateLearningDiagnosis: (userId, data) => api.post(`/learning-diagnoses/${userId}`, data, withSilentError({ timeout: 120000 })),
```

- [ ] **Step 4: 改造 `LearningAnalytics.vue`，不新增路由**

替换 `MetricStrip` 与 `Progress` 的重复概览，以单页状态实现：

```javascript
const dimension = ref('subject')
const rangeKey = ref('7d')
const analytics = ref(emptyAnalytics())
const diagnosis = ref(null)

async function loadAnalytics() { /* getLearningAnalytics(user.id, { dimension, range_key: rangeKey }) */ }
async function generateDiagnosis() { /* 当前 dimension/range_key 调用 generateLearningDiagnosis */ }
function startTargetedPractice(target) {
  router.push({ path: '/practice-center', query: { tab: 'bank', subject: target.subject || '', category: target.topic || '', bank_scope: target.question_bank_id ? 'custom' : undefined, bank_id: target.question_bank_id || undefined } })
}
async function addRecommendedReviews(target) { /* 对 target.review_question_ids 逐个调用 createReviewTask */ }
```

使用一个响应式 SVG/Canvas-free 图表，不引入新图表依赖。图表在 `trend` 为空时显示统一空状态；列表以表格/网格紧凑呈现规定字段。诊断状态有加载、无历史诊断、错误和 `data_limited` 提示；四部分按字段存在性显示，按钮在缺少可执行目标时禁用。

- [ ] **Step 5: 运行前端检查并确认通过**

Run: `node --test frontend/tests/learning-analytics.test.mjs`

Expected: PASS.

### Task 4: 完整验证

**Files:**
- Verify: `backend/tests/test_learning_analytics.py`
- Verify: `frontend/tests/learning-analytics.test.mjs`

- [ ] **Step 1: 运行学习分析、复盘、出题与讯飞后端测试**

Run: `cd backend; python -m unittest tests.test_learning_analytics tests.test_review_api tests.test_question_generation tests.test_xfyun_service -v`

Expected: PASS.

- [ ] **Step 2: 运行前端所有新增回归检查与构建**

Run: `node --test frontend/tests/learning-analytics.test.mjs frontend/tests/knowledge-question-context.test.mjs; cd frontend; npm run build`

Expected: PASS; Vite 生成生产构建。

- [ ] **Step 3: 运行差异检查**

Run: `git diff --check`

Expected: no whitespace errors.
