# Stage Resource Consistency Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the resource center's required-stage lecture list exactly match the learning page while preserving historical resources in secondary collapsed sections.

**Architecture:** The learning page passes the selected stage index. The resource center loads the existing stage-progress endpoint and sends its resource IDs plus the fetched library list through a small pure partition helper. Exact IDs drive the required group; the current heuristic remains only as a fallback when canonical stage progress is unavailable.

**Tech Stack:** Vue 3 Composition API, Vue Router, native Node test runner, Vite.

---

### Task 1: Add the stage resource partition contract

**Files:**
- Create: `frontend/tests/stage-resource-context.test.mjs`
- Create: `frontend/src/utils/stageResourceContext.mjs`

- [ ] **Step 1: Write the failing test**

```js
test('canonical stage ids keep required lectures exact and ordered', () => {
  const result = partitionStageResources(resources, [30, 31])
  assert.deepEqual(result.required.map(item => item.id), [30, 31])
  assert.deepEqual(result.otherOngoing.map(item => item.id), [29])
})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `node --test frontend/tests/stage-resource-context.test.mjs`
Expected: FAIL because `stageResourceContext.mjs` does not exist.

- [ ] **Step 3: Write minimal implementation**

```js
export function partitionStageResources(resources = [], stageResourceIds = []) {
  const byId = new Map(resources.map(item => [String(item.id), item]))
  const required = stageResourceIds.map(id => byId.get(String(id))).filter(Boolean)
  const requiredIds = new Set(required.map(item => String(item.id)))
  return {
    required,
    otherOngoing: resources.filter(item => item.learning_status !== 'completed' && !requiredIds.has(String(item.id))),
    otherCompleted: resources.filter(item => item.learning_status === 'completed' && !requiredIds.has(String(item.id)))
  }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `node --test frontend/tests/stage-resource-context.test.mjs`
Expected: all stage-resource-context tests pass.

### Task 2: Carry stage identity from the learning page

**Files:**
- Modify: `frontend/src/utils/learningContext.js`
- Modify: `frontend/src/views/LearningPlanView.vue`
- Test: `frontend/tests/stage-resource-context.test.mjs`

- [ ] **Step 1: Add a failing route-contract test**

Load `learningContext.js` as an ES module data URL and assert that `buildResourceRoute({ stageIndex: 2 })` emits `query.stage_index === '2'`.

- [ ] **Step 2: Run the test and confirm the missing field failure**

Run: `node --test frontend/tests/stage-resource-context.test.mjs`
Expected: FAIL with actual `undefined` for `stage_index`.

- [ ] **Step 3: Add `stageIndex` to the route helper and both learning-page resource jumps**

`buildResourceRoute` serializes `stage_index`, and `LearningPlanView.vue` passes `selectedStageIndex`. The direct-resource route includes the same field and keeps `resource_id`.

- [ ] **Step 4: Run the focused test**

Run: `node --test frontend/tests/stage-resource-context.test.mjs`
Expected: all tests pass.

### Task 3: Use canonical IDs in the resource center

**Files:**
- Modify: `frontend/src/views/ResourceHub.vue`
- Test: `frontend/tests/stage-resource-context.test.mjs`

- [ ] **Step 1: Load canonical stage progress**

Resolve the selected stage from `route.query.stage_index`, call `api.getStageProgress(path.id, stageIndex, user.id)`, and store it on `pathContext` without blocking the library when the request fails.

- [ ] **Step 2: Replace heuristic-first grouping**

When stage progress is available, use `partitionStageResources(resources, stageProgress.resources.map(item => item.id))`. Label the first group `本阶段必学`; keep the heuristic list only when stage progress is unavailable.

- [ ] **Step 3: Keep secondary groups collapsed and non-duplicating**

Render “更多相关资料” and “已学完” with a toggle, initially collapsed. Determine completed card actions from each resource status so a required group may contain both active and completed items.

- [ ] **Step 4: Honor direct resource links**

After the resource list loads, find `route.query.resource_id` and invoke the existing `showDetail` function once.

### Task 4: Verify the full change

**Files:**
- Verify only; no new production files.

- [ ] **Step 1: Run focused frontend tests**

Run: `node --test frontend/tests/*.test.mjs`
Expected: zero failures.

- [ ] **Step 2: Run root workflow tests**

Run: `npm test`
Expected: zero failures.

- [ ] **Step 3: Run the production build**

Run: `npm run build`
Expected: Vite exits with code 0.

- [ ] **Step 4: Inspect the final diff**

Confirm only the two new docs, the new helper/test, and targeted learning/resource files changed for this fix; preserve all pre-existing user edits.
