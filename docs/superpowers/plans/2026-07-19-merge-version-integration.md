# Merge Version Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build `02_7_19` into the merged application while preserving its interface and multi-provider upload pipeline, importing `01_7_16` learning capabilities and SQLite history with source-preferred conflict resolution.

**Architecture:** Keep the target application's layout, router, `backend/knowledge` clients and model routing as the platform shell. Add focused practice, migration, provider-capability, tutor, resource, profile and graph adapters that call those shared services. A standalone, idempotent SQLite migration reads the source database, maps stable identities and imports source-authoritative business records without calling external APIs.

**Tech Stack:** FastAPI, SQLAlchemy, SQLite, httpx, Xfyun ChatDoc, Xfyun Spark Lite/X2/X2-Flash, Vue 3, Element Plus, Three.js, Node test runner, pytest, PptxGenJS.

---

## File map

| Path | Responsibility |
| --- | --- |
| `backend/database.py` | Unified SQLAlchemy schema and lightweight schema upgrades. |
| `backend/practice_service.py` | Five-type grading, question-bank tree, wrong-question and review state transitions. |
| `backend/migration/merge_version.py` | Preflight, backup, dry-run, import, remapping and reconciliation report. |
| `backend/provider_capabilities.py` | Safe server-side capability status for all configured provider clients. |
| `backend/main.py` | Existing FastAPI application; imports new services and exposes compatible routes. |
| `backend/tests/test_merge_version_migration.py` | Isolated SQLite source/target data migration coverage. |
| `backend/tests/test_practice_tree_and_wrong_questions.py` | Grading, wrong-question and review regression coverage. |
| `frontend/src/api.js` | Single client surface for new practice, migration-safe resource, tutor and graph routes. |
| `frontend/src/views/PracticeCenter.vue` | Target-styled question-bank branch tree and entry points. |
| `frontend/src/views/Practice.vue` | Five-type practice, submission feedback and follow-up actions. |
| `frontend/src/components/questions/*.vue` | Reusable renderers for five question types. |
| `frontend/src/views/AITutor.vue` | Target-styled collaboration context, attachments, cards and actions. |
| `frontend/src/views/ResourceManager.vue`, `frontend/src/components/resources/*` | Resource type support, recycle bin, categorisation and PPT preview/download. |
| `frontend/src/views/ProfileChat.vue` | Portrait dimensions, confirmation history, Markdown export and privacy settings. |
| `frontend/src/views/KnowledgeGraph.vue`, `frontend/src/components/KnowledgeSphere.vue`, `frontend/src/components/KnowledgeGraph2D.vue` | 3D/2D graph, readable node details and course action links. |
| `frontend/src/router/index.js` | Routes for wrong questions, review and retained target pages. |

### Task 1: Establish a reproducible target baseline

**Files:**

- Modify: `.gitignore`
- Modify: `README.md`
- Test: `tests/dev-workflow.test.mjs`

- [ ] **Step 1: Add the regression assertion that runtime data and secrets cannot be staged.**

```js
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

test('gitignore excludes local databases, uploads, backups and environment files', () => {
  const content = readFileSync('.gitignore', 'utf8')
  for (const entry of ['.env', '*.db', 'backend/uploads/', '.migration-backups/']) {
    assert.match(content, new RegExp(entry.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')))
  }
})
```

- [ ] **Step 2: Run the test and verify that it fails because the runtime paths are not all ignored.**

Run: `node --test tests/dev-workflow.test.mjs`

Expected: one failing assertion mentioning `backend/uploads/` or `.migration-backups/`.

- [ ] **Step 3: Add the exact ignore entries and baseline instructions.**

Append this block to `.gitignore`:

```gitignore
# User runtime data and merge migration backups
backend/uploads/
.migration-backups/
merge-migration-report*.json
```

Add a short `README.md` section stating that local `.env`, `backend/learning_platform.db`, `backend/uploads/` and `.migration-backups/` are not versioned and that `merge_version` is the integration branch.

- [ ] **Step 4: Run target baseline verification.**

Run: `node --test tests/dev-workflow.test.mjs; npm --prefix frontend run build; python -m pytest backend/tests -q --ignore=backend/tests/test_xfyun_live.py`

Expected: static tests and production build pass; provider-live test remains intentionally excluded because it requires credentials.

- [ ] **Step 5: Commit the baseline.**

```powershell
git add .gitignore README.md tests/dev-workflow.test.mjs
git commit -m "chore: establish merge version baseline"
```

### Task 2: Unify the database schema without replacing target upload models

**Files:**

- Modify: `backend/database.py`
- Create: `backend/tests/test_merge_version_schema.py`

- [ ] **Step 1: Write schema tests against a temporary SQLite database.**

```python
def test_merge_schema_contains_practice_tree_and_preserves_knowledge_tables(tmp_path, monkeypatch):
    db_path = tmp_path / 'target.db'
    monkeypatch.setattr(database, 'SQLALCHEMY_DATABASE_URL', f'sqlite:///{db_path}')
    engine = database.create_engine(database.SQLALCHEMY_DATABASE_URL)
    database.Base.metadata.create_all(engine)
    names = set(database.inspect(engine).get_table_names())
    assert {'question_banks', 'wrong_questions', 'review_tasks', 'review_histories'} <= names
    assert {'knowledge_documents', 'knowledge_jobs', 'knowledge_document_chunks'} <= names

def test_wrong_question_has_one_row_per_user_and_question():
    columns = {column.name for column in database.WrongQuestion.__table__.columns}
    assert {'user_id', 'question_id', 'wrong_count', 'last_error_reason', 'mastery_status'} <= columns
    assert any({'user_id', 'question_id'} == set(constraint.columns.keys())
               for constraint in database.WrongQuestion.__table__.constraints
               if hasattr(constraint, 'columns'))
```

- [ ] **Step 2: Run the tests and verify failure before adding source learning models.**

Run: `python -m pytest backend/tests/test_merge_version_schema.py -q`

Expected: import or table assertions fail for `QuestionBank` and `WrongQuestion`.

- [ ] **Step 3: Add the source learning entities and compatible fields.**

In `backend/database.py`, import `Boolean`, `JSON` and `UniqueConstraint`, then define the source-authoritative models with these required columns:

```python
class QuestionBank(Base):
    __tablename__ = 'question_banks'
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    parent_id = Column(Integer, ForeignKey('question_banks.id'), nullable=True, index=True)
    name = Column(String, nullable=False)
    node_type = Column(String, nullable=False, default='bank')
    subject = Column(String, default='')
    description = Column(Text, default='')
    sort_order = Column(Integer, default=0)
    is_deleted = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class WrongQuestion(Base):
    __tablename__ = 'wrong_questions'
    __table_args__ = (UniqueConstraint('user_id', 'question_id', name='uq_wrong_question_user_question'),)
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey('questions.id'), nullable=False, index=True)
    user_answer = Column(Text, default='')
    correct_answer = Column(Text, default='')
    question_type = Column(String, default='single_choice')
    subject = Column(String, default='')
    question_bank_path = Column(String, default='')
    knowledge_point = Column(String, default='')
    wrong_count = Column(Integer, default=1, nullable=False)
    last_error_reason = Column(Text, default='')
    mastery_status = Column(String, default='needs_reinforcement')
    last_wrong_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

Also add `ReviewTask`, `ReviewHistory`, `TutorKnowledgeCard`, `KnowledgeTree`, `KnowledgeCard`, `KnowledgeCardMessage` and `TutorAttachment` with the source fields, and extend existing `Question`, `PracticeRecord`, `StudentProfile`, `ChatConversation`, `LearningPath` and `GeneratedResource` only with source fields not already represented in the target schema. Add idempotent `ALTER TABLE` checks to `_run_lightweight_migrations()` for each new nullable column.

- [ ] **Step 4: Run schema tests and existing knowledge tests.**

Run: `python -m pytest backend/tests/test_merge_version_schema.py backend/tests/test_knowledge_repository.py backend/tests/test_knowledge_api.py -q`

Expected: PASS; the knowledge tables remain present and usable.

- [ ] **Step 5: Commit the unified schema.**

```powershell
git add backend/database.py backend/tests/test_merge_version_schema.py
git commit -m "feat: add merged learning schema"
```

### Task 3: Build the idempotent SQLite import tool

**Files:**

- Create: `backend/migration/__init__.py`
- Create: `backend/migration/merge_version.py`
- Create: `backend/tests/test_merge_version_migration.py`

- [ ] **Step 1: Write temporary-database migration tests.**

```python
def test_source_user_overwrites_matching_target_user_and_reassigns_target_document(tmp_path):
    source_db, target_db = seed_conflicting_databases(tmp_path)
    report = migrate(source_db, target_db, dry_run=False)
    with open_session(target_db) as session:
        user = session.query(User).filter_by(email='learner@example.com').one()
        document = session.query(KnowledgeDocument).one()
        assert user.nickname == '来自当前项目的名称'
        assert document.user_id == user.id
        assert report['overwritten']['users'] == 1

def test_question_tree_and_wrong_question_are_idempotent(tmp_path):
    source_db, target_db = seed_source_tree_and_wrong_question(tmp_path)
    first = migrate(source_db, target_db, dry_run=False)
    second = migrate(source_db, target_db, dry_run=False)
    with open_session(target_db) as session:
        assert session.query(QuestionBank).count() == 2
        wrong = session.query(WrongQuestion).one()
        assert wrong.wrong_count == 3
    assert first['created']['question_banks'] == 2
    assert second['created']['question_banks'] == 0
```

- [ ] **Step 2: Run tests and verify failure before the migration module exists.**

Run: `python -m pytest backend/tests/test_merge_version_migration.py -q`

Expected: FAIL with `ModuleNotFoundError: backend.migration.merge_version`.

- [ ] **Step 3: Implement preflight, backup, identity mapping and import transactions.**

`backend/migration/merge_version.py` must expose this public entry point:

```python
def migrate(source_path: str | Path, target_path: str | Path, *, dry_run: bool = True,
            backup_dir: str | Path = '.migration-backups') -> dict:
    source_path, target_path = Path(source_path), Path(target_path)
    preflight(source_path, target_path)
    if not dry_run:
        create_backup(target_path, Path(backup_dir))
    report = new_report(source_path, target_path, dry_run)
    with target_transaction(target_path) as target, source_session(source_path) as source:
        user_map = import_users(source, target, report)
        bank_map = import_question_banks(source, target, user_map, report)
        question_map = import_questions(source, target, user_map, bank_map, report)
        import_practice_and_wrong_questions(source, target, user_map, question_map, report)
        import_reviews_resources_conversations_profiles(source, target, user_map, question_map, report)
        preserve_target_knowledge_ownership(target, user_map, report)
        validate_references(target, report)
        if dry_run:
            target.rollback()
    write_report(report)
    return report
```

Use normalized email, then normalized username, for `import_users`. Use the natural keys specified in the design document for banks and questions. Update source-authoritative business fields on match; never delete target `KnowledgeDocument`, `KnowledgeJob`, `KnowledgeRepository`, `KnowledgeDocumentChunk`, `KnowledgeNode` or `KnowledgeEdge` rows. Copy source runtime files only after a successful database transaction and only by SHA-256 content hash.

Add a CLI:

```python
if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', required=True)
    parser.add_argument('--target', required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    print(json.dumps(migrate(args.source, args.target, dry_run=not args.apply), ensure_ascii=False, indent=2))
```

- [ ] **Step 4: Run unit tests and dry-run the real source database into a copied target database.**

Run: `python -m pytest backend/tests/test_merge_version_migration.py -q`

Expected: PASS.

Run: `Copy-Item ..\01_7_16\backend\learning_platform.db .migration-backups\source-preview.db; python -m backend.migration.merge_version --source .migration-backups\source-preview.db --target backend\learning_platform.db`

Expected: JSON report with `dry_run: true`; no target rows or files are changed.

- [ ] **Step 5: Commit migration tooling.**

```powershell
git add backend/migration backend/tests/test_merge_version_migration.py
git commit -m "feat: add source preferred sqlite migration"
```

### Task 4: Add reusable grading, wrong-question and review services

**Files:**

- Create: `backend/practice_service.py`
- Modify: `backend/main.py`
- Create: `backend/tests/test_practice_tree_and_wrong_questions.py`

- [ ] **Step 1: Write grading and state-transition tests.**

```python
@pytest.mark.parametrize(('question_type', 'answer', 'correct', 'expected'), [
    ('single_choice', 'a', 'A', True),
    ('multiple_choice', ['B', 'A'], 'A,B', True),
    ('true_false', '正确', 'true', True),
    ('fill_blank', '  Newton ', 'newton', True),
    ('short_answer', '只写一个词', '包含两个评分点', False),
])
def test_grade_answer_normalizes_supported_types(question_type, answer, correct, expected):
    result = grade_answer(question_type, answer, correct, scoring_points=['评分点一', '评分点二'])
    assert result.is_correct is expected

def test_wrong_answer_upserts_once_and_correct_answers_change_status(session, question, user):
    first = record_submission(session, user.id, question, '错误答案')
    second = record_submission(session, user.id, question, '仍然错误')
    assert session.query(WrongQuestion).count() == 1
    assert second.wrong_question.wrong_count == 2
    for _ in range(3):
        record_submission(session, user.id, question, question.correct_answer)
    assert session.query(WrongQuestion).one().mastery_status == 'mastered'
```

- [ ] **Step 2: Run tests and verify failure before the service exists.**

Run: `python -m pytest backend/tests/test_practice_tree_and_wrong_questions.py -q`

Expected: FAIL with `ModuleNotFoundError: backend.practice_service`.

- [ ] **Step 3: Implement the typed domain functions.**

```python
@dataclass(frozen=True)
class GradeResult:
    is_correct: bool
    score: float
    reason: str

def grade_answer(question_type: str, user_answer: object, correct_answer: object,
                 *, scoring_points: list[str] | None = None, passing_score: float = 0.6) -> GradeResult:
    normalized_type = normalize_question_type(question_type)
    if normalized_type == 'multiple_choice':
        return grade_set_answer(user_answer, correct_answer)
    if normalized_type == 'short_answer':
        return grade_short_answer(str(user_answer or ''), scoring_points or [], passing_score)
    return grade_text_answer(normalize_answer(user_answer), normalize_answer(correct_answer))

def record_submission(session: Session, user_id: int, question: Question, user_answer: object) -> SubmissionResult:
    grade = grade_answer(question.question_type, user_answer, question.correct_answer,
                         scoring_points=question.scoring_points or [])
    record = PracticeRecord(user_id=user_id, question_id=question.id,
                            user_answer=serialize_answer(user_answer), is_correct=grade.is_correct,
                            score=grade.score)
    session.add(record)
    wrong = update_wrong_question(session, user_id, question, record.user_answer, grade)
    update_learning_feedback(session, user_id, question, grade)
    session.flush()
    return SubmissionResult(record=record, grade=grade, wrong_question=wrong)
```

`update_wrong_question` increments one `(user_id, question_id)` row on failure, sets `needs_reinforcement`, and records the latest reason/time. On correct answers it changes the existing row to `pending_consolidation`; three consecutive correct answers or a completed review changes it to `mastered`. `update_learning_feedback` calls the target mastery service rather than duplicating stage-completion rules.

- [ ] **Step 4: Expose compatible FastAPI routes without deleting target routes.**

Add these handlers to `backend/main.py`, all validating `user_id` ownership:

```python
@app.get('/api/wrong-questions/{user_id}')
def list_wrong_questions(user_id: int, subject: str | None = None, question_bank_path: str | None = None,
                         knowledge_point: str | None = None, question_type: str | None = None,
                         status: str | None = None, db: Session = Depends(get_db)) -> dict: ...

@app.post('/api/wrong-questions/{wrong_id}/review')
def add_wrong_question_to_review(wrong_id: int, user_id: int, db: Session = Depends(get_db)) -> dict: ...

@app.post('/api/wrong-questions/{wrong_id}/analyze')
async def analyze_wrong_question(wrong_id: int, user_id: int, db: Session = Depends(get_db)) -> dict: ...

@app.delete('/api/wrong-questions/{wrong_id}')
def remove_wrong_question(wrong_id: int, user_id: int, db: Session = Depends(get_db)) -> dict: ...
```

Replace only the body of target `/api/practice/submit` so it delegates to `record_submission`; retain its response model fields and add `score`, `reason`, `wrong_question_id` and `mastery_status`.

- [ ] **Step 5: Run practice and mastery regression tests.**

Run: `python -m pytest backend/tests/test_practice_tree_and_wrong_questions.py backend/tests/test_mastery_service.py backend/tests/test_mastery_api.py -q`

Expected: PASS.

- [ ] **Step 6: Commit the practice domain.**

```powershell
git add backend/practice_service.py backend/main.py backend/tests/test_practice_tree_and_wrong_questions.py
git commit -m "feat: add grading wrong-question and review workflow"
```

### Task 5: Restore custom question-bank branch trees and directory-scoped practice

**Files:**

- Modify: `backend/main.py`
- Modify: `backend/practice_service.py`
- Modify: `frontend/src/api.js`
- Modify: `frontend/src/views/QuestionBank.vue`
- Modify: `frontend/src/views/PracticeCenter.vue`
- Create: `frontend/tests/practice-tree.test.mjs`

- [ ] **Step 1: Add a frontend contract test.**

```js
test('practice center loads user-owned question-bank tree and passes bank path to practice', () => {
  const api = readFileSync('frontend/src/api.js', 'utf8')
  const center = readFileSync('frontend/src/views/PracticeCenter.vue', 'utf8')
  assert.match(api, /getQuestionBankTree/)
  assert.match(center, /questionBankPath|selectedBank/)
  assert.match(center, /router\.push/)
})
```

- [ ] **Step 2: Run it and verify it fails before API integration.**

Run: `node --test frontend/tests/practice-tree.test.mjs`

Expected: FAIL because the target API has no `getQuestionBankTree` function.

- [ ] **Step 3: Implement tree CRUD and directory practice routes.**

Add these exact API clients to `frontend/src/api.js`:

```js
export const getQuestionBankTree = (userId) => api.get('/question-banks/tree', { params: { user_id: userId } })
export const createQuestionBankNode = (payload) => api.post('/question-banks', payload)
export const updateQuestionBankNode = (nodeId, payload) => api.patch(`/question-banks/${nodeId}`, payload)
export const deleteQuestionBankNode = (nodeId, userId) => api.delete(`/question-banks/${nodeId}`, { params: { user_id: userId } })
export const restoreQuestionBankNode = (nodeId, userId) => api.post(`/question-banks/${nodeId}/restore`, { user_id: userId })
export const getWrongQuestions = (userId, params = {}) => api.get(`/wrong-questions/${userId}`, { params })
```

Add `/api/question-banks/tree`, list/create/update/delete/trash/restore handlers from the source behavior to `backend/main.py`. The tree endpoint must filter `QuestionBank.user_id == user_id` and return a nested `children` list with `directory`/`bank` node types. Directory selections must expand descendant banks before querying questions; no client-provided question IDs may bypass ownership checks.

- [ ] **Step 4: Adapt target-styled branch-tree UI.**

In `QuestionBank.vue`, render a compact `el-tree` whose node label contains `node_type`, question count and delete state. In `PracticeCenter.vue`, place the selected path next to the existing subject/difficulty controls, load `getQuestionBankTree(user.id)` on mount, and navigate with:

```js
router.push({
  path: '/practice/custom',
  query: { bank_id: selectedBank.value.id, bank_path: selectedBank.value.full_path, subject: selectedBank.value.subject }
})
```

Use the existing target visual tokens and leave `KnowledgeWorkspace.vue` unchanged.

- [ ] **Step 5: Run frontend and backend tree tests.**

Run: `node --test frontend/tests/practice-tree.test.mjs; python -m pytest backend/tests/test_practice_tree_and_wrong_questions.py -q`

Expected: PASS.

- [ ] **Step 6: Commit branch-tree integration.**

```powershell
git add backend/main.py backend/practice_service.py frontend/src/api.js frontend/src/views/QuestionBank.vue frontend/src/views/PracticeCenter.vue frontend/tests/practice-tree.test.mjs
git commit -m "feat: integrate custom question bank practice tree"
```

### Task 6: Add five target-styled question renderers and practice follow-up UI

**Files:**

- Create: `frontend/src/components/questions/QuestionRenderer.vue`
- Create: `frontend/src/components/questions/SingleChoiceQuestion.vue`
- Create: `frontend/src/components/questions/MultipleChoiceQuestion.vue`
- Create: `frontend/src/components/questions/TrueFalseQuestion.vue`
- Create: `frontend/src/components/questions/FillBlankQuestion.vue`
- Create: `frontend/src/components/questions/ShortAnswerQuestion.vue`
- Modify: `frontend/src/views/Practice.vue`
- Create: `frontend/tests/question-renderers.test.mjs`

- [ ] **Step 1: Write renderer contract tests.**

```js
test('question renderer selects all five supported question components', () => {
  const source = readFileSync('frontend/src/components/questions/QuestionRenderer.vue', 'utf8')
  for (const type of ['single_choice', 'multiple_choice', 'true_false', 'fill_blank', 'short_answer']) {
    assert.match(source, new RegExp(type))
  }
})

test('practice page exposes answer reason and wrong-question actions', () => {
  const source = readFileSync('frontend/src/views/Practice.vue', 'utf8')
  assert.match(source, /wrong_question_id/)
  assert.match(source, /加入复盘|wrong/i)
})
```

- [ ] **Step 2: Run tests and verify failure before components are created.**

Run: `node --test frontend/tests/question-renderers.test.mjs`

Expected: FAIL with missing component file.

- [ ] **Step 3: Implement a single answer contract.**

Each renderer must implement `v-model` and emit normalized values: uppercase option key for single/true-false, sorted key array for multiple, string for fill/short answer. `QuestionRenderer.vue` selects the component as follows:

```vue
<component
  :is="componentByType[normalizedType]"
  v-model="answer"
  :question="question"
  :disabled="disabled"
/>
```

In `Practice.vue`, replace direct option rendering with `QuestionRenderer`, post the normalized answer through existing `submitPractice`, show server `reason` and `score`, then expose “查看解析”, “AI 分析错误原因”, “加入复盘” and “错题本” only when `wrong_question_id` is present.

- [ ] **Step 4: Verify renderers and production build.**

Run: `node --test frontend/tests/question-renderers.test.mjs; npm --prefix frontend run build`

Expected: PASS.

- [ ] **Step 5: Commit practice UI.**

```powershell
git add frontend/src/components/questions frontend/src/views/Practice.vue frontend/tests/question-renderers.test.mjs
git commit -m "feat: support five question types in practice"
```

### Task 7: Apply the verified source data migration and validate it

**Files:**

- Modify: `backend/migration/merge_version.py`
- Create: `docs/merge-migration-runbook.md`

- [ ] **Step 1: Write a runbook check that captures required migration evidence.**

```python
def test_report_contains_all_required_sections(tmp_path):
    report = migrate(seed_source(tmp_path), seed_target(tmp_path), dry_run=True)
    assert {'preflight', 'created', 'overwritten', 'skipped', 'failures', 'id_maps', 'integrity'} <= report.keys()
    assert report['integrity']['orphan_count'] == 0
```

- [ ] **Step 2: Run the check and verify the report has the required shape.**

Run: `python -m pytest backend/tests/test_merge_version_migration.py -q`

Expected: PASS after Task 3; otherwise add the missing report section before proceeding.

- [ ] **Step 3: Create the operational runbook.**

Document these exact commands in `docs/merge-migration-runbook.md`:

```powershell
New-Item -ItemType Directory -Force .migration-backups | Out-Null
Copy-Item ..\01_7_16\backend\learning_platform.db .migration-backups\source-before-merge.db
if (Test-Path backend\learning_platform.db) { Copy-Item backend\learning_platform.db .migration-backups\target-before-merge.db }
python -m backend.migration.merge_version --source .migration-backups\source-before-merge.db --target backend\learning_platform.db
python -m backend.migration.merge_version --source .migration-backups\source-before-merge.db --target backend\learning_platform.db --apply
```

The runbook must require reviewing the generated report before treating the migration as successful and state that any failed integrity check is restored from `.migration-backups/target-before-merge.db`.

- [ ] **Step 4: Execute the real migration only after dry-run integrity is zero.**

Run: the two CLI commands above, first without `--apply`, then with `--apply`.

Expected: source-preferred import report, `integrity.orphan_count == 0`, and a non-empty target `backend/learning_platform.db`.

- [ ] **Step 5: Run read-only integrity checks.**

Run: `python -c "import sqlite3; c=sqlite3.connect('backend/learning_platform.db'); print(c.execute('PRAGMA foreign_key_check').fetchall()); print(c.execute('PRAGMA integrity_check').fetchone()[0])"`

Expected: `[]` and `ok`.

- [ ] **Step 6: Commit only the tool and runbook, never database/backup artifacts.**

```powershell
git add backend/migration/merge_version.py docs/merge-migration-runbook.md backend/tests/test_merge_version_migration.py
git commit -m "docs: add merge migration runbook"
```

### Task 8: Preserve multi-provider APIs through a safe capability layer

**Files:**

- Create: `backend/provider_capabilities.py`
- Modify: `backend/main.py`
- Modify: `frontend/src/api.js`
- Create: `backend/tests/test_provider_capabilities.py`

- [ ] **Step 1: Write capability tests that do not require credentials.**

```python
def test_capabilities_report_configured_and_missing_without_secrets(monkeypatch):
    monkeypatch.delenv('XFYUN_CHATDOC_API_PASSWORD', raising=False)
    payload = ProviderCapabilityService.from_env().as_dict()
    assert payload['chatdoc']['status'] == 'not_configured'
    assert 'password' not in repr(payload).lower()

def test_existing_spark_models_remain_reported(monkeypatch):
    monkeypatch.setenv('XFYUN_SPARK_API_PASSWORD', 'secret')
    payload = ProviderCapabilityService.from_env().as_dict()
    assert {'lite', 'spark-x', 'spark-x-flash'} <= set(payload['spark']['models'])
```

- [ ] **Step 2: Run and verify failure before the service exists.**

Run: `python -m pytest backend/tests/test_provider_capabilities.py -q`

Expected: FAIL with missing module.

- [ ] **Step 3: Implement the provider facade and endpoint.**

```python
class ProviderCapabilityService:
    @classmethod
    def from_env(cls) -> 'ProviderCapabilityService': ...

    def as_dict(self) -> dict:
        return {
            'chatdoc': {'status': self.chatdoc_status, 'label': '讯飞 ChatDoc'},
            'spark': {'status': self.spark_status, 'models': self.models},
            'optional': self.optional_capabilities,
        }
```

Expose `GET /api/integrations/capabilities`; retain the existing `/api/integrations/xfyun/status` response for compatibility. `frontend/src/api.js` adds `getProviderCapabilities()`. Do not add API keys, base URLs or request headers to the response.

- [ ] **Step 4: Run provider and existing configuration tests.**

Run: `python -m pytest backend/tests/test_provider_capabilities.py backend/tests/test_xfyun_config.py backend/tests/test_model_policy.py -q`

Expected: PASS.

- [ ] **Step 5: Commit capability preservation.**

```powershell
git add backend/provider_capabilities.py backend/main.py frontend/src/api.js backend/tests/test_provider_capabilities.py
git commit -m "feat: expose safe provider capability status"
```

### Task 9: Adapt AI tutor, documents and knowledge cards to target knowledge services

**Files:**

- Modify: `backend/main.py`
- Modify: `backend/database.py`
- Modify: `frontend/src/api.js`
- Modify: `frontend/src/views/AITutor.vue`
- Modify: `frontend/src/components/QuestionFollowupDialog.vue`
- Create: `backend/tests/test_tutor_collaboration.py`
- Create: `frontend/tests/tutor-collaboration.test.mjs`

- [ ] **Step 1: Write tutor context tests.**

```python
def test_tutor_context_uses_retrieved_citations_not_full_document(session, user, document):
    payload = build_tutor_context(session, user.id, '解释递归终止条件', subject='Python')
    assert payload['citations']
    assert len(payload['rag_context']) < 6000
    assert document.raw_content not in payload['rag_context']

def test_tutor_action_is_limited_to_three_known_actions():
    actions = normalize_tutor_actions(['生成专项练习', '加入复盘', '调整学习路径', '查看关联知识点'])
    assert len(actions) == 3
    assert set(actions) <= {'practice', 'review', 'path', 'knowledge'}
```

- [ ] **Step 2: Run and verify failure before target adapters are added.**

Run: `python -m pytest backend/tests/test_tutor_collaboration.py -q`

Expected: FAIL with missing `build_tutor_context`.

- [ ] **Step 3: Implement tutor adaptation against the target `backend/knowledge` services.**

Create helper functions in `backend/main.py` or a focused `backend/tutor_service.py` that combine current subject, recent wrong questions, weak knowledge, active path stage, graph relations and `KnowledgeContextService` citations. All attachment uploads continue through FastAPI, then target ChatDoc pipeline where supported; an attachment remains `processing` or `failed` rather than being injected whole into Spark context.

Preserve the existing target streaming endpoint and model selector. Add current-project-compatible routes for tutor knowledge cards and attachment lifecycle, enforce `user_id` ownership, store only file metadata/remote IDs/content fragments, and return citation file names and snippets with every answer.

- [ ] **Step 4: Adapt the target-styled tutor UI.**

Add a compact attachment chip strip with select, replace, remove and processing/error state; add a collapsible learning-context panel; add a knowledge-card count/drawer and at most three answer action buttons. Keep target scrolling/model selection behavior and use `getProviderCapabilities()` to show a non-blocking configuration message.

- [ ] **Step 5: Run tutor tests and production build.**

Run: `python -m pytest backend/tests/test_tutor_collaboration.py backend/tests/test_tutor_model_selection.py -q; node --test frontend/tests/tutor-collaboration.test.mjs; npm --prefix frontend run build`

Expected: PASS.

- [ ] **Step 6: Commit tutor integration.**

```powershell
git add backend/main.py backend/tutor_service.py backend/database.py frontend/src/api.js frontend/src/views/AITutor.vue frontend/src/components/QuestionFollowupDialog.vue backend/tests/test_tutor_collaboration.py frontend/tests/tutor-collaboration.test.mjs
git commit -m "feat: integrate tutor context attachments and knowledge cards"
```

### Task 10: Migrate resource workbench, PPT and recycle-bin behavior

**Files:**

- Modify: `backend/agents/resource_agent.py`
- Modify: `backend/main.py`
- Modify: `backend/database.py`
- Create: `frontend/scripts/generate-resource-presentation.mjs`
- Modify: `frontend/src/views/ResourceManager.vue`
- Modify: `frontend/src/components/resources/ResourceCard.vue`
- Modify: `frontend/src/components/resources/ResourceDetailDialog.vue`
- Create: `frontend/src/components/resources/PresentationPreviewDialog.vue`
- Modify: `frontend/package.json`
- Create: `backend/tests/test_resource_merge_features.py`
- Create: `frontend/tests/resource-presentation.test.mjs`

- [ ] **Step 1: Write resource behavior tests.**

```python
def test_deleted_resource_is_hidden_until_restored(session, resource):
    soft_delete_resource(session, resource, resource.user_id)
    assert list_resources(session, resource.user_id, status='in_progress') == []
    assert list_resources(session, resource.user_id, status='recycle_bin') == [resource]
    restore_resource(session, resource, resource.user_id)
    assert resource.is_deleted is False

def test_resource_prompt_truncates_context_before_spark_call():
    prompt = build_resource_prompt(topic='排序', retrieved_chunks=['x' * 10000])
    assert len(prompt) < 14000
```

- [ ] **Step 2: Run tests and verify failure before recycle/PPT extensions.**

Run: `python -m pytest backend/tests/test_resource_merge_features.py -q; node --test frontend/tests/resource-presentation.test.mjs`

Expected: FAIL for missing soft-delete and preview contracts.

- [ ] **Step 3: Implement bounded resource generation and persistence.**

Extend `GeneratedResource` with source path, knowledge points, generation parameters, citation metadata, favourite, deleted-at and deleted-by fields. Use target Spark router and ChatDoc snippets; cap both retrieved source text and model output request so a single call stays below the configured safe context budget. PPT generation must write only under ignored `backend/uploads/resources/<user_id>/`, persist the relative file name, and expose an owned streaming download endpoint.

Support the existing types plus `ppt`. Animation content must use the explicit label “动画演示方案” and structured steps, never claim a video was created.

- [ ] **Step 4: Update target resource UI without duplicate action buttons.**

Use one primary action (“开始学习” or “继续学习”) per card, keep secondary actions in a compact menu, add type/category filters and recycle-bin toggle. Render PPT in `PresentationPreviewDialog.vue` using generated slide previews and a dedicated download action; add at least three named templates (`简洁课堂`, `深色技术`, `重点复习`) to the generator input.

- [ ] **Step 5: Verify resource behaviors.**

Run: `python -m pytest backend/tests/test_resource_merge_features.py -q; node --test frontend/tests/resource-presentation.test.mjs; npm --prefix frontend run build`

Expected: PASS.

- [ ] **Step 6: Commit resource integration.**

```powershell
git add backend/agents/resource_agent.py backend/main.py backend/database.py frontend/scripts/generate-resource-presentation.mjs frontend/src/views/ResourceManager.vue frontend/src/components/resources frontend/package.json backend/tests/test_resource_merge_features.py frontend/tests/resource-presentation.test.mjs
git commit -m "feat: merge learning resources ppt and recycle bin"
```

### Task 11: Adapt portrait, knowledge graph and learning links

**Files:**

- Modify: `backend/main.py`
- Modify: `backend/database.py`
- Modify: `frontend/src/api.js`
- Modify: `frontend/src/views/ProfileChat.vue`
- Modify: `frontend/src/views/KnowledgeGraph.vue`
- Modify: `frontend/src/components/KnowledgeSphere.vue`
- Create: `frontend/src/components/KnowledgeGraph2D.vue`
- Create: `backend/tests/test_portrait_graph_links.py`
- Create: `frontend/tests/knowledge-graph-merge.test.mjs`

- [ ] **Step 1: Write portrait and graph contracts.**

```python
def test_confirmed_portrait_dimension_is_not_overwritten_by_one_event(session, profile):
    profile.dimensions = {'learning_pace': {'value': '稳步学习', 'confirmed': True}}
    changed = apply_portrait_evidence(session, profile.user_id, 'learning_pace', '高强度冲刺', confidence=0.4)
    assert changed is False

def test_graph_node_actions_are_owned_and_point_to_learning_routes(client, user, node):
    payload = client.get(f'/api/knowledge-graph/{user.id}/nodes/{node.id}').json()
    assert {'practice', 'resource', 'review', 'tutor'} & set(payload['actions'])
```

- [ ] **Step 2: Run tests and verify failure before source portrait/graph adaptation.**

Run: `python -m pytest backend/tests/test_portrait_graph_links.py -q; node --test frontend/tests/knowledge-graph-merge.test.mjs`

Expected: FAIL for missing confirmation history or 2D component.

- [ ] **Step 3: Implement durable portrait evidence and graph node actions.**

Add portrait dimensions, confirmation timestamps, confidence/evidence history, auto-update setting, recommendation setting and privacy reset/export routes. Markdown export must include readable Chinese labels and no internal enum names. Continue using target knowledge-node/edge tables; filter extraction artifacts such as `begin`, `end`, `display_name`, `display_value`, file names and address-like keys before publishing nodes.

Node details return name, course path, explanation, mastery evidence, prerequisites, successors, linked questions/resources/path stage and one primary action. Preserve the target 3D sphere as default, add the 2D view switch, prevent clicks on back-facing 3D nodes and keep full course-core labels readable.

- [ ] **Step 4: Wire graph and portrait actions to existing routes.**

Use `/practice-center`, `/resources/manage`, `/tutor`, review route and path route query parameters; do not add a parallel graph or exploration page. Keep the existing knowledge-exploration/tree distinction in UI copy.

- [ ] **Step 5: Run graph and profile verification.**

Run: `python -m pytest backend/tests/test_portrait_graph_links.py -q; node --test frontend/tests/knowledge-graph-merge.test.mjs; npm --prefix frontend run build`

Expected: PASS.

- [ ] **Step 6: Commit portrait and graph integration.**

```powershell
git add backend/main.py backend/database.py frontend/src/api.js frontend/src/views/ProfileChat.vue frontend/src/views/KnowledgeGraph.vue frontend/src/components/KnowledgeSphere.vue frontend/src/components/KnowledgeGraph2D.vue backend/tests/test_portrait_graph_links.py frontend/tests/knowledge-graph-merge.test.mjs
git commit -m "feat: merge learning portrait and knowledge graph actions"
```

### Task 12: Complete routing, regression tests and GitHub release

**Files:**

- Modify: `frontend/src/router/index.js`
- Create: `frontend/src/views/WrongQuestions.vue`
- Create: `frontend/src/views/ReviewSession.vue`
- Modify: `package.json`
- Modify: `README.md`
- Test: `backend/tests/test_merge_version_migration.py`
- Test: `backend/tests/test_practice_tree_and_wrong_questions.py`
- Test: `frontend/tests/*.test.mjs`

- [ ] **Step 1: Write a route regression test.**

```js
test('merged router exposes practice tree, wrong questions and review under the target layout', () => {
  const router = readFileSync('frontend/src/router/index.js', 'utf8')
  for (const path of ['/practice-center', '/wrong-questions', '/review']) {
    assert.match(router, new RegExp(path.replace('/', '\\/')))
  }
  assert.match(router, /AppLayout/)
})
```

- [ ] **Step 2: Run it and verify failure before routes are registered.**

Run: `node --test frontend/tests/router-merge.test.mjs`

Expected: FAIL until wrong-question and review routes exist.

- [ ] **Step 3: Add target-layout routes and compact pages.**

Create `WrongQuestions.vue` with subject/path/knowledge/type/status filters and actions for re-practice, explanation, AI analysis, review and removal. Create `ReviewSession.vue` with task progress, answer submission and mastery feedback. Register both in `frontend/src/router/index.js` as authenticated target-layout routes, passing only user-owned IDs/query values to the API.

- [ ] **Step 4: Run full verification without live external calls.**

Run: `python -m pytest backend/tests -q --ignore=backend/tests/test_xfyun_live.py`

Expected: PASS.

Run: `node --test tests/*.test.mjs frontend/tests/*.test.mjs; npm --prefix frontend run build`

Expected: PASS; Vite may retain non-fatal chunk-size/deprecated-CJS warnings.

Run: `git status --short`

Expected: source code, tests and docs only; no `.env`, database, uploads, backups or migration report are staged.

- [ ] **Step 5: Commit final integration and configure the GitHub branch.**

```powershell
git add frontend/src/router/index.js frontend/src/views/WrongQuestions.vue frontend/src/views/ReviewSession.vue frontend/tests/router-merge.test.mjs package.json README.md
git commit -m "feat: complete merged learning platform workflow"
git remote add origin https://github.com/moveon78/AI-.git
git push -u origin merge_version
```

If `origin` already exists, verify it with `git remote -v` and use `git push -u origin merge_version`; never force-push.
