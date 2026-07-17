# Xfyun Knowledge Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the legacy local material workflow with a persistent Xfyun ChatDoc + Spark X2 pipeline that publishes cited learning resources, private questions, knowledge graphs, retrieval, and tutoring context into the existing platform.

**Architecture:** Add a focused `backend/knowledge/` package whose clients isolate Xfyun protocols, whose repository owns persistence, and whose pipeline owns resumable state transitions. Keep FastAPI route assembly in `main.py`, publish into the existing resource/question tables through one idempotent publisher, and replace the oversized tools view with a componentized Vue workspace. Legacy material tables remain read-only and are not deleted.

**Tech Stack:** Python 3, FastAPI, SQLAlchemy, httpx, python-dotenv, SQLite, pytest, Vue 3, Element Plus, Node test runner, Vite, Xfyun ChatDoc API, Spark X2 HTTP API.

---

## File map

### Backend files to create

- `backend/knowledge/__init__.py` — package exports and service construction.
- `backend/knowledge/config.py` — environment-only Xfyun settings.
- `backend/knowledge/errors.py` — stable domain exceptions and Xfyun error mapping.
- `backend/knowledge/clients/chatdoc.py` — ChatDoc signing, document, repository, vector search, and SSE methods.
- `backend/knowledge/clients/spark.py` — Spark X2 chat, Function Call, usage, and streaming methods.
- `backend/knowledge/schemas.py` — normalized document, chunk, graph, usage, and job payloads.
- `backend/knowledge/repository.py` — SQLAlchemy persistence and idempotency operations.
- `backend/knowledge/pipeline.py` — resumable stage machine and worker recovery.
- `backend/knowledge/retriever.py` — normalized hybrid retrieval and citations.
- `backend/knowledge/publisher.py` — idempotent resource/question/graph publishing.
- `backend/knowledge/router.py` — `/api/integrations/xfyun` and `/api/knowledge` routes.
- `backend/tests/test_xfyun_config.py` — safe configuration/status behavior.
- `backend/tests/test_chatdoc_client.py` — signing and response/error contracts.
- `backend/tests/test_spark_client.py` — structured calls, thinking modes, and usage.
- `backend/tests/test_knowledge_repository.py` — idempotency and ownership.
- `backend/tests/test_knowledge_pipeline.py` — state transitions, retry, and recovery.
- `backend/tests/test_knowledge_api.py` — upload, status, detail, search, delete, and graph API.
- `backend/tests/test_knowledge_publisher.py` — downstream publication and deduplication.
- `backend/tests/test_knowledge_integration.py` — tutor/path/resource retrieval integration.
- `backend/tests/test_xfyun_live.py` — opt-in real API smoke test.

### Backend files to modify

- `backend/requirements.txt` — add `python-dotenv`.
- `backend/database.py:28-49,174-254` — extend question/resource models and add new knowledge tables.
- `backend/main.py:1-40,1946-2084,2553-2703` — include knowledge router and replace local retrieval entry points.
- `backend/agents/base.py:1-71` — remove hardcoded Moonshot client and delegate to Spark client.
- `backend/agents/tutoring_agent.py:24-55` — accept normalized citations/context.
- `backend/agents/path_agent.py:35-80` — accept knowledge summary and prerequisites.

### Frontend files to create

- `frontend/src/views/KnowledgeWorkspace.vue` — tools page composition and data orchestration.
- `frontend/src/components/knowledge/DocumentUploader.vue` — format/size validation and upload.
- `frontend/src/components/knowledge/ProcessingTimeline.vue` — stage progress and retry.
- `frontend/src/components/knowledge/DocumentLibrary.vue` — document list and selection.
- `frontend/src/components/knowledge/DocumentDetail.vue` — summary, chunks, resources, questions, graph, and citations.
- `frontend/src/components/knowledge/DocumentChat.vue` — selected document/repository SSE chat.
- `frontend/src/utils/knowledgeJobs.mjs` — pure stage/progress/error mapping.
- `frontend/tests/knowledge-jobs.test.mjs` — state mapping tests.

### Frontend files to modify

- `frontend/src/views/ResourceManager.vue:1-7` — mount `KnowledgeWorkspace`.
- `frontend/src/api.js:307-334` — expose knowledge endpoints and SSE helper.
- `frontend/src/views/AITutor.vue:392-450` — consume normalized knowledge citations.
- `frontend/src/views/KnowledgeGraph.vue:260-606` — load backend nodes/edges instead of synthesizing document graph locally.
- `frontend/src/views/ResourceHub.vue:897-978` — preserve and display document citations.
- `frontend/src/views/PracticeCenter.vue` — request user-private generated questions alongside public questions.

### Documentation/config files

- `backend/.env.example` — safe variable names and endpoint defaults.
- `README.md` — Xfyun setup, supported formats, smoke test, and cost controls.

---

### Task 1: Safe Xfyun configuration and status endpoint

**Files:**
- Create: `backend/knowledge/config.py`
- Create: `backend/knowledge/errors.py`
- Create: `backend/knowledge/router.py`
- Create: `backend/tests/test_xfyun_config.py`
- Create: `backend/.env.example`
- Modify: `backend/requirements.txt`
- Modify: `backend/main.py:1-40`

- [ ] **Step 1: Write failing configuration tests**

```python
def test_settings_report_flags_without_exposing_secrets(monkeypatch):
    monkeypatch.setenv("XFYUN_CHATDOC_APP_ID", "app12345")
    monkeypatch.setenv("XFYUN_CHATDOC_SECRET", "secret-value")
    monkeypatch.setenv("XFYUN_SPARK_API_PASSWORD", "password-value")
    status = XfyunSettings.from_env().public_status()
    assert status == {
        "chatdoc_configured": True,
        "spark_configured": True,
        "spark_model": "spark-x",
    }
    assert "secret" not in repr(status).lower()
    assert "password-value" not in repr(status)


def test_status_endpoint_never_returns_credentials(client):
    response = client.get("/api/integrations/xfyun/status")
    assert response.status_code == 200
    assert set(response.json()) == {"chatdoc_configured", "spark_configured", "spark_model"}
```

- [ ] **Step 2: Run the test and verify RED**

Run: `python -m pytest backend/tests/test_xfyun_config.py -q`

Expected: collection fails because `backend.knowledge.config` does not exist.

- [ ] **Step 3: Implement settings and the read-only status route**

```python
@dataclass(frozen=True)
class XfyunSettings:
    chatdoc_app_id: str
    chatdoc_secret: str
    chatdoc_base_url: str
    spark_api_password: str
    spark_base_url: str
    spark_model: str

    @classmethod
    def from_env(cls) -> "XfyunSettings":
        load_dotenv(Path(__file__).resolve().parents[1] / ".env")
        return cls(
            chatdoc_app_id=os.getenv("XFYUN_CHATDOC_APP_ID", "").strip(),
            chatdoc_secret=os.getenv("XFYUN_CHATDOC_SECRET", "").strip(),
            chatdoc_base_url=os.getenv("XFYUN_CHATDOC_BASE_URL", "https://chatdoc.xfyun.cn").rstrip("/"),
            spark_api_password=os.getenv("XFYUN_SPARK_API_PASSWORD", "").strip(),
            spark_base_url=os.getenv("XFYUN_SPARK_BASE_URL", "https://spark-api-open.xf-yun.com/x2").rstrip("/"),
            spark_model=os.getenv("XFYUN_SPARK_MODEL", "spark-x").strip(),
        )

    def public_status(self) -> dict:
        return {
            "chatdoc_configured": bool(self.chatdoc_app_id and self.chatdoc_secret),
            "spark_configured": bool(self.spark_api_password),
            "spark_model": self.spark_model,
        }
```

Add `GET /api/integrations/xfyun/status`, include the router from `main.py`, add `python-dotenv`, and create `.env.example` with blank credential values.

- [ ] **Step 4: Run the focused tests and verify GREEN**

Run: `python -m pytest backend/tests/test_xfyun_config.py -q`

Expected: all tests pass and the response contains no secret values or lengths.

- [ ] **Step 5: Commit the configuration slice**

```powershell
git add backend/knowledge backend/tests/test_xfyun_config.py backend/.env.example backend/requirements.txt backend/main.py
git commit -m "feat: add safe xfyun configuration"
```

### Task 2: ChatDoc API client

**Files:**
- Create: `backend/knowledge/clients/__init__.py`
- Create: `backend/knowledge/clients/chatdoc.py`
- Create: `backend/knowledge/schemas.py`
- Create: `backend/tests/test_chatdoc_client.py`

- [ ] **Step 1: Write failing signing and protocol tests**

```python
def test_signature_matches_documented_algorithm():
    signature = build_chatdoc_signature("app123", "secret456", 1700000000)
    auth = hashlib.md5(b"app1231700000000").hexdigest()
    expected = base64.b64encode(hmac.new(b"secret456", auth.encode(), hashlib.sha1).digest()).decode()
    assert signature == expected


@pytest.mark.asyncio
async def test_upload_uses_auto_ocr_summary_and_step_by_step(http_mock, client):
    http_mock.post("/openapi/v1/file/upload", json={"code": 0, "data": {"fileId": "file-1"}})
    result = await client.upload_document("lesson.pdf", b"pdf", ["repo-1"])
    assert result.file_id == "file-1"
    request = http_mock.last_request
    assert b'parseType' in request.content and b'AUTO' in request.content
    assert b'needSummary' in request.content and b'true' in request.content
    assert b'stepByStep' in request.content and b'true' in request.content
```

Add tests for status, summary, split, embedding, chunks, repo create/add, hybrid search (`es=true`, `embedding=true`, `reRank=true`), delete, timeout, `405`, quota errors, and malformed JSON.

- [ ] **Step 2: Run the client tests and verify RED**

Run: `python -m pytest backend/tests/test_chatdoc_client.py -q`

Expected: import failure for `XfyunChatDocClient`.

- [ ] **Step 3: Implement the normalized client**

```python
class XfyunChatDocClient:
    def __init__(self, settings: XfyunSettings, http: httpx.AsyncClient):
        self.settings = settings
        self.http = http

    async def _request(self, method: str, path: str, *, data=None, json_body=None, files=None) -> dict:
        timestamp = int(time.time())
        headers = build_chatdoc_headers(self.settings, timestamp)
        response = await self.http.request(
            method,
            f"{self.settings.chatdoc_base_url}{path}",
            headers=headers,
            data=data,
            json=json_body,
            files=files,
        )
        payload = response.json()
        if response.status_code >= 400 or payload.get("code") not in (None, 0):
            raise map_chatdoc_error(response.status_code, payload)
        return payload

    async def upload_document(self, filename: str, content: bytes, repo_ids: list[str]) -> UploadedDocument:
        payload = await self._request(
            "POST",
            "/openapi/v1/file/upload",
            data={"repoIds": repo_ids, "parseType": "AUTO", "needSummary": "true", "stepByStep": "true"},
            files={"file": (filename, content, "application/octet-stream")},
        )
        return UploadedDocument(file_id=payload["data"]["fileId"], parse_type=payload["data"].get("parseType", "AUTO"))

    async def hybrid_search(self, query: str, *, repo_ids: list[str], file_ids: list[str], top_n: int = 6) -> list[SearchHit]:
        payload = await self._request("POST", "/openapi/v1/vector/search", json_body={
            "repoIds": repo_ids, "fileIds": file_ids, "content": query,
            "topN": top_n, "esTopN": top_n, "es": True, "embedding": True, "reRank": True,
            "chatExtends": {"retrievalFilterPolicy": "REGULAR"},
        })
        return [SearchHit.from_xfyun(item) for item in payload.get("data", [])]
```

Implement the remaining methods through `_request` with this exact map: status `POST /openapi/v1/file/status` (`fileIds`); start/query summary `POST /openapi/v1/file/summary/start|query` (`fileId`); split `POST /openapi/v1/file/split` (custom chunk size); vectorize `POST /openapi/v1/file/embedding`; chunks `POST /openapi/v1/file/chunks`; repository create/add `POST /openapi/v1/repo/create|file/add`; delete `POST /openapi/v1/file/del`. `_request` injects authentication and retries only timeouts, `429`, and transient server errors.

- [ ] **Step 4: Run the ChatDoc tests and verify GREEN**

Run: `python -m pytest backend/tests/test_chatdoc_client.py -q`

Expected: signing, request-shape, normalization, and error tests pass without a live API call.

- [ ] **Step 5: Commit the ChatDoc client**

```powershell
git add backend/knowledge/clients backend/knowledge/schemas.py backend/knowledge/errors.py backend/tests/test_chatdoc_client.py
git commit -m "feat: add xfyun chatdoc client"
```

### Task 3: Spark X2 client and shared Agent migration

**Files:**
- Create: `backend/knowledge/clients/spark.py`
- Create: `backend/tests/test_spark_client.py`
- Modify: `backend/agents/base.py:1-71`
- Modify: `backend/agents/profile_agent.py`
- Modify: `backend/agents/resource_agent.py`
- Modify: `backend/agents/path_agent.py`
- Modify: `backend/agents/tutoring_agent.py`
- Modify: `backend/agents/evaluator_agent.py`
- Modify: `backend/agents/safety_agent.py`

- [ ] **Step 1: Write failing Spark contract tests**

```python
@pytest.mark.asyncio
async def test_structured_call_forces_function_schema(http_mock, client):
    http_mock.post("/chat/completions", json=spark_tool_response("submit_document_analysis", {"title": "树", "concepts": []}, 42))
    result = await client.structured(
        messages=[{"role": "user", "content": "分析"}],
        tool_name="submit_document_analysis",
        schema=DOCUMENT_ANALYSIS_SCHEMA,
        thinking="disabled",
        max_tokens=1800,
    )
    assert result.data["title"] == "树"
    assert result.usage.total_tokens == 42
```

Add tests for `thinking=auto`, forced tool choice, malformed arguments, streaming content, reasoning-content exclusion, token usage, auth failure, and secret redaction.

- [ ] **Step 2: Run the Spark tests and verify RED**

Run: `python -m pytest backend/tests/test_spark_client.py -q`

Expected: import failure for `XfyunSparkClient`.

- [ ] **Step 3: Implement Spark X2 and compatibility methods**

```python
class XfyunSparkClient:
    async def structured(self, *, messages: list[dict], tool_name: str, schema: dict, thinking: str, max_tokens: int) -> StructuredResult:
        response = await self.http.post(
            f"{self.settings.spark_base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.settings.spark_api_password}"},
            json={
                "model": self.settings.spark_model,
                "messages": messages,
                "stream": False,
                "thinking": {"type": thinking},
                "max_tokens": max_tokens,
                "tools": [{"type": "function", "function": {"name": tool_name, "description": "提交结构化分析结果", "parameters": schema}}],
                "tool_choice": {"type": "function", "name": tool_name},
            },
        )
        payload = response.json()
        call = payload["choices"][0]["message"]["tool_calls"][0]["function"]
        return StructuredResult(data=json.loads(call["arguments"]), usage=TokenUsage.from_xfyun(payload.get("usage", {})))

    async def chat(self, system_prompt: str, user_message: str, temperature: float = 0.7, **_) -> str:
        result = await self.complete([{"role": "user", "content": f"{system_prompt}\n\n{user_message}"}], temperature=temperature)
        return result.content
```

Implement `complete` and `chat_stream` with the same endpoint, bearer header, `model=spark-x`, SSE `[DONE]` termination, and content-only yielding. Build the client from settings in `agents/base.py`, remove the hardcoded Moonshot key, and retain the existing `chat`/`chat_stream` interface so current agents migrate without feature rewrites.

- [ ] **Step 4: Run focused Agent and Spark tests**

Run: `python -m pytest backend/tests/test_spark_client.py backend/tests/test_stage_access.py -q`

Expected: Spark contract passes and existing stage tests do not require a real API.

- [ ] **Step 5: Commit the model migration**

```powershell
git add backend/knowledge/clients/spark.py backend/tests/test_spark_client.py backend/agents
git commit -m "feat: migrate agents to spark x2"
```

### Task 4: Knowledge persistence and schema migration

**Files:**
- Modify: `backend/database.py:28-49,174-254`
- Create: `backend/knowledge/repository.py`
- Create: `backend/tests/test_knowledge_repository.py`

- [ ] **Step 1: Write failing repository tests**

```python
def test_duplicate_upload_reuses_document(repository, user, pdf_bytes):
    first = repository.create_document(user.id, "算法", "lesson.pdf", pdf_bytes)
    second = repository.create_document(user.id, "算法", "lesson.pdf", pdf_bytes)
    assert second.document.id == first.document.id
    assert second.created is False


def test_user_cannot_read_another_users_document(repository, users, document):
    assert repository.get_document(document.id, users.other.id) is None
```

Add tests for one repository per user+subject, checkpoints, usage accumulation, chunk replacement, graph replacement, and source-key deduplication.

- [ ] **Step 2: Run the repository tests and verify RED**

Run: `python -m pytest backend/tests/test_knowledge_repository.py -q`

Expected: missing models/repository failure.

- [ ] **Step 3: Add models and additive migrations**

```python
class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    repository_id = Column(Integer, ForeignKey("knowledge_repositories.id"), index=True)
    remote_file_id = Column(String, unique=True, nullable=True)
    file_sha256 = Column(String(64), index=True, nullable=False)
    subject = Column(String, index=True, nullable=False)
    status = Column(String, default="queued", index=True)
    summary = Column(Text, nullable=True)
    analysis = Column(JSON, default=dict)
    token_usage = Column(JSON, default=dict)
```

Add `KnowledgeRepository`, `KnowledgeJob`, `KnowledgeDocumentChunk`, `KnowledgeNode`, and `KnowledgeEdge`. Extend `GeneratedResource` and `Question` with nullable `source_document_id`; add nullable `owner_user_id` to generated questions. Use the repository's existing additive SQLite migration style and never drop legacy columns/tables.

- [ ] **Step 4: Run repository and schema tests**

Run: `python -m pytest backend/tests/test_knowledge_repository.py -q`

Expected: all idempotency, ownership, and persistence tests pass.

- [ ] **Step 5: Commit persistence**

```powershell
git add backend/database.py backend/knowledge/repository.py backend/tests/test_knowledge_repository.py
git commit -m "feat: persist knowledge pipeline state"
```

### Task 5: Resumable knowledge pipeline

**Files:**
- Create: `backend/knowledge/pipeline.py`
- Create: `backend/tests/test_knowledge_pipeline.py`
- Modify: `backend/knowledge/__init__.py`
- Modify: `backend/main.py` application startup/shutdown hooks

- [ ] **Step 1: Write failing state-machine tests**

```python
@pytest.mark.asyncio
async def test_pipeline_reaches_ready_and_records_checkpoints(pipeline, job):
    await pipeline.run(job.id)
    assert pipeline.repository.get_job(job.id).stage == "ready"
    assert pipeline.repository.get_document(job.document_id, job.user_id).status == "ready"
    assert pipeline.publisher.calls == ["resources", "questions", "graph"]


@pytest.mark.asyncio
async def test_retry_resumes_after_last_successful_stage(pipeline, failed_job):
    await pipeline.retry(failed_job.id)
    assert pipeline.chatdoc.upload_calls == 0
    assert pipeline.chatdoc.vectorize_calls == 1
```

Cover every transition, terminal auth/quota failure, retryable timeout, restart recovery, duplicate dispatch, and concurrency limit 2.

- [ ] **Step 2: Run pipeline tests and verify RED**

Run: `python -m pytest backend/tests/test_knowledge_pipeline.py -q`

Expected: missing `KnowledgePipeline`.

- [ ] **Step 3: Implement explicit stages**

```python
STAGES = (
    "queued", "uploading", "parsing", "summarizing", "chunking",
    "vectorizing", "analyzing", "generating_resources",
    "generating_graph", "publishing", "ready",
)

class KnowledgePipeline:
    async def run(self, job_id: int) -> None:
        job = self.repository.claim_job(job_id)
        if not job:
            return
        try:
            start = STAGES.index(job.stage)
            for stage in STAGES[start + 1:]:
                await self.handlers[stage](job.document_id)
                self.repository.checkpoint(job.id, stage)
                if stage == "ready":
                    break
        except KnowledgeError as exc:
            self.repository.fail_job(job.id, exc.public_code, exc.public_message, exc.retryable)

    async def retry(self, job_id: int) -> None:
        self.repository.requeue_retryable_job(job_id)
        await self.queue.put(job_id)

    async def recover_pending(self) -> None:
        for job_id in self.repository.recoverable_job_ids():
            await self.queue.put(job_id)
```

Each stage loads fresh database state, writes a checkpoint only after success, and stores a sanitized error on failure. Start two worker tasks during FastAPI startup and cancel them cleanly during shutdown.

- [ ] **Step 4: Run pipeline tests and verify GREEN**

Run: `python -m pytest backend/tests/test_knowledge_pipeline.py -q`

Expected: transition, retry, recovery, and concurrency tests pass.

- [ ] **Step 5: Commit the pipeline**

```powershell
git add backend/knowledge/pipeline.py backend/knowledge/__init__.py backend/tests/test_knowledge_pipeline.py backend/main.py
git commit -m "feat: add resumable knowledge pipeline"
```

### Task 6: Knowledge API, retrieval, chat, and deletion

**Files:**
- Modify: `backend/knowledge/router.py`
- Create: `backend/knowledge/retriever.py`
- Create: `backend/tests/test_knowledge_api.py`
- Modify: `backend/main.py:2553-2703`

- [ ] **Step 1: Write failing API tests**

```python
def test_upload_returns_document_and_job(client, user, pdf_file):
    response = client.post(
        "/api/knowledge/documents",
        data={"user_id": user.id, "subject": "数据结构"},
        files={"file": ("tree.pdf", pdf_file, "application/pdf")},
    )
    assert response.status_code == 202
    assert set(response.json()) >= {"document_id", "job_id", "status"}


def test_upload_rejects_oversize_or_unsupported_files(client, user):
    response = client.post("/api/knowledge/documents", data={"user_id": user.id, "subject": "算法"}, files={"file": ("a.exe", b"x", "application/octet-stream")})
    assert response.status_code == 400
```

Add tests for list/detail ownership, progress, retry, hybrid search citations, graph response, SSE chat headers, delete state, and remote delete failure.

- [ ] **Step 2: Run API tests and verify RED**

Run: `python -m pytest backend/tests/test_knowledge_api.py -q`

Expected: upload route returns 404.

- [ ] **Step 3: Implement endpoints and normalized retrieval**

```python
@router.post("/knowledge/documents", status_code=202)
async def upload_document(user_id: int = Form(...), subject: str = Form(...), file: UploadFile = File(...)):
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    validate_upload(file.filename or "", content)
    result = services.repository.create_document(user_id, subject, file.filename or "document", content)
    if result.created:
        await services.pipeline.enqueue(result.job.id)
    return {"document_id": result.document.id, "job_id": result.job.id, "status": result.job.status}

@router.get("/knowledge/jobs/{job_id}")
def get_job(job_id: int, user_id: int):
    job = services.repository.get_owned_job(job_id, user_id)
    if not job:
        raise HTTPException(status_code=404, detail="处理任务不存在")
    return serialize_job(job)

@router.post("/knowledge/search")
async def search(request: KnowledgeSearchRequest):
    hits = await services.retriever.search(
        user_id=request.user_id,
        subject=request.subject,
        query=request.query,
        document_ids=request.document_ids,
        top_n=request.top_n,
    )
    return {"results": [hit.to_dict() for hit in hits]}
```

Accept only official ChatDoc formats, enforce 20 MB, hash bytes before dispatch, return normalized citations, and keep legacy material endpoints available only for read-only compatibility.

- [ ] **Step 4: Run API tests and verify GREEN**

Run: `python -m pytest backend/tests/test_knowledge_api.py -q`

Expected: API behavior and user isolation pass with fake clients.

- [ ] **Step 5: Commit the API slice**

```powershell
git add backend/knowledge/router.py backend/knowledge/retriever.py backend/tests/test_knowledge_api.py backend/main.py
git commit -m "feat: expose knowledge document api"
```

### Task 7: Learning resource, question, and graph publishing

**Files:**
- Create: `backend/knowledge/publisher.py`
- Create: `backend/tests/test_knowledge_publisher.py`
- Modify: `backend/agents/resource_agent.py`
- Modify: `backend/main.py:2037-2155,2360-2410`

- [ ] **Step 1: Write failing publisher tests**

```python
def test_publish_is_idempotent(publisher, analyzed_document):
    first = publisher.publish(analyzed_document)
    second = publisher.publish(analyzed_document)
    assert second.resource_ids == first.resource_ids
    assert publisher.count_resources(analyzed_document.id) == 3
    assert publisher.count_questions(analyzed_document.id) == 5


def test_generated_questions_are_private(publisher, analyzed_document):
    publisher.publish(analyzed_document)
    assert publisher.questions_for_user(analyzed_document.user_id)
    assert not publisher.questions_for_user(analyzed_document.user_id + 1)
```

Add validation tests that reject graph edges referencing missing nodes and resource citations referencing missing chunks.

- [ ] **Step 2: Run publisher tests and verify RED**

Run: `python -m pytest backend/tests/test_knowledge_publisher.py -q`

Expected: missing `IntegrationPublisher`.

- [ ] **Step 3: Implement schema-forced generation and transactional publication**

```python
RESOURCE_PACK_SCHEMA = {
    "type": "object",
    "required": ["resources", "questions"],
    "properties": {
        "resources": {"type": "array", "items": RESOURCE_SCHEMA},
        "questions": {"type": "array", "items": QUESTION_SCHEMA},
    },
}

GRAPH_SCHEMA = {
    "type": "object",
    "required": ["nodes", "edges"],
    "properties": {
        "nodes": {"type": "array", "items": NODE_SCHEMA},
        "edges": {"type": "array", "items": EDGE_SCHEMA},
    },
}
```

Force Spark Function Calls `submit_resource_pack` and `submit_knowledge_graph`, validate references, and publish by stable source keys inside one transaction.

- [ ] **Step 4: Run publisher tests and verify GREEN**

Run: `python -m pytest backend/tests/test_knowledge_publisher.py -q`

Expected: publication, privacy, validation, and deduplication tests pass.

- [ ] **Step 5: Commit downstream publication**

```powershell
git add backend/knowledge/publisher.py backend/tests/test_knowledge_publisher.py backend/agents/resource_agent.py backend/main.py
git commit -m "feat: publish document learning artifacts"
```

### Task 8: Replace the tools page with the knowledge workspace

**Files:**
- Create: `frontend/src/views/KnowledgeWorkspace.vue`
- Create: `frontend/src/components/knowledge/DocumentUploader.vue`
- Create: `frontend/src/components/knowledge/ProcessingTimeline.vue`
- Create: `frontend/src/components/knowledge/DocumentLibrary.vue`
- Create: `frontend/src/components/knowledge/DocumentDetail.vue`
- Create: `frontend/src/components/knowledge/DocumentChat.vue`
- Create: `frontend/src/utils/knowledgeJobs.mjs`
- Create: `frontend/tests/knowledge-jobs.test.mjs`
- Modify: `frontend/src/views/ResourceManager.vue:1-7`
- Modify: `frontend/src/api.js:307-334`

- [ ] **Step 1: Write failing pure UI-state tests**

```javascript
test('maps vectorizing to a stable visible progress state', () => {
  assert.deepEqual(jobPresentation({ stage: 'vectorizing', progress: 52 }), {
    label: '正在构建向量索引',
    progress: 52,
    tone: 'processing',
    retryable: false
  })
})

test('failed job exposes retry only when backend permits it', () => {
  assert.equal(jobPresentation({ stage: 'failed', retryable: true }).retryable, true)
})
```

- [ ] **Step 2: Run the Node test and verify RED**

Run: `node --test frontend/tests/knowledge-jobs.test.mjs`

Expected: module-not-found for `knowledgeJobs.mjs`.

- [ ] **Step 3: Implement state mapping and componentized workspace**

```javascript
export function jobPresentation(job = {}) {
  if (job.stage === 'failed') return { label: job.error_summary || '处理失败', progress: job.progress || 0, tone: 'error', retryable: Boolean(job.retryable) }
  const meta = STAGE_META[job.stage] || STAGE_META.queued
  return { label: meta.label, progress: Number(job.progress || meta.progress), tone: meta.tone, retryable: false }
}
```

Implement upload, polling with cleanup, task retry, document selection, detail tabs, delete confirmation, and SSE document chat. `ResourceManager.vue` mounts `KnowledgeWorkspace`; do not modify the shared sidebar/top-right account shell.

- [ ] **Step 4: Run frontend tests and production build**

Run: `node --test frontend/tests/knowledge-jobs.test.mjs frontend/tests/stage-access.test.mjs frontend/tests/stage-resource-context.test.mjs`

Run: `npm --prefix frontend run build`

Expected: all Node tests pass and Vite exits 0.

- [ ] **Step 5: Commit the new tools page**

```powershell
git add frontend/src/views/KnowledgeWorkspace.vue frontend/src/views/ResourceManager.vue frontend/src/components/knowledge frontend/src/utils/knowledgeJobs.mjs frontend/src/api.js frontend/tests/knowledge-jobs.test.mjs
git commit -m "feat: replace tools page with knowledge workspace"
```

### Task 9: Integrate tutoring, resources, practice, paths, and graph

**Files:**
- Create: `backend/tests/test_knowledge_integration.py`
- Modify: `backend/main.py:1451-1612,1946-2084,2200-2220`
- Modify: `backend/agents/tutoring_agent.py`
- Modify: `backend/agents/path_agent.py`
- Modify: `frontend/src/views/AITutor.vue:392-450`
- Modify: `frontend/src/views/ResourceHub.vue:897-978`
- Modify: `frontend/src/views/PracticeCenter.vue`
- Modify: `frontend/src/views/KnowledgeGraph.vue:260-606`

- [ ] **Step 1: Write failing cross-feature tests**

```python
def test_tutor_uses_chatdoc_citations(client, ready_document, fake_retriever):
    response = client.post("/api/tutor/stream", json={"user_id": ready_document.user_id, "subject": ready_document.subject, "question": "什么是递归？"})
    assert response.status_code == 200
    assert fake_retriever.last_query == "什么是递归？"


def test_private_document_questions_do_not_leak(client, users, generated_question):
    owner = client.get("/api/questions", params={"user_id": users.owner.id}).json()
    other = client.get("/api/questions", params={"user_id": users.other.id}).json()
    assert generated_question.id in {item["id"] for item in owner}
    assert generated_question.id not in {item["id"] for item in other}
```

Add tests for graph sources, resource citations, and path context containing summaries but not entire document content.

- [ ] **Step 2: Run integration tests and verify RED**

Run: `python -m pytest backend/tests/test_knowledge_integration.py -q`

Expected: tutor still calls legacy keyword retrieval and private question filtering fails.

- [ ] **Step 3: Route all consumers through normalized knowledge services**

```python
hits = await knowledge_retriever.search(
    user_id=user_id,
    subject=subject,
    query=f"{question}\n{context}",
    top_n=6,
)
citations = [hit.to_citation() for hit in hits]
merged_context = "\n\n".join([context, knowledge_retriever.render_context(hits)])
```

Replace document-level frontend graph construction with `/api/knowledge/users/{user_id}/graph`; retain mastery overlays and existing navigation actions.

- [ ] **Step 4: Run full automated verification**

Run: `python -m pytest backend/tests -q`

Run: `node --test frontend/tests/*.test.mjs tests/*.test.mjs`

Run: `npm --prefix frontend run build`

Expected: zero failures and Vite exits 0.

- [ ] **Step 5: Commit cross-feature integration**

```powershell
git add backend/main.py backend/agents backend/tests/test_knowledge_integration.py frontend/src/views
git commit -m "feat: integrate knowledge across learning flows"
```

### Task 10: Live smoke test, documentation, and final verification

**Files:**
- Create: `backend/tests/test_xfyun_live.py`
- Modify: `README.md`
- Modify: `backend/.env.example`

- [ ] **Step 1: Add an opt-in live smoke test**

```python
@pytest.mark.skipif(os.getenv("RUN_XFYUN_LIVE") != "1", reason="live quota test is opt-in")
def test_xfyun_credentials_and_small_document(live_client, tiny_markdown):
    result = live_client.process_small_document(tiny_markdown)
    assert result.remote_status == "vectored"
    assert result.search_hits
    assert result.spark_usage.total_tokens > 0
```

- [ ] **Step 2: Document exact setup and cost controls**

Document `.env` variables, supported formats, 20 MB/1M-character limits, status endpoint, live-test command, `thinking` policy, concurrency 2, deletion behavior, and the fact that ChatDoc usage is separate from Spark token usage.

- [ ] **Step 3: Run the live credential smoke test with a tiny file**

Run from PowerShell after the server/test fixture is ready:

```powershell
$env:RUN_XFYUN_LIVE='1'
python -m pytest backend/tests/test_xfyun_live.py -q -s
Remove-Item Env:RUN_XFYUN_LIVE
```

Expected: upload reaches `vectored`, vector search returns at least one hit, Spark returns `code=0`, and the test prints only token usage and remote status—not credentials.

- [ ] **Step 4: Run final verification from a clean process**

```powershell
python -m pytest backend/tests -q
node --test frontend/tests/*.test.mjs tests/*.test.mjs
npm --prefix frontend run build
git diff --check
```

Expected: all commands exit 0; no credential appears in tracked files or test output.

- [ ] **Step 5: Commit documentation and live smoke coverage**

```powershell
git add backend/tests/test_xfyun_live.py backend/.env.example README.md
git commit -m "test: verify xfyun knowledge workflow"
```

---

## Plan self-review checklist

- Every design requirement maps to Tasks 1–10.
- ChatDoc and Spark responsibilities remain separate.
- Legacy tables are preserved; all schema changes are additive.
- Secrets are environment-only and never returned.
- Every production slice begins with a failing test and a RED run.
- Live API use is opt-in and cannot consume quota during normal tests.
- Each task ends with focused verification and a small commit.
