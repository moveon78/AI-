# Knowledge Exploration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add persistent, per-question AI knowledge-exploration trees with branching cards, bounded child counts, and an interactive review view.

**Architecture:** Keep existing `chat_conversations` intact. Persist exploration trees, cards, and card messages in dedicated SQLite tables; reuse the tutoring agent for card replies while sending only the card-local context. Use a Vue split workspace and dependency-free SVG tree visualizer.

**Tech Stack:** FastAPI, SQLAlchemy, SQLite, Vue 3 Composition API, Element Plus, native SVG.

---

### Task 1: Persistence and tree-safe backend helpers

**Files:**
- Modify: `backend/database.py`
- Modify: `backend/main.py`

- [ ] Add tree, card, and message SQLAlchemy models plus lightweight SQLite migration columns.
- [ ] Add user-scoped helpers that serialize cards, collect descendants, and enforce a maximum of five direct child cards.
- [ ] Add root creation from a question/AI-analysis snapshot and atomic child-card creation.

### Task 2: Card APIs and local-context AI replies

**Files:**
- Modify: `backend/main.py`

- [ ] Add user-scoped tree/card retrieval, title update, summary refresh, last-view tracking, and recursive deletion endpoints.
- [ ] Add persistent card message creation and streaming assistant reply endpoint.
- [ ] Generate deterministic title/keywords/summary fallbacks when the AI summary request fails.

### Task 3: Frontend API and reusable card creation entry

**Files:**
- Modify: `frontend/src/api.js`
- Modify: `frontend/src/components/QuestionFollowupDialog.vue`

- [ ] Add knowledge-exploration API calls.
- [ ] Capture selected assistant text or use the full assistant message, then route the user to the created card.

### Task 4: Knowledge exploration workspace and tree review

**Files:**
- Create: `frontend/src/views/KnowledgeExploration.vue`
- Create: `frontend/src/components/knowledge-exploration/KnowledgeTreeCanvas.vue`
- Modify: `frontend/src/router/index.js`

- [ ] Build desktop split workspace and mobile hierarchy navigation.
- [ ] Render an SVG tree with hover summaries, collapse/expand, pan/zoom, current-node highlight, and post-create focus.
- [ ] Add card metadata, source folding, conversations, retry, update-summary, rename, return-parent, and guarded deletion controls.

### Task 5: Existing question entry points and focused verification

**Files:**
- Modify: `frontend/src/views/Practice.vue`
- Modify: `frontend/src/views/History.vue`
- Modify: `frontend/src/views/QuestionBank.vue`

- [ ] Add “查看知识探索树” near existing AI analysis/follow-up actions.
- [ ] Run syntax checks, a small backend behavior check for five-child enforcement and user scoping, and the Vite production build.
