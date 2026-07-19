# Global Subject Switching Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Follow test-driven development and do not start development servers.

**Goal:** Add a persistent global current-subject context so users can switch between existing subjects instantly or create a learning path for a new subject without losing any subject-specific progress.

**Architecture:** Store the authoritative `active_subject` and `active_path_id` on the user. Expose validated GET/PATCH learning-context endpoints, then consume them through a singleton Vue composable. `AppLayout` owns the global selector and query propagation; pages continue to use explicit route context, while `Home` resolves the active path instead of assuming the first path.

**Tech Stack:** FastAPI, SQLAlchemy, Pydantic, Vue 3 Composition API, Vue Router, Element Plus, pytest, Node test runner, Vite.

---

### Task 1: Persist and validate the backend learning context

**Files:**
- Create: `backend/tests/test_learning_context_api.py`
- Modify: `backend/database.py`
- Modify: `backend/schemas.py`
- Modify: `backend/main.py`

- [ ] **Step 1: Write failing API tests**

Create an in-memory SQLite fixture with dependency override and cover:

1. A legacy user with no saved context receives the most recently updated active path and the result is persisted.
2. PATCH accepts a path owned by the user when the subject matches.
3. PATCH rejects another user's path.
4. PATCH rejects a subject/path mismatch.
5. GET repairs a deleted, inactive or invalid saved path by selecting the latest valid path.
6. Available subjects include both the user's existing path subjects and system subjects, with path IDs attached where available.

- [ ] **Step 2: Run the focused test and verify RED**

Run: `python -m pytest backend/tests/test_learning_context_api.py -q`

Expected: failures show missing user columns, schemas and endpoints.

- [ ] **Step 3: Add user fields and additive migration**

Add nullable `active_subject` and `active_path_id` columns to `User`, and add both fields to the lightweight `users` migration map. Do not alter or delete existing path data.

- [ ] **Step 4: Add request schema and context helpers**

Add a strict request model containing `subject` and `path_id`. In `main.py`, centralize:

- valid path lookup (`user_id`, `status == active`, non-empty subject);
- saved-context validation;
- fallback selection ordered by `updated_at DESC, id DESC`;
- subject option assembly without duplicate normalized names.

- [ ] **Step 5: Add GET and PATCH endpoints**

Implement:

- `GET /api/users/{user_id}/learning-context`
- `PATCH /api/users/{user_id}/learning-context`

PATCH must validate ownership and subject equality before persisting. GET must repair invalid legacy state and persist the fallback. Neither endpoint may expose or select another user's path.

- [ ] **Step 6: Run focused tests and verify GREEN**

Run: `python -m pytest backend/tests/test_learning_context_api.py -q`

Expected: all context tests pass.

### Task 2: Add pure frontend context resolution and API client methods

**Files:**
- Create: `frontend/src/utils/subjectContext.mjs`
- Create: `frontend/tests/subject-context.test.mjs`
- Modify: `frontend/src/api.js`

- [ ] **Step 1: Write failing utility tests**

Cover the fixed resolution priority:

1. A valid route `subject + path_id` wins.
2. A valid backend active pair is second.
3. The most recently returned valid path is the fallback.
4. Invalid route/backend pairs are ignored.
5. A subject with no user path requires setup.
6. Navigation query contains the selected `subject + path_id` while preserving explicit extra query values.

- [ ] **Step 2: Run the focused test and verify RED**

Run: `node --test frontend/tests/subject-context.test.mjs`

Expected: module-not-found or missing-export failures.

- [ ] **Step 3: Implement pure helpers**

Export small deterministic helpers for path normalization, active-path resolution, subject option lookup, setup detection and route query construction. Do not read browser globals inside the helper module.

- [ ] **Step 4: Add API methods**

Add `getLearningContext(userId)` and `updateLearningContext(userId, payload)` to the existing API client.

- [ ] **Step 5: Run focused tests and verify GREEN**

Run: `node --test frontend/tests/subject-context.test.mjs`

Expected: all utility tests pass.

### Task 3: Add one reactive global context source

**Files:**
- Create: `frontend/src/composables/useSubjectContext.js`
- Modify: `frontend/tests/subject-context.test.mjs`

- [ ] **Step 1: Add failing source-contract tests**

Assert the composable exposes a shared singleton state and public operations to load, switch and clear context. Assert failed updates do not mutate the previous active selection.

- [ ] **Step 2: Run the focused test and verify RED**

Run: `node --test frontend/tests/subject-context.test.mjs`

Expected: missing composable or source-contract failure.

- [ ] **Step 3: Implement the singleton composable**

Use module-level Vue refs for context, loading, switching and error state. `loadContext` calls GET once per user unless forced. `switchContext` calls PATCH first and only commits local state after success. Expose computed current subject/path/options and a reset method for logout/user changes.

- [ ] **Step 4: Run focused tests and verify GREEN**

Run: `node --test frontend/tests/subject-context.test.mjs`

Expected: all tests pass.

### Task 4: Add the AppLayout selector and new-subject path flow

**Files:**
- Modify: `frontend/src/layouts/AppLayout.vue`
- Modify: `frontend/src/config/onboarding.js`
- Modify: `frontend/src/utils/learningContext.js`
- Modify: `frontend/tests/subject-context.test.mjs`

- [ ] **Step 1: Add failing UI source-contract tests**

Assert that AppLayout:

- renders a current-subject selector beside the account entry;
- provides the same selector in the mobile account area;
- opens a setup dialog for a subject without a path;
- generates the new path before calling `switchContext`;
- restores the prior selection on cancel or generation failure;
- routes main navigation with the active subject/path query.

- [ ] **Step 2: Run the focused test and verify RED**

Run: `node --test frontend/tests/subject-context.test.mjs`

Expected: selector/dialog/navigation assertions fail.

- [ ] **Step 3: Implement existing-subject switching**

Load context for the logged-in user, show grouped existing/new subject options, disable interactions while switching, persist the selected existing path, then navigate to Home with the new query.

- [ ] **Step 4: Implement new-subject setup**

Open a compact dialog using the existing onboarding goal options. Call `planLearningPathForUser` first; only after success call `switchContext`. On cancel/failure retain the previous subject and show a retryable error.

- [ ] **Step 5: Propagate context through shell navigation**

Replace implicit menu routing with a handler that appends the active query to Home, Learning, Practice, Resources, Knowledge Graph and Tutor destinations. Explicit material/question source parameters remain higher priority in destination pages.

- [ ] **Step 6: Run focused tests and verify GREEN**

Run: `node --test frontend/tests/subject-context.test.mjs`

Expected: all UI source-contract tests pass.

### Task 5: Make Home and route-driven pages honor the active context

**Files:**
- Modify: `frontend/src/views/Home.vue`
- Modify as needed: `frontend/src/views/LearningPlanView.vue`
- Modify as needed: `frontend/src/views/PracticeCenter.vue`
- Modify as needed: `frontend/src/views/ResourceHub.vue`
- Modify as needed: `frontend/src/views/KnowledgeGraph.vue`
- Modify as needed: `frontend/src/views/AITutor.vue`
- Modify: `frontend/tests/subject-context.test.mjs`

- [ ] **Step 1: Add failing page integration assertions**

Assert Home no longer assigns `paths[0]` directly and instead uses the shared resolver/context. Assert each route-driven learning page reads the active query or shared context while preserving explicit source-specific parameters.

- [ ] **Step 2: Run the focused test and verify RED**

Run: `node --test frontend/tests/subject-context.test.mjs`

Expected: Home selection or page integration assertions fail.

- [ ] **Step 3: Wire Home to active context**

Load paths and the global context, resolve the current path using route > backend > latest-valid priority, and ignore stale async results when the selected context changes.

- [ ] **Step 4: Fill remaining page context gaps**

Only change pages that do not already honor route `subject + path_id`. Do not replace explicit document/question context with the global subject.

- [ ] **Step 5: Run focused tests and verify GREEN**

Run: `node --test frontend/tests/subject-context.test.mjs`

Expected: all subject-context tests pass.

### Task 6: Full verification without starting servers

**Files:**
- Verify only.

- [ ] **Step 1: Run the full backend suite**

Run: `python -m pytest backend/tests -q`

Expected: all tests pass with no new failures.

- [ ] **Step 2: Run frontend and root tests**

Run: `node --test frontend/tests/*.test.mjs tests/*.test.mjs`

Expected: all tests pass.

- [ ] **Step 3: Build the production frontend**

Run: `npm run build`

Expected: Vite exits with code 0.

- [ ] **Step 4: Static safety audit**

Run targeted searches to verify no `paths[0]` active-selection shortcut remains in Home, PATCH validates ownership, and all main AppLayout navigation uses the context query.

- [ ] **Step 5: Confirm ports remain untouched**

Do not run `npm run dev`, Vite, Uvicorn or any browser E2E command that starts a local server.
