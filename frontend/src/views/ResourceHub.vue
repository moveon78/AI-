<template>
  <div class="page-stack resource-workbench-page">
    <section ref="generatorPanel" class="resource-generator section-card">
      <div class="generator-heading">
        <div>
          <p class="eyebrow">学习资源</p>
          <h2>根据当前学习状态生成资源</h2>
          <p>系统会结合当前科目、学习路径、薄弱点、错题、复盘记录和最近 AI 对话生成最需要的内容。</p>
        </div>
        <button type="button" class="text-button" :disabled="contextLoading" @click="loadResourceContext()">
          {{ contextLoading ? '读取中…' : '刷新学习状态' }}
        </button>
      </div>

      <div class="learning-context" aria-label="当前学习状态">
        <span v-if="resourceContext.subject" class="context-token">科目：{{ resourceContext.subject }}</span>
        <span v-if="resourceContext.question_bank?.label" class="context-token source">题库：{{ resourceContext.question_bank.label }}</span>
        <span v-if="resourceContext.current_stage?.name" class="context-token">阶段：{{ resourceContext.current_stage.name }}</span>
        <span v-if="weakPointText" class="context-token">薄弱点：{{ weakPointText }}</span>
        <span v-if="wrongQuestionText" class="context-token">错题：{{ wrongQuestionText }}</span>
        <span v-if="reviewText" class="context-token">复盘：{{ reviewText }}</span>
        <span v-if="resourceContext.recent_tutor_summary" class="context-token wide">AI 对话：已读取最近辅导要点</span>
        <span v-if="sourceText" class="context-token source">资料：{{ sourceText }}</span>
      </div>

      <div class="generator-form">
        <el-select v-model="genType" aria-label="资源类型">
          <el-option v-for="type in resourceTypes" :key="type.value" :label="type.label" :value="type.value" />
        </el-select>
        <el-select v-model="genQuestionBankKey" aria-label="题库范围" @change="changeQuestionBank">
          <el-option v-for="bank in questionBankOptions" :key="questionBankKey(bank)" :label="bank.label" :value="questionBankKey(bank)">
            <span>{{ bank.label }}</span>
            <small v-if="bank.question_count !== undefined">{{ bank.question_count }} 题</small>
          </el-option>
        </el-select>
        <el-select v-model="genTopic" filterable allow-create default-first-option placeholder="选择或输入目标知识点" aria-label="目标知识点">
          <el-option v-for="topic in topicOptions" :key="topic" :label="topic" :value="topic" />
        </el-select>
        <el-select v-model="genDifficulty" aria-label="难度">
          <el-option label="基础" value="easy" />
          <el-option label="进阶" value="medium" />
          <el-option label="挑战" value="hard" />
        </el-select>
        <el-select v-model="genMinutes" aria-label="预计学习时长">
          <el-option v-for="minute in durationOptions" :key="minute" :label="`${minute} 分钟`" :value="minute" />
        </el-select>
        <button type="button" class="primary-button" :disabled="generating || !genTopic.trim()" @click="generateResource">
          {{ generating ? '生成中…' : '生成资源' }}
        </button>
      </div>
    </section>

    <section class="resource-list-section">
      <header class="resource-list-heading">
        <div>
          <p class="eyebrow">资源列表</p>
          <h2>为当前学习持续整理</h2>
        </div>
        <div class="resource-list-tools">
          <div class="status-switch" role="tablist" aria-label="资源学习状态">
            <button type="button" :class="{ active: activeStatus === 'ongoing' }" @click="activeStatus = 'ongoing'">
              进行中 <span>{{ ongoingResources.length }}</span>
            </button>
            <button type="button" :class="{ active: activeStatus === 'completed' }" @click="activeStatus = 'completed'">
              已完成 <span>{{ completedResources.length }}</span>
            </button>
          </div>
          <button type="button" class="subtle-button recycle-button" @click="trashVisible = true">回收站 <span v-if="trashedResources.length">{{ trashedResources.length }}</span></button>
        </div>
      </header>

      <p v-if="loading" class="loading-line">正在读取已保存的学习资源…</p>

      <div v-else-if="visibleResources.length" class="resource-grid">
        <article v-for="resource in visibleResources" :key="resource.id" class="resource-card">
          <div class="resource-card-top">
            <span class="type-label" :class="typeMeta(resource.resource_type).tone">{{ typeMeta(resource.resource_type).label }}</span>
            <span class="path-label">{{ resource.source_path || resource.subject || '当前学习路径' }}</span>
          </div>
          <h3>{{ resource.title }}</h3>
          <dl class="resource-facts">
            <div>
              <dt>关联知识点</dt>
              <dd>{{ relatedPointText(resource) }}</dd>
            </div>
            <div>
              <dt>生成原因</dt>
              <dd>{{ resource.generation_reason || '依据当前学习状态生成。' }}</dd>
            </div>
            <div class="fact-row">
              <span>预计 {{ resource.estimated_minutes || 5 }} 分钟</span>
              <span>学习进度 {{ resource.progress_percent || 0 }}%</span>
            </div>
          </dl>
          <el-progress :percentage="Number(resource.progress_percent || 0)" :show-text="false" :stroke-width="6" />
          <div class="resource-card-actions">
            <button type="button" class="subtle-button" @click="openResource(resource, false)">查看</button>
            <button v-if="resource.learning_status !== 'completed'" type="button" class="primary-button small" @click="openResource(resource, true)">
              {{ resource.progress_percent > 0 ? '继续学习' : '开始学习' }}
            </button>
            <button v-else type="button" class="subtle-button" @click="reopenResource(resource)">再次学习</button>
            <button type="button" class="subtle-button danger-button" @click="moveResourceToTrash(resource)">删除</button>
          </div>
        </article>
      </div>

      <section v-else class="concise-empty">
        <p>{{ activeStatus === 'completed' ? '暂无已完成资源。完成学习后会自动归入这里。' : '暂无资源，先生成一份与当前学习状态匹配的资源。' }}</p>
        <button v-if="resources.length === 0" type="button" class="primary-button" @click="focusGenerator">生成第一份资源</button>
      </section>
    </section>

    <el-dialog v-model="detailVisible" :title="selectedResource?.title || '学习资源'" width="min(940px, 94vw)" top="4vh" destroy-on-close @closed="stopAnimationDemo">
      <div v-if="selectedResource" class="resource-detail">
        <div class="detail-overview">
          <span class="type-label" :class="typeMeta(selectedResource.resource_type).tone">{{ typeMeta(selectedResource.resource_type).label }}</span>
          <span>{{ selectedResource.source_path || selectedResource.subject || '当前学习路径' }}</span>
          <span>预计 {{ selectedResource.estimated_minutes || 5 }} 分钟</span>
          <span>关联：{{ relatedPointText(selectedResource) }}</span>
        </div>

        <div class="detail-action-bar">
          <template v-if="isDocumentOrReading">
            <button type="button" class="primary-button small" @click="beginLearning">{{ selectedResource.progress_percent > 0 ? '继续学习' : '开始学习' }}</button>
            <button type="button" class="subtle-button" @click="toggleFavorite">{{ selectedResource.is_favorited ? '取消收藏' : '收藏' }}</button>
            <button type="button" class="subtle-button" @click="addResourceToReview">加入复盘</button>
            <button type="button" class="subtle-button" @click="showSources = true">查看引用来源</button>
          </template>
          <template v-else-if="selectedResource.resource_type === 'mind_map'">
            <button type="button" class="subtle-button" @click="toggleMindMap">{{ mindMapExpanded ? '收起结构' : '展开结构' }}</button>
            <button type="button" class="subtle-button" @click="showRelatedKnowledge = !showRelatedKnowledge">查看关联知识</button>
            <button type="button" class="subtle-button" @click="openKnowledgeDetail">查看知识详解</button>
            <button type="button" class="subtle-button" @click="openKnowledgeExploration">查看知识探索树</button>
            <button type="button" class="subtle-button" @click="openKnowledgeGraph">查看知识图谱</button>
            <button type="button" class="subtle-button" @click="addResourceToReview">加入复盘</button>
          </template>
          <template v-else-if="selectedResource.resource_type === 'code_example'">
            <button type="button" class="subtle-button" @click="copyCode">复制代码</button>
            <button type="button" class="subtle-button" @click="showCodeGuide = !showCodeGuide">查看运行说明</button>
            <button type="button" class="subtle-button" @click="regenerateResource">重新生成</button>
            <button type="button" class="subtle-button" @click="addResourceToReview">加入复盘</button>
          </template>
          <template v-else-if="selectedResource.resource_type === 'animation_script'">
            <button type="button" class="primary-button small" @click="startAnimationDemo">开始演示</button>
            <button type="button" class="subtle-button" :disabled="animationStepIndex === 0" @click="previousAnimationStep">上一步</button>
            <button type="button" class="subtle-button" :disabled="animationStepIndex >= animationSteps.length - 1" @click="nextAnimationStep">下一步</button>
            <button type="button" class="subtle-button" @click="replayAnimation">重新播放</button>
            <button type="button" class="subtle-button" @click="addResourceToReview">加入复盘</button>
          </template>
          <button type="button" class="subtle-button danger-button" @click="moveResourceToTrash(selectedResource)">移入回收站</button>
        </div>

        <section class="progress-panel">
          <div>
            <span>当前学习进度</span>
            <strong>{{ progressDraft }}%</strong>
          </div>
          <el-slider v-model="progressDraft" :step="5" :show-tooltip="false" @change="saveProgress" />
          <button type="button" class="subtle-button" @click="markCompleted">标记完成</button>
        </section>

        <section v-if="selectedResource.resource_type === 'mind_map'" class="resource-content mindmap-content">
          <p v-if="!mindMapExpanded" class="collapsed-note">知识结构已收起。展开后可查看层级关系。</p>
          <div v-else-if="mermaidSvg" class="mermaid-shell" v-html="mermaidSvg"></div>
          <div v-else-if="mindMapOutline.length" class="mindmap-outline" aria-label="知识结构大纲">
            <div v-for="(node, index) in mindMapOutline" :key="`${node.label}-${index}`" :style="{ paddingLeft: `${node.level * 22}px` }">
              <span></span>{{ node.label }}
            </div>
          </div>
          <p v-else-if="mindMapExpanded" class="map-fallback">导图内容暂时无法解析，请重新生成该资源。</p>
          <div v-if="showRelatedKnowledge" class="related-knowledge">
            <strong>关联知识</strong>
            <span v-for="point in relatedPoints(selectedResource)" :key="point">{{ point }}</span>
          </div>
        </section>

        <section v-else-if="selectedResource.resource_type === 'code_example'" class="resource-content code-content">
          <pre><code>{{ fullContent }}</code></pre>
          <div v-if="showCodeGuide" class="code-guide">
            <strong>运行说明</strong>
            <p>将“最小可运行示例”保存为 Python 文件后运行；请对照资源内的输入输出示例和常见错误逐项检查。</p>
          </div>
        </section>

        <section v-else-if="selectedResource.resource_type === 'animation_script'" class="resource-content animation-content">
          <div class="animation-notice">
            <strong>动画演示方案</strong>
            <span>这是可逐步播放的图文演示方案，不是已生成的视频或动画文件。</span>
          </div>
          <article v-if="animationSteps.length" class="animation-step">
            <span>步骤 {{ animationStepIndex + 1 }} / {{ animationSteps.length }}</span>
            <h3>{{ animationSteps[animationStepIndex].title }}</h3>
            <div class="markdown-body" v-html="renderMarkdown(animationSteps[animationStepIndex].content)"></div>
          </article>
          <div v-else class="markdown-body" v-html="renderMarkdown(fullContent)"></div>
        </section>

        <section v-else class="resource-content markdown-body" v-html="renderMarkdown(fullContent)"></section>

        <section v-if="selectedResource.resource_type === 'reading_material'" class="reading-info">
          <div><span>预计阅读时间</span><strong>{{ selectedResource.estimated_minutes || 5 }} 分钟</strong></div>
          <div><span>推荐原因</span><strong>{{ selectedResource.generation_reason || '结合当前学习状态推荐。' }}</strong></div>
          <div><span>资料来源</span><strong>{{ citationSummary(selectedResource) }}</strong></div>
        </section>

        <section v-if="showSources" class="source-panel">
          <div class="source-panel-heading">
            <div>
              <h3>引用来源</h3>
              <p>优先展示 ChatDoc 课程资料与知识库中实际参与生成的来源片段。</p>
            </div>
            <button type="button" class="text-button" @click="showSources = false">收起</button>
          </div>
          <article v-for="(citation, index) in selectedResource.citations || []" :key="citation.chunk_id || index" class="citation-item">
            <strong>{{ citation.title || '课程资料' }}</strong>
            <span>{{ citation.source || '知识库' }} · {{ citation.chapter || '相关章节' }}</span>
            <p>{{ citation.snippet || '已作为生成资源的参考来源。' }}</p>
          </article>
          <p v-if="!(selectedResource.citations || []).length" class="muted">当前资源没有可展示的外部引用来源。</p>
        </section>
      </div>
    </el-dialog>

    <el-dialog v-model="trashVisible" title="资源回收站" width="min(720px, 94vw)">
      <div v-if="trashedResources.length" class="trash-list">
        <article v-for="resource in trashedResources" :key="resource.id" class="trash-item">
          <div>
            <span class="type-label" :class="typeMeta(resource.resource_type).tone">{{ typeMeta(resource.resource_type).label }}</span>
            <strong>{{ resource.title }}</strong>
            <p>删除时间：{{ formatDate(resource.deleted_at) }} · {{ relatedPointText(resource) }}</p>
          </div>
          <div class="resource-card-actions">
            <button type="button" class="subtle-button" @click="restoreResource(resource)">恢复资源</button>
            <button type="button" class="subtle-button danger-button" @click="permanentlyDeleteResource(resource)">彻底删除</button>
          </div>
        </article>
      </div>
      <p v-else class="muted">回收站为空。移入回收站的资源可在此恢复或彻底删除。</p>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { marked } from 'marked'
import api from '../api'

const route = useRoute()
const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const generatorPanel = ref(null)
const resources = ref([])
const trashedResources = ref([])
const loading = ref(false)
const contextLoading = ref(false)
const generating = ref(false)
const activeStatus = ref('ongoing')
const resourceContext = ref({
  subject: '', current_stage: {}, weak_points: [], wrong_questions: [], reviews: [],
  recent_tutor_summary: '', topic_options: [], available_sources: [], source_path: '',
  question_bank: {}, question_bank_options: []
})
const genType = ref('lecture_doc')
const genQuestionBankKey = ref('official')
const genTopic = ref('')
const genDifficulty = ref('medium')
const genMinutes = ref(15)
const detailVisible = ref(false)
const trashVisible = ref(false)
const selectedResource = ref(null)
const fullContent = ref('')
const progressDraft = ref(0)
const showSources = ref(false)
const showRelatedKnowledge = ref(false)
const showCodeGuide = ref(false)
const mindMapExpanded = ref(true)
const mermaidSvg = ref('')
const animationStepIndex = ref(0)
let animationTimer = null
let mermaidLib = null

const resourceTypes = [
  { value: 'lecture_doc', label: '文档', tone: 'blue' },
  { value: 'mind_map', label: '导图', tone: 'green' },
  { value: 'code_example', label: '代码', tone: 'violet' },
  { value: 'reading_material', label: '阅读', tone: 'amber' },
  { value: 'animation_script', label: '动画', tone: 'rose' }
]
const durationOptions = [5, 10, 15, 20, 30, 45, 60]
const ongoingResources = computed(() => resources.value.filter(item => item.learning_status !== 'completed'))
const completedResources = computed(() => resources.value.filter(item => item.learning_status === 'completed'))
const visibleResources = computed(() => activeStatus.value === 'completed' ? completedResources.value : ongoingResources.value)
const topicOptions = computed(() => resourceContext.value.topic_options || [])
const questionBankOptions = computed(() => resourceContext.value.question_bank_options || [])
const questionBankScope = computed(() => genQuestionBankKey.value.startsWith('custom:') ? 'custom' : 'official')
const questionBankId = computed(() => questionBankScope.value === 'custom' ? Number(genQuestionBankKey.value.slice(7)) : undefined)
const weakPointText = computed(() => (resourceContext.value.weak_points || []).map(item => item.topic).filter(Boolean).slice(0, 3).join('、'))
const wrongQuestionText = computed(() => (resourceContext.value.wrong_questions || []).map(item => item.topic || item.title).filter(Boolean).slice(0, 2).join('、'))
const reviewText = computed(() => (resourceContext.value.reviews || []).map(item => item.title).filter(Boolean).slice(0, 2).join('、'))
const sourceText = computed(() => (resourceContext.value.available_sources || []).map(item => `${item.title}${item.source === 'ChatDoc' ? '（ChatDoc）' : ''}`).slice(0, 2).join('、'))
const isDocumentOrReading = computed(() => ['lecture_doc', 'reading_material'].includes(selectedResource.value?.resource_type))
const animationSteps = computed(() => buildAnimationSteps(fullContent.value))
const mindMapOutline = computed(() => buildMindMapOutline(fullContent.value))

onMounted(async () => {
  const requestedSubject = typeof route.query.subject === 'string' ? route.query.subject : ''
  const requestedTopic = typeof route.query.topic === 'string' ? route.query.topic : ''
  const requestedType = typeof route.query.type === 'string' ? route.query.type : ''
  if (requestedTopic) genTopic.value = requestedTopic
  if (resourceTypes.some(item => item.value === requestedType)) genType.value = requestedType
  await Promise.all([loadResourceContext(requestedSubject), loadResources()])
  if (!genTopic.value) genTopic.value = topicOptions.value[0] || ''
  if (route.query.auto_generate === '1' && genTopic.value) await generateResource()
})

onUnmounted(stopAnimationDemo)

function questionBankKey(bank) {
  return bank?.scope === 'custom' ? `custom:${bank.id}` : 'official'
}

async function loadResourceContext(subject = '', resetTopic = false) {
  if (!user.value.id) return
  contextLoading.value = true
  try {
    const data = await api.getResourceContext(user.value.id, {
      subject: subject || resourceContext.value.subject || undefined,
      question_bank_scope: questionBankScope.value,
      question_bank_id: questionBankId.value
    })
    resourceContext.value = { ...resourceContext.value, ...data }
    const selectedKey = questionBankKey(data.question_bank)
    if (questionBankOptions.value.some(item => questionBankKey(item) === selectedKey)) genQuestionBankKey.value = selectedKey
    if ((resetTopic || !genTopic.value) && data.topic_options?.length) genTopic.value = data.topic_options[0]
  } catch {
    ElMessage.warning('暂时无法读取完整学习状态，仍可手动生成资源')
  } finally {
    contextLoading.value = false
  }
}

async function changeQuestionBank() {
  genTopic.value = ''
  await loadResourceContext('', true)
}

async function loadResources() {
  if (!user.value.id) return
  loading.value = true
  try {
    const [data, trashData] = await Promise.all([
      api.getUserResources(user.value.id, { limit: 200 }),
      api.getUserResources(user.value.id, { limit: 200, include_deleted: true })
    ])
    resources.value = data.resources || []
    trashedResources.value = trashData.resources || []
  } catch {
    resources.value = []
    trashedResources.value = []
  } finally {
    loading.value = false
  }
}

async function generateResource() {
  const topic = genTopic.value.trim()
  if (!topic || !user.value.id) return
  generating.value = true
  try {
    const resource = await api.generateResource({
      user_id: user.value.id,
      resource_type: genType.value,
      topic,
      subject: resourceContext.value.subject || undefined,
      question_bank_scope: questionBankScope.value,
      question_bank_id: questionBankId.value,
      difficulty: genDifficulty.value,
      expected_minutes: Number(genMinutes.value)
    })
    resources.value.unshift(resource)
    activeStatus.value = 'ongoing'
    ElMessage.success(`${typeMeta(resource.resource_type).label}已生成`)
    await loadResourceContext(resource.subject || '')
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '生成失败，请稍后重试')
  } finally {
    generating.value = false
  }
}

async function openResource(resource, begin = false) {
  stopAnimationDemo()
  selectedResource.value = { ...resource }
  fullContent.value = contentOf(resource)
  progressDraft.value = Number(resource.progress_percent || 0)
  showSources.value = false
  showRelatedKnowledge.value = false
  showCodeGuide.value = false
  mindMapExpanded.value = resource.interaction_state?.mind_map_expanded !== false
  animationStepIndex.value = Math.min(
    Number(resource.interaction_state?.animation_step || 0),
    Math.max(buildAnimationSteps(fullContent.value).length - 1, 0)
  )
  mermaidSvg.value = ''
  detailVisible.value = true
  try {
    const detail = await api.getResourceDetail(resource.id, user.value.id)
    selectedResource.value = { ...resource, ...detail }
    fullContent.value = contentOf(detail)
    progressDraft.value = Number(detail.progress_percent || 0)
    mindMapExpanded.value = detail.interaction_state?.mind_map_expanded !== false
    animationStepIndex.value = Math.min(
      Number(detail.interaction_state?.animation_step || 0),
      Math.max(buildAnimationSteps(fullContent.value).length - 1, 0)
    )
  } catch {
    ElMessage.warning('未能读取资源全文，已展示已保存的内容')
  }
  if (selectedResource.value.resource_type === 'mind_map' && mindMapExpanded.value) await renderMindMap()
  if (begin) await beginLearning()
}

async function beginLearning() {
  if (!selectedResource.value) return
  const nextProgress = Math.max(Number(selectedResource.value.progress_percent || 0), 10)
  if (nextProgress !== Number(selectedResource.value.progress_percent || 0)) {
    progressDraft.value = nextProgress
    await saveProgress(nextProgress, false)
  }
}

async function reopenResource(resource) {
  await openResource(resource, false)
  progressDraft.value = 10
  await saveProgress(10)
}

async function saveProgress(value = progressDraft.value, notify = true) {
  if (!selectedResource.value?.id) return
  const progress = Math.max(0, Math.min(100, Number(value || 0)))
  try {
    const result = await api.updateResourceProgress(selectedResource.value.id, {
      user_id: user.value.id,
      progress_percent: progress
    })
    applyResourceUpdate(result)
    progressDraft.value = Number(result.progress_percent || progress)
    if (notify) ElMessage.success(result.learning_status === 'completed' ? '资源已归入“已完成”' : '学习进度已保存')
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '学习进度保存失败')
  }
}

async function markCompleted() {
  progressDraft.value = 100
  await saveProgress(100)
}

async function toggleFavorite() {
  if (!selectedResource.value) return
  try {
    const result = await api.updateResourceProgress(selectedResource.value.id, {
      user_id: user.value.id,
      is_favorited: !selectedResource.value.is_favorited
    })
    applyResourceUpdate(result)
    ElMessage.success(result.is_favorited ? '已收藏' : '已取消收藏')
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '收藏状态保存失败')
  }
}

async function addResourceToReview() {
  if (!selectedResource.value?.id) return
  try {
    await api.createReviewTask({
      user_id: user.value.id,
      source_type: 'resource',
      source_id: String(selectedResource.value.id)
    })
    ElMessage.success('已加入复盘')
    await loadResourceContext()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '加入复盘失败')
  }
}

async function toggleMindMap() {
  mindMapExpanded.value = !mindMapExpanded.value
  await saveInteraction({ mind_map_expanded: mindMapExpanded.value })
  if (mindMapExpanded.value) await renderMindMap()
}

async function saveInteraction(interactionState) {
  if (!selectedResource.value?.id) return
  try {
    const result = await api.updateResourceProgress(selectedResource.value.id, {
      user_id: user.value.id,
      interaction_state: interactionState
    })
    applyResourceUpdate(result)
  } catch {
    // 交互状态不影响当前学习，可在下次操作时继续保存。
  }
}

async function copyCode() {
  try {
    await navigator.clipboard.writeText(fullContent.value || '')
    ElMessage.success('代码已复制')
  } catch {
    ElMessage.warning('复制失败，请手动复制代码')
  }
}

async function regenerateResource() {
  if (!selectedResource.value) return
  genType.value = selectedResource.value.resource_type
  genTopic.value = selectedResource.value.topic || relatedPoints(selectedResource.value)[0] || selectedResource.value.title
  genDifficulty.value = selectedResource.value.difficulty || 'medium'
  genMinutes.value = Number(selectedResource.value.estimated_minutes || 15)
  const params = selectedResource.value.generation_params || {}
  genQuestionBankKey.value = params.question_bank_scope === 'custom' && params.question_bank_id
    ? `custom:${params.question_bank_id}` : 'official'
  detailVisible.value = false
  await loadResourceContext(selectedResource.value.subject || '', true)
  await generateResource()
}

async function moveResourceToTrash(resource) {
  if (!resource?.id) return
  try {
    await ElMessageBox.confirm('资源会先移入回收站，之后仍可恢复。', '移入回收站', {
      confirmButtonText: '移入回收站', cancelButtonText: '取消', type: 'warning'
    })
    const result = await api.deleteResource(resource.id, user.value.id)
    resources.value = resources.value.filter(item => item.id !== resource.id)
    if (result.resource) trashedResources.value.unshift(result.resource)
    if (selectedResource.value?.id === resource.id) detailVisible.value = false
    ElMessage.success('资源已移入回收站')
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.error(error.response?.data?.detail || '移动资源失败')
  }
}

async function restoreResource(resource) {
  try {
    const restored = await api.restoreResource(resource.id, user.value.id)
    trashedResources.value = trashedResources.value.filter(item => item.id !== resource.id)
    resources.value.unshift(restored)
    ElMessage.success('资源已恢复到列表')
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '恢复资源失败')
  }
}

async function permanentlyDeleteResource(resource) {
  try {
    await ElMessageBox.confirm('彻底删除后无法恢复，确定继续吗？', '彻底删除资源', {
      confirmButtonText: '彻底删除', cancelButtonText: '取消', type: 'error'
    })
    await api.permanentlyDeleteResource(resource.id, user.value.id)
    trashedResources.value = trashedResources.value.filter(item => item.id !== resource.id)
    ElMessage.success('资源已彻底删除')
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.error(error.response?.data?.detail || '彻底删除失败')
  }
}

function startAnimationDemo() {
  stopAnimationDemo()
  animationStepIndex.value = 0
  saveInteraction({ animation_step: 0 })
  beginLearning()
  if (animationSteps.value.length <= 1) return
  animationTimer = window.setInterval(() => {
    if (animationStepIndex.value >= animationSteps.value.length - 1) {
      stopAnimationDemo()
      return
    }
    animationStepIndex.value += 1
    saveInteraction({ animation_step: animationStepIndex.value })
  }, 1600)
}

function stopAnimationDemo() {
  if (animationTimer) window.clearInterval(animationTimer)
  animationTimer = null
}

function previousAnimationStep() {
  stopAnimationDemo()
  animationStepIndex.value = Math.max(0, animationStepIndex.value - 1)
  saveInteraction({ animation_step: animationStepIndex.value })
}

function nextAnimationStep() {
  stopAnimationDemo()
  animationStepIndex.value = Math.min(animationSteps.value.length - 1, animationStepIndex.value + 1)
  saveInteraction({ animation_step: animationStepIndex.value })
}

function replayAnimation() {
  startAnimationDemo()
}

function openKnowledgeExploration() {
  const questionId = selectedResource.value?.generation_params?.question_id
  detailVisible.value = false
  if (questionId) {
    router.push(`/knowledge-exploration/${questionId}`)
    return
  }
  router.push({
    path: '/tutor',
    query: {
      subject: selectedResource.value?.subject || resourceContext.value.subject,
      prompt: `请用知识探索树的方式讲解：${relatedPoints(selectedResource.value)[0] || selectedResource.value?.topic || ''}`
    }
  })
}

function openKnowledgeDetail() {
  detailVisible.value = false
  const topic = relatedPoints(selectedResource.value)[0] || selectedResource.value?.topic || ''
  router.push({
    path: '/tutor',
    query: {
      subject: selectedResource.value?.subject || resourceContext.value.subject,
      prompt: `请针对「${topic}」给出结构化知识详解，并结合当前学习资源说明关键概念和易错点。`
    }
  })
}

function openKnowledgeGraph() {
  detailVisible.value = false
  router.push({
    path: '/knowledge-graph',
    query: {
      subject: selectedResource.value?.subject || resourceContext.value.subject,
      topic: relatedPoints(selectedResource.value)[0] || selectedResource.value?.topic || ''
    }
  })
}

async function renderMindMap() {
  if (!fullContent.value || !mindMapExpanded.value) return
  await nextTick()
  mermaidSvg.value = ''
  const code = String(fullContent.value)
    .replace(/^```mermaid\s*/i, '')
    .replace(/```\s*$/i, '')
    .trim()
  if (!/^(mindmap|graph\s+(?:TD|LR|BT|RL)|flowchart\s+)/i.test(code)) return
  try {
    const mermaid = await getMermaid()
    await mermaid.parse(code, { suppressErrors: true })
    const { svg } = await mermaid.render(`resource-mind-map-${Date.now()}`, code)
    mermaidSvg.value = svg
  } catch {
    mermaidSvg.value = ''
  }
}

async function getMermaid() {
  if (mermaidLib) return mermaidLib
  const module = await import('mermaid')
  mermaidLib = module.default
  mermaidLib.initialize({ startOnLoad: false, theme: 'default', securityLevel: 'strict', suppressErrorRendering: true })
  return mermaidLib
}

function applyResourceUpdate(result) {
  if (!result?.id) return
  const index = resources.value.findIndex(item => item.id === result.id)
  if (index >= 0) resources.value.splice(index, 1, { ...resources.value[index], ...result })
  if (selectedResource.value?.id === result.id) selectedResource.value = { ...selectedResource.value, ...result }
}

function focusGenerator() {
  generatorPanel.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function typeMeta(type) {
  return resourceTypes.find(item => item.value === type) || resourceTypes[0]
}

function relatedPoints(resource) {
  const points = Array.isArray(resource?.related_knowledge_points) ? resource.related_knowledge_points : []
  return [...new Set([resource?.topic, ...points].filter(Boolean))]
}

function relatedPointText(resource) {
  return relatedPoints(resource).slice(0, 4).join('、') || '未标注'
}

function citationSummary(resource) {
  const citations = resource?.citations || []
  if (!citations.length) return 'AI 生成的拓展阅读'
  return citations.map(item => item.title || item.source || '课程资料').slice(0, 2).join('、')
}

function formatDate(value) {
  const date = value ? new Date(value) : null
  if (!date || Number.isNaN(date.getTime())) return '刚刚'
  return date.toLocaleString('zh-CN', { hour12: false })
}

function contentOf(resource) {
  const value = resource?.content || resource?.content_preview || ''
  if (typeof value !== 'string') return String(value || '')
  const trimmed = value.trim()
  if (!trimmed.startsWith('{')) return trimmed
  try {
    const parsed = JSON.parse(trimmed)
    const content = parsed?.content
    if (Array.isArray(content) || (content && typeof content === 'object')) return JSON.stringify(content, null, 2)
    return String(content || trimmed)
  } catch {
    return extractEmbeddedResourceContent(trimmed) || trimmed
  }
}

function extractEmbeddedResourceContent(payload) {
  const match = String(payload || '').match(
    /"content"\s*:\s*"([\s\S]*?)(?<!\\)"\s*,\s*"(?:tags|difficulty|estimated_minutes|presentation_mode)"\s*:/
  )
  if (!match) return ''
  return match[1].replace(/\\n/g, '\n').replace(/\\"/g, '"').trim()
}

function buildMindMapOutline(content) {
  const source = String(content || '').replace(/```mermaid\s*/ig, '').replace(/```/g, '')
  const lines = source.split('\n').filter(line => line.trim() && !/^(mindmap|graph\s+\w+|flowchart\s+)/i.test(line.trim()))
  const indents = lines.map(line => line.match(/^\s*/)[0].replace(/\t/g, '  ').length)
  const baseIndent = indents.length ? Math.min(...indents) : 0
  return lines.map((line, index) => {
    const raw = line.trim()
    const label = raw
      .replace(/^[-*]\s*/, '')
      .replace(/^\w+\(\((.*?)\)\)$/, '$1')
      .replace(/^\w+\[(.*?)\]$/, '$1')
      .replace(/^\w+\{(.*?)\}$/, '$1')
      .replace(/[()\[\]{}]/g, '')
      .trim()
    return {
      label: label || `知识点 ${index + 1}`,
      level: Math.max(0, Math.floor((indents[index] - baseIndent) / 2))
    }
  }).slice(0, 80)
}

function buildAnimationSteps(content) {
  const text = normalizeAnimationContent(content)
  if (!text) return []
  const blocks = text.split(/(?=^##\s*(?:步骤|场景|第\s*\d+\s*步))/m).filter(Boolean)
  if (blocks.length <= 1) return [{ title: '演示说明', content: text }]
  return blocks.map((block, index) => {
    const lines = block.trim().split('\n')
    const heading = lines.shift().replace(/^##\s*/, '').trim()
    return { title: heading || `步骤 ${index + 1}`, content: lines.join('\n').trim() }
  })
}

function normalizeAnimationContent(content) {
  let value = String(content || '').trim()
  if (!value) return ''
  const unwrap = (candidate) => {
    try {
      const parsed = JSON.parse(candidate)
      if (Array.isArray(parsed)) return parsed
      if (parsed && typeof parsed === 'object') return parsed.steps || parsed.scenes || parsed.frames || parsed.content || candidate
      return parsed
    } catch {
      return candidate
    }
  }
  value = unwrap(value)
  if (Array.isArray(value)) {
    return value.map((step, index) => {
      const title = step?.title || step?.name || step?.scene || `步骤 ${index + 1}`
      const body = step?.content || step?.description || step?.action || step?.text || ''
      return `## 步骤 ${index + 1}：${title}\n${typeof body === 'string' ? body : JSON.stringify(body)}`
    }).join('\n\n')
  }
  return String(value)
    .replace(/^```(?:json|markdown)?\s*/i, '')
    .replace(/```\s*$/i, '')
    .replace(/\\n/g, '\n')
    .replace(/\\"/g, '"')
    .replace(/\\u([0-9a-fA-F]{4})/g, (_, hex) => String.fromCharCode(Number.parseInt(hex, 16)))
    .replace(/\u0000/g, '')
    .trim()
}

function renderMarkdown(text) {
  return marked.parse(String(text || ''))
}
</script>

<style scoped>
.resource-workbench-page { gap: 22px; }
.resource-generator, .resource-list-section { padding: 22px; }
.generator-heading, .resource-list-heading, .source-panel-heading { display: flex; justify-content: space-between; gap: 20px; align-items: flex-start; }
.generator-heading h2, .resource-list-heading h2 { margin: 3px 0 6px; font-size: 24px; }
.generator-heading p:not(.eyebrow), .source-panel-heading p { max-width: 760px; margin: 0; color: var(--color-muted); line-height: 1.65; }
.eyebrow { margin: 0; color: #4f46e5; font-size: 12px; font-weight: 800; letter-spacing: .08em; }
.learning-context { display: flex; flex-wrap: wrap; gap: 8px; margin: 16px 0; }
.context-token { max-width: 100%; padding: 6px 10px; border: 1px solid #dbe4f0; border-radius: 999px; color: #526072; background: #f8fafc; font-size: 12px; line-height: 1.35; }
.context-token.wide { border-color: #d9d6fe; background: #f7f5ff; color: #5b4bb7; }
.context-token.source { border-color: #c7e8da; background: #f1fbf6; color: #16704e; }
.generator-form { display: grid; grid-template-columns: .82fr 1.25fr 1.55fr .72fr .82fr auto; gap: 10px; align-items: center; }
.generator-form :deep(.el-select__option) { display: flex; justify-content: space-between; gap: 12px; }
.generator-form :deep(.el-select__option small) { color: var(--el-text-color-secondary); white-space: nowrap; }
.primary-button, .subtle-button, .text-button, .status-switch button { border: 0; font: inherit; cursor: pointer; }
.primary-button { min-height: 38px; padding: 0 16px; border-radius: 10px; color: #fff; background: #4f46e5; font-weight: 700; white-space: nowrap; }
.primary-button:hover { background: #4338ca; }
.primary-button:disabled, .subtle-button:disabled { cursor: not-allowed; opacity: .55; }
.primary-button.small { min-height: 34px; padding: 0 12px; font-size: 13px; }
.subtle-button { min-height: 34px; padding: 0 11px; border: 1px solid #dbe1ea; border-radius: 9px; color: #405064; background: #fff; font-size: 13px; white-space: nowrap; }
.subtle-button:hover, .text-button:hover { border-color: #a8a3f4; color: #4f46e5; }
.danger-button { color: #b5474d; }.danger-button:hover { border-color: #f0b8bd; color: #a6323a; background: #fff7f7; }
.text-button { padding: 4px 0; color: #4f46e5; background: transparent; font-size: 13px; white-space: nowrap; }
.resource-list-section { display: grid; gap: 16px; }
.status-switch { display: inline-flex; padding: 3px; border: 1px solid #dfe4ec; border-radius: 10px; background: #f7f8fa; }
.status-switch button { min-height: 32px; padding: 0 11px; border-radius: 7px; color: #667085; background: transparent; font-size: 13px; }
.status-switch button.active { color: #3730a3; background: #fff; box-shadow: 0 1px 3px rgba(15, 23, 42, .12); font-weight: 700; }
.status-switch span { margin-left: 4px; }
.resource-list-tools { display: flex; flex-wrap: wrap; align-items: center; justify-content: flex-end; gap: 9px; }.recycle-button span { margin-left: 4px; color: #7a5b18; font-weight: 700; }
.loading-line, .muted { margin: 0; color: var(--color-muted); font-size: 14px; }
.resource-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
.resource-card { display: grid; gap: 13px; min-width: 0; padding: 17px; border: 1px solid #e3e7ee; border-radius: 15px; background: #fff; }
.resource-card-top, .resource-card-actions, .detail-overview, .detail-action-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.trash-list { display: grid; gap: 10px; }.trash-item { display: flex; align-items: center; justify-content: space-between; gap: 14px; padding: 13px; border: 1px solid #e4e8ef; border-radius: 12px; background: #fbfcfe; }.trash-item > div:first-child { display: grid; gap: 7px; min-width: 0; }.trash-item strong { overflow: hidden; color: #344054; text-overflow: ellipsis; white-space: nowrap; }.trash-item p { margin: 0; color: #768196; font-size: 12px; }
.type-label { display: inline-flex; padding: 4px 8px; border-radius: 7px; font-size: 12px; font-weight: 800; }
.type-label.blue { background: #eaf1ff; color: #315ca7; }.type-label.green { background: #e8f7ef; color: #19724e; }.type-label.violet { background: #f0ecff; color: #6742b1; }.type-label.amber { background: #fff5df; color: #a86206; }.type-label.rose { background: #fff0f4; color: #b64b6c; }
.path-label { overflow: hidden; color: #748094; font-size: 12px; text-overflow: ellipsis; white-space: nowrap; }
.resource-card h3 { margin: 0; color: #263244; font-size: 17px; line-height: 1.45; }
.resource-facts { display: grid; gap: 10px; margin: 0; }.resource-facts div { display: grid; gap: 3px; }.resource-facts dt { color: #8a94a5; font-size: 12px; }.resource-facts dd { margin: 0; overflow: hidden; color: #526072; font-size: 13px; line-height: 1.5; text-overflow: ellipsis; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; }.resource-facts .fact-row { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px; color: #667085; font-size: 12px; }
.resource-card-actions { justify-content: flex-end; }
.concise-empty { display: flex; justify-content: space-between; align-items: center; gap: 16px; padding: 16px 0 2px; color: var(--color-muted); }.concise-empty p { margin: 0; }
.resource-detail { display: grid; gap: 16px; }.detail-overview { padding-bottom: 12px; border-bottom: 1px solid #ebedf2; color: #697586; font-size: 13px; }.detail-action-bar { padding: 2px 0; }.progress-panel { display: grid; grid-template-columns: auto minmax(160px, 1fr) auto; align-items: center; gap: 14px; padding: 12px 14px; border: 1px solid #e4e7ee; border-radius: 12px; background: #fafbfc; }.progress-panel span { display: block; color: #768196; font-size: 12px; }.progress-panel strong { color: #344054; font-size: 15px; }
.resource-content { min-height: 120px; }.markdown-body { color: #344054; line-height: 1.8; }.markdown-body :deep(h1), .markdown-body :deep(h2), .markdown-body :deep(h3) { color: #283446; }.markdown-body :deep(pre) { padding: 14px; overflow: auto; border-radius: 10px; color: #d7e1ff; background: #182033; }.code-content pre, .map-fallback { margin: 0; padding: 16px; overflow: auto; border-radius: 11px; color: #d7e1ff; background: #182033; line-height: 1.7; }.code-guide, .related-knowledge, .reading-info, .animation-notice { padding: 14px; border: 1px solid #dfe5ef; border-radius: 11px; background: #fafcff; }.code-guide { margin-top: 12px; }.code-guide p { margin: 7px 0 0; color: #667085; line-height: 1.65; }.collapsed-note { margin: 0; padding: 16px; color: #667085; border: 1px dashed #ccd4e0; border-radius: 11px; }.mermaid-shell { overflow: auto; padding: 14px; border: 1px solid #e1e6ee; border-radius: 11px; background: #fafcff; }.mermaid-shell :deep(svg) { display: block; min-width: 680px; max-width: none; margin: auto; }.related-knowledge { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; align-items: center; }.related-knowledge strong { margin-right: 4px; }.related-knowledge span { padding: 4px 8px; border-radius: 999px; color: #4f46a8; background: #eeefff; font-size: 12px; }.animation-content { display: grid; gap: 12px; }.animation-notice { display: grid; gap: 4px; border-color: #cbead9; background: #f4fbf7; color: #1d6f4d; }.animation-notice span { color: #4c7765; font-size: 13px; }.animation-step { padding: 16px; border: 1px solid #dfe5ef; border-radius: 12px; }.animation-step > span { color: #697586; font-size: 12px; }.animation-step h3 { margin: 7px 0; color: #2f3b4c; }.reading-info { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }.reading-info div { display: grid; gap: 5px; }.reading-info span { color: #7b8798; font-size: 12px; }.reading-info strong { color: #48566a; font-size: 13px; line-height: 1.55; }.source-panel { display: grid; gap: 10px; padding-top: 14px; border-top: 1px solid #e6eaf0; }.source-panel-heading h3 { margin: 0; color: #344054; font-size: 16px; }.citation-item { padding: 12px; border: 1px solid #e1e6ed; border-radius: 10px; background: #fbfcfe; }.citation-item strong, .citation-item span { display: block; }.citation-item span { margin-top: 4px; color: #768196; font-size: 12px; }.citation-item p { margin: 8px 0 0; color: #556276; font-size: 13px; line-height: 1.65; }
@media (max-width: 900px) { .generator-form { grid-template-columns: repeat(2, minmax(0, 1fr)); }.resource-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }.generator-form .primary-button { grid-column: span 2; }.reading-info { grid-template-columns: 1fr; } }
@media (max-width: 640px) { .resource-generator, .resource-list-section { padding: 16px; }.generator-heading, .resource-list-heading, .concise-empty, .source-panel-heading { align-items: stretch; flex-direction: column; }.generator-form, .resource-grid { grid-template-columns: 1fr; }.generator-form .primary-button { grid-column: auto; }.status-switch { width: fit-content; }.progress-panel { grid-template-columns: 1fr; }.resource-card-actions { justify-content: flex-start; } }
</style>
