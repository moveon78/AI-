# Intelligent Knowledge Import Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn knowledge import into a content-driven, batch-capable workflow that automatically classifies clear documents, pauses ambiguous documents for subject confirmation, and resumes every downstream learning feature without repeated user input.

**Architecture:** Upload files to ChatDoc without a repository, parse and split them, then classify the real content through a focused `SubjectClassifier`. Resolve every accepted subject through a canonical category registry that reuses aliases or creates a deterministic `category_code`; persist classification evidence and pause low-confidence jobs at a durable checkpoint. A subject-assignment service owns confirmation, remote repository membership, local subject migration, and downstream synchronization, while the Vue tool page submits batches immediately and surfaces pending confirmations as a first-class state.

**Tech Stack:** FastAPI, SQLAlchemy/SQLite, httpx, Xfyun ChatDoc, Xfyun Spark X2 structured calls, Vue 3, Element Plus, Node test runner, pytest.

---

## File map

- Create `backend/knowledge/classifier.py`: normalize Spark classification output and make the automatic-versus-confirm decision.
- Create `backend/knowledge/subject_categories.py`: normalize names, resolve aliases, seed common categories, and create deterministic codes for new subjects.
- Create `backend/knowledge/subject_assignment.py`: confirm pending subjects and migrate completed subjects while keeping ChatDoc repository membership and local outputs consistent.
- Create `backend/tests/test_knowledge_classifier.py`: threshold, normalization, and failure-fallback tests.
- Create `backend/tests/test_subject_categories.py`: stable-code, alias reuse, and duplicate-creation tests.
- Create `backend/tests/test_subject_assignment.py`: remote add/remove ordering and downstream synchronization tests.
- Create `frontend/src/components/knowledge/SubjectConfirmation.vue`: low-confidence confirmation and completed-document correction UI.
- Create `frontend/src/utils/knowledgeImports.mjs`: batch validation and upload-state helpers that can be tested without Vue.
- Create `frontend/tests/knowledge-imports.test.mjs`: batch limit and validation tests.
- Modify `backend/database.py`: subject category registry, foreign keys, classification fields, and additive SQLite migration.
- Modify `backend/knowledge/errors.py`: internal pause signal for a job that needs user input.
- Modify `backend/knowledge/clients/chatdoc.py`: upload without a repository and remove files from a repository.
- Modify `backend/knowledge/repository.py`: provisional documents, cross-subject deduplication, classification persistence, pause/resume, and atomic local subject synchronization.
- Modify `backend/knowledge/pipeline.py`: classification/assignment stages and transient-error retry.
- Modify `backend/knowledge/services.py`: construct and expose classifier and assignment service.
- Modify `backend/knowledge/router.py`: optional-subject upload, classification serialization, confirmation, and migration APIs.
- Modify `backend/tests/test_chatdoc_client.py`, `test_knowledge_repository.py`, `test_knowledge_pipeline.py`, and `test_knowledge_api.py`: regression and integration coverage.
- Modify `frontend/src/api.js`: subject-free upload and subject confirmation/migration calls.
- Modify `frontend/src/components/knowledge/DocumentUploader.vue`: immediate multi-file submission.
- Modify `frontend/src/components/knowledge/DocumentLibrary.vue`: pending-confirmation filter, ordering, and labels.
- Modify `frontend/src/components/knowledge/DocumentDetail.vue`: render confirmation/correction controls.
- Modify `frontend/src/components/knowledge/ProcessingTimeline.vue` and `frontend/src/utils/knowledgeJobs.mjs`: classification and waiting states.
- Modify `frontend/src/views/KnowledgeWorkspace.vue`: batch upload orchestration, pending metric, confirmation, migration, and polling behavior.
- Modify `README.md`: document the automatic classification workflow and API endpoints.

### Task 1: Create the canonical subject category registry

**Files:**
- Modify: `backend/database.py`
- Create: `backend/knowledge/subject_categories.py`
- Create: `backend/tests/test_subject_categories.py`

- [ ] **Step 1: Write failing category registry tests**

```python
def test_new_subject_gets_stable_category_code(registry):
    first = registry.resolve("经济学", source="ai", created_by_user_id=1)
    second = registry.resolve(" 经济学 ", source="user", created_by_user_id=2)
    assert first.id == second.id
    assert first.category_code == second.category_code
    assert first.category_code.startswith("subject_")


def test_alias_reuses_canonical_category(registry):
    canonical = registry.resolve("高等数学", source="system")
    alias = registry.resolve("高数", source="user", created_by_user_id=1)
    assert alias.id == canonical.id
    assert alias.category_code == canonical.category_code
```

- [ ] **Step 2: Run the tests and verify failure**

Run: `cd backend; python -m pytest tests/test_subject_categories.py -q`

Expected: FAIL because `SubjectCategory` and `SubjectCategoryRegistry` do not exist.

- [ ] **Step 3: Add category models and additive migrations**

Create `SubjectCategory` with `category_code`, `name`, `normalized_name`, `aliases`, `source`, `created_by_user_id`, `is_active`, and timestamps. Add nullable `subject_category_id` to `KnowledgeRepository`, `KnowledgeDocument`, `GeneratedResource`, and `Question`, plus `detected_subject_category_id` to `KnowledgeDocument`. Extend `_run_lightweight_migrations` for every new column without dropping existing data.

- [ ] **Step 4: Implement deterministic category resolution**

```python
import hashlib
import re
import unicodedata
from sqlalchemy.exc import IntegrityError
from database import SubjectCategory

DEFAULT_SUBJECTS = {
    "Python": ["python编程", "python语言"],
    "数据结构": ["数据结构与算法"],
    "高等数学": ["高数", "大学高数"],
    "线性代数": ["线代"],
    "大学英语": ["英语", "大学英文"],
    "物理": ["大学物理"],
    "人工智能": ["AI", "机器智能"],
}

def normalize_subject_name(value: str) -> str:
    value = unicodedata.normalize("NFKC", value or "").strip().casefold()
    return re.sub(r"[\s\-_·]+", "", value)

def category_code_for(name: str) -> str:
    digest = hashlib.sha256(normalize_subject_name(name).encode("utf-8")).hexdigest()
    return f"subject_{digest[:12]}"
```

`SubjectCategoryRegistry.resolve` must seed `DEFAULT_SUBJECTS`, query `normalized_name`, then scan the small alias sets. If absent, insert a new category with `category_code_for(name)`. On `IntegrityError`, rollback and fetch the winning row so concurrent requests reuse it.

- [ ] **Step 5: Run category tests**

Run: `cd backend; python -m pytest tests/test_subject_categories.py -q`

Expected: all category registry tests PASS.

- [ ] **Step 6: Commit the registry**

```powershell
git add backend/database.py backend/knowledge/subject_categories.py backend/tests/test_subject_categories.py
git commit -m "feat: register stable subject categories"
```

### Task 2: Persist provisional documents and classification state

**Files:**
- Modify: `backend/database.py:275-336`
- Modify: `backend/knowledge/repository.py:1-290`
- Test: `backend/tests/test_knowledge_repository.py`

- [ ] **Step 1: Write failing repository tests**

Add tests proving deduplication ignores the provisional subject and that classification can pause and resume:

```python
def test_duplicate_upload_is_reused_across_subjects():
    store, session, user, _ = make_store()
    try:
        first = store.create_document(user.id, None, "lesson.pdf", b"same")
        second = store.create_document(user.id, "数学", "renamed.pdf", b"same")
        assert second.created is False
        assert second.document.id == first.document.id
    finally:
        session.close()


def test_classification_state_can_pause_and_confirm():
    store, session, user, _ = make_store()
    try:
        created = store.create_document(user.id, None, "lesson.pdf", b"pdf")
        store.save_classification(
            created.document.id,
            subject="高等数学",
            category="微积分",
            confidence=0.71,
            candidates=[{"subject": "高等数学", "confidence": 0.71}],
            evidence="内容主要讨论极限与导数",
            language="zh",
        )
        store.pause_for_subject(created.job.id)
        assert store.get_job(created.job.id, user.id).stage == "awaiting_subject_confirmation"
        document = store.get_document(created.document.id, user.id)
        assert document.detected_subject == "高等数学"
        assert document.subject_confirmed_at is None
    finally:
        session.close()
```

- [ ] **Step 2: Run the repository tests and verify failure**

Run: `cd backend; python -m pytest tests/test_knowledge_repository.py -q`

Expected: FAIL because `subject=None`, `save_classification`, and `pause_for_subject` are not supported.

- [ ] **Step 3: Add additive model fields and migration**

Add the following columns to `KnowledgeDocument` and the lightweight SQLite migration map:

```python
detected_subject = Column(String, nullable=True, index=True)
detected_category = Column(String, nullable=True)
classification_confidence = Column(Float, nullable=True)
classification_candidates = Column(JSON, default=list)
classification_evidence = Column(Text, nullable=True)
classification_language = Column(String, nullable=True)
subject_source = Column(String, nullable=True)
subject_confirmed_at = Column(DateTime, nullable=True)
```

Use SQL declarations that preserve existing installations:

```python
knowledge_document_columns = {
    "detected_subject": "VARCHAR",
    "detected_category": "VARCHAR",
    "classification_confidence": "FLOAT",
    "classification_candidates": "JSON",
    "classification_evidence": "TEXT",
    "classification_language": "VARCHAR",
    "subject_source": "VARCHAR",
    "subject_confirmed_at": "DATETIME",
}
for name, declaration in knowledge_document_columns.items():
    if name not in existing_knowledge_document_columns:
        connection.execute(text(
            f"ALTER TABLE knowledge_documents ADD COLUMN {name} {declaration}"
        ))
```

- [ ] **Step 4: Implement provisional persistence**

Define an internal local-only subject and make the hash query independent of subject:

```python
PENDING_SUBJECT = "__pending__"

def create_document(self, user_id, subject, filename, content, *, mime_type="application/octet-stream"):
    normalized_subject = (subject or "").strip() or PENDING_SUBJECT
    digest = hashlib.sha256(content).hexdigest()
    existing = self.session.query(KnowledgeDocument).filter(
        KnowledgeDocument.user_id == user_id,
        KnowledgeDocument.file_sha256 == digest,
        KnowledgeDocument.deleted_at.is_(None),
    ).first()
    if existing:
        job = self.session.query(KnowledgeJob).filter(
            KnowledgeJob.document_id == existing.id
        ).order_by(KnowledgeJob.id.desc()).first()
        if not job:
            job = KnowledgeJob(document_id=existing.id, user_id=user_id)
            self.session.add(job)
            self.session.commit()
            self.session.refresh(job)
        return CreateDocumentResult(existing, job, False)
    repository, _ = self.get_or_create_repository(user_id, normalized_subject)
    document = KnowledgeDocument(
        user_id=user_id,
        repository_id=repository.id,
        file_sha256=digest,
        file_name=filename,
        mime_type=mime_type,
        file_size=len(content),
        file_content=content,
        subject=normalized_subject,
        status="queued",
    )
    self.session.add(document)
    self.session.flush()
    job = KnowledgeJob(
        document_id=document.id,
        user_id=user_id,
        stage="queued",
        last_successful_stage="queued",
        status="pending",
        checkpoint={},
    )
    self.session.add(job)
    self.session.commit()
    self.session.refresh(document)
    self.session.refresh(job)
    return CreateDocumentResult(document, job, True)

def save_classification(self, document_id, **classification):
    document = self.get_document_internal(document_id)
    document.detected_subject = classification.get("subject")
    document.detected_category = classification.get("category")
    document.classification_confidence = classification.get("confidence")
    document.classification_candidates = classification.get("candidates") or []
    document.classification_evidence = classification.get("evidence")
    document.classification_language = classification.get("language")
    self.session.commit()

def pause_for_subject(self, job_id):
    job = self.get_job(job_id)
    job.stage = "awaiting_subject_confirmation"
    job.last_successful_stage = "classifying"
    job.status = "awaiting_input"
    job.retryable = False
    self.session.commit()

def confirm_subject_locally(self, document_id, user_id, subject, *, source):
    document = self.get_document(document_id, user_id)
    repository, _ = self.get_or_create_repository(user_id, subject)
    document.repository_id = repository.id
    document.subject = repository.subject
    document.subject_source = source
    document.subject_confirmed_at = datetime.utcnow()
    self.session.commit()
    self.session.refresh(document)
    return document

def resume_after_subject(self, document_id, user_id):
    document = self.get_document(document_id, user_id)
    job = self.session.query(KnowledgeJob).filter(
        KnowledgeJob.document_id == document.id
    ).order_by(KnowledgeJob.id.desc()).first()
    job.stage = "classifying"
    job.last_successful_stage = "classifying"
    job.status = "pending"
    job.error_code = None
    job.error_message = None
    self.session.commit()
    self.session.refresh(job)
    return job

def sync_output_subjects(self, document_id, user_id, subject):
    self.session.query(GeneratedResource).filter_by(
        source_document_id=document_id, user_id=user_id
    ).update({GeneratedResource.subject: subject}, synchronize_session=False)
    self.session.query(Question).filter_by(
        source_document_id=document_id, owner_user_id=user_id
    ).update({Question.subject: subject}, synchronize_session=False)
    self.session.commit()
```

Import `GeneratedResource` and `Question` from `database`. The provisional repository is local-only and must never be created in ChatDoc.

- [ ] **Step 5: Run repository tests**

Run: `cd backend; python -m pytest tests/test_knowledge_repository.py -q`

Expected: all repository tests PASS.

- [ ] **Step 6: Commit the persistence slice**

```powershell
git add backend/database.py backend/knowledge/repository.py backend/tests/test_knowledge_repository.py
git commit -m "feat: persist knowledge classification state"
```

When confirming locally, resolve the name through `SubjectCategoryRegistry` and write `subject_category_id` on the document and repository. `sync_output_subjects` must write the same category id to generated resources and questions as well as the display name.

### Task 3: Add structured subject classification

**Files:**
- Create: `backend/knowledge/classifier.py`
- Create: `backend/tests/test_knowledge_classifier.py`

- [ ] **Step 1: Write failing classifier tests**

```python
import asyncio
from knowledge.classifier import SubjectClassifier
from knowledge.schemas import StructuredResult, TokenUsage


class FakeSpark:
    def __init__(self, data):
        self.data = data

    async def structured(self, **kwargs):
        return StructuredResult(self.data, TokenUsage(10, 4, 14), "sid")


def test_high_confidence_requires_threshold_and_margin():
    result = asyncio.run(SubjectClassifier(FakeSpark({
        "subject": "高等数学",
        "category": "微积分",
        "confidence": 0.91,
        "alternatives": [{"subject": "数学分析", "confidence": 0.60}],
        "evidence": "讨论极限、导数与积分",
        "language": "zh",
    })).classify("微积分.pdf", "概要", ["导数定义"]))
    assert result.auto_confirm is True
    assert result.subject == "高等数学"


def test_small_margin_requires_confirmation():
    result = asyncio.run(SubjectClassifier(FakeSpark({
        "subject": "人工智能",
        "category": "机器学习",
        "confidence": 0.86,
        "alternatives": [{"subject": "数据结构", "confidence": 0.78}],
        "evidence": "同时包含模型与算法实现",
        "language": "zh",
    })).classify("notes.pdf", "概要", ["模型和树算法"]))
    assert result.auto_confirm is False
```

- [ ] **Step 2: Run tests and verify failure**

Run: `cd backend; python -m pytest tests/test_knowledge_classifier.py -q`

Expected: FAIL because `SubjectClassifier` does not exist.

- [ ] **Step 3: Implement the classifier boundary**

Create immutable result types and the exact schema:

```python
from dataclasses import dataclass, field

SUBJECT_CLASSIFICATION_SCHEMA = {
    "type": "object",
    "properties": {
        "subject": {"type": "string"},
        "category": {"type": "string"},
        "confidence": {"type": "number"},
        "alternatives": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "subject": {"type": "string"},
                "confidence": {"type": "number"},
            },
            "required": ["subject", "confidence"],
        }},
        "evidence": {"type": "string"},
        "language": {"type": "string"},
    },
    "required": ["subject", "category", "confidence", "alternatives", "evidence", "language"],
}

@dataclass(frozen=True)
class SubjectClassification:
    subject: str
    category: str
    confidence: float
    alternatives: list[dict] = field(default_factory=list)
    evidence: str = ""
    language: str = ""
    auto_confirm: bool = False
    usage: object | None = None
```

`SubjectClassifier.classify` must clamp confidence to `[0, 1]`, remove empty or duplicate candidates, calculate `margin = confidence - second_confidence`, and set `auto_confirm = confidence >= 0.82 and margin >= 0.15`. The prompt must state that filename is weak evidence and content is authoritative.

- [ ] **Step 4: Run classifier tests**

Run: `cd backend; python -m pytest tests/test_knowledge_classifier.py -q`

Expected: all classifier tests PASS.

- [ ] **Step 5: Commit the classifier**

```powershell
git add backend/knowledge/classifier.py backend/tests/test_knowledge_classifier.py
git commit -m "feat: classify document subjects from parsed content"
```

### Task 4: Pause and resume the processing pipeline automatically

**Files:**
- Modify: `backend/knowledge/errors.py`
- Modify: `backend/knowledge/pipeline.py`
- Modify: `backend/knowledge/services.py`
- Modify: `backend/tests/test_knowledge_pipeline.py`

- [ ] **Step 1: Extend fake providers and write failing pipeline tests**

Add `add_files_to_repository` tracking to `FakeChatDoc`, make `FakeSpark` return `submit_subject_classification`, then add:

```python
def test_low_confidence_pauses_before_vectorizing():
    pipeline, store, session, user, created, chatdoc, _ = make_pipeline(
        classification_confidence=0.62
    )
    try:
        asyncio.run(pipeline.run(created.job.id))
        job = store.get_job(created.job.id, user.id)
        assert job.stage == "awaiting_subject_confirmation"
        assert job.status == "awaiting_input"
        assert chatdoc.vectorize_calls == 0
    finally:
        session.close()


def test_transient_stage_retries_three_times_before_failure():
    pipeline, store, session, user, created, chatdoc, _ = make_pipeline()
    chatdoc.transient_failures_remaining = 2
    try:
        asyncio.run(pipeline.run(created.job.id))
        assert store.get_job(created.job.id, user.id).stage == "ready"
        assert chatdoc.upload_calls == 3
    finally:
        session.close()
```

- [ ] **Step 2: Run the focused pipeline tests and verify failure**

Run: `cd backend; python -m pytest tests/test_knowledge_pipeline.py -q`

Expected: FAIL because classification, pause state, and automatic retry do not exist.

- [ ] **Step 3: Add stages and the pause signal**

Add `SubjectConfirmationRequired` in `errors.py`, then define stages:

```python
STAGES = (
    "queued", "uploading", "parsing", "summarizing", "chunking",
    "classifying", "assigning_repository", "vectorizing", "analyzing",
    "generating_resources", "generating_graph", "publishing", "ready",
)
```

The `run` method must catch `SubjectConfirmationRequired` separately and return without calling `record_failure`.

- [ ] **Step 4: Upload unassigned, classify, and assign**

Change `_upload` to call:

```python
uploaded = await self.chatdoc.upload_document(
    document.file_name,
    bytes(document.file_content or b""),
    [],
)
```

Implement `_classify` using the stored summary and `list_chunks`. Save the result and token usage. If `auto_confirm` is false, call `pause_for_subject` and raise `SubjectConfirmationRequired`. If true, call `assignment.confirm_pending(document.id, document.user_id, result.subject, source="ai")`; this only updates the local subject and repository reference, so the next stage remains the single owner of remote repository membership.

If the classifier still raises a transient provider error after the third automatic attempt, save an empty classification result with evidence `自动识别暂不可用，请手动确认科目`, pause the job, and raise `SubjectConfirmationRequired` instead of marking the whole document failed.

Implement `_assign_repository` idempotently: create the remote repository only when missing, add the remote file, reject a non-empty `failedList`, and mark `assigned_remote_repo_id` in the job checkpoint so a resumed job never adds the same membership twice.

- [ ] **Step 5: Retry only transient errors**

Wrap every stage handler:

```python
async def _run_stage_with_retry(self, handler, document_id):
    for attempt in range(1, 4):
        try:
            return await handler(document_id)
        except XfyunTransientError:
            if attempt == 3:
                raise
            await asyncio.sleep(self.retry_base_delay * (2 ** (attempt - 1)))
```

Set `retry_base_delay=0` in tests and a small production default such as `0.75` seconds.

- [ ] **Step 6: Run pipeline tests**

Run: `cd backend; python -m pytest tests/test_knowledge_pipeline.py -q`

Expected: all pipeline tests PASS, including no vectorization before low-confidence confirmation.

- [ ] **Step 7: Commit the pipeline slice**

```powershell
git add backend/knowledge/errors.py backend/knowledge/pipeline.py backend/knowledge/services.py backend/tests/test_knowledge_pipeline.py
git commit -m "feat: pause ambiguous knowledge imports"
```

### Task 5: Confirm and migrate subjects consistently

**Files:**
- Create: `backend/knowledge/subject_assignment.py`
- Modify: `backend/knowledge/clients/chatdoc.py`
- Modify: `backend/knowledge/repository.py`
- Create: `backend/tests/test_subject_assignment.py`
- Modify: `backend/tests/test_chatdoc_client.py`

- [ ] **Step 1: Write failing remote migration tests**

```python
def test_assignment_adds_new_repo_before_local_commit_and_removes_old():
    service, store, chatdoc, document = make_assignment_service(ready=True)
    asyncio.run(service.migrate_ready(document.id, document.user_id, "高等数学"))
    assert chatdoc.calls == [
        ("add", "repo-new", ["file-1"]),
        ("remove", "repo-old", ["file-1"]),
    ]
    updated = store.get_document(document.id, document.user_id)
    assert updated.subject == "高等数学"


def test_remove_failure_preserves_original_local_subject():
    service, store, chatdoc, document = make_assignment_service(ready=True)
    chatdoc.remove_error = XfyunTransientError("temporary")
    with pytest.raises(XfyunTransientError):
        asyncio.run(service.migrate_ready(document.id, document.user_id, "高等数学"))
    assert store.get_document(document.id, document.user_id).subject == "物理"
```

- [ ] **Step 2: Run tests and verify failure**

Run: `cd backend; python -m pytest tests/test_subject_assignment.py tests/test_chatdoc_client.py -q`

Expected: FAIL because subject assignment and repository removal are not implemented.

- [ ] **Step 3: Add ChatDoc removal support**

```python
async def remove_files_from_repository(self, repo_id: str, file_ids: list[str]) -> list[str]:
    payload = await self._request(
        "POST",
        "/openapi/v1/repo/file/remove",
        json_body={"repoId": repo_id, "fileIds": file_ids},
    )
    return [str(item) for item in (payload.get("data") or {}).get("failedList", [])]
```

Add a client test asserting endpoint, JSON body, and failed-list parsing.

- [ ] **Step 4: Implement `SubjectAssignmentService`**

The service must expose two operations:

1. `confirm_pending` verifies ownership, normalizes the subject, rejects an empty or `__pending__` value, and calls `confirm_subject_locally`. It does not enqueue jobs or touch ChatDoc repositories.
2. `migrate_ready` verifies ownership, creates/reuses the target local and remote repository, adds the remote file to the target repository, removes it from the previous remote repository when different, and only then calls `confirm_subject_locally` plus `sync_output_subjects`.

Implement the service with these public methods:

```python
from database import KnowledgeDocument
from knowledge.errors import KnowledgeError, XfyunAPIError
from knowledge.repository import PENDING_SUBJECT


class SubjectAssignmentService:
    def __init__(self, repository, chatdoc):
        self.repository = repository
        self.chatdoc = chatdoc

    def _document_and_subject(self, document_id, user_id, subject):
        document = self.repository.get_document(document_id, user_id)
        if not document:
            raise KnowledgeError("document not found")
        normalized = subject.strip()
        if not normalized or normalized == PENDING_SUBJECT:
            raise KnowledgeError("invalid subject")
        return document, normalized

    def confirm_pending(
        self, document_id: int, user_id: int, subject: str, *, source: str
    ) -> KnowledgeDocument:
        document, normalized = self._document_and_subject(
            document_id, user_id, subject
        )
        return self.repository.confirm_subject_locally(
            document.id, user_id, normalized, source=source
        )

    async def _ensure_remote_repository(self, repository):
        if repository.remote_repo_id:
            return repository
        remote_id = await self.chatdoc.create_repository(
            repository.name,
            description=f"{repository.subject} 学习资料",
            tags=[repository.subject, "智能学习平台"],
        )
        self.repository.set_remote_repository(repository.id, remote_id)
        return self.repository.get_repository(repository.id)

    async def migrate_ready(
        self, document_id: int, user_id: int, subject: str
    ) -> KnowledgeDocument:
        document, normalized = self._document_and_subject(
            document_id, user_id, subject
        )
        if document.subject == normalized:
            return document
        old_repository = self.repository.get_repository(document.repository_id)
        target_repository, _ = self.repository.get_or_create_repository(
            user_id, normalized
        )
        target_repository = await self._ensure_remote_repository(target_repository)
        failed = await self.chatdoc.add_files_to_repository(
            target_repository.remote_repo_id, [document.remote_file_id]
        )
        if failed:
            raise XfyunAPIError("target repository rejected the document")
        old_remote_id = getattr(old_repository, "remote_repo_id", None)
        try:
            if old_remote_id and old_remote_id != target_repository.remote_repo_id:
                failed = await self.chatdoc.remove_files_from_repository(
                    old_remote_id, [document.remote_file_id]
                )
                if failed:
                    raise XfyunAPIError("source repository rejected removal")
            updated = self.repository.confirm_subject_locally(
                document.id, user_id, normalized, source="user"
            )
            self.repository.sync_output_subjects(document.id, user_id, normalized)
            return updated
        except Exception:
            await self.chatdoc.remove_files_from_repository(
                target_repository.remote_repo_id, [document.remote_file_id]
            )
            if old_remote_id and old_remote_id != target_repository.remote_repo_id:
                await self.chatdoc.add_files_to_repository(
                    old_remote_id, [document.remote_file_id]
                )
            raise
```

- [ ] **Step 5: Run subject assignment and client tests**

Run: `cd backend; python -m pytest tests/test_subject_assignment.py tests/test_chatdoc_client.py -q`

Expected: all selected tests PASS.

- [ ] **Step 6: Commit subject assignment**

```powershell
git add backend/knowledge/subject_assignment.py backend/knowledge/clients/chatdoc.py backend/knowledge/repository.py backend/tests/test_subject_assignment.py backend/tests/test_chatdoc_client.py
git commit -m "feat: synchronize knowledge subject assignments"
```

### Task 6: Expose confirmation and correction APIs

**Files:**
- Modify: `backend/knowledge/router.py`
- Modify: `backend/knowledge/services.py`
- Modify: `backend/tests/test_knowledge_api.py`

- [ ] **Step 1: Write failing API tests**

```python
def test_upload_without_subject_and_confirm_ambiguous_document():
    client, services, store, session, user, _ = make_client()
    try:
        response = client.post(
            "/api/knowledge/documents",
            data={"user_id": user.id},
            files={"file": ("limits.pdf", b"pdf", "application/pdf")},
        )
        assert response.status_code == 202
        document_id = response.json()["document_id"]
        confirmed = client.post(
            f"/api/knowledge/documents/{document_id}/subject/confirm",
            json={"user_id": user.id, "subject": "高等数学"},
        )
        assert confirmed.status_code == 202
        assert services.assignment.confirm_calls[-1]["subject"] == "高等数学"
        assert services.pipeline.enqueued[-1] == response.json()["job_id"]
    finally:
        session.close()


def test_subject_confirmation_rejects_another_user():
    client, _, store, session, user, other = make_client()
    try:
        document = store.create_document(user.id, None, "x.pdf", b"pdf").document
        response = client.post(
            f"/api/knowledge/documents/{document.id}/subject/confirm",
            json={"user_id": other.id, "subject": "数学"},
        )
        assert response.status_code == 404
    finally:
        session.close()
```

- [ ] **Step 2: Run API tests and verify failure**

Run: `cd backend; python -m pytest tests/test_knowledge_api.py -q`

Expected: FAIL because upload still requires subject and confirmation endpoints do not exist.

- [ ] **Step 3: Serialize classification state**

Return this shape from list and detail serialization:

```python
"subject": None if document.subject == PENDING_SUBJECT else document.subject,
"classification": {
    "subject": document.detected_subject,
    "category": document.detected_category,
    "confidence": document.classification_confidence,
    "candidates": document.classification_candidates or [],
    "evidence": document.classification_evidence,
    "language": document.classification_language,
    "source": document.subject_source,
},
"requires_subject_confirmation": job.stage == "awaiting_subject_confirmation",
"subject_category": services.categories.serialize(document.subject_category_id),
```

Add `awaiting_subject_confirmation: 48` and `classifying: 45` to `STAGE_PROGRESS`.

- [ ] **Step 4: Add request models and endpoints**

```python
class SubjectAssignmentRequest(BaseModel):
    user_id: int
    subject: str = Field(min_length=1, max_length=100)

@knowledge_router.post("/documents/{document_id}/subject/confirm", status_code=202)
async def confirm_document_subject(document_id: int, request: SubjectAssignmentRequest, services=Depends(get_knowledge_services)):
    document = services.repository.get_document(document_id, request.user_id)
    if not document:
        raise HTTPException(status_code=404, detail="知识文档不存在")
    if not services.repository.requires_subject_confirmation(document_id, request.user_id):
        raise HTTPException(status_code=409, detail="当前资料不需要科目确认")
    updated = services.assignment.confirm_pending(
        document_id, request.user_id, request.subject, source="user"
    )
    job = services.repository.resume_after_subject(document_id, request.user_id)
    await services.pipeline.enqueue(job.id)
    return {
        "document_id": updated.id,
        "job_id": job.id,
        "subject": updated.subject,
        "status": "resumed",
    }
```

Add a `PATCH /documents/{document_id}/subject` endpoint using the same request model and `assignment.migrate_ready`. Change upload `subject` to `Form(None)`.

Add `GET /api/subject-categories` and extend `/api/subjects` with a `categories` array while preserving the existing `subjects` array. Confirmation responses must include `subject_category: {id, category_code, name}`.

- [ ] **Step 5: Run API tests**

Run: `cd backend; python -m pytest tests/test_knowledge_api.py -q`

Expected: all API tests PASS.

- [ ] **Step 6: Commit API changes**

```powershell
git add backend/knowledge/router.py backend/knowledge/services.py backend/tests/test_knowledge_api.py
git commit -m "feat: expose knowledge subject confirmation APIs"
```

### Task 7: Replace the manual uploader with immediate batch import

**Files:**
- Create: `frontend/src/utils/knowledgeImports.mjs`
- Create: `frontend/tests/knowledge-imports.test.mjs`
- Modify: `frontend/src/components/knowledge/DocumentUploader.vue`
- Modify: `frontend/src/api.js:336-345`
- Modify: `frontend/src/views/KnowledgeWorkspace.vue:170-390`

- [ ] **Step 1: Write failing batch utility tests**

```javascript
import test from 'node:test'
import assert from 'node:assert/strict'
import { validateKnowledgeBatch } from '../src/utils/knowledgeImports.mjs'

test('accepts up to ten supported files and reports each rejection', () => {
  const valid = Array.from({ length: 10 }, (_, index) => ({
    name: `lesson-${index}.pdf`, size: 1024
  }))
  assert.equal(validateKnowledgeBatch(valid).accepted.length, 10)
  const result = validateKnowledgeBatch([
    ...valid,
    { name: 'too-many.pdf', size: 1024 },
    { name: 'unsafe.exe', size: 10 },
  ])
  assert.equal(result.accepted.length, 10)
  assert.equal(result.rejected.length, 2)
})
```

- [ ] **Step 2: Run the frontend test and verify failure**

Run: `node --test frontend/tests/knowledge-imports.test.mjs`

Expected: FAIL because the utility does not exist.

- [ ] **Step 3: Implement deterministic batch validation**

```javascript
export const MAX_KNOWLEDGE_FILES = 10
export const MAX_KNOWLEDGE_BYTES = 20 * 1024 * 1024
export const KNOWLEDGE_EXTENSIONS = new Set([
  'txt', 'md', 'doc', 'docx', 'pdf', 'xls', 'xlsx', 'csv',
  'jpg', 'jpeg', 'png', 'bmp', 'ppt', 'pptx'
])

export function validateKnowledgeBatch(files = []) {
  const accepted = []
  const rejected = []
  files.forEach((file, index) => {
    const extension = String(file.name || '').split('.').pop().toLowerCase()
    let reason = ''
    if (index >= MAX_KNOWLEDGE_FILES) reason = '单次最多导入 10 份资料'
    else if (!KNOWLEDGE_EXTENSIONS.has(extension)) reason = '不支持该文件格式'
    else if (!file.size) reason = '文件内容为空'
    else if (file.size > MAX_KNOWLEDGE_BYTES) reason = '单文件不能超过 20MB'
    ;(reason ? rejected : accepted).push(reason ? { file, reason } : file)
  })
  return { accepted, rejected }
}
```

- [ ] **Step 4: Make `DocumentUploader` submit immediately**

Enable `multiple`, set `:limit="10"`, remove the subject selector and submit button, and emit one batch after selection:

```javascript
function submitSelection(uploadFiles) {
  const rawFiles = uploadFiles.map((item) => item.raw).filter(Boolean)
  const { accepted, rejected } = validateKnowledgeBatch(rawFiles)
  rejected.forEach(({ file, reason }) => ElMessage.warning(`${file.name}：${reason}`))
  if (accepted.length) emit('submit', { files: accepted })
  uploadRef.value?.clearFiles()
}
```

Guard duplicate `on-change` emissions by scheduling one microtask and reading the upload component's current file list once.

- [ ] **Step 5: Orchestrate independent uploads**

Change `uploadKnowledgeDocument(file, userId)` so it does not append `subject`. In `KnowledgeWorkspace`, replace the boolean with `uploadingCount` and upload each file independently:

```javascript
async function uploadBatch({ files }) {
  uploadOpen.value = false
  const results = await Promise.allSettled(files.map(async (file) => {
    uploadingCount.value += 1
    try {
      return await api.uploadKnowledgeDocument(file, user.value.id)
    } finally {
      uploadingCount.value -= 1
    }
  }))
  const succeeded = results.filter((item) => item.status === 'fulfilled')
  const failed = results.length - succeeded.length
  await loadDocuments()
  if (succeeded.length) ElMessage.success(`已提交 ${succeeded.length} 份资料，AI 正在识别科目`)
  if (failed) ElMessage.warning(`${failed} 份资料提交失败，可重新导入`)
}
```

- [ ] **Step 6: Run batch tests and frontend build**

Run: `node --test frontend/tests/knowledge-imports.test.mjs frontend/tests/knowledge-jobs.test.mjs`

Expected: all selected Node tests PASS.

Run: `cd frontend; npm run build`

Expected: Vite exits 0.

- [ ] **Step 7: Commit batch import**

```powershell
git add frontend/src/utils/knowledgeImports.mjs frontend/tests/knowledge-imports.test.mjs frontend/src/components/knowledge/DocumentUploader.vue frontend/src/api.js frontend/src/views/KnowledgeWorkspace.vue
git commit -m "feat: import knowledge files in batches"
```

### Task 8: Add pending-confirmation and correction UI

**Files:**
- Create: `frontend/src/components/knowledge/SubjectConfirmation.vue`
- Modify: `frontend/src/utils/knowledgeJobs.mjs`
- Modify: `frontend/tests/knowledge-jobs.test.mjs`
- Modify: `frontend/src/components/knowledge/ProcessingTimeline.vue`
- Modify: `frontend/src/components/knowledge/DocumentLibrary.vue`
- Modify: `frontend/src/components/knowledge/DocumentDetail.vue`
- Modify: `frontend/src/views/KnowledgeWorkspace.vue`
- Modify: `frontend/src/api.js`

- [ ] **Step 1: Write failing waiting-state tests**

```javascript
test('awaiting subject confirmation is visible but stops polling', () => {
  assert.deepEqual(jobPresentation({ stage: 'awaiting_subject_confirmation', progress: 48 }), {
    label: '等待确认科目', progress: 48, tone: 'attention', retryable: false
  })
  assert.equal(isKnowledgeJobActive({
    stage: 'awaiting_subject_confirmation', status: 'awaiting_input'
  }), false)
})
```

- [ ] **Step 2: Run the waiting-state test and verify failure**

Run: `node --test frontend/tests/knowledge-jobs.test.mjs`

Expected: FAIL because the stage has no presentation and is still treated as active.

- [ ] **Step 3: Add classification stage presentation**

Add `classifying`, `awaiting_subject_confirmation`, and `assigning_repository` to `KNOWLEDGE_STAGES` and `STAGE_META`. Update `isKnowledgeJobActive` to stop on `awaiting_subject_confirmation`, `ready`, and `failed`.

- [ ] **Step 4: Build `SubjectConfirmation.vue`**

The component props and events must be:

```javascript
const props = defineProps({
  classification: { type: Object, default: () => ({}) },
  currentSubject: { type: String, default: '' },
  mode: { type: String, default: 'confirm' },
  loading: Boolean,
})
const emit = defineEmits(['confirm', 'cancel'])
```

Initialize the editable subject from `classification.subject || currentSubject`, render candidate buttons, show `Math.round(confidence * 100)%`, display evidence, and emit the trimmed subject. Disable submission when empty or loading.

- [ ] **Step 5: Integrate confirmation and migration**

Add API methods:

```javascript
confirmKnowledgeSubject: (documentId, userId, subject) =>
  api.post(`/knowledge/documents/${documentId}/subject/confirm`, { user_id: userId, subject }),
updateKnowledgeSubject: (documentId, userId, subject) =>
  api.patch(`/knowledge/documents/${documentId}/subject`, { user_id: userId, subject }),
```

`DocumentDetail` must show `SubjectConfirmation` immediately for `requires_subject_confirmation`; otherwise it shows the normal detail and a “修改科目” action. `KnowledgeWorkspace` handles both events, reloads the detail/list, and schedules polling after confirmation.

- [ ] **Step 6: Prioritize pending documents and expose the metric**

Sort in `DocumentLibrary` with waiting documents first, then active, failed, and ready. Add a “待确认” filter option. Replace the least useful hero metric when needed so `summaryMetrics` contains:

```javascript
{ label: '待确认', value: waiting, unit: '份', tone: waiting ? 'warning' : undefined }
```

- [ ] **Step 7: Run frontend tests and build**

Run: `$files = @(Get-ChildItem 'frontend/tests/*.test.mjs','tests/*.test.mjs' | ForEach-Object { $_.FullName }); node --test $files`

Expected: all Node tests PASS.

Run: `cd frontend; npm run build`

Expected: Vite exits 0 with no compilation errors.

- [ ] **Step 8: Commit the confirmation UI**

```powershell
git add frontend/src/components/knowledge/SubjectConfirmation.vue frontend/src/utils/knowledgeJobs.mjs frontend/tests/knowledge-jobs.test.mjs frontend/src/components/knowledge/ProcessingTimeline.vue frontend/src/components/knowledge/DocumentLibrary.vue frontend/src/components/knowledge/DocumentDetail.vue frontend/src/views/KnowledgeWorkspace.vue frontend/src/api.js
git commit -m "feat: confirm ambiguous knowledge subjects"
```

### Task 9: Verify the full intelligent knowledge workflow

**Files:**
- Modify: `backend/tests/test_xfyun_live.py`
- Modify: `README.md`

- [ ] **Step 1: Extend the opt-in live test**

Add an environment-gated test that uploads without `repoIds`, classifies a short unambiguous document, creates a temporary repository, adds the file, and deletes the remote file in `finally`. Assert the structured result contains a non-empty subject and confidence between zero and one. Never print credentials.

- [ ] **Step 2: Update documentation**

Document:

- immediate batch import up to 10 files;
- high-confidence automatic classification thresholds;
- stable category codes, alias reuse, and automatic creation for list-external subjects;
- low-confidence confirmation and resume;
- confirmation and subject-patch endpoints;
- three automatic transient retries;
- the `XFYUN_LIVE_TEST=1` command and expected remote cleanup.

- [ ] **Step 3: Run the complete backend suite**

Run: `cd backend; python -m pytest tests -q`

Expected: all non-live tests PASS and the live test is skipped unless explicitly enabled.

- [ ] **Step 4: Run the complete frontend suite and build**

Run: `$files = @(Get-ChildItem 'frontend/tests/*.test.mjs','tests/*.test.mjs' | ForEach-Object { $_.FullName }); node --test $files`

Expected: all Node tests PASS.

Run: `cd frontend; npm run build`

Expected: Vite exits 0.

- [ ] **Step 5: Run the opt-in Xfyun smoke test once**

Run: `cd backend; $env:XFYUN_LIVE_TEST='1'; python -m pytest tests/test_xfyun_live.py -q; Remove-Item Env:XFYUN_LIVE_TEST`

Expected: PASS; the test removes its temporary ChatDoc file in `finally`.

- [ ] **Step 6: Browser-test the user workflow**

Run the local app, open `/resources/manage`, and verify:

1. selecting two files starts two uploads without a subject field or start button;
2. a low-confidence document renders candidate subjects and evidence;
3. confirming a subject changes the stage and processing resumes automatically;
4. a ready document can change subject and retains its generated resources;
5. resource, practice, graph, and tutor navigation still carry `document_id` and `subject`.

Capture the final desktop screenshot and inspect it for clipped content, invalid nested controls, unreadable confidence text, and mobile-width overflow.

- [ ] **Step 7: Run final safety checks**

Run: `git diff --check`

Expected: exit 0.

Run:

```powershell
rg -n --hidden -g '!backend/.env' -g '!**/*.db' -g '!**/node_modules/**' -g '!frontend/dist/**' -g '!.git/**' 'sk-[A-Za-z0-9_-]{12,}|APIpassword\s*=\s*[^\s#]+|APISecret\s*=\s*[^\s#]+' .
```

Expected: no credential values in tracked or untracked source files.

- [ ] **Step 8: Commit verification and docs**

```powershell
git add backend/tests/test_xfyun_live.py README.md
git commit -m "test: verify intelligent knowledge import"
```
