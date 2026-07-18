<template>
  <div class="page-stack learning-path-page">
    <section class="section-card path-topbar">
      <div>
        <span class="section-kicker">学习路径</span>
        <h1>当前学习路线</h1>
        <el-breadcrumb separator="/" class="directory-breadcrumb" aria-label="当前学习路线所属层次">
          <el-breadcrumb-item>学习路径</el-breadcrumb-item>
          <el-breadcrumb-item>我的题库</el-breadcrumb-item>
          <el-breadcrumb-item v-for="node in directoryPath" :key="node.id">
            <button type="button" @click="selectDirectory(node.id)">{{ node.name }}</button>
          </el-breadcrumb-item>
          <el-breadcrumb-item v-if="!directoryPath.length">选择题库目录</el-breadcrumb-item>
          <el-breadcrumb-item v-else-if="currentPath && !isParentOutline">当前学习路线</el-breadcrumb-item>
        </el-breadcrumb>
      </div>
      <div class="path-selector">
        <el-tree-select
          v-model="selectedDirectoryId"
          :data="bankTree"
          node-key="id"
          :props="treeProps"
          placeholder="选择题库目录"
          check-strictly
          @change="onDirectoryChange"
        />
        <el-button v-if="currentPath && !isParentOutline" plain @click="managerOpen = true">管理路线</el-button>
      </div>
    </section>

    <section v-if="!selectedDirectoryId" class="section-card state-card">
      <h2>选择一个题库目录</h2>
      <p>父目录查看总体进度；进入具体子目录后，可生成与该目录题目同步的学习路线。</p>
    </section>

    <section v-else-if="loading" class="section-card state-card"><p>正在读取当前目录进度…</p></section>

    <section v-else-if="!currentPath" class="section-card setup-card">
      <div>
        <span class="section-kicker">尚未生成</span>
        <h2>为当前题库生成学习路径</h2>
        <p>路线会根据本目录题目的练习进度、错题、复盘和最近学情诊断生成。</p>
      </div>
      <div class="goal-form">
        <el-select v-model="targetSettings.subject" placeholder="科目">
          <el-option v-for="item in subjects" :key="item" :label="item" :value="item" />
        </el-select>
        <el-date-picker v-model="targetSettings.exam_date" type="date" value-format="YYYY-MM-DD" placeholder="考试日期（可选）" />
        <el-input-number v-model="targetSettings.daily_minutes" :min="10" :max="480" :step="10" controls-position="right" />
      </div>
      <el-button type="primary" :loading="generating" @click="generatePath">生成当前题库路线</el-button>
    </section>

    <section v-else-if="isParentOutline" class="section-card outline-card">
      <div class="section-title compact">
        <div><span class="section-kicker">父目录总览</span><h2>{{ currentPath.directory?.name || currentPath.title }}</h2></div>
        <span>{{ currentPath.summary?.practiced_count || 0 }}/{{ currentPath.summary?.question_count || 0 }} 已练</span>
      </div>
      <div class="outline-metrics">
        <span>正确率 {{ Number(currentPath.summary?.accuracy || 0).toFixed(1) }}%</span>
        <span>练习 {{ currentPath.summary?.attempt_count || 0 }} 次</span>
      </div>
      <button v-for="child in currentPath.children || []" :key="child.id" type="button" class="child-outline" @click="selectDirectory(child.id)">
        <strong>{{ child.name }}</strong>
        <span>{{ child.summary?.practiced_count || 0 }}/{{ child.summary?.question_count || 0 }} 已练 · {{ Number(child.summary?.accuracy || 0).toFixed(1) }}%</span>
      </button>
    </section>

    <section v-else class="route-layout">
      <article class="section-card timeline-card">
        <div class="section-title compact">
          <div><span class="section-kicker">当前目录路线</span><h2>{{ currentPath.title }}</h2></div>
          <span>{{ completedStageCount }}/{{ currentPath.stages.length }} 阶段完成</span>
        </div>
        <p class="route-description">{{ currentPath.description }}</p>

        <ol class="stage-timeline">
          <li v-for="(stage, index) in currentPath.stages" :key="stage.id" :class="['stage-item', stage.status]">
            <span class="stage-marker">{{ index + 1 }}</span>
            <div class="stage-content">
              <div class="stage-heading">
                <div><h3>{{ stage.name }}</h3><p>{{ stageGoal(stage) }}</p></div>
                <span class="stage-status">{{ stageStatusLabel(stage.status) }}</span>
              </div>
              <div class="stage-meta">
                <span>{{ taskProgress(stage) }}</span>
                <span>建议 {{ stage.recommended_question_count || 0 }} 题</span>
              </div>
              <el-progress :percentage="stageProgress(stage)" :show-text="false" :stroke-width="6" />
              <el-button v-if="stage.status === 'active'" type="primary" @click="continueCurrentPractice(stage)">继续当前练习</el-button>
              <el-collapse class="stage-details">
                <el-collapse-item title="展开知识点、资源与完成依据" name="details">
                  <div class="detail-grid">
                    <p><strong>知识点</strong>{{ stage.topics?.join('、') || '待补充' }}</p>
                    <p><strong>推荐资源</strong>{{ stage.resources?.join('、') || '暂无' }}</p>
                    <p><strong>进入前提</strong>{{ stage.prerequisites?.join('、') || '无' }}</p>
                    <p><strong>完成条件</strong>{{ completionText(stage) }}</p>
                  </div>
                </el-collapse-item>
              </el-collapse>
            </div>
          </li>
        </ol>
      </article>

      <aside class="section-card current-summary">
        <span class="section-kicker">当前阶段摘要</span>
        <h2>{{ activeStage?.name || '路线已完成' }}</h2>
        <p><strong>当前目标</strong>{{ stageGoal(activeStage) }}</p>
        <p><strong>下一项任务</strong>{{ nextTask?.title || '完成本阶段建议题量' }}</p>
        <p><strong>完成条件</strong>{{ completionText(activeStage) }}</p>
        <el-button v-if="activeStage" type="primary" @click="continueCurrentPractice(activeStage)">继续当前阶段</el-button>
      </aside>
    </section>

    <el-drawer v-model="managerOpen" title="管理路线" size="min(520px, 92vw)">
      <div v-if="currentPath" class="manager-panel">
        <div class="manager-head"><strong>阶段顺序</strong><el-button plain size="small" :loading="generating" @click="generatePath(true)">重新评估</el-button></div>
        <div v-for="(stage, index) in currentPath.stages" :key="stage.id" class="manage-stage">
          <div><strong>{{ stage.name }}</strong><small>{{ stageStatusLabel(stage.status) }}</small></div>
          <div>
            <el-button text :disabled="index === 0 || stage.status === 'completed'" @click="moveStage(index, -1)">上移</el-button>
            <el-button text :disabled="index === currentPath.stages.length - 1 || stage.status === 'completed'" @click="moveStage(index, 1)">下移</el-button>
          </div>
          <label v-for="task in stage.tasks" :key="task.id" class="task-row">
            <el-checkbox :model-value="task.completed" :disabled="stage.status === 'completed'" @change="updateTask(task, { completed: $event })">{{ task.title }}</el-checkbox>
            <el-button text type="danger" :disabled="stage.status === 'completed'" @click="removeTask(task)">删除</el-button>
          </label>
          <el-button plain size="small" :disabled="stage.status === 'completed'" @click="addTask(stage)">新增任务</el-button>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../api'

const route = useRoute()
const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const bankTree = ref([])
const subjects = ref([])
const selectedDirectoryId = ref(Number(route.query.bank_id) || null)
const currentPath = ref(null)
const loading = ref(false)
const generating = ref(false)
const managerOpen = ref(false)
const targetSettings = ref({ subject: '', exam_date: '', daily_minutes: 40 })
const treeProps = { value: 'id', label: 'name', children: 'children' }

const selectedNode = computed(() => findNode(bankTree.value, selectedDirectoryId.value))
const directoryPath = computed(() => findPath(bankTree.value, selectedDirectoryId.value))
const isParentOutline = computed(() => Boolean(currentPath.value?.is_parent_outline))
const completedStageCount = computed(() => (currentPath.value?.stages || []).filter(stage => stage.status === 'completed').length)
const activeStage = computed(() => (currentPath.value?.stages || []).find(stage => stage.status === 'active') || null)
const nextTask = computed(() => activeStage.value?.tasks?.find(task => !task.completed) || null)

onMounted(async () => {
  await Promise.all([loadBankTree(), loadSubjects()])
  if (selectedDirectoryId.value) await loadDirectoryPath()
})

watch(() => route.query.bank_id, async value => {
  const nextId = Number(value) || null
  if (nextId && nextId !== selectedDirectoryId.value) {
    selectedDirectoryId.value = nextId
    await loadDirectoryPath()
  }
})

async function loadBankTree() {
  const data = await api.getQuestionBankTree(user.value.id)
  bankTree.value = data.nodes || []
  if (!selectedDirectoryId.value && bankTree.value[0]) selectedDirectoryId.value = bankTree.value[0].id
}

async function loadSubjects() {
  const data = await api.getSubjects()
  subjects.value = data.subjects || []
}

async function onDirectoryChange() {
  await selectDirectory(selectedDirectoryId.value)
}

async function selectDirectory(directoryId) {
  selectedDirectoryId.value = Number(directoryId)
  router.replace({ path: '/learning-plan', query: { ...route.query, bank_id: String(directoryId) } })
  await loadDirectoryPath()
}

async function loadDirectoryPath() {
  if (!selectedDirectoryId.value) return
  loading.value = true
  currentPath.value = null
  const node = selectedNode.value
  if (node?.subject) targetSettings.value.subject = node.subject
  try {
    currentPath.value = await api.getDirectoryLearningPath(user.value.id, selectedDirectoryId.value)
  } catch (error) {
    if (error.response?.status !== 404) console.error(error)
  } finally {
    loading.value = false
  }
}

async function generatePath(reevaluate = false) {
  if (!selectedDirectoryId.value) return
  generating.value = true
  try {
    const profileResponse = await api.getProfile(user.value.id).catch(() => null)
    currentPath.value = await api.planPath({
      user_id: user.value.id,
      directory_id: selectedDirectoryId.value,
      profile: profileResponse?.exists ? profileResponse.profile : {},
      target_settings: targetSettings.value,
      reevaluate
    })
    ElMessage.success(reevaluate ? '未完成阶段已重新评估' : (currentPath.value.is_parent_outline ? '已生成目录总览' : '学习路径已生成'))
  } catch (error) {
    console.error(error)
    ElMessage.error('生成学习路径失败')
  } finally {
    generating.value = false
  }
}

function continueCurrentPractice(stage) {
  const task = stage?.tasks?.find(item => !item.completed)
  router.push({
    path: '/practice-center',
    query: {
      tab: 'bank',
      bank_scope: 'custom',
      bank_id: String(selectedDirectoryId.value),
      topic: task?.topic || stage?.topics?.[0] || ''
    }
  })
}

async function moveStage(index, direction) {
  const next = [...currentPath.value.stages]
  const target = index + direction
  if (target < 0 || target >= next.length || next[index].status === 'completed' || next[target].status === 'completed') return
  ;[next[index], next[target]] = [next[target], next[index]]
  try {
    currentPath.value = await api.reorderLearningPathStages(currentPath.value.id, { user_id: user.value.id, stage_ids: next.map(stage => stage.id) })
  } catch (error) { console.error(error) }
}

async function addTask(stage) {
  try {
    const { value } = await ElMessageBox.prompt('任务名称', '新增任务', { inputPlaceholder: '例如：完成 5 道二叉树遍历题' })
    if (!value?.trim()) return
    await api.createLearningPathTask(currentPath.value.id, { user_id: user.value.id, stage_id: stage.id, title: value.trim() })
    await loadDirectoryPath()
  } catch {}
}

async function updateTask(task, changes) {
  await api.updateLearningPathTask(currentPath.value.id, task.id, { user_id: user.value.id, ...changes })
  await loadDirectoryPath()
}

async function removeTask(task) {
  await api.deleteLearningPathTask(currentPath.value.id, task.id, user.value.id)
  await loadDirectoryPath()
}

function stageGoal(stage) {
  return stage?.goal || stage?.goals?.[0] || stage?.topics?.join('、') || '完成当前目录练习'
}

function stageProgress(stage) {
  if (!stage) return 0
  if (stage.status === 'completed') return 100
  const tasks = stage.tasks || []
  if (tasks.length) return Math.round(tasks.filter(task => task.completed).length / tasks.length * 100)
  return 0
}

function taskProgress(stage) {
  const tasks = stage?.tasks || []
  return tasks.length ? `${tasks.filter(task => task.completed).length}/${tasks.length} 项任务` : '待开始'
}

function completionText(stage) {
  if (!stage) return '当前路线已完成'
  const criteria = stage.completion_criteria || {}
  const count = criteria.min_questions || stage.recommended_question_count || 0
  const accuracy = Math.round(Number(criteria.min_accuracy ?? 0.7) * 100)
  return `${count || '建议'} 题，正确率达到 ${accuracy}%`
}

function stageStatusLabel(status) {
  return ({ completed: '已完成', active: '进行中', pending: '待开始' })[status] || '待开始'
}

function findNode(nodes, id) {
  for (const node of nodes || []) {
    if (Number(node.id) === Number(id)) return node
    const child = findNode(node.children, id)
    if (child) return child
  }
  return null
}

function findPath(nodes, id, parents = []) {
  for (const node of nodes || []) {
    const path = [...parents, node]
    if (Number(node.id) === Number(id)) return path
    const found = findPath(node.children, id, path)
    if (found.length) return found
  }
  return []
}
</script>

<style scoped>
.learning-path-page { gap: 18px; }
.path-topbar, .setup-card, .outline-card, .timeline-card, .current-summary, .state-card { padding: 24px; }
.path-topbar, .section-title, .stage-heading, .manager-head, .manage-stage > div { display: flex; align-items: center; justify-content: space-between; gap: 14px; }
.path-topbar h1, .setup-card h2, .outline-card h2, .timeline-card h2, .current-summary h2 { margin: 6px 0; color: var(--ink-strong); }
.section-kicker { color: var(--ink-faint); font-size: .76rem; font-weight: 700; letter-spacing: .12em; }
.directory-breadcrumb button { border: 0; background: transparent; color: var(--ink-soft); cursor: pointer; padding: 0; }
.path-selector { display: flex; gap: 10px; min-width: min(100%, 390px); }
.path-selector :deep(.el-tree-select) { flex: 1; }
.state-card, .setup-card { display: grid; gap: 16px; justify-items: start; }
.state-card p, .setup-card p, .route-description, .stage-heading p, .current-summary p { color: var(--ink-soft); line-height: 1.65; margin: 0; }
.goal-form { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; width: min(100%, 760px); }
.outline-metrics, .stage-meta { display: flex; gap: 10px; flex-wrap: wrap; color: var(--ink-soft); font-size: .88rem; }
.child-outline { width: 100%; display: flex; justify-content: space-between; gap: 14px; text-align: left; padding: 15px 0; border: 0; border-top: 1px solid rgba(33,36,42,.08); background: transparent; cursor: pointer; color: var(--ink-strong); }
.child-outline span { color: var(--ink-soft); }
.route-layout { display: grid; grid-template-columns: minmax(0, 1fr) minmax(270px, .34fr); gap: 18px; align-items: start; }
.timeline-card { min-width: 0; }
.route-description { margin: 0 0 18px; }
.stage-timeline { display: grid; gap: 4px; list-style: none; padding: 0; margin: 0; }
.stage-item { display: grid; grid-template-columns: 34px minmax(0, 1fr); gap: 12px; position: relative; }
.stage-item:not(:last-child)::before { content: ''; position: absolute; left: 16px; top: 34px; bottom: -5px; width: 2px; background: rgba(111,133,168,.2); }
.stage-marker { z-index: 1; display: grid; place-items: center; width: 34px; height: 34px; border-radius: 50%; background: rgba(245,240,234,.98); color: var(--ink-soft); font-weight: 700; }
.stage-item.active .stage-marker { background: #6f85a8; color: #fff; }
.stage-item.completed .stage-marker { background: #607d67; color: #fff; }
.stage-content { display: grid; gap: 12px; padding: 0 0 22px; }
.stage-heading h3 { margin: 0 0 4px; color: var(--ink-strong); }
.stage-status { padding: 5px 9px; border-radius: 999px; background: rgba(245,240,234,.96); color: var(--ink-soft); font-size: .78rem; white-space: nowrap; }
.stage-details { --el-collapse-border-color: rgba(33,36,42,.08); }
.detail-grid { display: grid; gap: 8px; color: var(--ink-soft); line-height: 1.6; }
.detail-grid p { margin: 0; }.detail-grid strong, .current-summary strong { color: var(--ink-strong); margin-right: 8px; }
.current-summary { position: sticky; top: 24px; display: grid; align-content: start; gap: 14px; }
.current-summary .el-button { margin-top: 4px; }
.manager-panel { display: grid; gap: 18px; }.manage-stage { display: grid; gap: 10px; padding: 14px; border: 1px solid rgba(33,36,42,.08); border-radius: 16px; }.manage-stage small { color: var(--ink-faint); }.task-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
@media (max-width: 900px) { .path-topbar, .route-layout { grid-template-columns: 1fr; }.path-topbar { align-items: stretch; flex-direction: column; }.goal-form { grid-template-columns: 1fr; }.current-summary { position: static; }.path-selector { min-width: 0; }.child-outline { flex-direction: column; } }
</style>
