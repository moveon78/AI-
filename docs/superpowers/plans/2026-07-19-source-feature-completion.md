# Source Feature Completion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Complete the source-project learning features that are absent from the merged target while retaining the target UI shell and knowledge-upload architecture.

**Architecture:** Add source-compatible APIs on top of the target FastAPI models, with adapters where target endpoint names differ. Restore the knowledge-exploration tree as a focused route, then expose its existing persisted cards through the target navigation. Preserve current target learning-context, stage-assessment, and knowledge-document workflows.

**Tech Stack:** Vue 3, Element Plus, FastAPI, SQLAlchemy, SQLite, existing Spark/ChatDoc knowledge services.

---

### Task 1: Knowledge exploration route and card tree

**Files:**
- Create: `frontend/src/views/KnowledgeExploration.vue`
- Create: `frontend/src/components/knowledge-exploration/KnowledgeTreeCanvas.vue`
- Modify: `frontend/src/router/index.js`
- Modify: `frontend/src/api.js`
- Test: `backend/tests/test_knowledge_exploration_compat.py`

- [ ] Add source-compatible tree/card endpoints when absent, enforcing card ownership by `user_id`.
- [ ] Present the persisted knowledge-card tree with a selected-card detail pane and follow-up message input.
- [ ] Add `/knowledge-exploration/:questionId` and link it from question follow-up surfaces.
- [ ] Verify API ownership and frontend production build.

### Task 2: Learning diagnostics and practice-detail compatibility

**Files:**
- Modify: `backend/main.py`
- Modify: `frontend/src/api.js`
- Modify: `frontend/src/views/LearningAnalytics.vue`
- Test: `backend/tests/test_learning_diagnosis_compat.py`

- [ ] Add the source-compatible practice-record detail and diagnosis endpoints as thin views over practice records, wrong questions, review history, and learning progress.
- [ ] Surface latest diagnosis in the existing target analysis page without reintroducing duplicate dashboards.
- [ ] Verify per-user isolation and deterministic fallback when AI is unavailable.

### Task 3: Directory learning-path task operations

**Files:**
- Modify: `backend/main.py`
- Modify: `frontend/src/api.js`
- Modify: `frontend/src/views/LearningPlanView.vue`
- Test: `backend/tests/test_path_task_compat.py`

- [ ] Restore source-compatible directory-path lookup, stage reordering, and task create/update/delete APIs while retaining target stage gates.
- [ ] Add compact task controls to the target learning-plan view.
- [ ] Verify only the path owner can mutate stages or tasks.

### Task 4: Resource and conversation compatibility

**Files:**
- Modify: `backend/main.py`
- Modify: `frontend/src/api.js`
- Modify: `frontend/src/views/ResourceHub.vue`
- Test: `backend/tests/test_resource_compatibility.py`

- [ ] Add source-compatible resource context, presentation download alias, and permanent-delete alias to the target resource services.
- [ ] Add conversation-list API without changing target single-conversation behavior.
- [ ] Verify aliases preserve user isolation and target endpoints remain unchanged.

### Task 5: Full regression and local handoff

**Files:**
- Modify: `docs/merge-version-features.md`

- [ ] Run `python -m pytest tests -q --ignore=tests/test_xfyun_live.py` from `backend`.
- [ ] Run `npm --prefix frontend run build` and `node --test tests/*.test.mjs` from repository root.
- [ ] Update the feature document and leave all changes uncommitted and unpushed as requested.
