# Question Bank Directory Tree Implementation Plan

**Goal:** Replace the flat user-created question-bank list with a user-isolated, nested directory tree and recoverable deletion.

**Architecture:** Reuse `question_banks` as a tree-node table. Nodes carry `parent_id`, `node_type`, and soft-delete metadata; existing banks become root nodes automatically. Questions retain `question_bank_id` and gain a soft-delete timestamp so deleting a node hides its direct questions without losing history.

**Implementation steps:**

1. Add tree and soft-delete columns with SQLite-compatible lightweight migrations.
2. Add authenticated-by-user tree, rename, move, delete, restore, and trash endpoints; reject cross-user node access and descendant cycles.
3. Filter normal question queries to active nodes only and provide a move endpoint for questions.
4. Replace the custom-bank selector with a compact file-explorer tree, breadcrumb, context actions, move dialog, and recycle-bin dialog.
5. Add regression tests for ownership, recursive delete/restore, and tree UI hooks; run backend tests and frontend build.
