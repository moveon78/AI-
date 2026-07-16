# Learning Stage Access Locking Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Keep future learning stages visible but locked, allow read-only access to completed stages, and prevent future-stage AI generation through both the Vue UI and FastAPI endpoints.

**Architecture:** A small pure frontend policy module determines whether a stage can be selected, which URL stage is valid, and whether lecture preparation is allowed. FastAPI applies a matching server-side policy before progress calculation, AI calls, or database writes. The learning page removes next-stage prefetching and relies on the route watcher as the single stage-switch loading path.

**Tech Stack:** Vue 3, Vue Router, Node.js built-in test runner, FastAPI, Python `unittest`.

---

## File Structure

- Create `frontend/src/utils/stageAccess.mjs`: pure stage visibility, selection, URL normalization, and preparation policy.
- Create `frontend/tests/stage-access.test.mjs`: Node built-in unit tests for the frontend policy.
- Modify `frontend/src/views/LearningPlanView.vue`: render locked stages, constrain route selection, remove future-stage requests and next-stage prefetch.
- Create `backend/tests/test_stage_access.py`: unit tests for backend access policy and endpoint wiring.
- Modify `backend/main.py`: enforce read/current-only preparation and completion rules before expensive work.

### Task 1: Backend stage access policy

**Files:**
- Create: `backend/tests/test_stage_access.py`
- Modify: `backend/main.py:472-478`
- Modify: `backend/main.py:2302-2400`
- Modify: `backend/main.py:2403-2424`

- [ ] **Step 1: Write failing backend policy tests**

Create tests that fail cleanly while the policy function is absent, then cover bounds, future reads, historical reads, and current-only preparation:

```python
import importlib
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import HTTPException

main = importlib.import_module("main")


class StageAccessPolicyTests(unittest.TestCase):
    def setUp(self):
        self.path = SimpleNamespace(current_stage=2, stages=[{}, {}, {}, {}])

    def policy(self):
        policy = getattr(main, "validate_stage_access", None)
        self.assertIsNotNone(policy, "validate_stage_access must be implemented")
        return policy

    def test_completed_and_current_stages_are_readable(self):
        policy = self.policy()
        policy(self.path, 1, operation="read")
        policy(self.path, 2, operation="read")

    def test_future_stage_read_is_forbidden(self):
        policy = self.policy()
        with self.assertRaises(HTTPException) as caught:
            policy(self.path, 3, operation="read")
        self.assertEqual(caught.exception.status_code, 403)

    def test_prepare_is_current_stage_only(self):
        policy = self.policy()
        with self.assertRaises(HTTPException) as caught:
            policy(self.path, 1, operation="prepare")
        self.assertEqual(caught.exception.status_code, 403)
        policy(self.path, 2, operation="prepare")

    def test_out_of_range_stage_is_not_found(self):
        policy = self.policy()
        with self.assertRaises(HTTPException) as caught:
            policy(self.path, 5, operation="read")
        self.assertEqual(caught.exception.status_code, 404)


class PrepareEndpointWiringTests(unittest.IsolatedAsyncioTestCase):
    async def test_prepare_checks_access_before_generation(self):
        path = SimpleNamespace(current_stage=2, stages=[{}, {}], user_id=7)
        db = MagicMock()
        db.query.return_value.filter.return_value.first.return_value = path
        denied = HTTPException(status_code=403, detail="denied")
        with patch.object(main, "validate_stage_access", side_effect=denied) as validate, \
             patch.object(main, "compute_stage_progress") as compute, \
             patch.object(main.orchestrator, "generate_resources", new=AsyncMock()) as generate:
            with self.assertRaises(HTTPException):
                await main.prepare_stage_pack(1, 1, {"user_id": 7}, db)
        validate.assert_called_once_with(path, 1, operation="prepare")
        compute.assert_not_called()
        generate.assert_not_awaited()
```

- [ ] **Step 2: Run backend tests and verify RED**

Run from `backend`:

```powershell
python -m unittest tests.test_stage_access -v
```

Expected: failures state that `validate_stage_access` is missing and endpoint wiring does not call it.

- [ ] **Step 3: Implement the minimal backend policy**

Add before `compute_stage_progress`:

```python
def validate_stage_access(path: LearningPath, stage_index: int, operation: str = "read") -> None:
    stages = path.stages or []
    if stage_index < 1 or stage_index > len(stages):
        raise HTTPException(status_code=404, detail="阶段不存在")

    current_stage = max(int(path.current_stage or 1), 1)
    if stage_index > current_stage:
        raise HTTPException(status_code=403, detail="请先完成当前阶段后再访问后续阶段")

    if operation in {"prepare", "complete"} and stage_index != current_stage:
        detail = "已完成阶段只能查看已有讲义" if operation == "prepare" else "只能完成当前进行中的阶段"
        raise HTTPException(status_code=403, detail=detail)
```

Call it at the start of `compute_stage_progress` with `operation="read"`, after locating a path in `prepare_stage_pack` with `operation="prepare"`, and after locating a path in `complete_stage` with `operation="complete"`. Remove the `force` bypass from ordinary completion decisions.

- [ ] **Step 4: Run backend tests and verify GREEN**

```powershell
python -m unittest tests.test_stage_access -v
```

Expected: all stage-access tests pass and the mocked generator is never called for denied access.

- [ ] **Step 5: Commit the backend policy**

```powershell
git add backend/tests/test_stage_access.py backend/main.py
git commit -m "fix: enforce learning stage access on backend"
```

### Task 2: Frontend access policy

**Files:**
- Create: `frontend/tests/stage-access.test.mjs`
- Create: `frontend/src/utils/stageAccess.mjs`

- [ ] **Step 1: Write failing frontend policy tests**

Use a guarded dynamic import so the missing implementation produces assertion failures rather than a loader crash:

```javascript
import test from 'node:test'
import assert from 'node:assert/strict'

const policy = await import('../src/utils/stageAccess.mjs').catch(() => ({}))

test('future stages are visible but inaccessible', () => {
  assert.equal(typeof policy.canAccessStage, 'function')
  assert.equal(policy.canAccessStage(3, 2), false)
  assert.equal(policy.canAccessStage(2, 2), true)
  assert.equal(policy.canAccessStage(1, 2), true)
})

test('future route selections fall back to current stage', () => {
  assert.equal(typeof policy.normalizeAccessibleStageIndex, 'function')
  assert.equal(policy.normalizeAccessibleStageIndex(5, 2, 5), 2)
  assert.equal(policy.normalizeAccessibleStageIndex(1, 2, 5), 1)
  assert.equal(policy.normalizeAccessibleStageIndex(0, 2, 5), 2)
})

test('only the current stage can prepare lectures', () => {
  assert.equal(typeof policy.shouldPrepareStage, 'function')
  assert.equal(policy.shouldPrepareStage(2, 2), true)
  assert.equal(policy.shouldPrepareStage(1, 2), false)
  assert.equal(policy.shouldPrepareStage(3, 2), false)
})
```

- [ ] **Step 2: Run frontend tests and verify RED**

Run from `frontend`:

```powershell
node --test tests/stage-access.test.mjs
```

Expected: three failures because the exported policy functions do not exist.

- [ ] **Step 3: Implement the minimal pure policy**

```javascript
export function canAccessStage(stageIndex, currentStageIndex) {
  return Number(stageIndex) >= 1 && Number(stageIndex) <= Number(currentStageIndex)
}

export function normalizeAccessibleStageIndex(requestedIndex, currentStageIndex, stageCount) {
  const current = Math.max(1, Math.min(Number(currentStageIndex) || 1, Number(stageCount) || 1))
  const requested = Number(requestedIndex)
  return canAccessStage(requested, current) ? requested : current
}

export function shouldPrepareStage(stageIndex, currentStageIndex) {
  return Number(stageIndex) === Number(currentStageIndex)
}
```

- [ ] **Step 4: Run frontend tests and verify GREEN**

```powershell
node --test tests/stage-access.test.mjs
```

Expected: 3 tests pass.

- [ ] **Step 5: Commit the frontend policy**

```powershell
git add frontend/tests/stage-access.test.mjs frontend/src/utils/stageAccess.mjs
git commit -m "test: define frontend stage access policy"
```

### Task 3: Integrate locked stages into the learning page

**Files:**
- Modify: `frontend/src/views/LearningPlanView.vue:23-39`
- Modify: `frontend/src/views/LearningPlanView.vue:149-285`
- Modify: `frontend/src/views/LearningPlanView.vue:342-389`
- Modify: `frontend/src/views/LearningPlanView.vue:661-760`

- [ ] **Step 1: Wire the tested policy into stage rendering**

Import the policy:

```javascript
import {
  canAccessStage,
  normalizeAccessibleStageIndex,
  shouldPrepareStage
} from '../utils/stageAccess.mjs'
```

Mark each normalized stage with `locked: !canAccessStage(stageIndex, currentStageIndex.value)`. Bind it in the template:

```vue
:disabled="stage.locked"
:aria-disabled="stage.locked"
:title="stage.locked ? '完成当前阶段后解锁' : stage.name"
```

- [ ] **Step 2: Constrain URL and click selection**

Make `syncStageFromQuery` choose `normalizeAccessibleStageIndex(stageQ, currentStageIndex.value, normalizedStages.value.length)`. If a future URL is corrected, replace `stage_index` with the current stage. Add an early return in `selectStage` when `canAccessStage(index, currentStageIndex.value)` is false.

- [ ] **Step 3: Remove duplicate and future-stage loading paths**

In `selectStage`, update the route but do not call `loadStageProgress` directly; the route watcher is the single loading path. In `loadStageProgress`, call `ensurePrepared` only when `shouldPrepareStage(selectedStageIndex.value, currentStageIndex.value)` is true. Delete the next-stage prefetch block entirely.

- [ ] **Step 4: Add locked visual treatment**

Add styles that keep the step visible but clearly disabled:

```css
.step:disabled,
.step.locked {
  cursor: not-allowed;
  opacity: 0.42;
}

.step:disabled:hover,
.step.locked:hover {
  transform: none;
  box-shadow: none;
}
```

- [ ] **Step 5: Re-run frontend policy tests**

```powershell
node --test tests/stage-access.test.mjs
```

Expected: 3 tests pass.

- [ ] **Step 6: Build the frontend**

```powershell
npm run build
```

Expected: Vite build exits 0 without Vue compilation errors.

- [ ] **Step 7: Commit the page integration**

```powershell
git add frontend/src/views/LearningPlanView.vue
git commit -m "fix: lock future learning stages"
```

### Task 4: Browser and full regression verification

**Files:**
- Verify only; no production file changes expected.

- [ ] **Step 1: Run all new automated tests**

```powershell
Set-Location backend
python -m unittest discover -s tests -v
Set-Location ..\frontend
node --test tests/*.test.mjs
```

Expected: all Python and Node tests pass.

- [ ] **Step 2: Run the production frontend build**

```powershell
Set-Location frontend
npm run build
```

Expected: build exits 0.

- [ ] **Step 3: Verify the real page with intercepted generation requests**

Open the current `guangtw` path in Playwright with preparation requests mocked. Confirm:

- stages 3-5 are visible and disabled while stage 2 is current;
- clicking or attempting to activate a locked stage produces zero progress and prepare requests for that stage;
- URL `stage_index=5` is corrected to `stage_index=2`;
- stage 1 remains selectable and produces one progress GET with no prepare POST;
- stage 2 produces at most one progress GET and one prepare POST when preparation is needed;
- no next-stage prepare request is emitted.

- [ ] **Step 4: Review diff and workspace boundaries**

```powershell
git diff --check
git status --short
```

Expected: no whitespace errors; only intended stage-access files differ from their pre-task state, while unrelated pre-existing worktree edits remain untouched.
