# Source Feature Gap Closure Implementation Plan

> **For agentic workers:** Execute each item with a failing regression test before production changes. This plan deliberately leaves all work uncommitted because the user requested no GitHub update yet.

**Goal:** Close the remaining functional gaps between the source project and the merged project while retaining the merged project's UI shell and multi-provider upload architecture.

**Architecture:** Reuse the merged project's APIs and data models wherever the source contract is already available. Restore missing front-end behavior as small compatibility layers instead of replacing the partner's pages. Add only route/status aliases required by established source links.

**Tech Stack:** Vue 3, Element Plus, FastAPI, SQLAlchemy, SQLite, existing Spark/ChatDoc integration services.

---

### Task 1: Restore selectable branching in knowledge exploration

- [x] Add a failing UI contract that requires the `index` loop variable used by the selection handler.
- [x] Declare `index` in the message loop and verify the selection handler can run.

### Task 2: Restore reading-position behavior in merged chat surfaces

- [x] Add UI contracts for `followLatest`, scroll threshold handling, and “回到最新”.
- [x] Apply the behavior to AI Tutor, question follow-up dialog, and portrait dialogue without changing their merged layout.

### Task 3: Restore source-compatible tutor actions and navigation aliases

- [x] Add per-message tutor actions that reuse current practice, review, learning-path, graph, and knowledge-card APIs.
- [x] Add the `/review/:taskId` compatibility redirect to the existing focused review route.
- [x] Confirm the retained provider configuration already exposes the non-secret XFYun integration-status endpoint.

### Task 4: Audit source feature contracts against target implementations

- [x] Validate practice question types, wrong-question workflow, custom-bank tree scope, review session, resources, portrait, and graph against source contracts.
- [x] Migrate only missing behavior, preserving target layouts and APIs.

### Task 5: Regression and handoff

- [x] Run target backend tests, static frontend tests, and production build.
- [x] Report migrated features and any intentionally retained target-specific alternatives without committing or pushing.
