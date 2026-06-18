<template>
  <div class="page-stack learning-plan-view">
    <section class="plan-hero section-card">
      <div class="plan-hero-grid">
        <article class="hero-copy">
          <span class="section-kicker">学习规划</span>
          <h2>先看学习主线，再切换到知识结构视角。</h2>
          <p>
            路径负责告诉你下一阶段该学什么，知识结构负责解释这些内容之间如何关联。两者放在同一个页面里理解会更连贯。
          </p>

          <div class="view-switch">
            <button
              v-for="item in viewItems"
              :key="item.key"
              type="button"
              class="view-chip"
              :class="{ active: activeView === item.key }"
              @click="setView(item.key)"
            >
              <span>{{ item.label }}</span>
              <small>{{ item.desc }}</small>
            </button>
          </div>
        </article>

        <aside class="hero-side">
          <div class="hero-stat-card">
            <span>当前路径</span>
            <strong>{{ currentPath?.title || '等待生成' }}</strong>
          </div>
          <div class="hero-stat-card">
            <span>学习阶段</span>
            <strong>{{ stageSummary }}</strong>
          </div>
          <div class="hero-stat-card">
            <span>知识资料</span>
            <strong>{{ materials.length }} 份</strong>
          </div>
        </aside>
      </div>
    </section>

    <section class="plan-layout">
      <div class="plan-main">
        <component :is="activeComponent" />
      </div>

      <aside class="plan-sidebar">
        <article class="section-card side-card">
          <div class="side-title">
            <h3>规划摘要</h3>
            <p>先聚焦最值得继续推进的结构信息。</p>
          </div>
          <div class="summary-list">
            <div class="summary-item">
              <span>当前视角</span>
              <strong>{{ activeViewLabel }}</strong>
            </div>
            <div class="summary-item">
              <span>覆盖科目</span>
              <strong>{{ coveredSubjectCount }}</strong>
            </div>
            <div class="summary-item">
              <span>路径数量</span>
              <strong>{{ paths.length }}</strong>
            </div>
            <div class="summary-item">
              <span>图谱课程</span>
              <strong>{{ graphCourseCount }}</strong>
            </div>
          </div>
        </article>

        <article class="section-card side-card">
          <div class="side-title">
            <h3>当前重点</h3>
            <p>这些关键词会在路径和图谱里反复出现。</p>
          </div>
          <div class="tag-group">
            <el-tag
              v-for="item in highlightedTopics.slice(0, 8)"
              :key="item"
              effect="plain"
              type="success"
            >
              {{ item }}
            </el-tag>
            <span v-if="!highlightedTopics.length" class="empty-copy">先生成学习路径或导入课程资料，这里会自动出现结构关键词。</span>
          </div>
        </article>

        <article class="section-card side-card">
          <div class="side-title">
            <h3>关联入口</h3>
            <p>从结构视角继续跳去行动页面。</p>
          </div>
          <div class="action-list">
            <button type="button" class="action-card" @click="router.push('/resources')">
              <strong>查看配套资源</strong>
              <small>继续当前路径所需的讲义、导图和练习包</small>
            </button>
            <button type="button" class="action-card" @click="router.push('/tutor')">
              <strong>继续 AI 辅导</strong>
              <small>围绕当前阶段或知识点继续追问</small>
            </button>
          </div>
        </article>
      </aside>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '../api'
import LearningPath from './LearningPath.vue'
import KnowledgeGraph from './KnowledgeGraph.vue'

const route = useRoute()
const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const paths = ref([])
const materials = ref([])

const viewItems = [
  { key: 'path', label: '路径主线', desc: '按阶段继续推进学习' },
  { key: 'graph', label: '知识结构', desc: '从知识点关系反向理解主线' }
]

const activeView = computed(() => {
  const view = typeof route.query.view === 'string' ? route.query.view : 'path'
  return viewItems.some(item => item.key === view) ? view : 'path'
})
const activeViewLabel = computed(() => viewItems.find(item => item.key === activeView.value)?.label || '路径主线')
const activeComponent = computed(() => activeView.value === 'graph' ? KnowledgeGraph : LearningPath)
const currentPath = computed(() => paths.value[0] || null)
const stageSummary = computed(() => {
  if (!currentPath.value?.stages?.length) return '等待生成'
  return `${currentPath.value.current_stage || 1}/${currentPath.value.stages.length}`
})
const coveredSubjectCount = computed(() => {
  const subjects = new Set([
    ...paths.value.map(item => item.subject).filter(Boolean),
    ...materials.value.map(item => item.subject).filter(Boolean)
  ])
  return subjects.size
})
const graphCourseCount = computed(() => {
  const subjectSet = new Set(materials.value.map(item => item.subject).filter(Boolean))
  return Math.max(subjectSet.size, materials.value.length)
})
const highlightedTopics = computed(() => {
  const fromPath = currentPath.value?.stages?.flatMap(stage => stage.topics || []) || []
  const fromMaterial = materials.value.flatMap(item => item.knowledge_points || [])
  return [...new Set([...fromPath, ...fromMaterial].filter(Boolean))].slice(0, 12)
})

onMounted(async () => {
  await Promise.all([loadPaths(), loadMaterials()])
})

async function loadPaths() {
  try {
    const data = await api.getPaths(user.value.id)
    paths.value = data.paths || []
  } catch (error) {
    console.error(error)
  }
}

async function loadMaterials() {
  try {
    const data = await api.getMaterials(user.value.id)
    materials.value = data.materials || []
  } catch (error) {
    console.error(error)
  }
}

function setView(view) {
  router.replace({
    path: '/learning-plan',
    query: {
      ...route.query,
      view
    }
  })
}
</script>

<style scoped>
.learning-plan-view {
  gap: 22px;
}

.plan-hero,
.side-card {
  padding: 28px;
}

.plan-hero-grid,
.plan-layout {
  display: grid;
  gap: 18px;
}

.plan-hero-grid {
  grid-template-columns: minmax(0, 1.24fr) 280px;
}

.plan-layout {
  grid-template-columns: minmax(0, 1fr) 320px;
  align-items: start;
}

.hero-copy h2 {
  margin: 10px 0;
  font-size: clamp(2rem, 1.7rem + 0.6vw, 2.7rem);
  line-height: 1.08;
  letter-spacing: -0.04em;
}

.hero-copy p,
.view-chip small,
.side-title p,
.action-card small,
.empty-copy {
  color: var(--ink-soft);
  line-height: 1.76;
}

.view-switch,
.summary-list,
.tag-group,
.action-list,
.hero-side {
  display: grid;
  gap: 12px;
}

.view-switch {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  margin-top: 22px;
}

.view-chip,
.hero-stat-card,
.summary-item,
.action-card {
  text-align: left;
  padding: 16px 18px;
  border: 1px solid rgba(16, 36, 64, 0.08);
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.9);
  box-shadow: 0 10px 24px rgba(16, 36, 64, 0.04);
  transition:
    transform var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-base) var(--ease-premium),
    border-color var(--motion-fast) var(--ease-standard);
}

.view-chip.active,
.view-chip:hover,
.action-card:hover {
  transform: translateY(-2px);
  border-color: rgba(82, 119, 107, 0.18);
  box-shadow: 0 16px 30px rgba(16, 36, 64, 0.07);
}

.hero-stat-card span,
.summary-item span {
  display: block;
  color: var(--ink-faint);
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.hero-stat-card strong,
.summary-item strong {
  display: block;
  margin-top: 8px;
  font-size: 1.16rem;
  color: var(--ink-strong);
}

.side-title {
  margin-bottom: 14px;
}

.side-title h3 {
  margin: 0 0 6px;
  color: var(--ink-strong);
}

@media (max-width: 1180px) {
  .plan-hero-grid,
  .plan-layout {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .plan-hero,
  .side-card {
    padding: 18px;
  }

  .view-switch {
    grid-template-columns: 1fr;
  }
}
</style>
