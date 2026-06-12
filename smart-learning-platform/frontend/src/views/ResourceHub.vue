<template>
  <div class="page-stack">
    <el-card>
      <div v-if="linkedHint" class="linked-banner">
        <el-tag type="primary" effect="plain">来自 AI 推荐</el-tag>
        <span>{{ linkedHint }}</span>
      </div>
      <div class="resource-hero">
        <div>
          <h2>AI 资源中心</h2>
          <p>按科目、难度和资源类型沉淀讲解、练习、代码案例与拓展阅读。</p>
        </div>

        <div class="resource-stats">
          <div>
            <span>资源总数</span>
            <strong>{{ resources.length }}</strong>
          </div>
          <div>
            <span>预计学习</span>
            <strong>{{ totalMinutes }}分钟</strong>
          </div>
          <div>
            <span>覆盖科目</span>
            <strong>{{ coveredSubjects }}</strong>
          </div>
        </div>
      </div>

      <div class="gen-panel">
        <el-select v-model="genType" placeholder="资源类型">
          <el-option
            v-for="item in resourceTypes"
            :key="item.value"
            :label="item.label"
            :value="item.value"
          />
        </el-select>
        <el-select v-model="genSubject" placeholder="科目" clearable>
          <el-option v-for="subject in subjects" :key="subject" :label="subject" :value="subject" />
        </el-select>
        <el-select v-model="genDifficulty" placeholder="难度">
          <el-option label="简单" value="easy" />
          <el-option label="中等" value="medium" />
          <el-option label="困难" value="hard" />
        </el-select>
        <el-input
          v-model="genTopic"
          placeholder="输入知识点/主题"
          clearable
          @keyup.enter="generate"
        />
        <el-button type="primary" @click="generate" :loading="generating" :disabled="!genTopic.trim()">
          <el-icon><MagicStick /></el-icon>
          生成资源
        </el-button>
      </div>
    </el-card>

    <el-card>
      <div class="filter-row">
        <el-radio-group v-model="filterType" size="small" @change="loadResources">
          <el-radio-button value="">全部</el-radio-button>
          <el-radio-button
            v-for="item in resourceTypes"
            :key="item.value"
            :value="item.value"
          >
            {{ item.short }}
          </el-radio-button>
        </el-radio-group>

        <div class="filter-controls">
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
            placeholder="搜索标题/主题/内容"
            clearable
            @keyup.enter="loadResources"
            @clear="loadResources"
          />
          <el-button @click="loadResources">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
        </div>
      </div>

      <div class="type-overview">
        <button
          v-for="item in typeOverview"
          :key="item.value"
          type="button"
          class="type-chip"
          :class="{ active: filterType === item.value }"
          @click="setType(item.value)"
        >
          <span>{{ item.label }}</span>
          <strong>{{ item.count }}</strong>
        </button>
      </div>
    </el-card>

    <section class="resource-grid" v-loading="loading">
      <article
        v-for="res in resources"
        :key="res.id"
        class="resource-card"
      >
        <div class="card-head">
          <el-tag :type="typeMeta(res.resource_type).tag" size="small" effect="plain">
            {{ typeMeta(res.resource_type).label }}
          </el-tag>
          <el-tag :type="diffMap[res.difficulty]" size="small" effect="plain">
            {{ diffText[res.difficulty] || res.difficulty }}
          </el-tag>
          <span>{{ formatTime(res.created_at) }}</span>
        </div>

        <h3>{{ res.title }}</h3>
        <div class="card-subtitle">
          <span>{{ res.subject || '综合' }}</span>
          <span v-if="res.topic">{{ res.topic }}</span>
        </div>

        <div class="card-content-preview">
          <div v-if="res.resource_type === 'mind_map'" class="visual-preview">
            <el-icon><Share /></el-icon>
            <span>思维导图资源</span>
          </div>
          <pre v-else-if="res.resource_type === 'code_example'">{{ res.content_preview }}</pre>
          <p v-else>{{ res.content_preview || '暂无内容预览' }}</p>
        </div>

        <div class="card-tags">
          <el-tag
            v-for="tag in (res.tags || []).slice(0, 4)"
            :key="tag"
            size="small"
            effect="plain"
            type="info"
          >
            {{ tag }}
          </el-tag>
        </div>

        <div class="card-actions">
          <span><el-icon><Timer /></el-icon>{{ res.estimated_minutes || 5 }}分钟</span>
          <el-button text type="primary" @click="showDetail(res)">
            查看详情
          </el-button>
        </div>
      </article>

      <el-empty v-if="resources.length === 0 && !loading" description="暂无资源，试试生成一些吧" />
    </section>

    <el-dialog v-model="detailVisible" :title="selectedResource?.title" width="760px" top="6vh" destroy-on-close>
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
          <el-button size="small" @click="copyContent">
            <el-icon><DocumentCopy /></el-icon>
            复制内容
          </el-button>
          <el-button size="small" @click="downloadContent">
            <el-icon><Download /></el-icon>
            下载 Markdown
          </el-button>
        </div>

        <div v-if="selectedResource.resource_type === 'mind_map' && fullContent" class="mermaid-render">
          <pre class="mermaid-code">{{ fullContent }}</pre>
        </div>

        <div v-else-if="selectedResource.resource_type === 'code_example' && fullContent" class="code-render">
          <pre><code>{{ fullContent }}</code></pre>
        </div>

        <div v-else-if="fullContent" class="markdown-body" v-html="renderMarkdown(fullContent)"></div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import api from '../api'

const route = useRoute()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const resources = ref([])
const subjects = ref([])
const loading = ref(false)
const generating = ref(false)
const filterType = ref('')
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

const resourceTypes = [
  { value: 'lecture_doc', label: '讲解文档', short: '文档', tag: 'primary' },
  { value: 'mind_map', label: '思维导图', short: '导图', tag: 'success' },
  { value: 'practice_questions', label: '练习题目', short: '题目', tag: 'warning' },
  { value: 'code_example', label: '代码案例', short: '代码', tag: 'danger' },
  { value: 'reading_material', label: '拓展阅读', short: '阅读', tag: 'info' }
]
const diffMap = { easy: 'success', medium: 'warning', hard: 'danger' }
const diffText = { easy: '简单', medium: '中等', hard: '困难' }

const totalMinutes = computed(() => resources.value.reduce((sum, item) => sum + Number(item.estimated_minutes || 0), 0))
const coveredSubjects = computed(() => new Set(resources.value.map(item => item.subject || '综合')).size)
const typeOverview = computed(() => resourceTypes.map(item => ({
  ...item,
  count: resources.value.filter(resource => resource.resource_type === item.value).length
})))
const linkedHint = computed(() => {
  if (route.query.source !== 'recommendation') return ''
  const subject = route.query.subject || genSubject.value || '当前科目'
  const topic = route.query.topic ? `，已预填主题「${route.query.topic}」` : ''
  return `当前资源面板已按 ${subject} 的推荐结果联动${topic}。`
})

onMounted(async () => {
  if (typeof route.query.subject === 'string' && route.query.subject) {
    genSubject.value = route.query.subject
    filterSubject.value = route.query.subject
  }
  if (typeof route.query.topic === 'string' && route.query.topic) {
    genTopic.value = route.query.topic
    keyword.value = route.query.topic
  }
  if (typeof route.query.type === 'string' && route.query.type) {
    genType.value = route.query.type
    filterType.value = route.query.type
  }
  await Promise.all([loadSubjects(), loadResources()])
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
    if (filterSubject.value) params.subject = filterSubject.value
    if (filterDifficulty.value) params.difficulty = filterDifficulty.value
    if (keyword.value.trim()) params.keyword = keyword.value.trim()
    const data = await api.getUserResources(user.value.id, params)
    resources.value = data.resources || []
  } catch {} finally {
    loading.value = false
  }
}

async function generate() {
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
      subject: genSubject.value
    })
    ElMessage.success(`${typeMeta(genType.value).label}已生成！`)
    genTopic.value = ''
    await loadResources()
  } catch (e) {
    ElMessage.error('生成失败')
  } finally {
    generating.value = false
  }
}

async function showDetail(res) {
  selectedResource.value = res
  detailVisible.value = true
  fullContent.value = ''

  try {
    const detail = await api.getResourceDetail(res.id, user.value.id)
    selectedResource.value = { ...res, ...detail }
    fullContent.value = detail.content || '(暂无内容)'
  } catch (e) {
    fullContent.value = res.content_preview || '(暂无内容)'
  }
}

function typeMeta(type) {
  return resourceTypes.find(item => item.value === type) || { label: type, tag: 'info' }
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

function formatTime(dateStr) {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleDateString('zh-CN')
}
</script>

<style scoped>
.linked-banner {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 14px;
  padding: 12px 14px;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  border-radius: var(--radius);
  color: #1d4ed8;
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
  font-size: 22px;
}

.resource-hero p {
  margin: 6px 0 0;
  color: var(--color-muted);
  line-height: 1.7;
}

.resource-stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(96px, 1fr));
  gap: 10px;
}

.resource-stats div,
.type-chip {
  padding: 12px;
  background: #f9fafb;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
}

.resource-stats span,
.type-chip span {
  display: block;
  color: var(--color-muted);
  font-size: 12px;
}

.resource-stats strong,
.type-chip strong {
  display: block;
  margin-top: 5px;
  color: var(--color-text);
  font-size: 20px;
}

.gen-panel,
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
  transition: border-color 0.2s ease, background 0.2s ease;
}

.type-chip:hover,
.type-chip.active {
  border-color: var(--color-primary);
  background: var(--color-primary-soft);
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
  padding: 18px;
  background: #ffffff;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  box-shadow: var(--shadow-soft);
  transition: transform 0.2s, box-shadow 0.2s;
}

.resource-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 10px 26px rgba(15, 23, 42, 0.1);
}

.card-head {
  display: flex;
  align-items: center;
  gap: 8px;
}

.card-head span:last-child {
  margin-left: auto;
  color: var(--color-muted);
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
  color: var(--color-muted);
  font-size: 13px;
}

.card-content-preview {
  min-height: 110px;
  max-height: 130px;
  padding: 12px;
  overflow: hidden;
  background: #f9fafb;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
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

.card-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: auto;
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

.mermaid-render, .code-render { margin-top: 16px; }
.mermaid-code {
  background: #f8f9fa; padding: 20px; border-radius: 8px;
  font-family: monospace; font-size: 14px; white-space: pre-wrap;
  line-height: 1.6;
}
.code-render pre {
  background: #1e1e2e; color: #cdd6f4; padding: 20px;
  border-radius: 8px; overflow-x: auto;
  font-family: 'Fira Code', monospace; font-size: 13px; line-height: 1.7;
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
  .resource-grid { grid-template-columns: 1fr; }
  .resource-stats { grid-template-columns: 1fr; }
  .gen-panel,
  .filter-row,
  .filter-controls {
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
