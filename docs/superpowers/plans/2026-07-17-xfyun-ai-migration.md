# XFYun AI Migration Implementation Plan

**Goal:** Migrate every server-side AI capability to the XFYun Spark X2 and ChatDoc APIs without changing existing frontend request or response contracts.

**Architecture:** A single `xfyun_service.py` owns environment loading, Spark HTTP/SSE calls, ChatDoc signatures, document upload, and document chat. Existing agents retain their prompts and call the shared service through the existing `ai_client` import. Course materials preserve local chunks for fast UI citations while optionally synchronizing uploads to ChatDoc.

**Tech Stack:** FastAPI, httpx, SQLite, Vue 3, python-dotenv, Python unittest.

---

### Task 1: Add secure configuration and unified XFYun service

- [ ] Add `.env.example` with the five approved variable names and keep `.env` ignored.
- [ ] Add service tests for configuration status, ChatDoc HMAC-SHA1 signing, and Spark request payloads.
- [ ] Implement `backend/xfyun_service.py` with `chat`, `stream_chat`, `upload_document`, and `stream_document_chat`.

### Task 2: Route every AI workflow through the service

- [ ] Replace the legacy provider client in `agents/base.py` with the unified XFYun client.
- [ ] Replace direct answer analysis and question explanation calls in `main.py`.
- [ ] Retain all existing agent prompts and endpoint schemas so question generation, tutoring, tree cards, profiles, paths, resources, evaluations, summaries, and safety checks use Spark X2 unchanged at the API boundary.

### Task 3: Use ChatDoc for course documents

- [ ] Sync supported material uploads to ChatDoc when configured, while retaining local extraction/chunks for compatibility.
- [ ] Use ChatDoc document QA in tutor and knowledge-card flows when a synchronized course document is available; fall back to local RAG plus Spark otherwise.

### Task 4: Status, verification, and documentation

- [ ] Add `GET /api/integrations/xfyun/status` with configuration booleans only.
- [ ] Remove old provider references and hard-coded credentials.
- [ ] Run unit tests, backend startup, frontend build, and a Spark call only when the local Spark password is configured.
