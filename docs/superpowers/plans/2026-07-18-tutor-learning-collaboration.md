# AI 辅导动态学习协同 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 AI 辅导中基于真实学习数据生成动态预设问题，并以可自动收起的学习协同面板承载上下文和跳转操作。

**Architecture:** 保持 `AITutor.vue` 作为聊天页面入口，新增一层前端学习快照归一化与建议选择逻辑。快照并发读取既有学习分析、复盘和学习路径接口；接口失败时降级为当前路由与科目上下文。协同面板与移动端抽屉共享相同的派生数据和操作定义。

**Tech Stack:** Vue 3 Composition API、Element Plus、既有 Axios API 层、Vite 源码测试。

---

### Task 1: 建立动态建议与协同面板的回归测试

**Files:**
- Create: `frontend/tests/ai-tutor-learning-collaboration.test.mjs`
- Modify: `frontend/src/views/AITutor.vue`

- [ ] **Step 1: 写入失败测试，约束动态建议与面板收起的源码契约**

```js
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const source = readFileSync(new URL('../src/views/AITutor.vue', import.meta.url), 'utf8')
assert.match(source, /const suggestedPrompts = computed\(\(\) => buildSuggestedPrompts\(learningSnapshot\.value\)\)/)
assert.match(source, /suggestedPrompts\.slice\(0, 4\)/)
assert.match(source, /const hasCollaborationContent = computed/)
assert.match(source, /v-if="contextOpen && hasCollaborationContent"/)
assert.match(source, /openPracticeCenter/)
assert.match(source, /openReviewCenter/)
```

- [ ] **Step 2: 运行测试，确认当前实现失败**

Run: `node frontend/tests/ai-tutor-learning-collaboration.test.mjs`

Expected: `AssertionError`，因为当前页面还没有学习快照和协同面板自动收起逻辑。

- [ ] **Step 3: 提交测试基线**

```bash
git add frontend/tests/ai-tutor-learning-collaboration.test.mjs
git commit -m "test: define tutor learning collaboration contracts"
```

### Task 2: 在 AI 辅导中汇总可降级的学习快照并生成问题

**Files:**
- Modify: `frontend/src/views/AITutor.vue`

- [ ] **Step 1: 新增学习快照状态及加载方法**

```js
const learningSnapshot = ref({ analysis: null, diagnosis: null, reviews: [], path: null, ready: false })

async function loadLearningSnapshot() {
  if (!user.value.id) return
  const directoryId = Number(route.query.bank_id || route.query.directory_id) || null
  const [analytics, diagnosis, reviews, path] = await Promise.allSettled([
    api.getLearningAnalytics(user.value.id, { dimension: 'subject', range_key: '30d' }),
    api.getLearningDiagnosis(user.value.id, { dimension: 'subject', range_key: '30d' }),
    api.getReviewTasks(user.value.id, 'today'),
    directoryId ? api.getDirectoryLearningPath(user.value.id, directoryId) : Promise.resolve(null)
  ])
  learningSnapshot.value = {
    analysis: analytics.status === 'fulfilled' ? analytics.value : null,
    diagnosis: diagnosis.status === 'fulfilled' ? diagnosis.value : null,
    reviews: reviews.status === 'fulfilled' ? reviews.value.tasks || [] : [],
    path: path.status === 'fulfilled' ? path.value : null,
    ready: true
  }
}
```

- [ ] **Step 2: 以固定上限和去重规则生成预设问题**

```js
function buildSuggestedPrompts(snapshot) {
  const prompts = []
  const weakTopic = firstWeakTopic(snapshot)
  const errorTopic = firstRecentErrorTopic(snapshot)
  const activeStage = firstActiveStage(snapshot.path)
  if (weakTopic) prompts.push(`我在「${weakTopic}」较薄弱，请先讲清核心概念`)
  if (errorTopic) prompts.push(`分析我在「${errorTopic}」最近错题的常见原因`)
  if (activeStage) prompts.push(`结合当前阶段「${activeStage}」，我下一步该练什么？`)
  if (snapshot.reviews.length) prompts.push('帮我安排今天最需要复盘的内容')
  prompts.push(`请检查我是否真正理解${selectedSubject.value || '当前科目'}的关键概念`)
  return [...new Set(prompts)].slice(0, 4)
}
```

- [ ] **Step 3: 在初次加载、科目切换和 AI 回答结束后刷新快照**

```js
onMounted(async () => {
  await Promise.all([loadSubjects(), loadConversation(), loadConversationList(), loadLearningSnapshot()])
})
watch(selectedSubject, () => loadLearningSnapshot())
// 在 sendTutorMessage 的 finally 中：
loadLearningSnapshot()
```

- [ ] **Step 4: 运行源码测试，确认动态建议契约通过**

Run: `node frontend/tests/ai-tutor-learning-collaboration.test.mjs`

Expected: `AI tutor learning collaboration contracts passed`

- [ ] **Step 5: 提交动态建议实现**

```bash
git add frontend/src/views/AITutor.vue frontend/tests/ai-tutor-learning-collaboration.test.mjs
git commit -m "feat: add dynamic AI tutor prompts"
```

### Task 3: 将右侧区域改造为自动收起的学习协同面板

**Files:**
- Modify: `frontend/src/views/AITutor.vue`

- [ ] **Step 1: 定义协同面板的单一派生数据源**

```js
const collaborationActions = computed(() => [
  { key: 'practice', label: '开始专项练习', show: Boolean(firstWeakTopic(learningSnapshot.value)), run: openPracticeCenter },
  { key: 'review', label: '查看今日复盘', show: learningSnapshot.value.reviews.length > 0, run: openReviewCenter },
  { key: 'path', label: '查看当前路径', show: Boolean(firstActiveStage(learningSnapshot.value.path)), run: openLearningPlan },
  { key: 'analysis', label: '查看学情分析', show: Boolean(learningSnapshot.value.analysis || learningSnapshot.value.diagnosis), run: openLearningAnalytics },
  { key: 'graph', label: '打开知识图谱', show: relatedTopics.value.length > 0, run: openKnowledgeGraph }
].filter(item => item.show).slice(0, 3))

const hasCollaborationContent = computed(() => Boolean(
  contextNote.value.trim() || collaborationActions.value.length || relatedTopics.value.length || firstActiveStage(learningSnapshot.value.path)
))
```

- [ ] **Step 2: 替换桌面侧栏和移动抽屉的重复内容**

```vue
<aside v-if="contextOpen && hasCollaborationContent" class="tutor-context-panel section-card">
  <div class="context-panel-head"><div><p class="eyebrow">学习协同</p><h3>围绕当前进度继续</h3></div><button type="button" class="context-close" @click="toggleContext">收起</button></div>
  <p v-if="contextSummary" class="collaboration-context">{{ contextSummary }}</p>
  <div v-if="collaborationActions.length" class="collaboration-actions"><button v-for="action in collaborationActions" :key="action.key" type="button" @click="action.run">{{ action.label }}</button></div>
  <div v-if="relatedTopics.length" class="tag-cloud compact"><span v-for="topic in relatedTopics.slice(0, 3)" :key="topic" class="topic-tag">{{ topic }}</span></div>
</aside>
```

- [ ] **Step 3: 为五个业务入口配置带上下文的路由跳转**

```js
function openPracticeCenter() { router.push({ path: '/practice-center', query: { subject: selectedSubject.value || undefined, topic: firstWeakTopic(learningSnapshot.value) || undefined } }) }
function openReviewCenter() { router.push({ path: '/practice-center', query: { tab: 'history' } }) }
function openLearningAnalytics() { router.push({ path: '/analytics', query: { subject: selectedSubject.value || undefined } }) }
```

- [ ] **Step 4: 更新响应式布局，使无侧栏时聊天区占满宽度**

```css
.tutor-workspace { display:grid; grid-template-columns:minmax(0, 1fr) minmax(230px, 300px); gap:18px; }
.tutor-workspace:has(.tutor-chat-card:only-child) { grid-template-columns:minmax(0, 1fr); }
@media (max-width:900px) { .tutor-workspace { grid-template-columns:1fr; } .tutor-context-panel { display:none; } }
```

- [ ] **Step 5: 运行测试与构建**

Run: `node frontend/tests/ai-tutor-learning-collaboration.test.mjs; npm --prefix frontend run build`

Expected: 测试打印通过信息，Vite 构建退出码为 `0`。

- [ ] **Step 6: 提交协同面板实现**

```bash
git add frontend/src/views/AITutor.vue frontend/tests/ai-tutor-learning-collaboration.test.mjs
git commit -m "feat: add tutor learning collaboration panel"
```
