<template>
  <div class="page-stack teacher-dashboard">
    <section class="section-card dashboard-hero">
      <div class="hero-row">
        <div>
          <span class="section-kicker">教师备课与教学资料生成平台</span>
          <h2>教师备课首页</h2>
          <p>快速生成备课资料，沉淀可复用教学资源。</p>
        </div>

        <div class="hero-actions">
          <button type="button" class="primary-btn" @click="router.push('/teacher/prep-materials')">
            生成资料
          </button>
          <button type="button" class="secondary-btn" @click="router.push('/teacher/my-materials')">
            我的资料
          </button>
        </div>
      </div>
    </section>

    <section class="dashboard-grid">
      <article class="section-card task-card">
        <div class="card-head">
          <div>
            <span class="section-kicker">当前备课任务</span>
            <h3>Python 基础语法备课</h3>
          </div>
        </div>

        <div class="task-grid">
          <article v-for="item in taskItems" :key="item.label" class="task-info">
            <span>{{ item.label }}</span>
            <strong>{{ item.value }}</strong>
          </article>
        </div>

        <div class="type-row">
          <span v-for="item in materialTags" :key="item" class="type-chip">
            {{ item }}
          </span>
        </div>

        <div class="button-row">
          <button type="button" class="primary-btn" @click="router.push('/teacher/prep-materials')">
            生成资料
          </button>
          <button type="button" class="secondary-btn" @click="router.push('/teacher/my-materials')">
            我的资料
          </button>
        </div>
      </article>

      <aside class="dashboard-side">
        <section class="section-card side-card">
          <h3>今日重点</h3>
          <strong class="focus-text">变量与数据类型</strong>
        </section>

        <section class="section-card side-card">
          <h3>资料状态</h3>
          <div class="metric-grid">
            <article v-for="item in metrics" :key="item.label" class="metric-item">
              <strong>{{ item.value }}</strong>
              <span>{{ item.label }}</span>
            </article>
          </div>
        </section>
      </aside>
    </section>

    <section class="section-card feature-shell">
      <div class="card-head compact">
        <div>
          <h3>核心功能</h3>
        </div>
      </div>

      <div class="feature-grid">
        <article v-for="item in coreCards" :key="item.title" class="feature-card">
          <strong>{{ item.title }}</strong>
          <p>{{ item.copy }}</p>
          <button type="button" class="entry-btn" @click="router.push(item.path)">
            进入
          </button>
        </article>
      </div>
    </section>

    <section class="section-card more-shell">
      <div class="card-head compact">
        <div>
          <h3>更多教学工具</h3>
        </div>
      </div>

      <div class="more-grid">
        <button
          v-for="item in moreCards"
          :key="item.title"
          type="button"
          class="more-card"
          @click="router.push(item.path)"
        >
          <strong>{{ item.title }}</strong>
          <span>{{ item.copy }}</span>
        </button>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../../api'

const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const savedMaterials = ref([])
const TEACHING_RESOURCE_TYPES = [
  'lesson_prep',
  'lesson_plan',
  'class_intro',
  'knowledge_script',
  'classroom_exercise',
  'class_question',
  'blackboard_structure'
]

const taskItems = [
  { label: '课程主题', value: 'Python 基础语法' },
  { label: '授课对象', value: '大一新生' },
  { label: '课时安排', value: '2 课时' },
  { label: '资料类型', value: '备课资料' }
]

const materialTags = ['教案', '导入', '讲解稿', '练习', '板书']

const metrics = computed(() => [
  { label: '资源', value: Math.max(savedMaterials.value.length, 3) },
  { label: '素材', value: Math.max(savedMaterials.value.length * 2, 6) },
  { label: '图谱', value: 8 },
  { label: '路径', value: 3 }
])

const coreCards = [
  { title: '备课资料', copy: '生成完整备课资料。', path: '/teacher/prep-materials' },
  { title: '教案草稿', copy: '生成教学目标与流程。', path: '/teacher/lesson-draft' },
  { title: '课堂导入', copy: '生成课堂开场内容。', path: '/teacher/class-intro' },
  { title: '知识讲解', copy: '生成知识点讲解稿。', path: '/teacher/knowledge-explanation' },
  { title: '随堂练习', copy: '生成课堂练习题。', path: '/teacher/in-class-exercises' },
  { title: '我的资料', copy: '查看已保存资料。', path: '/teacher/my-materials' }
]

const moreCards = [
  { title: '课堂提问', copy: '生成提问设计。', path: '/teacher/class-questions' },
  { title: '板书结构', copy: '生成板书结构。', path: '/teacher/blackboard-structure' },
  { title: '课程图谱', copy: '查看课程结构。', path: '/teacher/course-graph' },
  { title: '题库素材', copy: '查看题库素材。', path: '/teacher/question-bank' },
  { title: '教学路径', copy: '参考教学路径。', path: '/teacher/teaching-path' },
  { title: 'AI 助手', copy: '继续追问备课内容。', path: '/teacher/ai-assistant' }
]

onMounted(async () => {
  if (!user.value?.id) return
  try {
    const data = await api.getUserResources(user.value.id, { limit: 120 })
    savedMaterials.value = (data.resources || []).filter(item => TEACHING_RESOURCE_TYPES.includes(item.resource_type))
  } catch {
    savedMaterials.value = []
  }
})
</script>

<style scoped>
.teacher-dashboard,
.dashboard-side,
.feature-grid,
.more-grid,
.metric-grid,
.task-grid {
  display: grid;
  gap: 18px;
}

.dashboard-hero,
.task-card,
.side-card,
.feature-shell,
.more-shell {
  padding: 30px;
}

.hero-row {
  display: flex;
  align-items: end;
  justify-content: space-between;
  gap: 20px;
}

.hero-row h2,
.card-head h3 {
  margin: 10px 0 0;
  color: var(--ink-strong);
  letter-spacing: -0.04em;
}

.hero-row h2 {
  font-size: clamp(2rem, 1.76rem + 0.76vw, 2.8rem);
  line-height: 1.14;
}

.hero-row p,
.feature-card p,
.more-card span {
  color: var(--ink-soft);
  line-height: 1.72;
}

.hero-actions,
.button-row,
.type-row {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.dashboard-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 280px;
  gap: 20px;
  align-items: start;
}

.card-head.compact {
  margin-bottom: 2px;
}

.task-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  margin-top: 18px;
}

.task-info,
.feature-card,
.more-card,
.metric-item {
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.78);
  box-shadow: 0 10px 22px rgba(34, 37, 41, 0.04);
}

.task-info,
.feature-card,
.more-card,
.metric-item {
  padding: 18px;
}

.task-info span,
.metric-item span {
  display: block;
  color: var(--ink-faint);
  font-size: 0.78rem;
  font-weight: 700;
  letter-spacing: 0.08em;
}

.task-info strong,
.feature-card strong,
.more-card strong,
.metric-item strong,
.focus-text {
  display: block;
  margin-top: 8px;
  color: var(--ink-strong);
}

.type-chip {
  display: inline-flex;
  align-items: center;
  min-height: 30px;
  padding: 0 12px;
  border-radius: 999px;
  background: rgba(238, 242, 255, 0.92);
  color: var(--brand-700);
  font-size: 0.76rem;
  font-weight: 700;
}

.feature-grid {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.feature-card {
  display: grid;
  gap: 10px;
}

.entry-btn,
.primary-btn,
.secondary-btn,
.more-card {
  transition:
    transform var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-fast) var(--ease-standard),
    border-color var(--motion-fast) var(--ease-standard);
}

.entry-btn,
.primary-btn {
  border: none;
  background: var(--brand-600);
  color: #fff;
  box-shadow: 0 14px 24px rgba(94, 117, 162, 0.2);
}

.entry-btn {
  min-height: 40px;
  width: fit-content;
  padding: 0 16px;
  border-radius: 999px;
  font-weight: 700;
}

.primary-btn,
.secondary-btn {
  min-height: 46px;
  padding: 0 22px;
  border-radius: 999px;
  font-weight: 700;
}

.secondary-btn,
.more-card {
  border: 1px solid rgba(84, 88, 96, 0.08);
  background: rgba(255, 255, 255, 0.84);
  color: var(--ink-default);
}

.side-card h3 {
  margin: 0;
}

.focus-text {
  font-size: 1.12rem;
}

.metric-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  margin-top: 16px;
}

.metric-item {
  min-height: 98px;
}

.more-grid {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.more-card {
  display: grid;
  gap: 6px;
  text-align: left;
}

.entry-btn:hover,
.primary-btn:hover,
.secondary-btn:hover,
.more-card:hover {
  transform: translateY(-1px);
}

@media (max-width: 1180px) {
  .feature-grid,
  .more-grid,
  .dashboard-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .dashboard-hero,
  .task-card,
  .side-card,
  .feature-shell,
  .more-shell {
    padding: 22px;
  }

  .hero-row,
  .hero-actions,
  .button-row {
    flex-direction: column;
    align-items: stretch;
  }

  .task-grid,
  .metric-grid {
    grid-template-columns: 1fr;
  }
}
</style>
