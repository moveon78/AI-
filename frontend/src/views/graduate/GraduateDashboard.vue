<template>
  <div class="page-stack graduate-dashboard">
    <section class="section-card dashboard-hero">
      <div class="hero-copy">
        <div>
          <span class="section-kicker">研究生论文与专业研究平台</span>
          <h2>研究生论文与专业研究首页</h2>
          <p>
            围绕论文选题、开题报告、论文结构、文献摘要和专业知识体系，构建研究生阶段的个性化研究空间。
          </p>
        </div>

        <div class="hero-actions">
          <button type="button" class="primary-btn" @click="router.push('/graduate/paper-assistant')">
            进入论文辅助
          </button>
          <button type="button" class="secondary-btn" @click="router.push('/graduate/resources')">
            查看研究资源
          </button>
        </div>
      </div>
    </section>

    <section class="dashboard-grid">
      <article class="section-card current-track-card">
        <div class="card-head">
          <div>
            <span class="section-kicker">当前研究主线</span>
            <h3>人工智能方向论文选题与知识体系构建</h3>
          </div>
          <span class="track-chip">当前阶段：{{ currentStage }}</span>
        </div>

        <p class="lead-copy">
          当前先围绕选题论证、开题准备、结构搭建和研究资料沉淀来组织入口，生成结果会优先沉淀到研究资源中心。
        </p>

        <div class="track-grid">
          <article v-for="item in trackItems" :key="item.label" class="track-block">
            <span>{{ item.label }}</span>
            <strong>{{ item.value }}</strong>
            <small>{{ item.caption }}</small>
          </article>
        </div>

        <div class="stage-row">
          <span
            v-for="stage in stages"
            :key="stage"
            class="stage-pill"
            :class="{ active: stage === currentStage }"
          >
            {{ stage }}
          </span>
        </div>

        <div class="resource-row">
          <button type="button" class="resource-entry" @click="router.push('/graduate/resources')">
            <strong>推荐资源</strong>
            <span>优先查看已生成论文资料、研究笔记和待继续推进的内容。</span>
          </button>
          <button type="button" class="resource-entry" @click="router.push('/graduate/knowledge-graph')">
            <strong>专业知识图谱入口</strong>
            <span>把当前研究方向放回知识结构里，快速定位概念、方法和关联主题。</span>
          </button>
        </div>

        <div class="cta-row">
          <button type="button" class="primary-btn" @click="router.push('/graduate/paper-assistant')">
            进入论文辅助
          </button>
          <button type="button" class="secondary-btn" @click="router.push('/graduate/resources')">
            查看研究资源
          </button>
        </div>
      </article>

      <aside class="dashboard-side">
        <section class="section-card side-card">
          <h3>当前研究重点</h3>
          <div class="tag-list">
            <span v-for="item in focusTags" :key="item" class="tag-chip">
              {{ item }}
            </span>
          </div>
        </section>

        <section class="section-card side-card">
          <h3>研究资料状态</h3>
          <div class="status-list">
            <article v-for="item in statusItems" :key="item.label" class="status-item">
              <div>
                <strong>{{ item.value }}</strong>
                <span>{{ item.label }}</span>
              </div>
              <small>{{ item.caption }}</small>
            </article>
          </div>
        </section>
      </aside>
    </section>

    <section class="section-card feature-card-shell">
      <div class="card-head">
        <div>
          <span class="section-kicker">功能入口</span>
          <h3>研究阶段常用能力</h3>
        </div>
      </div>

      <div class="feature-grid">
        <button
          v-for="item in featureCards"
          :key="item.title"
          type="button"
          class="feature-card"
          @click="router.push(item.path)"
        >
          <div class="feature-top">
            <span class="feature-badge">{{ item.badge }}</span>
            <span class="feature-arrow">›</span>
          </div>
          <strong>{{ item.title }}</strong>
          <p>{{ item.copy }}</p>
        </button>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

const savedDrafts = computed(() => {
  try {
    return JSON.parse(localStorage.getItem('graduate-resource-center') || '[]')
  } catch {
    return []
  }
})

const currentStage = '选题'
const stages = ['选题', '开题', '结构设计', '表达优化']
const focusTags = ['选题论证', '开题报告', '研究方法', '论文结构']

const trackItems = computed(() => [
  { label: '当前研究方向', value: '人工智能与专业应用', caption: '围绕选题与知识体系构建主线推进' },
  { label: '推荐资源', value: `${Math.max(savedDrafts.value.length, 3)} 份可继续资料`, caption: '至少保留 3 份起步资料，继续补充研究沉淀' },
  { label: '图谱入口', value: '专业知识图谱', caption: '从概念、方法到研究主题做关联梳理' }
])

const statusItems = computed(() => [
  { label: '已生成论文资料', value: `${savedDrafts.value.length} 份`, caption: '论文辅助结果会优先保存到研究资源中心' },
  { label: '已沉淀研究资源', value: `${Math.max(savedDrafts.value.length + 2, 3)} 项`, caption: '包含论文建议、研究笔记和阶段资料' },
  { label: '已关联图谱节点', value: `${Math.max(savedDrafts.value.length + 4, 6)} 个`, caption: '研究主题、方法与关键概念持续关联中' },
  { label: '最近评估结果', value: '研究主线已建立', caption: '当前更适合继续推进选题与资料沉淀' }
])

const featureCards = [
  {
    badge: '论文辅助',
    title: '论文选题助手',
    copy: '根据专业方向和兴趣主题生成论文选题建议。',
    path: '/graduate/topic-assistant'
  },
  {
    badge: '开题准备',
    title: '开题报告辅助',
    copy: '生成选题背景、研究意义、研究内容、研究方法和进度安排。',
    path: '/graduate/proposal-assistant'
  },
  {
    badge: '结构设计',
    title: '论文结构生成',
    copy: '根据题目生成论文大纲、章节结构和写作思路。',
    path: '/graduate/structure-generator'
  },
  {
    badge: '表达优化',
    title: '论文表达优化',
    copy: '优化论文段落表达，使内容更规范、清晰、学术化。',
    path: '/graduate/writing-optimizer'
  },
  {
    badge: '文献速读',
    title: '文献速读摘要',
    copy: '输入文献摘要或正文片段，快速提炼研究问题、方法、结论和启发。',
    path: '/graduate/literature-summary'
  },
  {
    badge: '资源沉淀',
    title: '研究资源中心',
    copy: '保存论文资料、研究笔记、专业资源和 AI 生成内容。',
    path: '/graduate/resources'
  }
]
</script>

<style scoped>
.graduate-dashboard,
.dashboard-side,
.status-list,
.feature-grid,
.track-grid {
  display: grid;
  gap: 18px;
}

.dashboard-hero,
.current-track-card,
.side-card,
.feature-card-shell {
  padding: 30px;
}

.hero-copy {
  display: flex;
  align-items: end;
  justify-content: space-between;
  gap: 20px;
}

.hero-copy h2,
.card-head h3 {
  margin: 10px 0 0;
  color: var(--ink-strong);
  letter-spacing: -0.04em;
}

.hero-copy h2 {
  font-size: clamp(2.1rem, 1.82rem + 0.8vw, 3rem);
  line-height: 1.14;
}

.hero-copy p,
.lead-copy,
.resource-entry span,
.feature-card p,
.status-item small {
  color: var(--ink-soft);
  line-height: 1.75;
}

.hero-actions,
.cta-row,
.stage-row,
.tag-list,
.resource-row {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.primary-btn,
.secondary-btn,
.resource-entry,
.feature-card {
  transition:
    transform var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-fast) var(--ease-standard),
    border-color var(--motion-fast) var(--ease-standard);
}

.primary-btn,
.secondary-btn {
  min-height: 46px;
  padding: 0 22px;
  border-radius: 999px;
  font-weight: 700;
}

.primary-btn {
  border: none;
  background: var(--brand-600);
  color: #fff;
  box-shadow: 0 14px 24px rgba(94, 117, 162, 0.2);
}

.secondary-btn {
  border: 1px solid rgba(84, 88, 96, 0.08);
  background: rgba(255, 255, 255, 0.86);
  color: var(--ink-default);
}

.dashboard-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 320px;
  gap: 20px;
  align-items: start;
}

.card-head {
  display: flex;
  align-items: start;
  justify-content: space-between;
  gap: 16px;
}

.track-chip,
.stage-pill,
.tag-chip,
.feature-badge {
  display: inline-flex;
  align-items: center;
}

.track-chip,
.stage-pill,
.feature-badge {
  min-height: 30px;
  padding: 0 12px;
  border-radius: 999px;
  font-size: 0.76rem;
  font-weight: 700;
}

.track-chip,
.feature-badge {
  background: rgba(238, 242, 255, 0.9);
  color: var(--brand-700);
}

.track-grid,
.feature-grid {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.track-block,
.status-item,
.feature-card,
.resource-entry {
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.78);
  box-shadow: 0 10px 22px rgba(34, 37, 41, 0.04);
}

.track-block,
.status-item {
  padding: 18px;
}

.track-block span,
.status-item span {
  display: block;
  color: var(--ink-faint);
  font-size: 0.78rem;
  font-weight: 700;
  letter-spacing: 0.08em;
}

.track-block strong,
.status-item strong,
.feature-card strong,
.resource-entry strong {
  display: block;
  margin-top: 8px;
  color: var(--ink-strong);
  font-size: 1rem;
}

.track-block small {
  display: block;
  margin-top: 8px;
  color: var(--ink-soft);
  line-height: 1.65;
}

.stage-pill {
  background: rgba(245, 244, 240, 0.92);
  color: var(--ink-soft);
  border: 1px solid rgba(84, 88, 96, 0.08);
}

.stage-pill.active {
  background: rgba(111, 133, 168, 0.16);
  color: var(--brand-700);
  border-color: rgba(111, 133, 168, 0.18);
}

.resource-row {
  margin-top: 8px;
}

.resource-entry {
  flex: 1;
  min-width: 220px;
  padding: 18px;
  text-align: left;
}

.tag-chip {
  min-height: 32px;
  padding: 0 12px;
  border-radius: 12px;
  background: rgba(245, 244, 240, 0.96);
  color: var(--ink-soft);
  font-size: 0.82rem;
  border: 1px solid rgba(84, 88, 96, 0.08);
}

.status-list {
  margin-top: 16px;
}

.status-item {
  display: flex;
  align-items: start;
  justify-content: space-between;
  gap: 16px;
}

.status-item small {
  max-width: 140px;
  font-size: 0.78rem;
}

.feature-grid {
  margin-top: 18px;
}

.feature-card {
  display: grid;
  gap: 12px;
  padding: 20px;
  text-align: left;
}

.feature-card:hover,
.resource-entry:hover,
.primary-btn:hover,
.secondary-btn:hover {
  transform: translateY(-1px);
}

.feature-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.feature-arrow {
  color: var(--ink-faint);
  font-size: 1.25rem;
  line-height: 1;
}

@media (max-width: 1180px) {
  .dashboard-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 980px) {
  .track-grid,
  .feature-grid {
    grid-template-columns: 1fr;
  }

  .hero-copy,
  .card-head {
    flex-direction: column;
    align-items: start;
  }
}

@media (max-width: 760px) {
  .dashboard-hero,
  .current-track-card,
  .side-card,
  .feature-card-shell {
    padding: 22px;
  }

  .hero-actions,
  .cta-row {
    width: 100%;
    flex-direction: column;
  }

  .primary-btn,
  .secondary-btn,
  .resource-entry {
    width: 100%;
  }
}
</style>
