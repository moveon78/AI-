# Resource Model Selection and Lecture Exit Ticket Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add per-document Lite/X2 selection, move resources to primary navigation, and replace manual lecture completion with a bottom exit-ticket CTA whose questions are prepared ahead of time.

**Architecture:** Persist `processing_model` on each knowledge document and resolve an immutable Spark client per model. Share mastery attempt keys between lecture prefetch and the assessment page so both calls resolve to one backend attempt. Keep unbound resources read-only instead of inferring objectives.

**Tech Stack:** FastAPI, SQLAlchemy/SQLite, httpx, Vue 3, Element Plus, Node test runner, pytest.

---

### Task 1: Complete provider recovery hardening

**Files:**
- Modify: `backend/knowledge/pipeline.py`
- Modify: `backend/knowledge/repository.py`
- Test: `backend/tests/test_knowledge_pipeline.py`
- Test: `backend/tests/test_spark_client.py`

- [ ] Run the new recovery/output-budget tests and confirm they fail at the missing graph checkpoint and old 5000-token setting.
- [ ] Add `generating_resources` to recoverable provider checkpoints and set graph generation to `thinking="auto"`, `max_tokens=3000`.
- [ ] Run `python -m pytest tests/test_knowledge_pipeline.py tests/test_spark_client.py -q` and expect all tests to pass.

### Task 2: Persist and validate the selected model

**Files:**
- Modify: `backend/database.py`
- Modify: `backend/knowledge/config.py`
- Modify: `backend/knowledge/repository.py`
- Modify: `backend/knowledge/router.py`
- Modify: `backend/.env.example`
- Test: `backend/tests/test_xfyun_config.py`
- Test: `backend/tests/test_knowledge_api.py`

- [ ] Write failing tests asserting status exposes configured model options without credentials, upload stores `processing_model`, invalid/unconfigured models return 400, and retry may switch model.
- [ ] Add `processing_model` to `KnowledgeDocument`; migrate historical rows with `spark-x` while new uploads receive the validated request value.
- [ ] Extend upload and retry APIs with `processing_model` and serialize it on documents/jobs.
- [ ] Add separate Lite/X2 password and endpoint settings while retaining current X2 environment compatibility.
- [ ] Run the targeted API/config tests and expect them to pass.

### Task 3: Route structured generation through the persisted model

**Files:**
- Create: `backend/knowledge/clients/spark_router.py`
- Modify: `backend/knowledge/clients/spark.py`
- Modify: `backend/knowledge/services.py`
- Modify: `backend/knowledge/classifier.py`
- Modify: `backend/knowledge/pipeline.py`
- Test: `backend/tests/test_spark_client.py`
- Test: `backend/tests/test_knowledge_pipeline.py`

- [ ] Write failing tests showing Lite uses `/v1`, `model=lite`, JSON response format and no function tools, while X2 keeps function tools.
- [ ] Implement immutable model clients and a router that rejects unavailable models.
- [ ] Resolve the document model in classification, analysis, learning-pack and graph stages.
- [ ] Run client and pipeline tests and expect them to pass.

### Task 4: Add the frontend model selector

**Files:**
- Create: `frontend/src/utils/knowledgeModels.mjs`
- Modify: `frontend/src/api.js`
- Modify: `frontend/src/views/KnowledgeWorkspace.vue`
- Test: `frontend/tests/knowledge-models.test.mjs`

- [ ] Write failing utility tests for Lite-first default selection, disabled unconfigured options, and per-user preference keys.
- [ ] Render the selector in the tools hero and persist the user choice locally.
- [ ] Send the choice with upload and retry requests, and show each document's actual model.
- [ ] Run `node --test tests/knowledge-models.test.mjs` and expect all tests to pass.

### Task 5: Move resources to primary navigation

**Files:**
- Modify: `frontend/src/layouts/AppLayout.vue`
- Test: `frontend/tests/navigation-source.test.mjs`

- [ ] Write a source-level regression test asserting resources are the fourth primary item and absent from `moreNavItems`.
- [ ] Reorder desktop/mobile navigation to `今日、学习、练习、资源、辅导、我的`.
- [ ] Run the navigation test and expect it to pass.

### Task 6: Prefetch lecture exit tickets and move the CTA to the bottom

**Files:**
- Modify: `frontend/src/utils/mastery.mjs`
- Modify: `frontend/src/components/mastery/MasteryAssessmentPanel.vue`
- Modify: `frontend/src/components/resources/ResourceDetailDialog.vue`
- Test: `frontend/tests/mastery.test.mjs`
- Test: `frontend/tests/resource-detail-source.test.mjs`

- [ ] Write failing tests for a shared stable attempt key and for the required bottom CTA/no top completion action.
- [ ] Extract mastery storage/idempotency helpers and use them in the assessment panel.
- [ ] On bound lecture open, call the assessment start endpoint with the shared key; do not expose answers.
- [ ] On bottom CTA click, mark read and navigate to the exit ticket; show an explicit disabled reason when unbound.
- [ ] Run frontend unit tests and expect them to pass.

### Task 7: Full verification

**Files:**
- Verify all modified files.

- [ ] Run `python -m pytest -q` from `backend` and expect the complete suite to pass.
- [ ] Run `npm --prefix frontend test` if available; otherwise run `node --test frontend/tests/*.test.mjs`.
- [ ] Run `npm --prefix frontend run build` and expect Vite build success.
- [ ] Query the existing document state without starting new services and report whether it is ready or retryable.
