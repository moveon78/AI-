# Tutor Model Selection and Lite Default Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let users select Lite or X2 for tutoring while making Lite the default for every AI call that does not explicitly select a model.

**Architecture:** Centralize default model resolution and immutable client lookup in `agents/base.py`, then inject the selected client into `TutoringAgent` per request. The frontend reuses the existing knowledge-model preference helper and sends `processing_model` with every tutor stream request. Legacy callers keep using a shared default client, which resolves to Lite whenever Lite is configured.

**Tech Stack:** FastAPI, Python asyncio/httpx, Vue 3, Element Plus, Node test runner, pytest.

---

### Task 1: Make Lite the backend default and fix Lite streaming

**Files:**
- Modify: `backend/tests/test_xfyun_config.py`
- Modify: `backend/tests/test_spark_client.py`
- Modify: `backend/knowledge/config.py`
- Modify: `backend/knowledge/clients/spark.py`
- Modify: `backend/.env.example`
- Modify: `backend/.env`

- [ ] **Step 1: Write failing default and streaming tests**

Add assertions that `XfyunSettings.from_env().spark_model == "lite"` when `XFYUN_SPARK_MODEL` is absent, and add a Lite streaming test that constructs `XfyunSparkClient(..., model_id="lite")` while settings still contain `spark_model="spark-x"`:

```python
assert payload["model"] == "lite"
assert "thinking" not in payload
```

- [ ] **Step 2: Run the focused tests and verify RED**

Run: `python -m pytest backend/tests/test_xfyun_config.py backend/tests/test_spark_client.py -q`

Expected: failures show the configuration fallback and streaming payload still use `spark-x`.

- [ ] **Step 3: Implement the minimal default changes**

Change the configuration fallback and environment examples to Lite:

```python
spark_model=os.getenv("XFYUN_SPARK_MODEL", "lite").strip() or "lite"
```

Build streaming request bodies from `self.model_id`, and only include `thinking` when the selected client is not Lite:

```python
body["model"] = self.model_id
if self.model_id != "lite":
    body["thinking"] = {"type": str(kwargs.get("thinking", "disabled"))}
```

- [ ] **Step 4: Run the focused tests and verify GREEN**

Run: `python -m pytest backend/tests/test_xfyun_config.py backend/tests/test_spark_client.py -q`

Expected: all tests pass.

### Task 2: Centralize model routing and add tutor request selection

**Files:**
- Create: `backend/tests/test_tutor_model_selection.py`
- Modify: `backend/agents/base.py`
- Modify: `backend/agents/tutoring_agent.py`
- Modify: `backend/main.py`

- [ ] **Step 1: Write failing client-routing tests**

Cover the public behavior with fake clients/router:

```python
assert resolve_ai_model(settings, None) == "lite"
assert resolve_ai_model(settings, "spark-x") == "spark-x"
with pytest.raises(KnowledgeConfigurationError):
    resolve_ai_model(settings_without_lite, "lite")
```

Also assert that `TutoringAgent.tutor_stream(..., client=fake_lite)` yields from the injected client and never touches the shared client.

- [ ] **Step 2: Run the new tests and verify RED**

Run: `python -m pytest backend/tests/test_tutor_model_selection.py -q`

Expected: imports/signatures fail because request-scoped routing does not exist.

- [ ] **Step 3: Add immutable default and selected-client helpers**

Expose a model resolver and router in `agents/base.py`:

```python
def resolve_ai_model(settings, requested_model=None):
    model = (requested_model or settings.default_spark_model).strip()
    if model not in {"lite", "spark-x"} or not settings.is_model_configured(model):
        raise KnowledgeConfigurationError(f"Xfyun Spark model {model} is not configured.")
    return model

def get_ai_client(requested_model=None):
    return ai_router.for_model(resolve_ai_model(ai_settings, requested_model))
```

Set `ai_client = get_ai_client()` so every existing Agent defaults to Lite. Extend `TutoringAgent.tutor` and `tutor_stream` with an optional `client` parameter and use the supplied immutable client.

- [ ] **Step 4: Route `/api/tutor/stream` before streaming starts**

Read `processing_model`, resolve it before creating `StreamingResponse`, convert configuration errors to HTTP 400, and pass the client into `TutoringAgent.tutor_stream`:

```python
selected_client = get_ai_client(body.get("processing_model"))
async for chunk in orchestrator.tutoring_agent.tutor_stream(
    question, merged_context, profile, client=selected_client
):
    yield chunk
```

- [ ] **Step 5: Run routing tests and verify GREEN**

Run: `python -m pytest backend/tests/test_tutor_model_selection.py -q`

Expected: all tests pass.

### Task 3: Remove remaining implicit X2 defaults

**Files:**
- Modify: `backend/tests/test_knowledge_pipeline.py`
- Modify: `backend/tests/test_knowledge_repository.py`
- Modify: `backend/database.py`
- Modify: `backend/knowledge/repository.py`
- Modify: `backend/knowledge/pipeline.py`
- Modify: `backend/knowledge/router.py`

- [ ] **Step 1: Write failing persistence and pipeline tests**

Assert omitted model values become Lite:

```python
created = store.create_document(user.id, "算法", "a.pdf", b"pdf")
assert created.document.processing_model == "lite"
```

Assert the pipeline fallback requests `lite` for legacy documents with an empty model and document serialization reports `lite` instead of `spark-x`.

- [ ] **Step 2: Run focused tests and verify RED**

Run: `python -m pytest backend/tests/test_knowledge_repository.py backend/tests/test_knowledge_pipeline.py backend/tests/test_knowledge_api.py -q`

Expected: at least one omitted-model assertion returns `spark-x`.

- [ ] **Step 3: Replace implicit fallback literals only**

Change defaults in creation, schema migration, pipeline lookup and API serialization from `spark-x` to `lite`. Keep explicit X2 selections, X2 client definitions and model-option labels unchanged.

- [ ] **Step 4: Run focused tests and verify GREEN**

Run: `python -m pytest backend/tests/test_knowledge_repository.py backend/tests/test_knowledge_pipeline.py backend/tests/test_knowledge_api.py -q`

Expected: all tests pass.

### Task 4: Add the tutor model picker and request payload

**Files:**
- Create: `frontend/src/utils/tutorModels.mjs`
- Create: `frontend/tests/tutor-models.test.mjs`
- Modify: `frontend/src/views/AITutor.vue`

- [ ] **Step 1: Write failing frontend behavior tests**

Define a small pure helper contract:

```javascript
assert.equal(resolveTutorModel(status, 'spark-x'), 'spark-x')
assert.equal(resolveTutorModel(status, ''), 'lite')
assert.deepEqual(withTutorModel({ question: 'Q' }, 'lite'), {
  question: 'Q', processing_model: 'lite'
})
```

Add source assertions that the selector disables during streaming and `sendMessage` applies `withTutorModel`.

- [ ] **Step 2: Run the new frontend test and verify RED**

Run: `node --test frontend/tests/tutor-models.test.mjs`

Expected: module-not-found or missing-export failure.

- [ ] **Step 3: Implement the pure helper and Vue wiring**

Reuse `resolveKnowledgeModel`, `knowledgeModelPreferenceKey`, and `knowledgeModelLabel`. Load `api.getXfyunStatus()` on mount, persist changes to the shared preference key, disable unconfigured options, disable switching while streaming, and wrap the stream payload:

```javascript
for await (const chunk of api.tutorStreamFetch(withTutorModel({
  question: msg,
  // existing context fields
}, selectedSparkModel.value))) {
```

If no configured model is available, disable Send and show a clear provider error.

- [ ] **Step 4: Run frontend unit tests and verify GREEN**

Run: `node --test frontend/tests/*.test.mjs`

Expected: all tests pass.

### Task 5: Full verification

**Files:**
- Verify only; do not start development servers.

- [ ] **Step 1: Run backend suite**

Run: `python -m pytest backend/tests -q`

Expected: all tests pass with no new failures.

- [ ] **Step 2: Run frontend and root unit tests**

Run: `node --test frontend/tests/*.test.mjs tests/*.test.mjs`

Expected: all tests pass.

- [ ] **Step 3: Build the frontend**

Run: `npm run build`

Expected: Vite exits with code 0 and produces the production bundle.

- [ ] **Step 4: Audit remaining X2 literals**

Run: `rg -n 'DEFAULT .spark-x.|or .spark-x.|XFYUN_SPARK_MODEL=spark-x|processing_model: str = .spark-x.' backend frontend/src`

Expected: no implicit X2 fallback remains; explicit X2 option/client identifiers and tests may remain.
