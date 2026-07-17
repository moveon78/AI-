<template>
  <div class="review-dashboard" :class="{ embedded }" v-loading="loading">
    <section class="review-head">
      <div class="review-metrics">
        <div><span>今日待复盘</span><strong>{{ summary.due_today || 0 }}</strong></div>
        <div><span>已逾期</span><strong>{{ summary.overdue || 0 }}</strong></div>
        <div><span>预计用时</span><strong>{{ summary.estimated_minutes || 0 }} 分钟</strong></div>
      </div>
      <el-button type="primary" :disabled="!todayTasks.length" @click="startToday">开始今日复盘</el-button>
    </section>

    <div class="review-filters" role="tablist" aria-label="复盘任务筛选">
      <button v-for="item in filters" :key="item.key" type="button" :class="{ active: scope === item.key }" @click="scope = item.key">
        {{ item.label }}
      </button>
    </div>

    <section class="task-list">
      <div v-for="task in tasks" :key="task.id" class="task-row">
        <div class="task-copy">
          <strong>{{ task.title }}</strong>
          <span>{{ task.subject || '通用' }} · {{ taskStatus(task) }}</span>
        </div>
        <time>{{ task.status === 'completed' ? '已完成' : formatReviewTime(task.next_review_at) }}</time>
        <el-button size="small" :type="task.status === 'completed' ? 'default' : 'primary'" :disabled="task.status === 'completed'" @click="startTask(task)">
          开始复盘
        </el-button>
      </div>
      <el-empty v-if="!tasks.length && !loading" :description="emptyText" :image-size="72" />
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import api from '../api'

defineProps({ embedded: { type: Boolean, default: false } })

const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const loading = ref(false)
const scope = ref('today')
const tasks = ref([])
const summary = ref({ due_today: 0, overdue: 0, estimated_minutes: 0 })
const filters = [
  { key: 'today', label: '今日' },
  { key: 'overdue', label: '逾期' },
  { key: 'upcoming', label: '即将复盘' },
  { key: 'completed', label: '已完成' }
]

const todayTasks = computed(() => scope.value === 'today' ? tasks.value : [])
const emptyText = computed(() => scope.value === 'today' ? '今天没有待复盘任务' : '没有符合条件的复盘任务')

onMounted(loadTasks)
watch(scope, loadTasks)

async function loadTasks() {
  if (!user.value.id) return
  loading.value = true
  try {
    const data = await api.getReviewTasks(user.value.id, scope.value)
    tasks.value = data.tasks || []
    summary.value = data.summary || summary.value
  } finally {
    loading.value = false
  }
}

function startToday() {
  if (todayTasks.value[0]) startTask(todayTasks.value[0])
}

function startTask(task) {
  if (!task?.id) return
  window.location.assign(`/review/${task.id}`)
}

function taskStatus(task) {
  if (task.status === 'completed') return '已完成'
  return task.is_overdue ? '已逾期' : '待复盘'
}

function formatReviewTime(value) {
  if (!value) return '待安排'
  const date = new Date(value)
  return date.toLocaleDateString('zh-CN', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' })
}
</script>

<style scoped>
.review-dashboard{display:grid;gap:16px;padding:20px 22px}.review-head{display:flex;align-items:center;justify-content:space-between;gap:16px}.review-metrics{display:flex;gap:10px;flex-wrap:wrap}.review-metrics>div{min-width:100px;padding:10px 13px;border:1px solid rgba(84,88,96,.09);border-radius:14px;background:rgba(255,255,255,.62)}.review-metrics span{display:block;color:var(--ink-faint);font-size:.72rem}.review-metrics strong{display:block;margin-top:4px;color:var(--ink-strong);font-size:1rem}.review-filters{display:flex;gap:7px;padding-bottom:2px;border-bottom:1px solid rgba(84,88,96,.08)}.review-filters button{border:0;border-radius:10px;padding:7px 11px;background:transparent;color:var(--ink-soft);font:600 .8rem/1 inherit;cursor:pointer}.review-filters button.active{background:var(--brand-soft);color:var(--brand-700)}.task-list{display:grid}.task-row{display:grid;grid-template-columns:minmax(0,1fr) 132px auto;align-items:center;gap:14px;padding:14px 2px;border-bottom:1px solid rgba(84,88,96,.08)}.task-copy{min-width:0;display:grid;gap:4px}.task-copy strong{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--ink-strong)}.task-copy span,.task-row time{color:var(--ink-faint);font-size:.78rem}.task-row time{text-align:right}@media(max-width:640px){.review-dashboard{padding:16px}.review-head{align-items:stretch;flex-direction:column}.review-head :deep(.el-button){width:100%}.review-metrics{display:grid;grid-template-columns:repeat(3,1fr)}.review-metrics>div{min-width:0}.task-row{grid-template-columns:1fr auto}.task-row time{grid-column:1;text-align:left}.task-row :deep(.el-button){grid-column:2;grid-row:1 / span 2}}
</style>
