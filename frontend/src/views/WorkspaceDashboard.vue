<template>
  <div class="page-stack workspace-dashboard">
    <section class="section-card workspace-hero">
      <div class="hero-main">
        <div class="hero-copy">
          <span class="section-kicker">{{ heroEyebrow }}</span>
          <h2>{{ heroTitle }}</h2>
          <p>{{ heroDescription }}</p>
        </div>

        <div class="hero-stats">
          <article v-for="item in heroStats" :key="item.label" class="hero-stat-card">
            <span>{{ item.label }}</span>
            <strong>{{ item.value }}</strong>
            <small>{{ item.caption }}</small>
          </article>
        </div>
      </div>

      <div class="hero-actions">
        <button
          v-for="action in heroActions"
          :key="action.label"
          type="button"
          class="hero-action"
          :class="{ primary: action.primary }"
          @click="router.push(action.path)"
        >
          {{ action.label }}
        </button>
      </div>
    </section>

    <section class="workspace-grid">
      <article class="section-card board-card">
        <div class="section-head">
          <div>
            <h3>当前可用入口</h3>
            <p>先复用现有能力，保持轻量入口，不做复杂后台管理系统。</p>
          </div>
        </div>

        <div class="card-grid">
          <button
            v-for="item in capabilityCards"
            :key="item.title"
            type="button"
            class="workbench-card capability-card"
            @click="router.push(item.path)"
          >
            <div class="capability-top">
              <span class="capability-badge">{{ item.eyebrow }}</span>
              <span class="capability-arrow">›</span>
            </div>
            <strong>{{ item.title }}</strong>
            <p>{{ item.copy }}</p>
          </button>
        </div>
      </article>

      <aside class="workspace-side">
        <section class="section-card side-card">
          <h3>本次接入范围</h3>
          <div class="scope-list">
            <article v-for="item in scopeCards" :key="item.title" class="scope-item">
              <strong>{{ item.title }}</strong>
              <p>{{ item.copy }}</p>
            </article>
          </div>
        </section>

        <section class="section-card side-card">
          <h3>暂不接入</h3>
          <div class="tag-list">
            <span v-for="item in excludedFeatures" :key="item" class="tag-chip">
              {{ item }}
            </span>
          </div>
        </section>
      </aside>
    </section>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()

const workspace = computed(() => route.meta.workspace || 'graduate')

const graduateConfig = {
  heroEyebrow: '研究生专业学习平台',
  heroTitle: '先把专业学习、资源沉淀和能力进阶入口搭起来。',
  heroDescription: '当前先复用已有的资源中心、AI 辅导、知识图谱、学习路径和档案能力，作为研究生工作台的基础框架。',
  heroStats: [
    { label: '当前状态', value: '基础框架', caption: '已接路由与布局' },
    { label: '复用能力', value: '5 项', caption: '资源 / 图谱 / 辅导 / 规划 / 档案' },
    { label: '本次目标', value: '轻量接入', caption: '不新增复杂业务' }
  ],
  heroActions: [
    { label: '进入资源中心', path: '/resources', primary: true },
    { label: '查看知识图谱', path: '/knowledge-graph', primary: false },
    { label: '打开 AI 辅导', path: '/tutor', primary: false }
  ],
  capabilityCards: [
    {
      eyebrow: '专业学习',
      title: '学习资源入口',
      copy: '继续复用资源中心，先承接专业讲义、阅读材料和已生成学习资源。',
      path: '/resources'
    },
    {
      eyebrow: '知识结构',
      title: '知识图谱入口',
      copy: '先复用现有知识图谱页面，承接专业学习中的概念关联与路径理解。',
      path: '/knowledge-graph'
    },
    {
      eyebrow: '导师协同',
      title: 'AI 辅导入口',
      copy: '先复用 AI 辅导页，承接研究生平台中的问题追问和阶段理解支持。',
      path: '/tutor'
    },
    {
      eyebrow: '学习主线',
      title: '学习规划入口',
      copy: '继续复用学习规划页，用来展示阶段推进、当前重点和下一步安排。',
      path: '/learning-plan'
    }
  ],
  scopeCards: [
    {
      title: '先做基础工作台',
      copy: '现在先把路由、顶部横幅、左侧导航和卡片入口搭起来，后续再叠加专业业务。'
    },
    {
      title: '复用现有能力',
      copy: '本轮不复制整套页面，优先使用现有资源、图谱、AI 辅导、学习路径和档案模块。'
    }
  ]
}

const teacherConfig = {
  heroEyebrow: '教师教学资料平台',
  heroTitle: '先把教学资料整理、资源沉淀和课程结构入口搭起来。',
  heroDescription: '当前先复用已有资料工具、资源中心、知识图谱和 AI 辅导能力，作为教师教学资料平台的基础工作台。',
  heroStats: [
    { label: '当前状态', value: '基础框架', caption: '已接路由与布局' },
    { label: '复用能力', value: '4 项', caption: '工具 / 资源 / 图谱 / 辅导' },
    { label: '本次目标', value: '教学资料端', caption: '不做管理后台' }
  ],
  heroActions: [
    { label: '打开资料工具', path: '/resources/manage', primary: true },
    { label: '进入资源中心', path: '/resources', primary: false },
    { label: '查看课程图谱', path: '/knowledge-graph', primary: false }
  ],
  capabilityCards: [
    {
      eyebrow: '资料整理',
      title: '学习工具入口',
      copy: '继续复用现有工具页，先承接课程资料导入、片段搜索和资料维护。',
      path: '/resources/manage'
    },
    {
      eyebrow: '资源沉淀',
      title: '资源中心入口',
      copy: '先复用资源中心，承接已有讲义、阅读材料和教学参考资源的查看。',
      path: '/resources'
    },
    {
      eyebrow: '课程结构',
      title: '课程图谱入口',
      copy: '继续复用知识图谱页，用来查看课程内容结构和概念关系。',
      path: '/knowledge-graph'
    },
    {
      eyebrow: '辅助支持',
      title: 'AI 辅导入口',
      copy: '先保留 AI 辅导能力，承接教学内容理解和资料追问场景。',
      path: '/tutor'
    }
  ],
  scopeCards: [
    {
      title: '只做基础入口',
      copy: '这次先接入教师端基础工作台，不扩展学生管理、成绩、作业等后台功能。'
    },
    {
      title: '保持现有风格',
      copy: '继续沿用浅米色背景、白色圆角卡片、蓝灰按钮和柔和阴影，不做复杂管理台。'
    }
  ]
}

const excludedFeatures = [
  '论文速读',
  '论文降重',
  '开题报告',
  '学生管理',
  '班级管理',
  '成绩管理',
  '作业批改',
  '组卷系统',
  'PPT 生成',
  '播客生成',
  '多模态上传'
]

const config = computed(() => (workspace.value === 'teacher' ? teacherConfig : graduateConfig))
const heroEyebrow = computed(() => config.value.heroEyebrow)
const heroTitle = computed(() => config.value.heroTitle)
const heroDescription = computed(() => config.value.heroDescription)
const heroStats = computed(() => config.value.heroStats)
const heroActions = computed(() => config.value.heroActions)
const capabilityCards = computed(() => config.value.capabilityCards)
const scopeCards = computed(() => config.value.scopeCards)
</script>

<style scoped>
.workspace-dashboard {
  gap: 24px;
}

.workspace-hero {
  padding: 34px;
}

.hero-main {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(280px, 0.75fr);
  gap: 20px;
  align-items: start;
}

.hero-copy h2 {
  margin: 12px 0 0;
  max-width: 10em;
  font-size: clamp(2.15rem, 1.88rem + 0.72vw, 3rem);
  line-height: 1.16;
  letter-spacing: -0.05em;
  text-wrap: balance;
}

.hero-copy p {
  max-width: 62ch;
  margin: 16px 0 0;
  color: var(--ink-soft);
}

.hero-stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.hero-stat-card,
.side-card,
.scope-item,
.capability-card {
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.78);
  box-shadow: 0 10px 22px rgba(34, 37, 41, 0.04);
}

.hero-stat-card {
  min-height: 128px;
  padding: 18px;
  display: grid;
  align-content: start;
  gap: 10px;
}

.hero-stat-card span,
.scope-item p,
.capability-card p {
  color: var(--ink-soft);
}

.hero-stat-card span {
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.08em;
}

.hero-stat-card strong {
  color: var(--ink-strong);
  font-size: 1.1rem;
  line-height: 1.2;
}

.hero-stat-card small {
  color: var(--ink-faint);
  font-size: 0.78rem;
  line-height: 1.55;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 26px;
}

.hero-action {
  min-height: 46px;
  padding: 0 22px;
  border-radius: 999px;
  border: 1px solid rgba(84, 88, 96, 0.1);
  background: rgba(255, 255, 255, 0.84);
  color: var(--ink-default);
  font-weight: 700;
}

.hero-action.primary {
  border: none;
  background: var(--brand-600);
  color: #fff;
  box-shadow: 0 14px 24px rgba(94, 117, 162, 0.2);
}

.workspace-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 320px;
  gap: 20px;
  align-items: start;
}

.board-card,
.side-card {
  padding: 30px;
}

.section-head h3,
.side-card h3 {
  margin: 0;
  font-size: 1.15rem;
}

.section-head p {
  margin: 8px 0 0;
  color: var(--ink-soft);
}

.card-grid,
.scope-list {
  display: grid;
  gap: 14px;
  margin-top: 22px;
}

.card-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.capability-card {
  display: grid;
  gap: 12px;
  padding: 20px;
  text-align: left;
  transition:
    transform var(--motion-fast) var(--ease-standard),
    border-color var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-fast) var(--ease-standard);
}

.capability-card:hover {
  transform: translateY(-1px);
  border-color: rgba(111, 133, 168, 0.18);
  box-shadow: 0 16px 28px rgba(34, 37, 41, 0.06);
}

.capability-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.capability-badge {
  display: inline-flex;
  align-items: center;
  min-height: 26px;
  padding: 0 10px;
  border-radius: 999px;
  background: rgba(238, 242, 255, 0.92);
  color: var(--brand-700);
  font-size: 0.72rem;
  font-weight: 700;
}

.capability-arrow {
  color: var(--ink-faint);
  font-size: 1.25rem;
  line-height: 1;
}

.capability-card strong,
.scope-item strong {
  color: var(--ink-strong);
  font-size: 0.98rem;
  line-height: 1.45;
}

.capability-card p,
.scope-item p {
  margin: 0;
  font-size: 0.84rem;
  line-height: 1.74;
}

.workspace-side {
  display: grid;
  gap: 16px;
}

.scope-item {
  padding: 16px;
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 16px;
}

.tag-chip {
  display: inline-flex;
  align-items: center;
  min-height: 30px;
  padding: 0 12px;
  border-radius: 12px;
  background: rgba(245, 244, 240, 0.96);
  color: var(--ink-soft);
  font-size: 0.78rem;
  border: 1px solid rgba(84, 88, 96, 0.08);
}

@media (max-width: 1180px) {
  .workspace-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 960px) {
  .hero-main,
  .card-grid,
  .hero-stats {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .workspace-hero,
  .board-card,
  .side-card {
    padding: 22px;
  }

  .hero-actions {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
