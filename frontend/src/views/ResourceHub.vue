<template>
  <div class="page-stack resource-hub-page">
    <section class="resource-hero-card section-card">
      <div v-if="sourceMeta.summary" class="linked-banner">
        <el-tag type="primary" effect="plain">{{ sourceMeta.label }}</el-tag>
        <span>{{ sourceMeta.summary }}</span>
      </div>

      <div class="resource-hero">
        <div class="resource-hero-copy">
          <span class="section-kicker">继续学习</span>
          <h2>继续学习资源</h2>
          <p>基于你当前阶段「{{ currentFocusStage }}」，为你精选了最相关的学习资源，帮你快速推进到下一阶段。</p>
          <button type="button" class="hero-primary-btn" @click="router.push('/resources/manage')">
            打开工具区
          </button>
        </div>

        <div class="resource-hero-stats">
          <article class="stat-card blue">
            <strong>{{ resources.length }}</strong>
            <span>推荐资源</span>
          </article>
          <article class="stat-card amber">
            <strong>{{ totalHours }}</strong>
            <span>预计学习</span>
          </article>
          <article class="stat-card green">
            <strong>{{ coveredSubjects }}</strong>
            <span>覆盖科目</span>
          </article>
          <article class="stat-card neutral">
            <strong>{{ statusCounts.completed || 0 }}</strong>
            <span>已学完</span>
          </article>
        </div>
      </div>
    </section>

    <section class="resource-strip section-card">
      <div class="strip-item">
        <span>当前主题</span>
        <strong>{{ genTopic.trim() || currentFocusTitle }}</strong>
      </div>
      <div class="strip-divider"></div>
      <div class="strip-item">
        <span>当前阶段</span>
        <strong>{{ currentFocusStage }}</strong>
      </div>
      <div class="strip-divider"></div>
      <div class="strip-item">
        <span>推荐优先级</span>
        <strong class="highlight">{{ currentFocusAction }}</strong>
      </div>
      <div class="strip-divider"></div>
      <div class="strip-item">
        <span>生成设置</span>
        <strong>{{ filterSubject || genSubject || '当前阶段 · 自动匹配' }}</strong>
      </div>
      <div class="strip-actions">
        <button type="button" class="secondary-btn" @click="loadResources">刷新推荐</button>
        <button type="button" class="primary-btn" @click="generate" :disabled="generating || !genTopic.trim()">
          {{ generating ? '生成中...' : '生成资源' }}
        </button>
      </div>
    </section>

    <section class="resource-toolbar">
      <div class="toolbar-tabs">
        <button
          v-for="item in toolbarTabs"
          :key="item.value"
          type="button"
          class="toolbar-tab"
          :class="{ active: activeTabValue === item.value }"
          @click="setToolbarTab(item.value)"
        >
          <span>{{ item.label }}</span>
          <strong>{{ item.count }}</strong>
        </button>
      </div>

      <div class="toolbar-controls">
        <el-select v-model="filterStatus" placeholder="状态" clearable @change="loadResources">
          <el-option label="全部" value="" />
          <el-option label="待学习" value="active" />
          <el-option label="学习中" value="in_progress" />
          <el-option label="已学完" value="completed" />
        </el-select>
        <el-select v-model="filterSubject" placeholder="科目" clearable @change="loadResources">
          <el-option v-for="subject in subjects" :key="subject" :label="subject" :value="subject" />
        </el-select>
        <el-select v-model="filterDifficulty" placeholder="难度" clearable @change="loadResources">
          <el-option label="简单" value="easy" />
          <el-option label="中等" value="medium" />
          <el-option label="困难" value="hard" />
        </el-select>
        <el-input
          v-model="keyword"
          placeholder="输入关键词搜索资源..."
          clearable
          @keyup.enter="loadResources"
          @clear="loadResources"
        />
      </div>
    </section>

    <section v-if="!filterStatus" class="resource-grid-section">
      <div class="group-head">
        <h3>继续学习中的资源</h3>
        <span>{{ ongoingResources.length }}</span>
      </div>

      <div class="resource-grid" v-loading="loading">
        <article
          v-for="res in ongoingResources"
          :key="res.id"
          class="resource-card"
        >
          <div class="resource-card-top">
            <div class="resource-badge-row">
              <span class="badge" :class="typeMeta(res.resource_type).tag">{{ typeMeta(res.resource_type).label }}</span>
              <span class="badge plain">{{ diffText[res.difficulty] || res.difficulty }}</span>
              <span class="badge status">{{ statusMeta(res.learning_status).label }}</span>
            </div>
            <span class="resource-date">{{ formatTime(res.created_at) }}</span>
          </div>

          <div class="resource-card-body">
            <h4>{{ res.title }}</h4>
            <p>{{ resourcePreviewText(res) || '暂无内容预览' }}</p>
          </div>

          <div v-if="res.learning_status === 'in_progress'" class="resource-progress">
            <div class="resource-progress-head">
              <span>学习进度</span>
              <strong>{{ res.progress_percent || 0 }}%</strong>
            </div>
            <el-progress :percentage="res.progress_percent || 0" :stroke-width="6" />
          </div>

          <div class="resource-card-footer">
            <span class="resource-time">{{ res.estimated_minutes || 5 }}分钟</span>
            <div class="resource-actions">
              <button type="button" class="ghost-btn" @click="showDetail(res)">详情</button>
              <button type="button" class="action-btn" @click="showDetail(res)">
                {{ res.learning_status === 'in_progress' ? '继续' : '开始' }}
              </button>
            </div>
          </div>
        </article>

        <div v-if="shouldShowLearningPlanBootstrap" class="empty-bootstrap-card">
          <div>
            <strong>当前阶段还没有现成资源</strong>
            <p>你是从学习规划点进来的，这里应该先给你一份能直接开始学的讲解资料。我可以立刻按当前阶段自动生成。</p>
          </div>
          <button type="button" class="primary-btn" @click="generateFromCurrentPlan" :disabled="generating">
            {{ generating ? '生成中...' : '生成本阶段学习资料' }}
          </button>
        </div>

        <el-empty v-else-if="ongoingResources.length === 0 && !loading" description="暂无进行中的资源" />
      </div>

      <div class="group-head done">
        <h3>已学完</h3>
        <span>{{ completedResources.length }}</span>
      </div>

      <div class="resource-grid completed-grid" v-loading="loading">
        <article
          v-for="res in completedResources"
          :key="res.id"
          class="resource-card completed"
        >
          <div class="resource-card-top">
            <div class="resource-badge-row">
              <span class="badge" :class="typeMeta(res.resource_type).tag">{{ typeMeta(res.resource_type).label }}</span>
              <span class="badge success">已学完</span>
            </div>
            <span class="resource-date">{{ formatTime(res.completed_at || res.created_at) }}</span>
          </div>

          <div class="resource-card-body">
            <h4>{{ res.title }}</h4>
            <p>{{ resourcePreviewText(res) || '暂无内容预览' }}</p>
          </div>

          <div class="resource-card-footer">
            <span class="resource-time">{{ res.estimated_minutes || 5 }}分钟</span>
            <div class="resource-actions">
              <button type="button" class="ghost-btn" @click="showDetail(res)">详情</button>
              <button type="button" class="action-btn secondary" @click="quickProgress(res, 50)">重学</button>
            </div>
          </div>
        </article>

        <el-empty v-if="completedResources.length === 0 && !loading" description="还没有完成的资源" />
      </div>
    </section>

    <section v-else class="resource-grid-section">
      <div class="resource-grid" v-loading="loading">
        <article
          v-for="res in resources"
          :key="res.id"
          class="resource-card"
        >
          <div class="resource-card-top">
            <div class="resource-badge-row">
              <span class="badge" :class="typeMeta(res.resource_type).tag">{{ typeMeta(res.resource_type).label }}</span>
              <span class="badge plain">{{ diffText[res.difficulty] || res.difficulty }}</span>
              <span class="badge status">{{ statusMeta(res.learning_status).label }}</span>
            </div>
            <span class="resource-date">{{ formatTime(res.created_at) }}</span>
          </div>

          <div class="resource-card-body">
            <h4>{{ res.title }}</h4>
            <p>{{ resourcePreviewText(res) || '暂无内容预览' }}</p>
          </div>

          <div class="resource-card-footer">
            <span class="resource-time">{{ res.estimated_minutes || 5 }}分钟</span>
            <div class="resource-actions">
              <button type="button" class="ghost-btn" @click="showDetail(res)">详情</button>
              <button type="button" class="action-btn" @click="showDetail(res)">
                {{ res.learning_status === 'in_progress' ? '继续' : '开始' }}
              </button>
            </div>
          </div>
        </article>

        <el-empty v-if="resources.length === 0 && !loading" description="暂无资源，试试生成一些吧" />
      </div>
    </section>

    <el-dialog v-model="detailVisible" :title="selectedResource?.title" :width="detailDialogWidth" top="4vh" destroy-on-close>
      <div v-if="selectedResource" class="detail-body">
        <div class="detail-meta">
          <el-tag :type="typeMeta(selectedResource.resource_type).tag">
            {{ typeMeta(selectedResource.resource_type).label }}
          </el-tag>
          <el-tag :type="diffMap[selectedResource.difficulty]" size="small">
            {{ diffText[selectedResource.difficulty] }}
          </el-tag>
          <span>{{ selectedResource.subject || '综合' }}</span>
          <span v-if="selectedResource.topic">{{ selectedResource.topic }}</span>
          <span>{{ selectedResource.estimated_minutes }}分钟</span>
        </div>

        <div class="detail-actions">
          <el-button size="small" type="success" @click="quickProgress(selectedResource, 100)">
            标记学完
          </el-button>
          <el-button size="small" @click="copyContent">
            <el-icon><DocumentCopy /></el-icon>
            复制内容
          </el-button>
          <el-button size="small" @click="downloadContent">
            <el-icon><Download /></el-icon>
            下载 Markdown
          </el-button>
          <el-button size="small" type="danger" @click="removeResource(selectedResource)">
            删除资源
          </el-button>
        </div>

        <div class="production-panel">
          <div class="production-item">
            <span>学习状态</span>
            <strong>{{ statusMeta(selectedResource.learning_status).label }}</strong>
          </div>
          <div class="production-item">
            <span>参考资料</span>
            <strong>{{ citationCount(selectedResource) }} 处</strong>
          </div>
          <div class="production-item">
            <span>生成记录</span>
            <strong>{{ workflowLogs.length || 0 }} 条</strong>
          </div>
          <div class="production-item">
            <span>推荐下一步</span>
            <strong>{{ detailSuggestion }}</strong>
          </div>
        </div>

        <div class="progress-editor">
          <div class="progress-head">
            <span>当前学习进度</span>
            <strong>{{ progressDraft }}%</strong>
          </div>
          <el-slider v-model="progressDraft" :step="5" show-stops />
          <div class="progress-actions">
            <el-button size="small" @click="syncProgress">保存进度</el-button>
            <el-button size="small" @click="quickProgress(selectedResource, 25)">25%</el-button>
            <el-button size="small" @click="quickProgress(selectedResource, 50)">50%</el-button>
            <el-button size="small" @click="quickProgress(selectedResource, 100)">100%</el-button>
          </div>
        </div>

        <el-tabs v-model="detailTab" class="detail-tabs">
          <el-tab-pane label="内容视图" name="content">
            <div class="detail-pane">
              <div v-if="selectedResource.resource_type === 'mind_map' && fullContent" class="mermaid-render">
                <div class="mindmap-toolbar">
                  <div>
                    <strong>导图视图</strong>
                    <p>已默认放大，拖动滚动条可查看完整结构。</p>
                  </div>
                  <div class="mindmap-actions">
                    <el-button size="small" @click="changeMindMapZoom(-0.15)">缩小</el-button>
                    <el-button size="small" @click="resetMindMapZoom">默认大小</el-button>
                    <el-button size="small" type="primary" @click="changeMindMapZoom(0.15)">放大</el-button>
                    <span>{{ Math.round(mindMapZoom * 100) }}%</span>
                  </div>
                </div>
                <div v-if="mermaidSvg" class="mermaid-shell">
                  <div class="mermaid-svg" :style="{ zoom: mindMapZoom }" v-html="mermaidSvg"></div>
                </div>
                <pre v-else class="mermaid-code">{{ fullContent }}</pre>
              </div>

              <div v-else-if="selectedResource.resource_type === 'code_example' && fullContent" class="code-render">
                <pre><code>{{ fullContent }}</code></pre>
              </div>

              <div v-else-if="selectedResource.resource_type === 'practice_questions' && fullContent" class="question-pack-render">
                <div v-if="practiceQuestionItems.length" class="question-pack-list">
                  <article
                    v-for="(question, index) in practiceQuestionItems"
                    :key="index"
                    class="question-pack-card"
                  >
                    <div class="question-pack-top">
                      <strong>第 {{ index + 1 }} 题</strong>
                      <el-tag size="small" type="warning" effect="plain">{{ question.type || '练习题' }}</el-tag>
                    </div>
                    <p class="question-pack-title">{{ question.question || question.title || '题干未提供' }}</p>
                    <ul v-if="question.choices?.length" class="question-choice-list">
                      <li v-for="(choice, choiceIndex) in question.choices" :key="choiceIndex">{{ choice }}</li>
                    </ul>
                    <div class="question-pack-answer">
                      <span>参考答案</span>
                      <strong>{{ question.answer || question.correct_answer || '未提供' }}</strong>
                    </div>
                    <p v-if="question.explanation" class="question-pack-explanation">{{ question.explanation }}</p>
                  </article>
                </div>
                <div v-else class="markdown-body" v-html="renderMarkdown(fullContent)"></div>
              </div>

              <div v-else-if="selectedResource.resource_type === 'animation_script' && fullContent" class="animation-render">
                <div class="media-placeholder">
                  <el-icon><VideoCamera /></el-icon>
                  <div>
                    <strong>可视化教学动画占位</strong>
                    <p>当前版本生成教学动画分镜脚本，可后续接入视频/动画生成服务。</p>
                  </div>
                </div>
                <div class="markdown-body" v-html="renderMarkdown(fullContent)"></div>
              </div>

              <div v-else-if="fullContent" class="markdown-body" v-html="renderMarkdown(fullContent)"></div>
            </div>
          </el-tab-pane>

          <el-tab-pane :label="`参考资料 ${citationCount(selectedResource)}`" name="citations">
            <div class="detail-pane">
              <div v-if="selectedResource.citations?.length" class="citation-panel standalone">
                <div class="panel-header">
                  <div>
                    <h4>引用课程资料</h4>
                    <p>这里展示生成本资源时参考过的课程资料片段，方便继续学习和核对内容来源。</p>
                  </div>
                </div>
                <div v-for="cite in selectedResource.citations" :key="cite.chunk_id" class="citation-item">
                  <strong>{{ cite.title }}</strong>
                  <span>{{ cite.chapter || '未分章' }} · {{ cite.subject || '综合' }}</span>
                  <p>{{ cite.snippet }}</p>
                </div>
              </div>
              <el-empty v-else description="当前资源未引用课程资料" />
            </div>
          </el-tab-pane>

          <el-tab-pane :label="`生成记录 ${workflowLogs.length}`" name="workflow">
            <div class="detail-pane">
              <div v-if="workflowLogs.length" class="workflow-panel standalone">
                <WorkflowVisualizer
                  headline="资源生成记录"
                  caption="这里展示资源整理时的步骤摘要、输出结果和参考依据。"
                  :logs="workflowLogs"
                />

                <div class="workflow-list">
                  <article
                    v-for="(log, index) in workflowLogs"
                    :key="log.id"
                    class="workflow-card"
                    :class="workflowTone(log.step_name)"
                  >
                    <div class="workflow-index">
                      <span>{{ index + 1 }}</span>
                      <i v-if="index < workflowLogs.length - 1"></i>
                    </div>

                    <div class="workflow-body">
                      <div class="workflow-top">
                        <div>
                          <strong>{{ log.step_name }}</strong>
                          <p>{{ workflowStageHint(log.step_name) }}</p>
                        </div>
                        <div class="workflow-badges">
                          <el-tag size="small" effect="plain">{{ simplifyAgentName(log.agent_name) }}</el-tag>
                          <el-tag size="small" :type="workflowStatusType(log.status)" effect="plain">
                            {{ workflowStatusText(log.status) }}
                          </el-tag>
                          <span class="workflow-time">{{ formatDateTime(log.created_at) }}</span>
                        </div>
                      </div>

                      <div class="workflow-grid">
                        <div class="workflow-block">
                          <span>输入摘要</span>
                          <p>{{ log.input_summary || '系统内部流转，无额外输入摘要。' }}</p>
                        </div>
                        <div class="workflow-block">
                          <span>输出结果</span>
                          <p>{{ log.output_summary || '该步骤已完成。' }}</p>
                        </div>
                      </div>

                      <div v-if="log.citations?.length" class="workflow-citations">
                        <span>引用课程资料 {{ log.citations.length }} 处</span>
                        <div class="workflow-citation-tags">
                          <el-tag
                            v-for="cite in log.citations.slice(0, 3)"
                            :key="`${log.id}-${cite.chunk_id}`"
                            size="small"
                            type="info"
                            effect="plain"
                          >
                            {{ cite.chapter || cite.title || '知识片段' }}
                          </el-tag>
                        </div>
                      </div>
                    </div>
                  </article>
                </div>
              </div>
              <el-empty v-else description="当前资源暂无协同日志" />
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { marked } from 'marked'
import api from '../api'
import WorkflowVisualizer from '../components/WorkflowVisualizer.vue'
import { getResourceSourceMeta } from '../utils/learningContext'

const route = useRoute()
const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const resources = ref([])
const subjects = ref([])
const loading = ref(false)
const generating = ref(false)
const filterType = ref('')
const filterStatus = ref('')
const filterSubject = ref('')
const filterDifficulty = ref('')
const keyword = ref('')
const genType = ref('lecture_doc')
const genSubject = ref('')
const genDifficulty = ref('medium')
const genTopic = ref('')
const detailVisible = ref(false)
const selectedResource = ref(null)
const fullContent = ref('')
const mermaidSvg = ref('')
const workflowLogs = ref([])
const progressDraft = ref(0)
const statusCounts = ref({ active: 0, in_progress: 0, completed: 0 })
const mindMapZoom = ref(1.35)
const detailTab = ref('content')
let mermaidLib = null

const resourceTypes = [
  { value: 'lecture_doc', label: '讲解文档', short: '文档', tag: 'primary' },
  { value: 'mind_map', label: '思维导图', short: '导图', tag: 'success' },
  { value: 'practice_questions', label: '练习题目', short: '题目', tag: 'warning' },
  { value: 'code_example', label: '代码案例', short: '代码', tag: 'danger' },
  { value: 'reading_material', label: '拓展阅读', short: '阅读', tag: 'info' },
  { value: 'animation_script', label: '动画分镜', short: '动画', tag: 'success' }
]
const diffMap = { easy: 'success', medium: 'warning', hard: 'danger' }
const diffText = { easy: '简单', medium: '中等', hard: '困难' }

const totalMinutes = computed(() => resources.value.reduce((sum, item) => sum + Number(item.estimated_minutes || 0), 0))
const totalHours = computed(() => `${(totalMinutes.value / 60).toFixed(1)}小时`)
const coveredSubjects = computed(() => new Set(resources.value.map(item => item.subject || '综合')).size)
const ongoingResources = computed(() => resources.value.filter(item => item.learning_status !== 'completed'))
const completedResources = computed(() => resources.value.filter(item => item.learning_status === 'completed'))
const typeOverview = computed(() => resourceTypes.map(item => ({
  ...item,
  count: resources.value.filter(resource => resource.resource_type === item.value).length
})))
const toolbarTabs = computed(() => ([
  { value: '', label: '全部', count: resources.value.length },
  ...typeOverview.value.map(item => ({ value: item.value, label: item.short, count: item.count })),
  { value: 'completed', label: '已学完', count: completedResources.value.length }
]))
const activeTabValue = computed(() => filterType.value || (filterStatus.value === 'completed' ? 'completed' : ''))
const sourceMeta = computed(() => getResourceSourceMeta(route.query))
const isFromLearningPlan = computed(() => route.query.source === 'learning-plan')
const currentFocusTitle = computed(() => {
  return (genTopic.value || keyword.value || '').trim() || '当前学习主题'
})
const currentFocusStage = computed(() => {
  return typeof route.query.stage_name === 'string' && route.query.stage_name
    ? route.query.stage_name
    : '未指定阶段'
})
const currentFocusAction = computed(() => {
  if (filterStatus.value === 'completed') return '回顾已完成资源，再决定是否重学'
  if (genType.value === 'practice_questions') return '先生成题目，再立即进入巩固'
  if (genType.value === 'mind_map') return '先看结构，再回到练习或讲解'
  return '先看讲解，再按需要进入练习或追问'
})
const detailSuggestion = computed(() => {
  if (!selectedResource.value) return '继续学习'
  if (selectedResource.value.learning_status === 'completed') return '去题库做同主题练习'
  if (selectedResource.value.resource_type === 'animation_script') return '补看分镜后进入 AI 辅导追问'
  if (selectedResource.value.resource_type === 'mind_map') return '根据导图回顾知识结构'
  if (selectedResource.value.resource_type === 'practice_questions') return '立刻用题目进行巩固'
  return '学完后进入路径页推进下一阶段'
})
const detailDialogWidth = computed(() => selectedResource.value?.resource_type === 'mind_map' ? '92vw' : '860px')
const shouldShowLearningPlanBootstrap = computed(() => {
  return (
    isFromLearningPlan.value &&
    !loading.value &&
    ongoingResources.value.length === 0 &&
    !!genTopic.value.trim()
  )
})

function setToolbarTab(value) {
  if (value === 'completed') {
    filterType.value = ''
    filterStatus.value = 'completed'
  } else {
    filterType.value = value
    filterStatus.value = ''
  }
  loadResources()
}
const workflowAgentCount = computed(() => new Set(workflowLogs.value.map(log => log.agent_name)).size)
const workflowCitationCount = computed(() => workflowLogs.value.reduce((sum, log) => sum + (Array.isArray(log.citations) ? log.citations.length : 0), 0))
const practiceQuestionItems = computed(() => parsePracticeQuestions(fullContent.value))

onMounted(async () => {
  if (typeof route.query.subject === 'string' && route.query.subject) {
    genSubject.value = route.query.subject
    filterSubject.value = route.query.subject
  }
  if (typeof route.query.topic === 'string' && route.query.topic) {
    genTopic.value = route.query.topic
    if (!isFromLearningPlan.value) {
      keyword.value = route.query.topic
    }
  }
  if (typeof route.query.type === 'string' && route.query.type) {
    genType.value = route.query.type
    filterType.value = route.query.type
  }
  await Promise.all([loadSubjects(), loadResources()])
  if (route.query.auto_generate === '1' && genTopic.value.trim() && resources.value.length === 0) {
    await generate(true)
    await clearAutoGenerateFlag()
  } else if (route.query.auto_generate === '1') {
    await clearAutoGenerateFlag()
  }
})

async function loadSubjects() {
  try {
    const data = await api.getSubjects()
    subjects.value = data.subjects || []
    if (!genSubject.value && subjects.value.length) genSubject.value = subjects.value[0]
  } catch {}
}

async function loadResources() {
  loading.value = true
  try {
    const params = { limit: 200 }
    if (filterType.value) params.resource_type = filterType.value
    if (filterStatus.value) params.learning_status = filterStatus.value
    if (filterSubject.value) params.subject = filterSubject.value
    if (filterDifficulty.value) params.difficulty = filterDifficulty.value
    if (isFromLearningPlan.value && route.query.path_id) params.path_id = Number(route.query.path_id)
    if (isFromLearningPlan.value && route.query.stage_index) params.stage_index = Number(route.query.stage_index)
    if (keyword.value.trim()) params.keyword = keyword.value.trim()
    const data = await api.getUserResources(user.value.id, params)
    resources.value = data.resources || []
    statusCounts.value = data.status_counts || { active: 0, in_progress: 0, completed: 0 }
  } catch {} finally {
    loading.value = false
  }
}

async function generate(keepTopic = false) {
  if (!genTopic.value) return

  let profileData = null
  try { const p = await api.getProfile(user.value.id); if (p.exists) profileData = p.profile } catch {}

  generating.value = true
  try {
    const res = await api.generateResource({
      resource_type: genType.value,
      topic: genTopic.value.trim(),
      user_id: user.value.id,
      profile: profileData,
      difficulty: genDifficulty.value,
      subject: genSubject.value,
      path_id: route.query.path_id ? Number(route.query.path_id) : null,
      stage_index: route.query.stage_index ? Number(route.query.stage_index) : null,
      stage_name: typeof route.query.stage_name === 'string' ? route.query.stage_name : '',
      plan_source: isFromLearningPlan.value ? 'learning-plan' : ''
    })
    ElMessage.success(`${typeMeta(genType.value).label}已生成！`)
    if (!keepTopic) genTopic.value = ''
    await loadResources()
  } catch (e) {
    ElMessage.error('生成失败')
  } finally {
    generating.value = false
  }
}

async function generateFromCurrentPlan() {
  await generate(true)
}

async function clearAutoGenerateFlag() {
  if (route.query.auto_generate !== '1') return
  await router.replace({
    path: route.path,
    query: {
      ...route.query,
      auto_generate: '0'
    }
  })
}

async function showDetail(res) {
  selectedResource.value = res
  detailVisible.value = true
  detailTab.value = 'content'
  fullContent.value = ''
  mermaidSvg.value = ''
  workflowLogs.value = []
  progressDraft.value = Number(res.progress_percent || 0)
  mindMapZoom.value = 1.35

  try {
    const detail = await api.getResourceDetail(res.id, user.value.id)
    const normalizedDetail = normalizeResourcePayload({ ...res, ...detail })
    selectedResource.value = normalizedDetail
    fullContent.value = normalizedDetail.content || '(暂无内容)'
    progressDraft.value = Number(detail.progress_percent || 0)
    if (normalizedDetail.workflow_id) await loadWorkflow(normalizedDetail.workflow_id)
    if (normalizedDetail.resource_type === 'mind_map') await renderMermaid(fullContent.value)
  } catch (e) {
    const normalizedFallback = normalizeResourcePayload(res)
    selectedResource.value = normalizedFallback
    fullContent.value = normalizedFallback.content || normalizedFallback.content_preview || '(暂无内容)'
  }
}

async function loadWorkflow(workflowId) {
  try {
    const data = await api.getWorkflowLogs(workflowId, user.value.id)
    workflowLogs.value = data.logs || []
  } catch {
    workflowLogs.value = []
  }
}

async function renderMermaid(text) {
  await nextTick()
  try {
    const mermaid = await getMermaid()
    const code = String(text || '').replace(/^```mermaid/i, '').replace(/```$/i, '').trim()
    const { svg } = await mermaid.render(`resource-map-${Date.now()}`, code)
    mermaidSvg.value = svg
  } catch {
    mermaidSvg.value = ''
  }
}

function typeMeta(type) {
  return resourceTypes.find(item => item.value === type) || { label: type, tag: 'info' }
}

function statusMeta(status) {
  const map = {
    active: { label: '待学习', tag: 'info' },
    in_progress: { label: '学习中', tag: 'warning' },
    completed: { label: '已学完', tag: 'success' }
  }
  return map[status] || map.active
}

async function setType(type) {
  filterType.value = filterType.value === type ? '' : type
  await loadResources()
}

async function copyContent() {
  try {
    await navigator.clipboard.writeText(fullContent.value || '')
    ElMessage.success('内容已复制')
  } catch {
    ElMessage.warning('复制失败，请手动选择内容')
  }
}

async function syncProgress() {
  if (!selectedResource.value?.id) return
  try {
    const result = await api.updateResourceProgress(selectedResource.value.id, {
      user_id: user.value.id,
      progress_percent: progressDraft.value
    })
    selectedResource.value = { ...selectedResource.value, ...result }
    ElMessage.success(result.learning_status === 'completed' ? '资源已自动归类到“已学完”' : '学习进度已保存')
    await loadResources()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '进度保存失败')
  }
}

async function quickProgress(res, progress) {
  try {
    const result = await api.updateResourceProgress(res.id, {
      user_id: user.value.id,
      progress_percent: progress
    })
    if (selectedResource.value?.id === res.id) {
      selectedResource.value = { ...selectedResource.value, ...result }
      progressDraft.value = result.progress_percent || progress
    }
    ElMessage.success(result.learning_status === 'completed' ? '资源已归类到“已学完”' : '进度已更新')
    await loadResources()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '更新失败')
  }
}

async function removeResource(res) {
  if (!res?.id) return
  try {
    await ElMessageBox.confirm(`确定删除资源“${res.title}”吗？`, '删除确认', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning'
    })
  } catch {
    return
  }

  try {
    await api.deleteResource(res.id, user.value.id)
    if (selectedResource.value?.id === res.id) {
      detailVisible.value = false
      selectedResource.value = null
    }
    ElMessage.success('资源已删除')
    await loadResources()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '删除失败')
  }
}

function downloadContent() {
  const blob = new Blob([fullContent.value || ''], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `${selectedResource.value?.title || 'learning-resource'}.md`
  link.click()
  URL.revokeObjectURL(url)
}

function renderMarkdown(text) {
  if (!text) return ''
  return marked(text)
}

function citationCount(resource) {
  return Array.isArray(resource?.citations) ? resource.citations.length : 0
}

function resourcePreviewText(resource) {
  const normalized = normalizeResourcePayload(resource)
  return normalized.content_preview || normalized.content || resource?.content_preview || ''
}

function practicePreviewLabel(resource) {
  const count = parsePracticeQuestions(resourcePreviewText(resource)).length
  return count ? `练习题资源 · 共 ${count} 题` : '练习题资源'
}

function normalizeResourcePayload(resource = {}) {
  const normalized = { ...resource }
  const parsed = parseStructuredResource(resource.content)

  if (parsed) {
    normalized.resource_type = parsed.type || normalized.resource_type
    normalized.title = parsed.title || normalized.title
    normalized.content = normalizeContentValue(parsed.content)
    normalized.tags = Array.isArray(parsed.tags) && parsed.tags.length ? parsed.tags : normalized.tags
    normalized.difficulty = parsed.difficulty || normalized.difficulty
    normalized.estimated_minutes = parsed.estimated_minutes || normalized.estimated_minutes
  } else if (normalized.content) {
    normalized.content = normalizeContentValue(normalized.content)
  }

  if (!normalized.content_preview) {
    normalized.content_preview = (normalized.content || '').slice(0, 200)
  } else {
    const parsedPreview = parseStructuredResource(normalized.content_preview)
    if (parsedPreview) {
      normalized.content_preview = normalizeContentValue(parsedPreview.content).slice(0, 200)
    } else {
      normalized.content_preview = normalizeContentValue(normalized.content_preview).slice(0, 200)
    }
  }

  return normalized
}

function parseStructuredResource(value) {
  if (typeof value !== 'string') return null
  const text = value.trim()
  if (!text.startsWith('{')) return null
  try {
    const parsed = JSON.parse(text)
    return typeof parsed === 'object' && parsed ? parsed : null
  } catch {
    return null
  }
}

function normalizeContentValue(value) {
  if (Array.isArray(value) || (value && typeof value === 'object')) {
    return JSON.stringify(value, null, 2)
  }
  return String(value || '').trim()
}

function parsePracticeQuestions(value) {
  if (typeof value !== 'string') return []
  const text = value.trim()
  if (!text.startsWith('[')) return []
  try {
    const parsed = JSON.parse(text)
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

function changeMindMapZoom(delta) {
  mindMapZoom.value = Math.max(0.85, Math.min(2.2, Number((mindMapZoom.value + delta).toFixed(2))))
}

function resetMindMapZoom() {
  mindMapZoom.value = 1.35
}

function simplifyAgentName(name = '') {
  return String(name).replace(/^ResourceAgent-/, 'ResourceAgent / ')
}

function workflowStatusType(status = '') {
  if (status === 'failed') return 'danger'
  if (status === 'running') return 'warning'
  return 'success'
}

function workflowStatusText(status = '') {
  if (status === 'failed') return '失败'
  if (status === 'running') return '进行中'
  return '已完成'
}

function workflowStageHint(stepName = '') {
  const hints = {
    '画像分析': '读取学生画像、练习表现和主题诉求，确定资源粒度。',
    '资料检索': '从课程知识库中命中相关片段，为生成内容提供依据。',
    '路径规划': '结合阶段目标与薄弱点规划当前资源在学习路径中的位置。',
    '资源生成': '由专业资源 Agent 生成文档、导图、习题、代码或动画分镜。',
    '安全校验': '对输出内容的规范性、可读性和安全性做最终检查。'
  }
  return hints[stepName] || '该步骤已完成对应的智能体任务。'
}

function workflowTone(stepName = '') {
  const tones = {
    '画像分析': 'tone-blue',
    '资料检索': 'tone-violet',
    '路径规划': 'tone-amber',
    '资源生成': 'tone-green',
    '安全校验': 'tone-slate'
  }
  return tones[stepName] || 'tone-blue'
}

async function getMermaid() {
  if (mermaidLib) return mermaidLib
  const module = await import('mermaid')
  mermaidLib = module.default
  mermaidLib.initialize({ startOnLoad: false, theme: 'default', securityLevel: 'loose' })
  return mermaidLib
}

function formatTime(dateStr) {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleDateString('zh-CN')
}

function formatDateTime(dateStr) {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}
</script>

<style scoped>
.resource-shell-card :deep(.el-card__body),
.resource-filter-shell :deep(.el-card__body) {
  display: grid;
  gap: 20px;
}

.linked-banner {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 14px;
  padding: 12px 14px;
  background: rgba(233, 241, 255, 0.88);
  border: 1px solid rgba(124, 156, 214, 0.28);
  border-radius: 18px;
  color: #31548f;
}

.resource-hero {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 20px;
  align-items: start;
  margin-bottom: 18px;
}

.resource-hero h2 {
  margin: 0;
  font-size: clamp(2rem, 1.72rem + 0.6vw, 2.7rem);
  letter-spacing: -0.05em;
}

.resource-hero p {
  margin: 6px 0 0;
  color: var(--color-text-soft);
  line-height: 1.7;
  max-width: 62ch;
}

.hero-context-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 16px;
}

.hero-context-chips span {
  display: inline-flex;
  align-items: center;
  min-height: 34px;
  padding: 0 13px;
  color: var(--color-text-soft);
  font-size: 12px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.74);
  border: 1px solid rgba(84, 88, 96, 0.08);
}

.hero-utility-actions {
  display: flex;
  gap: 10px;
  margin-top: 14px;
  flex-wrap: wrap;
}

.resource-stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(96px, 1fr));
  gap: 10px;
}

.resource-stats div,
.type-chip {
  padding: 15px 16px;
  background: rgba(255, 255, 255, 0.74);
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: 24px;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.7);
}

.resource-stats span,
.type-chip span {
  display: block;
  color: var(--color-text-soft);
  font-size: 12px;
}

.resource-stats strong,
.type-chip strong {
  display: block;
  margin-top: 5px;
  color: var(--color-text);
  font-size: 1.25rem;
}

.gen-panel,
.gen-workbench,
.filter-row,
.filter-controls {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.gen-panel .el-select {
  width: 150px;
}

.gen-panel .el-input {
  flex: 1 1 240px;
}

.gen-workbench {
  margin-top: 16px;
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(260px, 0.9fr);
  gap: 12px;
}

.workbench-card {
  padding: 18px;
  background: rgba(250, 246, 241, 0.84);
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: 26px;
  box-shadow: 0 12px 24px rgba(34, 37, 41, 0.04);
}

.workbench-label {
  display: block;
  margin-bottom: 12px;
  color: var(--color-text-soft);
  font-size: 12px;
}

.workbench-steps {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
}

.workbench-step {
  padding: 12px;
  border-radius: 12px;
  background: #fff;
  border: 1px solid var(--color-border);
}

.workbench-step strong {
  display: block;
  font-size: 14px;
}

.workbench-step p {
  margin: 6px 0 0;
  color: #64748b;
  font-size: 12px;
  line-height: 1.7;
}

.strategy-list {
  display: grid;
  gap: 10px;
}

.strategy-item {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  font-size: 13px;
  color: var(--color-text-soft);
}

.strategy-item strong {
  color: var(--color-text);
  text-align: right;
}

.filter-row {
  align-items: center;
  justify-content: space-between;
}

.filter-controls {
  justify-content: flex-end;
}

.filter-controls .el-select {
  width: 130px;
}

.filter-controls .el-input {
  width: 220px;
}

.type-overview {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(128px, 1fr));
  gap: 10px;
  margin-top: 16px;
}

.type-chip {
  text-align: left;
  cursor: pointer;
  transition: transform var(--motion-fast) var(--ease-standard), border-color var(--motion-fast) var(--ease-standard), background var(--motion-fast) var(--ease-standard), box-shadow var(--motion-fast) var(--ease-standard);
}

.type-chip:hover,
.type-chip.active {
  transform: translateY(-1px);
  border-color: rgba(111, 133, 168, 0.22);
  background: rgba(243, 238, 231, 0.96);
  box-shadow: 0 16px 30px rgba(34, 37, 41, 0.08);
}

.resource-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
  gap: 16px;
  min-height: 220px;
}

.resource-card {
  display: grid;
  align-content: start;
  gap: 12px;
  min-height: 280px;
  padding: 20px;
  background:
    linear-gradient(180deg, rgba(255, 252, 248, 0.92), rgba(245, 239, 232, 0.88)),
    rgba(255, 255, 255, 0.7);
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: 28px;
  box-shadow: 0 20px 40px rgba(34, 37, 41, 0.08);
  transition: transform var(--motion-fast) var(--ease-standard), box-shadow var(--motion-fast) var(--ease-standard), border-color var(--motion-fast) var(--ease-standard);
}

.resource-card:hover {
  transform: translateY(-3px);
  border-color: rgba(111, 133, 168, 0.2);
  box-shadow: 0 28px 52px rgba(34, 37, 41, 0.12);
}

.card-head {
  display: flex;
  align-items: center;
  gap: 8px;
}

.card-head span:last-child {
  margin-left: auto;
  color: var(--color-text-soft);
  font-size: 12px;
}

.resource-card h3 {
  margin: 0;
  min-height: 46px;
  font-size: 17px;
  line-height: 1.4;
}

.card-subtitle {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  color: var(--color-text-soft);
  font-size: 13px;
}

.card-content-preview {
  min-height: 110px;
  max-height: 130px;
  padding: 12px;
  overflow: hidden;
  background: rgba(250, 246, 241, 0.88);
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: 18px;
}

.card-content-preview p,
.card-content-preview pre {
  margin: 0;
  color: #4b5563;
  font-size: 13px;
  line-height: 1.7;
  white-space: pre-wrap;
}

.card-content-preview pre {
  color: #cdd6f4;
  background: #1e1e2e;
  border-radius: 6px;
  padding: 10px;
  overflow: hidden;
}

.visual-preview {
  display: grid;
  place-items: center;
  gap: 8px;
  min-height: 84px;
  color: var(--color-primary);
}

.visual-preview .el-icon {
  font-size: 32px;
}

.card-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  min-height: 24px;
}

.card-meta-strip {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  color: var(--color-text-soft);
  font-size: 12px;
}

.card-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: auto;
}
.card-action-buttons,
.progress-actions {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  justify-content: flex-end;
}
.card-progress,
.progress-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  color: var(--color-muted);
  font-size: 13px;
}
.card-progress strong,
.progress-head strong {
  color: var(--color-text);
}
.group-stack {
  display: grid;
  gap: 18px;
}
.resource-group {
  display: grid;
  gap: 12px;
}
.group-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.group-title h3 {
  margin: 0;
  font-size: 18px;
}
.group-title span {
  color: var(--color-muted);
}
.resource-card.completed {
  background:
    linear-gradient(180deg, rgba(248, 251, 247, 0.96), rgba(236, 242, 237, 0.86)),
    rgba(255, 255, 255, 0.7);
  border-color: rgba(96, 125, 103, 0.2);
}

.resource-shell-card,
.resource-filter-shell {
  animation: fadeUp var(--motion-slow) var(--ease-premium);
}

.card-actions span,
.detail-meta span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--color-muted);
  font-size: 12px;
}

.detail-meta { display: flex; gap: 8px; align-items: center; margin-bottom: 16px; flex-wrap: wrap; }
.detail-actions { display: flex; gap: 8px; justify-content: flex-end; margin-bottom: 14px; }
.production-panel {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 16px;
}
.production-item {
  padding: 14px;
  background: rgba(248, 244, 239, 0.92);
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}
.production-item span {
  display: block;
  margin-bottom: 6px;
  color: var(--color-muted);
  font-size: 12px;
}
.production-item strong {
  display: block;
  line-height: 1.6;
}
.progress-editor {
  margin-bottom: 18px;
  padding: 14px;
  background: rgba(248, 244, 239, 0.92);
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}
.detail-tabs {
  margin-top: 4px;
}
.detail-tabs :deep(.el-tabs__nav-wrap::after) {
  background-color: var(--color-border);
}
.detail-pane {
  padding-top: 8px;
}
.panel-header {
  margin-bottom: 12px;
}
.panel-header h4 {
  margin: 0;
}
.panel-header p {
  margin: 6px 0 0;
  color: var(--color-muted);
  line-height: 1.7;
}

.mermaid-render, .code-render, .animation-render { margin-top: 16px; }
.mindmap-toolbar {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: center;
  margin-bottom: 12px;
  padding: 14px 16px;
  background: linear-gradient(135deg, #eff6ff, #f8fafc);
  border: 1px solid #bfdbfe;
  border-radius: var(--radius);
}
.mindmap-toolbar strong {
  display: block;
}
.mindmap-toolbar p {
  margin: 6px 0 0;
  color: #64748b;
  font-size: 13px;
}
.mindmap-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.mindmap-actions span {
  min-width: 56px;
  text-align: right;
  color: var(--color-text);
  font-weight: 700;
}
.mermaid-shell {
  max-height: 72vh;
  overflow: auto;
  padding: 16px;
  background: #f8fafc;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}
.mermaid-code {
  background: #f8f9fa; padding: 20px; border-radius: 8px;
  font-family: monospace; font-size: 14px; white-space: pre-wrap;
  line-height: 1.6;
}
.mermaid-svg {
  width: max-content;
  min-width: 100%;
  transform-origin: top left;
}
.mermaid-svg :deep(svg) {
  display: block;
  min-width: 1160px;
  max-width: none;
  height: auto;
  margin: 0 auto;
}
.code-render pre {
  background: #1e1e2e; color: #cdd6f4; padding: 20px;
  border-radius: 8px; overflow-x: auto;
  font-family: 'Fira Code', monospace; font-size: 13px; line-height: 1.7;
}
.animation-preview {
  color: #0f766e;
}
.practice-preview {
  color: #d97706;
}
.question-pack-list {
  display: grid;
  gap: 14px;
}
.question-pack-card {
  padding: 16px;
  background: #fffbeb;
  border: 1px solid #fde68a;
  border-radius: 14px;
}
.question-pack-top {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  align-items: center;
  margin-bottom: 10px;
}
.question-pack-title {
  margin: 0;
  color: #1f2937;
  line-height: 1.8;
  font-weight: 600;
}
.question-choice-list {
  margin: 12px 0;
  padding-left: 20px;
  color: #4b5563;
  line-height: 1.8;
}
.question-pack-answer {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed #f59e0b;
}
.question-pack-answer span {
  color: var(--color-muted);
  font-size: 13px;
}
.question-pack-explanation {
  margin: 10px 0 0;
  color: #6b7280;
  line-height: 1.7;
}
.media-placeholder {
  display: flex;
  gap: 14px;
  align-items: center;
  margin-bottom: 16px;
  padding: 16px;
  background: #ecfdf5;
  border: 1px solid #bbf7d0;
  border-radius: var(--radius);
  color: #065f46;
}
.media-placeholder .el-icon {
  font-size: 34px;
  flex-shrink: 0;
}
.media-placeholder p {
  margin: 4px 0 0;
  color: #047857;
}
.citation-panel,
.workflow-panel {
  margin-top: 18px;
  padding-top: 16px;
  border-top: 1px solid var(--color-border);
}
.citation-panel.standalone,
.workflow-panel.standalone {
  margin-top: 0;
  padding-top: 0;
  border-top: 0;
}
.citation-panel h4,
.workflow-panel h4 {
  margin: 0 0 12px;
}
.workflow-header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
  margin-bottom: 16px;
}
.workflow-header p {
  margin: 6px 0 0;
  color: var(--color-muted);
  line-height: 1.7;
}
.workflow-summary {
  display: grid;
  grid-template-columns: repeat(3, minmax(84px, 1fr));
  gap: 10px;
  min-width: 280px;
}
.workflow-summary div {
  padding: 12px;
  background: #f8fafc;
  border: 1px solid var(--color-border);
  border-radius: 12px;
}
.workflow-summary span {
  display: block;
  color: var(--color-muted);
  font-size: 12px;
}
.workflow-summary strong {
  display: block;
  margin-top: 6px;
  font-size: 20px;
}
.workflow-list {
  display: grid;
  gap: 12px;
}
.workflow-card {
  display: grid;
  grid-template-columns: 44px minmax(0, 1fr);
  gap: 14px;
  padding: 16px;
  border: 1px solid var(--color-border);
  border-radius: 16px;
  background: #fff;
}
.workflow-card.tone-blue {
  background: linear-gradient(180deg, #f8fbff, #ffffff);
  border-color: #bfdbfe;
}
.workflow-card.tone-violet {
  background: linear-gradient(180deg, #fbf8ff, #ffffff);
  border-color: #ddd6fe;
}
.workflow-card.tone-amber {
  background: linear-gradient(180deg, #fffaf0, #ffffff);
  border-color: #fde68a;
}
.workflow-card.tone-green {
  background: linear-gradient(180deg, #f4fcf7, #ffffff);
  border-color: #bbf7d0;
}
.workflow-card.tone-slate {
  background: linear-gradient(180deg, #f8fafc, #ffffff);
  border-color: #cbd5e1;
}
.workflow-index {
  display: grid;
  justify-items: center;
  align-content: start;
  gap: 8px;
}
.workflow-index span {
  display: grid;
  width: 34px;
  height: 34px;
  place-items: center;
  border-radius: 50%;
  background: #2563eb;
  color: #fff;
  font-weight: 800;
}
.workflow-index i {
  width: 2px;
  min-height: 100%;
  background: linear-gradient(180deg, rgba(37, 99, 235, 0.3), rgba(148, 163, 184, 0));
}
.workflow-top {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: flex-start;
}
.workflow-top strong {
  display: block;
  font-size: 16px;
}
.workflow-top p {
  margin: 6px 0 0;
  color: #64748b;
  line-height: 1.7;
  font-size: 13px;
}
.workflow-badges {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: flex-end;
}
.workflow-time {
  color: var(--color-muted);
  font-size: 12px;
}
.workflow-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-top: 14px;
}
.workflow-block {
  padding: 12px;
  background: rgba(255, 255, 255, 0.75);
  border: 1px solid rgba(148, 163, 184, 0.2);
  border-radius: 12px;
}
.workflow-block span {
  display: block;
  margin-bottom: 6px;
  color: var(--color-muted);
  font-size: 12px;
}
.workflow-block p {
  margin: 0;
  color: #334155;
  line-height: 1.8;
  white-space: pre-wrap;
}
.workflow-citations {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed rgba(148, 163, 184, 0.35);
}
.workflow-citations span {
  color: var(--color-muted);
  font-size: 12px;
}
.workflow-citation-tags {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: flex-end;
}
.citation-item {
  padding: 12px;
  margin-bottom: 10px;
  background: #f9fafb;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}
.citation-item strong {
  display: block;
}
.citation-item span {
  display: block;
  margin-top: 4px;
  color: var(--color-muted);
  font-size: 12px;
}
.citation-item p {
  margin: 8px 0 0;
  color: #4b5563;
  line-height: 1.7;
}

.resource-hub-page {
  gap: 24px;
}

.resource-hero-card,
.resource-strip,
.resource-grid-section {
  animation: fadeUp 0.38s ease both;
}

.resource-toolbar {
  display: grid;
  gap: 16px;
}

.resource-hero-card {
  padding: 22px 24px 24px;
}

.resource-hero {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(340px, 0.9fr);
  gap: 24px;
  align-items: stretch;
}

.resource-hero-copy {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.resource-hero-copy h2 {
  margin: 0;
  font-size: clamp(28px, 3.4vw, 40px);
  line-height: 1.15;
  text-wrap: balance;
}

.resource-hero-copy p {
  margin: 0;
  max-width: 720px;
  color: var(--color-muted);
  line-height: 1.8;
  font-size: 15px;
}

.section-kicker {
  display: inline-flex;
  width: fit-content;
  padding: 7px 12px;
  border-radius: 999px;
  background: rgba(99, 102, 241, 0.08);
  color: #4f46e5;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.04em;
}

.hero-primary-btn,
.primary-btn,
.secondary-btn,
.ghost-btn,
.action-btn,
.toolbar-tab,
.strip-actions button {
  appearance: none;
  border: none;
  cursor: pointer;
  outline: none;
  transition: transform 0.2s ease, box-shadow 0.2s ease, background 0.2s ease, color 0.2s ease;
}

.hero-primary-btn,
.primary-btn,
.action-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: fit-content;
  min-height: 44px;
  padding: 0 20px;
  border-radius: 14px;
  background: linear-gradient(135deg, #5b74f6, #4f46e5);
  color: #fff;
  font-weight: 700;
  box-shadow: 0 18px 30px rgba(79, 70, 229, 0.18);
}

.hero-primary-btn:hover,
.primary-btn:hover,
.action-btn:hover,
.toolbar-tab:hover,
.secondary-btn:hover,
.ghost-btn:hover {
  transform: translateY(-1px);
}

.secondary-btn,
.ghost-btn {
  min-height: 42px;
  padding: 0 18px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.82);
  color: var(--color-text);
  border: 1px solid rgba(148, 163, 184, 0.18);
}

.action-btn.secondary {
  background: rgba(79, 70, 229, 0.08);
  color: #4f46e5;
  box-shadow: none;
}

.resource-hero-stats {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.stat-card {
  display: grid;
  gap: 8px;
  min-height: 118px;
  padding: 18px 18px 16px;
  border-radius: 22px;
  border: 1px solid rgba(148, 163, 184, 0.16);
  background: rgba(255, 255, 255, 0.74);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.65);
}

.stat-card strong {
  font-size: 28px;
  line-height: 1;
}

.stat-card span {
  color: var(--color-muted);
  font-size: 13px;
}

.stat-card.blue {
  background: linear-gradient(180deg, rgba(238, 242, 255, 0.95), rgba(255, 255, 255, 0.9));
}

.stat-card.amber {
  background: linear-gradient(180deg, rgba(255, 247, 237, 0.95), rgba(255, 255, 255, 0.9));
}

.stat-card.green {
  background: linear-gradient(180deg, rgba(240, 253, 244, 0.95), rgba(255, 255, 255, 0.9));
}

.stat-card.neutral {
  background: linear-gradient(180deg, rgba(248, 250, 252, 0.95), rgba(255, 255, 255, 0.9));
}

.resource-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr)) auto;
  gap: 0;
  align-items: stretch;
  overflow: hidden;
}

.strip-item {
  display: grid;
  gap: 8px;
  padding: 18px 20px;
}

.strip-item span {
  color: var(--color-muted);
  font-size: 12px;
}

.strip-item strong {
  font-size: 16px;
  line-height: 1.45;
}

.strip-item .highlight {
  color: #4f46e5;
}

.strip-divider {
  width: 1px;
  background: linear-gradient(180deg, rgba(226, 232, 240, 0), rgba(226, 232, 240, 1), rgba(226, 232, 240, 0));
}

.strip-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 12px;
  padding: 18px 20px;
}

.resource-toolbar {
  padding: 18px 20px;
  border-radius: calc(var(--radius) + 8px);
  border: 1px solid rgba(255, 255, 255, 0.72);
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.78), rgba(255, 255, 255, 0.58)),
    var(--glass-bg);
  box-shadow: var(--glass-shadow);
  backdrop-filter: blur(var(--glass-blur));
}

.toolbar-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.toolbar-tab {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  line-height: 1.4;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.82);
  color: #475569;
  box-shadow: inset 0 0 0 1px rgba(148, 163, 184, 0.16);
}

.toolbar-tab strong {
  color: #0f172a;
  font-size: 14px;
}

.toolbar-tab.active {
  background: rgba(79, 70, 229, 0.1);
  color: #4f46e5;
  box-shadow: inset 0 0 0 1px rgba(99, 102, 241, 0.2);
}

.toolbar-controls {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.resource-grid-section {
  display: grid;
  gap: 18px;
}

.group-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.group-head h3 {
  margin: 0;
  font-size: 26px;
}

.group-head span {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 38px;
  height: 38px;
  padding: 0 12px;
  border-radius: 999px;
  background: rgba(79, 70, 229, 0.08);
  color: #4f46e5;
  font-weight: 700;
}

.group-head.done {
  margin-top: 6px;
}

.resource-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}

.resource-card {
  display: grid;
  gap: 16px;
  min-height: 280px;
  padding: 20px;
  border-radius: 24px;
  border: 1px solid rgba(255, 255, 255, 0.7);
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.92), rgba(249, 250, 251, 0.86)),
    var(--glass-bg);
  box-shadow: 0 22px 44px rgba(15, 23, 42, 0.08);
  animation: fadeUp 0.38s ease both;
}

.resource-card.completed {
  opacity: 0.92;
}

.resource-card-top,
.resource-card-footer,
.resource-progress-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.resource-badge-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.badge {
  display: inline-flex;
  align-items: center;
  min-height: 28px;
  padding: 0 10px;
  border-radius: 999px;
  background: rgba(99, 102, 241, 0.08);
  color: #4f46e5;
  font-size: 12px;
  font-weight: 700;
}

.badge.primary {
  background: rgba(99, 102, 241, 0.1);
  color: #4f46e5;
}

.badge.success {
  background: rgba(34, 197, 94, 0.12);
  color: #15803d;
}

.badge.info {
  background: rgba(14, 165, 233, 0.12);
  color: #0369a1;
}

.badge.warning {
  background: rgba(245, 158, 11, 0.14);
  color: #b45309;
}

.badge.danger {
  background: rgba(239, 68, 68, 0.12);
  color: #b91c1c;
}

.badge.plain,
.badge.status {
  background: rgba(148, 163, 184, 0.12);
  color: #475569;
}

.resource-date,
.resource-time {
  color: var(--color-muted);
  font-size: 12px;
}

.resource-card-body {
  display: grid;
  gap: 10px;
  align-content: start;
}

.resource-card-body h4 {
  margin: 0;
  font-size: 21px;
  line-height: 1.3;
  word-break: break-word;
}

.resource-card-body p {
  margin: 0;
  color: #64748b;
  line-height: 1.8;
  font-size: 14px;
  word-break: break-word;
}

.resource-progress {
  display: grid;
  gap: 10px;
  padding: 14px 16px;
  border-radius: 18px;
  background: rgba(99, 102, 241, 0.05);
}

.resource-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.resource-actions .ghost-btn,
.resource-actions .action-btn {
  min-width: 76px;
}

.hero-primary-btn:focus-visible,
.primary-btn:focus-visible,
.secondary-btn:focus-visible,
.ghost-btn:focus-visible,
.action-btn:focus-visible,
.toolbar-tab:focus-visible {
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.16);
}

.resource-shell-card,
.resource-filter-shell,
.resource-hero-card,
.resource-strip,
.resource-grid-section,
.resource-card {
  animation: none;
}

.type-chip,
.resource-card,
.hero-primary-btn,
.primary-btn,
.secondary-btn,
.ghost-btn,
.action-btn,
.toolbar-tab {
  transition:
    background-color 0.16s ease,
    border-color 0.16s ease,
    box-shadow 0.16s ease,
    color 0.16s ease,
    transform 0.16s ease;
}

.resource-card:hover,
.hero-primary-btn:hover,
.primary-btn:hover,
.action-btn:hover,
.toolbar-tab:hover,
.secondary-btn:hover,
.ghost-btn:hover {
  transform: translateY(-0.5px);
}

@keyframes fadeUp {
  from {
    opacity: 0;
    transform: translateY(14px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@media (prefers-reduced-motion: reduce) {
  .resource-shell-card,
  .resource-filter-shell,
  .resource-card,
  .type-chip,
  .resource-hero-card,
  .resource-strip,
  .toolbar-tab {
    animation: none;
    transition: none;
  }
}

.markdown-body :deep(h1), .markdown-body :deep(h2), .markdown-body :deep(h3) { margin-top: 16px; }
.markdown-body :deep(pre) {
  background: #1e1e2e; color: #cdd6f4; padding: 14px;
  border-radius: 8px; overflow-x: auto; margin: 10px 0;
}
.markdown-body :deep(code) { font-family: 'Fira Code', monospace; }
.markdown-body :deep(ul), .markdown-body :deep(ol) { padding-left: 20px; }

@media (max-width: 760px) {
  .resource-hero,
  .resource-hero-stats,
  .resource-grid,
  .toolbar-controls,
  .resource-strip { grid-template-columns: 1fr; }
  .gen-workbench,
  .workbench-steps,
  .production-panel,
  .workflow-summary,
  .workflow-grid,
  .resource-stats { grid-template-columns: 1fr; }
  .strip-divider {
    display: none;
  }
  .strip-actions,
  .toolbar-tabs {
    flex-direction: column;
    align-items: stretch;
  }
  .resource-card-top,
  .resource-card-footer,
  .group-head {
    flex-direction: column;
    align-items: flex-start;
  }
  .gen-panel,
  .filter-row,
  .filter-controls,
  .mindmap-toolbar,
  .workflow-header,
  .workflow-top,
  .workflow-citations {
    flex-direction: column;
    align-items: stretch;
  }
  .card-actions,
  .detail-actions,
  .progress-actions {
    flex-direction: column;
    align-items: stretch;
  }
  .gen-panel .el-select,
  .gen-panel .el-input,
  .gen-panel .el-button,
  .filter-controls .el-select,
  .filter-controls .el-input,
  .filter-controls .el-button {
    width: 100%;
  }
}
</style>
