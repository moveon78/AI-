<template>
  <div class="page-stack knowledge-graph-page">
    <section class="graph-toolbar">
      <div class="toolbar-title">
        <span>课程知识星系 · {{ viewMode === '3d' ? '3D' : '2D' }}</span>
        <small>展示课程知识结构与跨图谱航线；知识探索树用于查看你的 AI 对话分支。</small>
      </div>
      <div class="toolbar-controls">
        <div class="toolbar-view-controls">
          <el-radio-group v-model="viewMode" class="view-mode-switch" aria-label="图谱展示方式">
            <el-radio-button label="3d">3D 图谱</el-radio-button>
            <el-radio-button label="2d">2D 图谱</el-radio-button>
          </el-radio-group>
        </div>
        <div class="toolbar-filter-controls">
          <label>课程选择
            <el-select v-model="selectedCourseId" placeholder="选择课程" @change="selectCourseById">
              <el-option v-for="course in courseCards" :key="course.id" :label="course.title" :value="course.id" />
            </el-select>
          </label>
          <label>搜索知识点
            <el-input v-model="searchQuery" clearable placeholder="输入知识点" />
          </label>
          <label>节点类型
            <el-select v-model="typeFilters" multiple collapse-tags placeholder="全部类型">
              <el-option v-for="item in nodeTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
            </el-select>
          </label>
          <label>掌握状态
            <el-select v-model="masteryFilter" clearable placeholder="全部状态">
              <el-option v-for="item in progressLegend" :key="item.key" :label="item.label" :value="item.key" />
            </el-select>
          </label>
        </div>
        <div class="toolbar-action-controls">
          <label v-if="viewMode === '3d'" class="switch-control">自动旋转 <el-switch v-model="autoRotate" /></label>
          <label v-if="viewMode === '3d'" class="switch-control">跨课程航线 <el-switch v-model="showGalaxyLinks" /></label>
          <el-button plain @click="focusCurrentChapter">聚焦当前章节</el-button>
          <el-button plain @click="resetGraph">复位图谱</el-button>
        </div>
      </div>
    </section>

    <section class="graph-workspace" :class="{ 'with-detail': activeNode }">
      <div class="graph-stage">
        <KnowledgeSphere
          v-if="viewMode === '3d'"
          :nodes="visibleGraphNodes"
          :links="visibleGraphLinks"
          :galaxy-nodes="galaxyNeighbors"
          :galaxy-links="galaxyLinks"
          :active-node-id="activeNode?.id || ''"
          :auto-rotate="autoRotate"
          :reset-token="resetToken"
          :title="selectedCourse?.title || '课程知识图谱'"
          :subtitle="graphSubtitle"
          @select="handleNodeSelect"
        />
        <KnowledgeGraph2D
          v-else
          :nodes="visibleGraphNodes"
          :links="visibleGraphLinks"
          :active-node-id="activeNode?.id || ''"
          @select="handleNodeSelect"
        />
        <div v-if="graphNodes.length && visibleGraphNodes.length < graphNodes.length" class="graph-load-hint">
          已按章节分层加载 {{ visibleGraphNodes.length }}/{{ graphNodes.length }} 个节点；点击章节展开其知识点。
        </div>
      </div>

      <aside v-if="activeNode" class="node-detail-panel">
        <div class="detail-heading">
          <div><span class="side-label">节点详情</span><h3>{{ activeNode.label }}</h3></div>
          <el-button text @click="closeNodeDetail">收起</el-button>
        </div>
        <section class="detail-introduction"><span>知识简介</span><p class="node-description">{{ activeNode.description || '该节点来自当前课程结构，可结合关联题目和学习资源继续理解。' }}</p></section>
        <div class="detail-tags"><el-tag :type="nodeTagType(activeNode.type)" effect="plain">{{ nodeTypeText(activeNode.type) }}</el-tag><el-tag effect="plain" :type="progressTagType(activeNode.status)">{{ progressText(activeNode.status) }}</el-tag></div>

        <section class="detail-block"><span>所属路径</span><p>{{ activeNode.parent_label || selectedCourse?.title || '当前课程核心' }}</p></section>
        <section class="detail-block"><span>判断依据</span><p>{{ activeNode.progress_note || activeNode.feedback_summary || '来自课程结构与当前学习记录的综合判断。' }}</p></section>
        <section class="detail-block"><span>来源与审核</span><p>{{ activeNode.source || '课程资料 / 系统题库' }} · 可信度 {{ percent(activeNode.confidence) }} · {{ reviewStatusText(activeNode.review_status) }}</p></section>
        <section class="detail-block relation-block"><span>前置知识</span><div><el-tag v-for="item in prerequisiteNodes" :key="item.id" size="small" effect="plain" @click="handleNodeSelect(item)">{{ item.label }}</el-tag><i v-if="!prerequisiteNodes.length">暂无</i></div></section>
        <section class="detail-block relation-block"><span>后续知识</span><div><el-tag v-for="item in followupNodes" :key="item.id" size="small" effect="plain" @click="handleNodeSelect(item)">{{ item.label }}</el-tag><i v-if="!followupNodes.length">暂无</i></div></section>
        <section class="detail-block"><span>关联题目</span><p>{{ activeNode.question_count || 0 }} 道题目可用于专项练习</p><el-button link type="primary" @click="goToQuestions">前往题库练习</el-button></section>
        <section class="detail-block"><span>资源与学习路径位置</span><p>{{ activeNode.feedback_summary || '尚未建立专属资源或路径。' }}</p><div class="detail-links"><el-button link type="primary" @click="goToResources(false)">前往学习资源</el-button><el-button link type="primary" @click="goToTutor">询问 AI</el-button><el-button v-for="stage in (activeNode.stage_refs || []).slice(0, 2)" :key="`${stage.path_id}-${stage.stage_index}`" link @click="goToPathStage(stage)">{{ stage.label }}</el-button></div></section>
        <div class="primary-action"><span>主要操作</span><el-button type="primary" @click="runPrimaryNodeAction">{{ primaryNodeAction.label }}</el-button></div>
      </aside>
    </section>

    <el-empty v-if="!courseCards.length && !loading" description="还没有课程资料或专题数据，先导入资料或生成学习路径吧" />

  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'
import KnowledgeSphere from '../components/KnowledgeSphere.vue'
import KnowledgeGraph2D from '../components/KnowledgeGraph2D.vue'
import { buildResourceRoute } from '../utils/learningContext'

const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const loading = ref(false)
const materials = ref([])
const questionCategories = ref([])
const resources = ref([])
const paths = ref([])
const stats = ref({ total_questions: 0, accuracy: 0, subject_stats: {} })
const progresses = ref([])
const selectedCourse = ref(null)
const selectedCourseId = ref('')
const activeMaterialDetail = ref(null)
const graphNodes = ref([])
const graphLinks = ref([])
const graphAnnotations = ref([])
const activeNode = ref(null)
const nodeInsights = ref([])
const searchQuery = ref('')
const typeFilters = ref([])
const masteryFilter = ref('')
const autoRotate = ref(true)
const showGalaxyLinks = ref(true)
const viewMode = ref('3d')
const expandedChapterIds = ref(new Set())
const resetToken = ref(0)
const progressLegend = [
  { key: 'unstarted', label: '未开始', color: '#64748b' },
  { key: 'weak', label: '需回补', color: '#f97316' },
  { key: 'building', label: '练习中', color: '#38bdf8' },
  { key: 'strong', label: '掌握较好', color: '#22c55e' }
]

const courseCards = computed(() => {
  const materialCards = materials.value.map((item) => ({
    id: `material-${item.id}`,
    kind: 'material',
    materialId: item.id,
    title: item.title,
    subject: item.subject,
    summary: `${item.chunk_count || 0} 个知识片段 / ${(item.chapters || []).length} 个章节`
  }))

  const subjectCards = questionCategories.value.map((item) => ({
    id: `subject-${item.subject}`,
    kind: 'subject',
    subject: item.subject,
    title: `${item.subject} 专题图谱`,
    summary: `${item.specializations?.length || 0} 个专题 / ${item.total || 0} 道题`
  }))

  return [...materialCards, ...subjectCards]
})

const nodeTypeOptions = [
  { value: 'root', label: '课程核心' }, { value: 'chapter', label: '章节' },
  { value: 'topic', label: '知识点' }, { value: 'practice', label: '练习专题' }, { value: 'path', label: '学习阶段' }
]

const visibleGraphNodes = computed(() => {
  const query = normalizeText(searchQuery.value)
  return graphNodes.value.filter((node) => {
    const isExpandedTopic = node.type !== 'topic' || expandedChapterIds.value.has(node.parent_id)
    const typeMatched = !typeFilters.value.length || typeFilters.value.includes(node.type)
    const statusMatched = !masteryFilter.value || node.status === masteryFilter.value
    const textMatched = !query || normalizeText([node.label, node.description, ...(node.related || [])].join(' ')).includes(query)
    const selectedPath = activeNode.value && (node.id === activeNode.value.id || directRelatedIds.value.has(node.id))
    return (isExpandedTopic || textMatched || selectedPath) && typeMatched && statusMatched && textMatched
  })
})

const visibleGraphLinks = computed(() => {
  const ids = new Set(visibleGraphNodes.value.map(item => item.id))
  return graphLinks.value.filter(link => ids.has(link.source) && ids.has(link.target))
})

const galaxyNeighbors = computed(() => {
  if (!showGalaxyLinks.value || !selectedCourse.value) return []
  const currentSubject = selectedCourse.value.subject || ''
  return courseCards.value
    .filter(course => course.id !== selectedCourse.value.id)
    .sort((left, right) => Number(right.subject === currentSubject) - Number(left.subject === currentSubject))
    .slice(0, 5)
    .map((course, index) => ({
      id: `galaxy:${course.id}`,
      label: course.title,
      type: 'galaxy',
      description: course.subject === currentSubject ? '同学科知识星系，可切换查看其课程结构。' : '可探索的跨课程知识星系；按需切换后加载完整结构。',
      related: [course.subject || '综合', course.summary || '课程图谱'],
      status: course.subject === currentSubject ? 'building' : 'unstarted',
      strength: course.subject === currentSubject ? 0.8 : 0.55,
      galaxy_course_id: course.id,
      galaxy_index: index,
      source: '课程图谱索引',
      confidence: 1,
      review_status: 'approved'
    }))
})

const galaxyLinks = computed(() => {
  const rootNode = graphNodes.value.find(node => node.type === 'root')
  if (!rootNode) return []
  return galaxyNeighbors.value.map(node => ({
    source: rootNode.id,
    target: node.id,
    color: '#b46cff',
    inter_galaxy: true
  }))
})

const directRelatedIds = computed(() => {
  if (!activeNode.value) return new Set()
  const ids = new Set([activeNode.value.id])
  graphLinks.value.forEach((link) => {
    if (link.source === activeNode.value.id) ids.add(link.target)
    if (link.target === activeNode.value.id) ids.add(link.source)
  })
  return ids
})

const prerequisiteNodes = computed(() => !activeNode.value ? [] : graphLinks.value
  .filter(link => link.target === activeNode.value.id)
  .map(link => graphNodes.value.find(node => node.id === link.source)).filter(Boolean))
const followupNodes = computed(() => !activeNode.value ? [] : graphLinks.value
  .filter(link => link.source === activeNode.value.id)
  .map(link => graphNodes.value.find(node => node.id === link.target)).filter(Boolean))
const primaryNodeAction = computed(() => {
  if (!activeNode.value) return { label: '生成学习资源', run: () => goToResources(true) }
  if (activeNode.value.status === 'weak') return { label: '开始专项练习', run: goToQuestions }
  if (activeNode.value.status === 'unstarted') return { label: '生成学习资源', run: () => goToResources(true) }
  if (activeNode.value.status === 'building') return { label: '加入复盘', run: () => router.push({ path: '/practice-center', query: { tab: 'review', subject: selectedCourse.value?.subject || '' } }) }
  return { label: '询问 AI', run: goToTutor }
})

const graphSubtitle = computed(() => {
  if (!selectedCourse.value) return '选择课程后会在这里生成立体知识图谱'
  if (selectedCourse.value.kind === 'material') {
    return '章节、知识点、练习专题和学习阶段会被映射到同一个知识球体中'
  }
  return '基于题库专题和学习路径生成的系统知识球体'
})

const selectedCourseDescription = computed(() => {
  if (!selectedCourse.value) return '左侧课程卡片会触发对应图谱生成。'
  if (selectedCourse.value.kind === 'material') {
    return '优先使用你导入的课程资料来构建章节和知识点，再叠加题库专题与学习路径。'
  }
  return '当前图谱由题库专题、学习路径和练习方向共同组成，适合在没有导入资料时快速查看结构。'
})

const selectedProgressMeta = computed(() => subjectProgressMeta(selectedCourse.value?.subject))
const hotNodes = computed(() => {
  const priority = { weak: 0, building: 1, unstarted: 2, strong: 3 }
  return [...graphNodes.value]
    .filter(item => item.type === 'topic')
    .sort((a, b) => {
      const statusDiff = (priority[a.status] ?? 9) - (priority[b.status] ?? 9)
      if (statusDiff !== 0) return statusDiff
      return Number(b.strength || 0) - Number(a.strength || 0)
    })
    .slice(0, 8)
})
const graphFeedbackMeta = computed(() => {
  if (activeNode.value) return activeNode.value
  const rootNode = graphNodes.value.find(item => item.type === 'root')
  if (rootNode) return rootNode
  return {
    resource_count: 0,
    completed_resource_count: 0,
    path_count: 0,
    stage_count: 0,
    stage_labels: [],
    summary: '选择课程后，这里会回写该主题已经沉淀的资源和路径情况。'
  }
})

onMounted(async () => {
  window.addEventListener('focus', refreshGraphLearningState)
  loading.value = true
  try {
    const [materialRes, categoryRes, resourceRes, pathRes, statsRes, progressRes] = await Promise.all([
      api.getMaterials(user.value.id, {}),
      api.getQuestionCategories(),
      api.getUserResources(user.value.id, { limit: 200 }),
      api.getPaths(user.value.id),
      api.getPracticeStatistics(user.value.id),
      api.getLearningProgress(user.value.id)
    ])
    materials.value = materialRes.materials || []
    questionCategories.value = categoryRes.categories || []
    resources.value = resourceRes.resources || []
    paths.value = pathRes.paths || []
    stats.value = statsRes || { total_questions: 0, accuracy: 0, subject_stats: {} }
    progresses.value = progressRes || []

    if (courseCards.value.length) {
      await selectCourse(courseCards.value[0])
    }
  } catch (error) {
    console.error(error)
    ElMessage.error('知识图谱加载失败')
  } finally {
    loading.value = false
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('focus', refreshGraphLearningState)
})

async function refreshGraphLearningState() {
  if (!selectedCourse.value) return
  try {
    const [resourceRes, pathRes, statsRes, progressRes] = await Promise.all([
      api.getUserResources(user.value.id, { limit: 200 }), api.getPaths(user.value.id),
      api.getPracticeStatistics(user.value.id), api.getLearningProgress(user.value.id)
    ])
    resources.value = resourceRes.resources || []
    paths.value = pathRes.paths || []
    stats.value = statsRes || stats.value
    progresses.value = progressRes || []
    if (selectedCourse.value.kind === 'material' && activeMaterialDetail.value) buildMaterialGraph(activeMaterialDetail.value)
    else buildSubjectGraph(selectedCourse.value.subject)
  } catch {}
}

async function selectCourse(course) {
  selectedCourse.value = course
  selectedCourseId.value = course.id
  activeNode.value = null
  nodeInsights.value = []
  expandedChapterIds.value = new Set()
  try {
    const result = await api.getKnowledgeGraphAnnotations(user.value.id, course.id)
    graphAnnotations.value = result.items || []
  } catch {
    graphAnnotations.value = []
  }

  if (course.kind === 'material') {
    try {
      const detail = await api.getMaterialDetail(course.materialId, user.value.id)
      activeMaterialDetail.value = detail
      buildMaterialGraph(detail)
    } catch (error) {
      console.error(error)
      ElMessage.error('课程资料详情加载失败')
    }
    return
  }

  activeMaterialDetail.value = null
  buildSubjectGraph(course.subject)
}

function selectCourseById(courseId) {
  const course = courseCards.value.find(item => item.id === courseId)
  return course ? selectCourse(course) : Promise.resolve()
}

function buildMaterialGraph(detail) {
  const categoryMeta = questionCategories.value.find(item => item.subject === detail.subject)
  const matchedPath = paths.value.find(item => item.subject === detail.subject)
  const progressMeta = subjectProgressMeta(detail.subject)
  const nodes = []
  const links = []
  const rootId = `root-${detail.id}`
  const chapterGroups = deriveChapterTopics(detail)

  nodes.push(attachNodeFeedback({
    id: rootId,
    label: detail.title,
    type: 'root',
    description: `${detail.subject} 的核心课程节点，汇聚章节、知识点、题库专题和学习阶段。`,
    related: uniqueTexts(chapterGroups.flatMap(group => group.topics)),
    recommendation: '先看课程核心结构，再顺着章节节点逐层展开。',
    goal: '把导入资料与练习专题连接起来，形成完整的知识地图。',
    status: progressMeta.status,
    strength: progressMeta.strength,
    progress_note: progressMeta.summary
  }, detail.subject))

  const chapterNodes = chapterGroups.map((group, index) => attachNodeFeedback({
    id: `chapter-${detail.id}-${index}`,
    label: group.title,
    type: 'chapter',
    description: group.summary || '该章节承载一组有来源的知识点，适合顺序展开学习。',
    related: group.topics,
    recommendation: group.topics.length ? '先读章节，再按本章知识点展开学习和练习。' : '先阅读章节内容，再补充可识别的知识点。',
    goal: group.topics.length ? `本章已归纳 ${group.topics.length} 个知识点，完成后进入对应练习。` : '完成章节阅读后，再进入对应练习专题检验理解。',
    status: nodeStatusByIndex(progressMeta, index),
    strength: nodeStrengthByIndex(progressMeta, index),
    progress_note: `${progressMeta.summary} · 建议从本章节开始建立结构感`
  }, detail.subject))

  chapterNodes.forEach((node) => {
    nodes.push(node)
    links.push({ source: rootId, target: node.id, color: '#4f87d6' })
  })

  chapterGroups.forEach((group, chapterIndex) => {
    const ownerChapter = chapterNodes[chapterIndex]
    group.topics.forEach((point, topicIndex) => {
      const sourceChunk = group.chunks.find(chunk => chunkKeywords(chunk).includes(point)) || group.chunks[0]
      const node = attachNodeFeedback({
        id: `topic-${detail.id}-${chapterIndex}-${topicIndex}`,
        label: point,
        type: 'topic',
        parent_id: ownerChapter?.id || rootId,
        parent_label: ownerChapter?.label || detail.title,
        description: sourceChunk?.chapter_title
          ? `依据“${sourceChunk.chapter_title}”中的课程片段归纳。`
          : `依据“${group.title}”的课程片段归纳。`,
        related: group.topics,
        source: '课程资料关键词（按章节归属）',
        confidence: 0.86,
        recommendation: '建议结合本章节片段与题库专题一起理解这个知识点。',
        goal: sourceChunk?.content ? sourceChunk.content.slice(0, 120) : '打开课程片段后继续阅读上下文。',
        status: nodeStatusByIndex(progressMeta, chapterIndex + topicIndex + 1),
        strength: nodeStrengthByIndex(progressMeta, chapterIndex + topicIndex + 1),
        progress_note: topicProgressNote(progressMeta, point)
      }, detail.subject)
      nodes.push(node)
      if (ownerChapter) links.push({ source: ownerChapter.id, target: node.id, color: '#36a176' })
    })
  })

  ;(categoryMeta?.specializations || []).slice(0, 5).forEach((spec, index) => {
    const specMeta = specializationProgressMeta(detail.subject, spec, index)
    const node = attachNodeFeedback({
      id: `practice-${detail.subject}-${index}`,
      label: spec.name,
      type: 'practice',
      description: `${detail.subject} 题库中的专题练习方向，目前共有 ${spec.total} 道相关题。`,
      related: [detail.subject, spec.name, '题库练习'],
      recommendation: specMeta.recommendation,
      goal: '做题后回到图谱，检查哪些知识点仍然薄弱。',
      status: specMeta.status,
      strength: specMeta.strength,
      progress_note: specMeta.note
    }, detail.subject)
    nodes.push(node)
    links.push({ source: rootId, target: node.id, color: '#d18b18' })
  })

  ;(matchedPath?.stages || []).slice(0, 4).forEach((stage, index) => {
    const node = attachNodeFeedback({
      id: `path-${detail.subject}-${index}`,
      label: stage.name || `阶段 ${index + 1}`,
      type: 'path',
      description: stage.goals?.[0] || '当前学习路径中的一个推进阶段。',
      related: stage.topics || [],
      recommendation: '按照路径阶段去安排学习节奏，会比零散刷题更稳。',
      goal: `预计 ${stage.estimated_hours || 0} 小时，可结合右侧入口生成资源。`,
      status: index === 0 ? progressMeta.status : 'building',
      strength: index === 0 ? progressMeta.strength : Math.max(0.45, progressMeta.strength - index * 0.08),
      progress_note: progressMeta.hasPractice ? '结合当前做题进度安排阶段推进' : '暂无做题记录，按推荐阶段起步'
    }, detail.subject)
    nodes.push(node)
    links.push({ source: rootId, target: node.id, color: '#8b74eb' })
  })

  commitGraph(nodes, links)
}

const GENERIC_TOPIC_WORDS = new Set([
  '知识点', '基础', '进阶', '课程', '学习', '内容', '方法', '概念', '总结', '介绍',
  '示例', '练习', '重点', '要点', '通用词', '其他', '相关', '章节', '资料', '分析'
])
const NOISY_TOPIC_PATTERN = /我们|你们|用户|系统|本章|本文|这里|可以|通过|进行|需要|如果|以及|所以|因为|其中|当前|相关|课程内容|学习内容/
const INVALID_TOPIC_PATTERN = /^(?:begin|end|root|全文|addr|display_?name|display_?value|id|type|content|children|nodes|links|metadata|title|label|name|value|key|data|source|target)$/i

function cleanTopicLabel(value) {
  return String(value || '')
    .replace(/^[-*#\d.、\s]+/, '')
    .replace(/[：:，,；;。！？!?]+$/g, '')
    .replace(/\s+/g, ' ')
    .trim()
}

function isMeaningfulTopic(value, chapterTitle = '') {
  const topic = cleanTopicLabel(value)
  const normalizedTopic = normalizeText(topic)
  const normalizedChapter = normalizeText(chapterTitle)
  if (topic.length < 2 || topic.length > 14 || !normalizedTopic) return false
  if (GENERIC_TOPIC_WORDS.has(topic) || GENERIC_TOPIC_WORDS.has(normalizedTopic)) return false
  if (INVALID_TOPIC_PATTERN.test(topic) || INVALID_TOPIC_PATTERN.test(normalizedTopic)) return false
  if (/\.(?:txt|md|markdown|pdf|docx?|pptx?)$/i.test(topic)) return false
  if (normalizedTopic === normalizedChapter) return false
  if (NOISY_TOPIC_PATTERN.test(topic)) return false
  if (/^(第?[一二三四五六七八九十\d]+[章节课]|[a-z]\.?\s*)$/i.test(topic)) return false
  return /[\u4e00-\u9fffA-Za-z]/.test(topic)
}

function chunkKeywords(chunk) {
  return uniqueTexts((Array.isArray(chunk?.keywords) ? chunk.keywords : [])
    .map(cleanTopicLabel)
    .filter(keyword => isMeaningfulTopic(keyword, chunk?.chapter_title)))
}

function deriveChapterTopics(detail) {
  const rawChapters = Array.isArray(detail?.chapters) && detail.chapters.length
    ? detail.chapters
    : uniqueTexts((detail?.chunks || []).map(chunk => chunk?.chapter_title)).map(title => ({ title }))
  const allChunks = Array.isArray(detail?.chunks) ? detail.chunks : []
  const fallbackPoints = Array.isArray(detail?.knowledge_points) ? detail.knowledge_points : []

  return rawChapters.slice(0, 8).map((chapter, index) => {
    const title = cleanTopicLabel(chapter?.title) || `章节 ${index + 1}`
    const normalizedTitle = normalizeText(title)
    const chunks = allChunks.filter(chunk => normalizeText(chunk?.chapter_title) === normalizedTitle)
    const chapterChunks = chunks.length ? chunks : allChunks.filter(chunk => !chunk?.chapter_title && index === 0)
    const scoreByTopic = new Map()

    chapterChunks.forEach((chunk) => {
      chunkKeywords(chunk).forEach((topic) => scoreByTopic.set(topic, (scoreByTopic.get(topic) || 0) + 3))
      fallbackPoints.forEach((point) => {
        const cleaned = cleanTopicLabel(point)
        const content = normalizeText([chunk?.content, ...(chunk?.keywords || [])].join(' '))
        if (isMeaningfulTopic(cleaned, title) && content.includes(normalizeText(cleaned))) {
          scoreByTopic.set(cleaned, (scoreByTopic.get(cleaned) || 0) + 1)
        }
      })
    })

    return {
      title,
      summary: chapter?.summary || (chapterChunks.length ? `依据 ${chapterChunks.length} 个本章课程片段归纳知识点。` : '尚未识别到可用的本章知识点。'),
      chunks: chapterChunks,
      topics: [...scoreByTopic.entries()]
        .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], 'zh-CN'))
        .slice(0, 6)
        .map(([topic]) => topic)
    }
  })
}

function buildSubjectGraph(subject) {
  const categoryMeta = questionCategories.value.find(item => item.subject === subject)
  const matchedPath = paths.value.find(item => item.subject === subject)
  const progressMeta = subjectProgressMeta(subject)
  const nodes = []
  const links = []
  const rootId = `root-${subject}`

  nodes.push(attachNodeFeedback({
    id: rootId,
    label: `${subject} 核心知识`,
    type: 'root',
    description: `${subject} 的知识核心节点，适合快速查看专题与学习阶段的结构关系。`,
    related: (categoryMeta?.specializations || []).map(item => item.name),
    recommendation: '先按专题了解知识分布，再到题库或资源中心深挖。',
    goal: '如果你还没有导入课程资料，这个图谱可以作为起步结构。',
    status: progressMeta.status,
    strength: progressMeta.strength,
    progress_note: progressMeta.summary
  }, subject))

  ;(categoryMeta?.specializations || []).slice(0, 8).forEach((spec, index) => {
    const specMeta = specializationProgressMeta(subject, spec, index)
    const chapterNode = attachNodeFeedback({
      id: `chapter-${subject}-${index}`,
      label: spec.name,
      type: 'chapter',
      description: `${subject} 的重点专题之一，包含 ${spec.total} 道相关题目。`,
      related: [subject, `${spec.easy} 简单`, `${spec.medium} 中等`, `${spec.hard} 困难`],
      recommendation: specMeta.recommendation,
      goal: '建立专题到题目的映射关系。',
      status: specMeta.status,
      strength: specMeta.strength,
      progress_note: specMeta.note
    }, subject)
    nodes.push(chapterNode)
    links.push({ source: rootId, target: chapterNode.id, color: '#4f87d6' })

    const topicNode = attachNodeFeedback({
      id: `topic-${subject}-${index}`,
      label: `${spec.name} 高频知识点`,
      type: 'topic',
      parent_id: chapterNode.id,
      parent_label: chapterNode.label,
      description: `这是从 ${spec.name} 专题中提炼出的高频知识簇。`,
      related: [spec.name, `${spec.total} 道题`, '题库专项'],
      recommendation: specMeta.recommendation,
      goal: '掌握这个知识簇后，再完成一次专题刷题。',
      status: specMeta.status,
      strength: specMeta.strength,
      progress_note: specMeta.note
    }, subject)
    nodes.push(topicNode)
    links.push({ source: chapterNode.id, target: topicNode.id, color: '#36a176' })
  })

  ;(categoryMeta?.specializations || []).slice(0, 4).forEach((spec, index) => {
    const specMeta = specializationProgressMeta(subject, spec, index)
    const node = attachNodeFeedback({
      id: `practice-${subject}-${index}`,
      label: `${spec.name} 专题练习`,
      type: 'practice',
      description: `适合在掌握 ${spec.name} 后立刻进入的专题练习。`,
      related: [spec.name, `${spec.total} 道题`, '专项训练'],
      recommendation: specMeta.recommendation,
      goal: '把知识点理解和做题反馈真正串起来。',
      status: specMeta.status,
      strength: specMeta.strength,
      progress_note: specMeta.note
    }, subject)
    nodes.push(node)
    links.push({ source: rootId, target: node.id, color: '#d18b18' })
  })

  ;(matchedPath?.stages || []).slice(0, 4).forEach((stage, index) => {
    const node = attachNodeFeedback({
      id: `path-${subject}-${index}`,
      label: stage.name || `阶段 ${index + 1}`,
      type: 'path',
      description: stage.goals?.[0] || '当前学习路径中的一个推进阶段。',
      related: stage.topics || [],
      recommendation: '把专题图谱和路径阶段一起看，会更容易安排学习顺序。',
      goal: `预计 ${stage.estimated_hours || 0} 小时完成这一阶段。`,
      status: index === 0 ? progressMeta.status : 'building',
      strength: index === 0 ? progressMeta.strength : Math.max(0.45, progressMeta.strength - index * 0.08),
      progress_note: progressMeta.hasPractice ? '路径根据当前练习数据继续推进' : '暂无练习记录，先按推荐路径起步'
    }, subject)
    nodes.push(node)
    links.push({ source: rootId, target: node.id, color: '#8b74eb' })
  })

  commitGraph(nodes, links)
}

function commitGraph(nodes, links) {
  const nodeMap = new Map(nodes.map(item => [item.id, item]))
  const mergedLinks = [...links]
  graphAnnotations.value.forEach((entry) => {
    const payload = entry.payload || {}
    if (entry.entry_type === 'node' && isUsableAnnotationNode(payload) && !nodeMap.has(payload.id)) {
      nodeMap.set(payload.id, attachNodeFeedback({
        ...payload,
        label: cleanTopicLabel(payload.label),
        status: payload.status || 'building',
        type: payload.type || 'topic',
        source: entry.source,
        confidence: entry.confidence,
        review_status: entry.review_status,
        parent_label: payload.parent_label || selectedCourse.value?.title || '',
      }, selectedCourse.value?.subject))
    }
    if (entry.entry_type === 'relation' && payload.source && payload.target) {
      mergedLinks.push({ source: payload.source, target: payload.target, color: payload.color || '#8b9abb', source_meta: entry.source, confidence: entry.confidence, review_status: entry.review_status })
    }
  })
  graphNodes.value = [...nodeMap.values()]
  graphLinks.value = mergedLinks.filter((link, index, list) => list.findIndex(item => item.source === link.source && item.target === link.target) === index)
}

function isUsableAnnotationNode(payload) {
  const label = cleanTopicLabel(payload?.label)
  return Boolean(payload?.id && isMeaningfulTopic(label))
}

async function handleNodeSelect(node) {
  if (node.galaxy_course_id) {
    await selectCourseById(node.galaxy_course_id)
    ElMessage.success(`已进入「${node.label}」知识星系`)
    return
  }
  activeNode.value = node
  if (node.type === 'chapter') {
    const next = new Set(expandedChapterIds.value)
    if (next.has(node.id)) next.delete(node.id)
    else next.add(node.id)
    expandedChapterIds.value = next
  }
  nodeInsights.value = []
  try {
    const result = await api.searchKnowledge({
      user_id: user.value.id,
      q: node.label,
      subject: selectedCourse.value?.subject,
      limit: 3
    })
    nodeInsights.value = result.results || []
  } catch (error) {
    nodeInsights.value = []
  }
}

function focusCurrentChapter() {
  const current = activeNode.value?.type === 'chapter'
    ? activeNode.value
    : graphNodes.value.find(node => node.type === 'chapter' && node.status === 'weak') || graphNodes.value.find(node => node.type === 'chapter')
  if (!current) return
  expandedChapterIds.value = new Set([...expandedChapterIds.value, current.id])
  activeNode.value = current
}

function resetGraph() {
  searchQuery.value = ''
  typeFilters.value = []
  masteryFilter.value = ''
  expandedChapterIds.value = new Set()
  activeNode.value = null
  resetToken.value += 1
}

function closeNodeDetail() {
  activeNode.value = null
}

function runPrimaryNodeAction() {
  primaryNodeAction.value.run()
}

function nodeCountByType(type) {
  return graphNodes.value.filter(item => item.type === type).length
}

function nodeTypeText(type) {
  const map = {
    root: '课程核心',
    chapter: '章节结构',
    topic: '知识点',
    practice: '练习专题',
    path: '学习阶段',
    galaxy: '关联星系'
  }
  return map[type] || '节点'
}

function progressText(status) {
  const map = {
    unstarted: '未开始',
    weak: '需回补',
    building: '练习中',
    strong: '掌握较好'
  }
  return map[status] || '待学习'
}

function reviewStatusText(status) {
  return ({ pending_review: '待审核', approved: '已审核', rejected: '未采纳' })[status] || '待审核'
}

function percent(value) {
  return `${Math.round(Number(value || 0) * 100)}%`
}

function progressTagType(status) {
  const map = {
    unstarted: 'info',
    weak: 'warning',
    building: 'primary',
    strong: 'success'
  }
  return map[status] || 'info'
}

function nodeTagType(type) {
  const map = {
    root: 'primary',
    chapter: 'success',
    topic: 'info',
    practice: 'warning',
    path: 'info'
  }
  return map[type] || 'info'
}

function activeTopicLabel() {
  return activeNode.value?.label || selectedCourse.value?.subject || '当前主题'
}

function activeCategoryLabel() {
  const label = activeNode.value?.label || ''
  return label.replace(/高频知识点|专题练习|专题图谱|核心知识/g, '').trim()
}

function normalizeText(value) {
  return String(value || '')
    .toLowerCase()
    .replace(/[()（）【】\[\]《》"'`]/g, ' ')
    .replace(/高频知识点|专题练习|专题图谱|核心知识|学习阶段|阶段|课程/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
}

function uniqueTexts(list) {
  return [...new Set(list.filter(Boolean))]
}

function resourceMatchTargets(resource, subject, targets) {
  if (subject && resource.subject && resource.subject !== subject) return false
  if (!targets.length) return subject ? resource.subject === subject : true
  const bucket = normalizeText([
    resource.title,
    resource.topic,
    resource.subject,
    ...(Array.isArray(resource.tags) ? resource.tags : [])
  ].join(' '))
  return targets.some(target => target && bucket.includes(target))
}

function stageMatchTargets(stage, targets) {
  const bucket = normalizeText([
    stage.name,
    ...(Array.isArray(stage.topics) ? stage.topics : []),
    ...(Array.isArray(stage.goals) ? stage.goals : []),
    ...(Array.isArray(stage.resources) ? stage.resources : [])
  ].join(' '))
  return targets.some(target => target && bucket.includes(target))
}

function parseTimestamp(value) {
  if (!value) return null
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? null : date
}

function pickLatestEvent(resourceCandidates, pathCandidates) {
  const normalized = [
    ...resourceCandidates
      .map((item) => {
        const timestamp = parseTimestamp(item.completed_at || item.created_at)
        if (!timestamp) return null
        return {
          kind: 'resource',
          timestamp,
          title: item.title || item.topic || '学习资源',
          description: `${item.subject || '综合'} · ${item.topic || typeText(item.resource_type)}`
        }
      })
      .filter(Boolean),
    ...pathCandidates
      .map((item) => {
        const timestamp = parseTimestamp(item.updated_at || item.created_at)
        if (!timestamp) return null
        return {
          kind: 'path',
          timestamp,
          title: item.title || `${item.subject || '综合'} 学习路径`,
          description: item.highlight_stage || `当前共 ${item.stage_total || 0} 个阶段`
        }
      })
      .filter(Boolean)
  ]

  return normalized.sort((a, b) => b.timestamp.getTime() - a.timestamp.getTime())[0] || null
}

function buildFeedbackMeta(node, subject) {
  const relatedTargets = Array.isArray(node.related) ? node.related : []
  const targets = uniqueTexts([
    normalizeText(node.label),
    ...relatedTargets.map(normalizeText)
  ]).filter(item => item.length >= 2)
  const subjectResources = resources.value.filter(item => !subject || !item.subject || item.subject === subject)
  const matchedResources = node.type === 'root'
    ? subjectResources
    : subjectResources.filter(item => resourceMatchTargets(item, subject, targets))
  const completedResources = matchedResources.filter(item => item.learning_status === 'completed')
  const subjectPaths = paths.value.filter(item => !subject || item.subject === subject)
  const matchedStages = []
  const matchedPathIds = new Set()
  const matchedPaths = []

  subjectPaths.forEach((path, pathIndex) => {
    const stages = Array.isArray(path.stages) ? path.stages : []
    const pathMatched = node.type === 'root'
      ? stages.length > 0
      : stages.some(stage => stageMatchTargets(stage, targets))
    if (pathMatched) {
      matchedPathIds.add(path.id || `${subject || 'path'}-${pathIndex}`)
      matchedPaths.push({
        ...path,
        stage_total: stages.length,
        highlight_stage: stages.find(stage => node.type === 'root' || stageMatchTargets(stage, targets))?.name || ''
      })
    }
    stages.forEach((stage, stageIndex) => {
      if (node.type === 'root' || stageMatchTargets(stage, targets)) {
        matchedStages.push({
          label: `${path.title || subject || '学习路径'} · ${stage.name || `阶段 ${stageIndex + 1}`}`,
          path_id: path.id || '',
          stage_index: stageIndex + 1,
          stage_name: stage.name || `阶段 ${stageIndex + 1}`
        })
      }
    })
  })

  const stageRefs = matchedStages.filter((item, index, list) => {
    return list.findIndex(ref => ref.path_id === item.path_id && ref.stage_index === item.stage_index) === index
  })
  const stageLabels = stageRefs.map(item => item.label)
  const resourceCount = matchedResources.length
  const completedCount = completedResources.length
  const pathCount = matchedPathIds.size
  const stageCount = stageLabels.length
  const latestEvent = pickLatestEvent(matchedResources, matchedPaths)

  let summary = '当前节点尚未沉淀专属资源，可直接生成第一份讲解或专项路径。'
  if (resourceCount || pathCount) {
    summary = `该节点已沉淀 ${resourceCount} 份资源`
    if (completedCount) summary += `，其中 ${completedCount} 份已学完`
    summary += `；已纳入 ${pathCount} 条学习路径`
    if (stageCount) summary += `，命中 ${stageCount} 个阶段`
  }

  return {
    resource_count: resourceCount,
    completed_resource_count: completedCount,
    path_count: pathCount,
    stage_count: stageCount,
    stage_labels: stageLabels,
    stage_refs: stageRefs,
    latest_event: latestEvent,
    feedback_summary: summary,
    summary
  }
}

function attachNodeFeedback(node, subject) {
  const feedback = buildFeedbackMeta(node, subject)
  const category = questionCategories.value.find(item => item.subject === subject)
  const relatedText = normalizeText([node.label, ...(node.related || [])].join(' '))
  const matchedSpecialization = (category?.specializations || []).find(item => relatedText.includes(normalizeText(item.name)))
  const next = {
    ...node,
    ...feedback,
    source: node.source || (selectedCourse.value?.kind === 'material' ? '课程资料结构提取' : '系统题库专题结构'),
    confidence: Number(node.confidence ?? (selectedCourse.value?.kind === 'material' ? 0.86 : 0.78)),
    review_status: node.review_status || 'approved',
    question_count: Number(node.question_count || matchedSpecialization?.total || 0),
    is_focus: Boolean(node.is_focus || node.status === 'weak'),
  }
  if (next.status === 'unstarted' && (feedback.resource_count > 0 || feedback.path_count > 0)) {
    next.status = 'building'
  }
  if (next.status === 'building' && feedback.completed_resource_count >= 2) {
    next.status = 'strong'
  }
  next.strength = Math.min(
    0.99,
    Math.max(
      0.24,
      Number(next.strength || 0.3) +
      Math.min(0.08, feedback.resource_count * 0.02) +
      Math.min(0.1, feedback.completed_resource_count * 0.04) +
      Math.min(0.06, feedback.path_count * 0.03)
    )
  )
  return next
}

function goToResources(autoGenerate = false) {
  router.push(buildResourceRoute({
    source: 'knowledge-graph',
    subject: selectedCourse.value?.subject || '',
    topic: activeTopicLabel(),
    stageName: activeNode.value?.type === 'path' ? activeNode.value?.label || '' : '',
    type: activeNode.value?.type === 'practice' ? 'practice_questions' : activeNode.value?.type === 'path' ? 'mind_map' : 'lecture_doc',
    autoGenerate
  }))
}

function goToPath(autoGenerate = false) {
  router.push({
    path: '/learning-plan',
    query: {
      source: 'knowledge-graph',
      subject: selectedCourse.value?.subject || '',
      topic: activeTopicLabel(),
      auto_generate: autoGenerate ? '1' : '0'
    }
  })
}

function goToPathStage(stageRef) {
  if (!stageRef) return
  router.push({
    path: '/learning-plan',
    query: {
      source: 'knowledge-graph',
      subject: selectedCourse.value?.subject || '',
      topic: activeTopicLabel(),
      path_id: stageRef.path_id || '',
      stage_index: String(stageRef.stage_index || 1),
      stage_name: stageRef.stage_name || '',
      auto_generate: '0'
    }
  })
}

function goToQuestions() {
  router.push({
    path: '/practice-center',
    query: {
      tab: 'bank',
      subject: selectedCourse.value?.subject || '',
      category: activeCategoryLabel()
    }
  })
}

function goToTutor() {
  router.push({
    path: '/tutor',
    query: {
      subject: selectedCourse.value?.subject || '',
      context: activeNode.value?.progress_note || activeNode.value?.description || '',
      prompt: `请围绕“${activeTopicLabel()}”帮我做一次分步骤讲解，并告诉我应该先补哪一块。`
    }
  })
}

function typeText(type) {
  const map = {
    lecture_doc: '讲解文档',
    practice_questions: '专项练习',
    code_example: '代码示例',
    mind_map: '思维导图',
    animation_script: '动画分镜'
  }
  return map[type] || '学习资源'
}

function formatRelativeTime(value) {
  const date = value instanceof Date ? value : parseTimestamp(value)
  if (!date) return '时间未知'
  const diff = Date.now() - date.getTime()
  const minute = 60 * 1000
  const hour = 60 * minute
  const day = 24 * hour
  if (diff < minute) return '刚刚'
  if (diff < hour) return `${Math.floor(diff / minute)} 分钟前`
  if (diff < day) return `${Math.floor(diff / hour)} 小时前`
  if (diff < day * 7) return `${Math.floor(diff / day)} 天前`
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
}

function parseWeakPoints(raw) {
  if (Array.isArray(raw)) return raw
  if (!raw) return []
  try {
    return JSON.parse(raw)
  } catch {
    return String(raw)
      .split(/[，,；;\n]/)
      .map(item => item.trim())
      .filter(Boolean)
  }
}

function subjectProgressMeta(subject) {
  const progress = progresses.value.find(item => item.subject === subject)
  const subjectStats = stats.value.subject_stats?.[subject] || {}
  const total = Number(progress?.total_questions ?? subjectStats.total ?? 0) || 0
  const accuracy = Number(
    progress?.accuracy_rate != null
      ? progress.accuracy_rate * 100
      : subjectStats.accuracy ?? 0
  ) || 0
  const weakPoints = parseWeakPoints(progress?.weak_points)
  let status = 'unstarted'
  let masteryLabel = '推荐起步'
  let strength = 0.22
  if (total > 0) {
    if (accuracy >= 80) {
      status = 'strong'
      masteryLabel = '掌握较好'
      strength = 0.95
    } else if (accuracy >= 60) {
      status = 'building'
      masteryLabel = '持续巩固'
      strength = 0.72
    } else {
      status = 'weak'
      masteryLabel = '优先回补'
      strength = 0.46
    }
  }
  const summary = total > 0
    ? `已练 ${total} 题，当前正确率 ${accuracy.toFixed(1)}%`
    : '暂无做题记录，将使用系统推荐路线作为默认起点'
  return {
    subject,
    hasPractice: total > 0,
    total,
    accuracy,
    weakPoints,
    status,
    strength,
    masteryLabel,
    summary
  }
}

function specializationProgressMeta(subject, spec, index) {
  const meta = subjectProgressMeta(subject)
  const weakPool = meta.weakPoints.join(' ')
  const matchedWeak = spec?.name && weakPool.includes(spec.name)
  let status = meta.status
  let strength = Math.max(0.24, meta.strength - index * 0.05)
  let recommendation = '先理解知识结构，再做一轮专题练习，反馈会更明显。'
  let note = meta.summary
  if (!meta.hasPractice) {
    status = index < 2 ? 'building' : 'unstarted'
    strength = index < 2 ? 0.58 : 0.28
    recommendation = '你还没开始做题，建议先从这个专题入手建立第一轮感觉。'
    note = `暂无做题记录，建议优先从 ${spec.name} 开始`
  } else if (matchedWeak || meta.accuracy < 60) {
    status = 'weak'
    strength = Math.min(strength, 0.48)
    recommendation = `当前更适合优先补 ${spec.name}，做完一轮后再回来看知识图谱会更清晰。`
    note = `该专题建议优先回补，当前整体正确率 ${meta.accuracy.toFixed(1)}%`
  } else if (meta.accuracy >= 80 && index < 2) {
    status = 'strong'
    strength = Math.max(strength, 0.88)
    recommendation = `这个专题已经具备进阶空间，可以把练习难度逐步提高。`
    note = `已具备较好基础，可继续进阶训练`
  } else {
    status = 'building'
    recommendation = `这个专题适合继续保持练习频率，逐步把正确率往上推。`
    note = `处于稳定练习阶段，建议保持专题刷题节奏`
  }
  return { status, strength, recommendation, note }
}

function nodeStatusByIndex(meta, index) {
  if (!meta.hasPractice) return index < 2 ? 'building' : 'unstarted'
  if (meta.accuracy < 60) return index % 3 === 0 ? 'weak' : 'building'
  if (meta.accuracy >= 80) return index % 4 === 0 ? 'strong' : 'building'
  return 'building'
}

function nodeStrengthByIndex(meta, index) {
  const base = meta.hasPractice ? meta.strength : 0.34
  return Math.max(0.25, Math.min(0.98, base - (index % 4) * 0.06 + (meta.hasPractice ? 0.06 : 0)))
}

function topicProgressNote(meta, point) {
  if (!meta.hasPractice) return `还没开始做题，建议先用 ${point} 打开第一轮学习`
  if (meta.accuracy < 60) return `当前整体正确率偏低，建议优先围绕 ${point} 做一次回补`
  if (meta.accuracy >= 80) return `你在该科目已有较好基础，可以把 ${point} 往综合应用延伸`
  return `建议围绕 ${point} 保持练习，继续把正确率往上提`
}
</script>

<style scoped>
.graph-hero {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 22px;
  align-items: start;
}

.hero-copy h2 {
  margin: 14px 0 0;
  font-size: clamp(2rem, 1.6rem + 0.7vw, 3rem);
  line-height: 1.02;
  letter-spacing: -0.04em;
}

.hero-copy p {
  margin: 8px 0 0;
  color: var(--ink-soft);
  line-height: 1.8;
  max-width: 720px;
}

.hero-stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(110px, 1fr));
  gap: 10px;
}

.hero-stats div {
  padding: 16px;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.94), rgba(244, 248, 255, 0.84));
  border: 1px solid rgba(255, 255, 255, 0.72);
  border-radius: 22px;
  box-shadow: 0 18px 36px rgba(15, 23, 42, 0.05);
}

.hero-stats span,
.section-label,
.side-label {
  display: block;
  color: var(--ink-soft);
  font-size: 12px;
}

.hero-stats strong {
  display: block;
  margin-top: 6px;
  font-size: 24px;
  letter-spacing: -0.03em;
}

.course-strip {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 12px;
}

.course-chip {
  padding: 18px;
  text-align: left;
  cursor: pointer;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.92), rgba(245, 248, 255, 0.82));
  border: 1px solid rgba(255, 255, 255, 0.72);
  border-radius: 24px;
  box-shadow: 0 18px 34px rgba(15, 23, 42, 0.05);
  transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
}

.course-chip:hover,
.course-chip.active {
  border-color: rgba(91, 140, 255, 0.34);
  transform: translateY(-2px);
  box-shadow: 0 20px 40px rgba(15, 23, 42, 0.08);
}

.course-chip strong {
  display: block;
  font-size: 16px;
}

.course-chip span {
  display: block;
  margin-top: 8px;
  color: var(--brand-700);
  font-size: 13px;
}

.course-chip small {
  display: block;
  margin-top: 6px;
  color: var(--ink-soft);
  line-height: 1.7;
}

.graph-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 320px;
  gap: 18px;
}

.graph-stage {
  min-height: 620px;
}

.graph-side {
  display: grid;
  gap: 12px;
  align-content: start;
}

.side-card {
  padding: 18px;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.94), rgba(246, 249, 255, 0.82));
  border: 1px solid rgba(255, 255, 255, 0.72);
  border-radius: 24px;
  box-shadow: 0 18px 36px rgba(15, 23, 42, 0.05);
}

.side-card h3 {
  margin: 10px 0 8px;
  font-size: 18px;
}

.side-card p {
  margin: 0;
  color: var(--ink-soft);
  line-height: 1.8;
}

.mastery-panel {
  display: grid;
  gap: 12px;
  margin-top: 12px;
}

.mastery-head {
  display: grid;
  gap: 4px;
}

.mastery-head strong {
  font-size: 18px;
}

.mastery-head span {
  color: var(--ink-soft);
  line-height: 1.7;
}

.progress-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.progress-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 10px;
  border-radius: 999px;
  background: rgba(248, 250, 255, 0.86);
  border: 1px solid rgba(214, 221, 234, 0.62);
  font-size: 12px;
  color: var(--ink-soft);
}

.progress-pill i {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.side-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}

.clickable-tag {
  cursor: pointer;
}

.structure-list {
  display: grid;
  gap: 10px;
  margin-top: 12px;
}

.structure-item {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  align-items: center;
  padding: 12px;
  background: rgba(248, 250, 255, 0.82);
  border: 1px solid rgba(214, 221, 234, 0.56);
  border-radius: 18px;
}

.structure-item span {
  color: var(--ink-soft);
  font-size: 13px;
}

.structure-item strong {
  font-size: 18px;
}

.feedback-list {
  margin-bottom: 12px;
}

.feedback-summary {
  margin: 0;
  color: var(--ink-soft);
  line-height: 1.7;
}

.feedback-event-card {
  margin-top: 12px;
  padding: 14px;
  border-radius: 20px;
  background: linear-gradient(135deg, rgba(242, 247, 255, 0.96), rgba(247, 252, 248, 0.92));
  border: 1px solid rgba(176, 195, 226, 0.24);
}

.feedback-event-head {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  align-items: center;
}

.feedback-event-head span {
  font-size: 12px;
  color: var(--ink-soft);
}

.feedback-event-card strong {
  display: block;
  margin-top: 10px;
  font-size: 15px;
  color: var(--color-text);
}

.feedback-event-card p {
  margin-top: 6px;
}

.action-card {
  display: grid;
  gap: 10px;
}

.drawer-header {
  padding: 20px;
  margin-bottom: 18px;
  background: linear-gradient(135deg, rgba(240, 245, 255, 0.96), rgba(248, 250, 255, 0.88));
  border: 1px solid rgba(191, 219, 254, 0.82);
  border-radius: 24px;
}

.drawer-header h3 {
  margin: 12px 0 8px;
  font-size: 22px;
}

.progress-tag {
  margin-left: 8px;
}

.drawer-header p {
  margin: 0;
  color: var(--ink-default);
  line-height: 1.8;
}

.drawer-section {
  display: grid;
  gap: 10px;
  margin-bottom: 18px;
}

.insight-list {
  display: grid;
  gap: 12px;
}

.insight-card {
  padding: 16px;
  background: linear-gradient(180deg, rgba(250, 252, 255, 0.92), rgba(244, 247, 253, 0.82));
  border: 1px solid rgba(214, 221, 234, 0.62);
  border-radius: 20px;
}

.insight-card strong {
  display: block;
  font-size: 15px;
}

.insight-card p {
  margin: 8px 0 0;
  color: var(--ink-default);
  line-height: 1.8;
}

.feedback-card {
  display: grid;
  gap: 14px;
}

.feedback-metrics {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.feedback-metrics div {
  padding: 12px 14px;
  border-radius: 18px;
  background: rgba(241, 246, 255, 0.88);
  border: 1px solid rgba(168, 191, 232, 0.22);
}

.feedback-metrics span {
  display: block;
  font-size: 12px;
  color: var(--ink-soft);
}

.feedback-metrics strong {
  display: block;
  margin-top: 6px;
  font-size: 20px;
  color: var(--color-text);
}

.progress-note {
  margin-top: 12px;
}

.drawer-actions {
  display: flex;
  gap: 10px;
  margin-top: 6px;
}

@media (max-width: 1100px) {
  .graph-layout,
  .graph-hero {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .hero-stats,
  .drawer-actions {
    grid-template-columns: 1fr;
    flex-direction: column;
  }
}

.knowledge-graph-page { gap: 14px; }
.graph-toolbar {
  display: grid;
  grid-template-columns: minmax(220px, .72fr) minmax(0, 1.9fr);
  gap: 18px;
  align-items: center;
  padding: 15px 18px;
  border: 1px solid rgba(214, 221, 234, .78);
  border-radius: 20px;
  background: rgba(255, 255, 255, .84);
  box-shadow: 0 12px 28px rgba(62, 79, 107, .06);
}
.toolbar-title span { display: block; color: #263248; font-weight: 800; font-size: 17px; }
.toolbar-title small { display: block; margin-top: 5px; color: var(--ink-soft); line-height: 1.45; }
.toolbar-controls { display: flex; flex-wrap: wrap; gap: 10px 12px; align-items: end; min-width: 0; }
.toolbar-view-controls, .toolbar-action-controls { display: flex; flex: 0 0 auto; align-items: end; gap: 8px; }
.toolbar-filter-controls { display: grid; flex: 1 1 610px; grid-template-columns: minmax(130px, 1.25fr) minmax(120px, 1fr) minmax(110px, .9fr) minmax(110px, .9fr); gap: 9px; min-width: 0; }
.toolbar-controls label { display: grid; min-width: 0; gap: 5px; color: #758198; font-size: 11px; white-space: nowrap; }
.toolbar-controls label :deep(.el-select), .toolbar-controls label :deep(.el-input) { min-width: 0; width: 100%; }
.toolbar-controls .switch-control { display: flex; align-items: center; gap: 7px; min-height: 32px; padding-bottom: 1px; }
.toolbar-action-controls :deep(.el-button), .view-mode-switch { white-space: nowrap; }
.graph-workspace { display: grid; grid-template-columns: minmax(0, 1fr); min-height: 680px; }.graph-workspace.with-detail { grid-template-columns: minmax(0, 1fr) 340px; gap: 14px; }
.graph-stage { position: relative; min-width: 0; min-height: 680px; }.graph-stage :deep(.sphere-shell), .graph-stage :deep(.sphere-canvas) { min-height: 680px; height: 680px; }
.graph-load-hint { position: absolute; left: 18px; bottom: 18px; max-width: 430px; padding: 9px 12px; color: #60708a; font-size: 12px; line-height: 1.5; background: rgba(255,255,255,.76); border: 1px solid rgba(214,221,234,.8); border-radius: 12px; backdrop-filter: blur(10px); }
.node-detail-panel { max-height: 680px; overflow-y: auto; padding: 18px; border: 1px solid rgba(214, 221, 234, .78); border-radius: 20px; background: rgba(255,255,255,.9); box-shadow: 0 14px 32px rgba(62,79,107,.06); }
.detail-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; }.detail-heading h3 { margin: 5px 0 0; color: #29364b; font-size: 19px; }.node-description { margin: 10px 0; color: #617088; line-height: 1.65; }.detail-tags, .relation-block > div, .detail-links { display: flex; flex-wrap: wrap; gap: 7px; }.detail-block { padding: 13px 0; border-top: 1px solid #edf0f5; }.detail-block > span, .primary-action > span { display: block; margin-bottom: 6px; color: #7b8799; font-size: 12px; }.detail-block p { margin: 0; color: #54627a; font-size: 13px; line-height: 1.6; }.relation-block :deep(.el-tag) { cursor: pointer; }.relation-block i { color: #9ca6b5; font-size: 12px; font-style: normal; }.primary-action { display: grid; gap: 5px; margin-top: 8px; padding-top: 14px; border-top: 1px solid #edf0f5; }.primary-action :deep(.el-button) { width: 100%; }
@media (max-width: 1380px) { .graph-toolbar { grid-template-columns: 1fr; }.graph-workspace.with-detail { grid-template-columns: minmax(0, 1fr) 310px; } }
@media (max-width: 960px) { .graph-workspace.with-detail { grid-template-columns: 1fr; }.node-detail-panel { max-height: none; }.toolbar-filter-controls { flex-basis: 100%; grid-template-columns: repeat(2, minmax(0, 1fr)); order: 3; }.toolbar-action-controls { margin-left: auto; }.graph-stage, .graph-stage :deep(.sphere-shell), .graph-stage :deep(.sphere-canvas) { min-height: 580px; height: 580px; } }
@media (max-width: 620px) { .toolbar-view-controls, .toolbar-action-controls { flex-wrap: wrap; }.toolbar-action-controls { margin-left: 0; }.toolbar-filter-controls { grid-template-columns: 1fr; }.toolbar-action-controls :deep(.el-button) { flex: 1 1 auto; } }
</style>
