# AI 辅导历史会话列表 Implementation Plan

**Goal:** 将历史对话抽屉改为紧凑可扫读列表。

### Task 1: 优化历史抽屉

- Modify: `frontend/src/views/AITutor.vue`
- 为记录增加标题、科目、摘要、更新时间和当前状态的派生展示。
- 使用单行截断摘要、浅蓝活动态和独立滚动列表。
- Run: `npm run build`（`frontend`）
