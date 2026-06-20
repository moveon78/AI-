<template>
  <div class="page-stack import-page">
    <section class="tool-hero section-card">
      <div class="tool-hero-copy">
        <div class="hero-label">学习工具中心</div>
        <h2>导入课程资料、构建知识库并快速检索学习内容</h2>
        <p>把资料导入、题目维护、模板查看和知识检索都放在同一处完成，不打断当前学习主线。</p>
      </div>
      <div class="tool-hero-actions">
        <button type="button" class="hero-action primary" @click="setActiveTab('material')">
          导入资料
        </button>
        <button type="button" class="hero-action secondary" @click="scrollToSection('knowledge-search')">
          搜索知识
        </button>
      </div>
      <div class="hero-orb hero-orb-large"></div>
      <div class="hero-orb hero-orb-small"></div>
    </section>

    <section class="quick-card-grid">
      <button
        v-for="card in quickCards"
        :key="card.key"
        type="button"
        class="quick-card section-card"
        @click="handleQuickCard(card.key)"
      >
        <div class="quick-card-icon" :class="card.tone">{{ card.abbr }}</div>
        <p>{{ card.label }}</p>
        <span>{{ card.desc }}</span>
      </button>
    </section>

    <section class="stats-grid">
      <article v-for="item in statsCards" :key="item.label" class="stats-card section-card">
        <div class="stats-card-icon" :class="item.tone">{{ item.abbr }}</div>
        <div>
          <span>{{ item.label }}</span>
          <strong>{{ item.value }}</strong>
        </div>
      </article>
    </section>

    <section class="workspace-shell">
      <div class="workspace-panel section-card">
        <div class="workspace-head">
          <div>
            <h3>{{ currentMode.title }}</h3>
            <p>{{ currentMode.desc }}</p>
          </div>
          <div class="workspace-tab-row">
            <button
              v-for="tab in importModes"
              :key="tab.value"
              type="button"
              class="workspace-tab"
              :class="{ active: activeTab === tab.value }"
              @click="setActiveTab(tab.value)"
            >
              {{ tab.label }}
            </button>
          </div>
        </div>

        <div v-if="activeTab === 'material'" class="workspace-body">
          <el-form label-position="top" class="import-form-stack">
            <el-form-item label="课程科目 *">
              <el-select v-model="materialForm.subject" filterable allow-create placeholder="例如：人工智能导论">
                <el-option v-for="s in allSubjects" :key="s" :label="s" :value="s" />
              </el-select>
            </el-form-item>
            <el-form-item label="资料标题">
              <el-input v-model="materialForm.title" placeholder="不填则使用文件名" />
            </el-form-item>
            <el-form-item label="来源链接 / 资料出处">
              <el-input v-model="materialForm.sourceUrl" placeholder="可选，用于文档说明和引用追溯" />
            </el-form-item>
            <el-upload
              ref="materialUpload"
              drag
              class="tool-upload"
              :auto-upload="false"
              :limit="1"
              accept=".md,.markdown,.txt,.pdf"
              :on-change="handleMaterialFileChange"
              :on-remove="() => { materialFile = null }"
            >
              <div class="upload-shell">
                <div class="upload-mark">导</div>
                <div class="upload-text">
                  <p>拖拽文件到这里，或点击上传</p>
                  <p class="upload-hint">支持 PDF、Markdown、TXT，系统会自动切分知识片段</p>
                </div>
              </div>
            </el-upload>
            <div class="workspace-actions">
              <button
                type="button"
                class="hero-action primary stretch"
                @click="doMaterialImport"
                :disabled="!materialFile || !materialForm.subject || materialImporting"
              >
                {{ materialImporting ? '导入中...' : '开始导入' }}
              </button>
              <button type="button" class="hero-action secondary stretch" @click="loadMaterials">
                刷新资料
              </button>
            </div>
          </el-form>
        </div>

        <div v-else-if="activeTab === 'file'" class="workspace-body">
          <el-upload
            ref="fileUpload"
            drag
            class="tool-upload"
            :auto-upload="false"
            :limit="1"
            accept=".json,.csv"
            :on-change="handleFileChange"
            :on-remove="() => { selectedFile = null; previewData = [] }"
          >
            <div class="upload-shell">
              <div class="upload-mark">题</div>
              <div class="upload-text">
                <p>将题目文件拖到这里，或点击上传</p>
                <p class="upload-hint">支持 JSON 与 CSV，单次最多 500 道题</p>
              </div>
            </div>
          </el-upload>

          <div v-if="previewData.length > 0" class="preview-shell">
            <div class="preview-banner">
              <span>{{ selectedFile?.name }} · 预览 {{ previewData.length }} 道题</span>
              <button type="button" class="hero-action primary" @click="doFileImport" :disabled="importing">
                {{ importing ? '导入中...' : '确认导入' }}
              </button>
            </div>
            <el-table :data="previewData.slice(0, 10)" stripe size="small" max-height="300">
              <el-table-column prop="title" label="标题" show-overflow-tooltip />
              <el-table-column prop="subject" label="科目" width="90" />
              <el-table-column prop="difficulty" label="难度" width="80">
                <template #default="{ row }">
                  <el-tag :type="diffTag(row.difficulty)" size="small">{{ diffText[row.difficulty] }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="question_type" label="题型" width="110" />
            </el-table>
          </div>
        </div>

        <div v-else-if="activeTab === 'json'" class="workspace-body">
          <div class="editor-toolbar">
            <span>粘贴 JSON 格式的题目数据</span>
            <div class="editor-actions">
              <button type="button" class="hero-action secondary compact" @click="loadTemplateToEditor">加载模板</button>
              <button type="button" class="hero-action primary compact" @click="doJsonImport" :disabled="importing">
                {{ importing ? '导入中...' : '导入' }}
              </button>
            </div>
          </div>
          <el-input
            v-model="jsonText"
            type="textarea"
            :rows="14"
            placeholder='[{"title":"题目标题","content":"题目内容","question_type":"single_choice","difficulty":"medium","subject":"科目","options":["A.选项","B.选项","C.选项","D.选项"],"correct_answer":"B","explanation":"解析"}]'
            class="json-textarea"
          />
          <div v-if="jsonParseError" class="parse-error">{{ jsonParseError }}</div>
          <div v-else-if="jsonText.trim()" class="parse-success">已识别 {{ jsonQuestionCount }} 道有效题目</div>
        </div>

        <div v-else-if="activeTab === 'manual'" class="workspace-body">
          <el-form :model="manualForm" label-position="top" class="manual-form-grid">
            <div class="manual-grid two">
              <el-form-item label="题目标题 *">
                <el-input v-model="manualForm.title" placeholder="如：Python基础：列表操作" />
              </el-form-item>
              <el-form-item label="科目 *">
                <el-select v-model="manualForm.subject" placeholder="选择/输入科目" filterable allow-create>
                  <el-option v-for="s in allSubjects" :key="s" :label="s" :value="s" />
                </el-select>
              </el-form-item>
            </div>
            <div class="manual-grid two">
              <el-form-item label="难度 *">
                <el-select v-model="manualForm.difficulty">
                  <el-option label="简单 (easy)" value="easy" />
                  <el-option label="中等 (medium)" value="medium" />
                  <el-option label="困难 (hard)" value="hard" />
                </el-select>
              </el-form-item>
              <el-form-item label="题型 *">
                <el-select v-model="manualForm.question_type">
                  <el-option label="单选题" value="single_choice" />
                  <el-option label="多选题" value="multiple_choice" />
                  <el-option label="填空题" value="fill_blank" />
                  <el-option label="简答题" value="essay" />
                </el-select>
              </el-form-item>
            </div>
            <el-form-item label="题目内容 *">
              <el-input v-model="manualForm.content" type="textarea" :rows="3" placeholder="输入完整的题目内容..." />
            </el-form-item>
            <el-form-item label="正确答案 *">
              <el-input v-model="manualForm.correct_answer" placeholder="单选填字母(如B)，多选用逗号分隔(如A,C)，填空填答案" />
            </el-form-item>
            <el-form-item label="选项（选择题必填，每行一个）">
              <el-input v-model="manualForm.optionsRaw" type="textarea" :rows="2" placeholder="A. 选项一&#10;B. 选项二&#10;C. 选项三&#10;D. 选项四" />
            </el-form-item>
            <el-form-item label="答案解析">
              <el-input v-model="manualForm.explanation" type="textarea" :rows="2" placeholder="可选，填写答案解析..." />
            </el-form-item>
            <div class="workspace-actions">
              <button type="button" class="hero-action primary stretch" @click="addManualQuestion" :disabled="!validateManual">
                添加到待导入列表
              </button>
              <button
                v-if="pendingQuestions.length > 0"
                type="button"
                class="hero-action secondary stretch"
                @click="doBatchImport"
              >
                {{ importing ? '导入中...' : `批量导入 ${pendingQuestions.length} 题` }}
              </button>
            </div>
            <div v-if="pendingQuestions.length > 0" class="preview-shell">
              <div class="preview-banner">
                <span>待导入列表 · {{ pendingQuestions.length }} 题</span>
                <button type="button" class="hero-action secondary compact" @click="pendingQuestions = []">清空列表</button>
              </div>
              <el-table :data="pendingQuestions" stripe size="small" max-height="280">
                <el-table-column prop="title" label="标题" show-overflow-tooltip />
                <el-table-column prop="subject" label="科目" width="90" />
                <el-table-column prop="difficulty" label="难度" width="80">
                  <template #default="{ row }">
                    <el-tag :type="diffTag(row.difficulty)" size="small">{{ diffText[row.difficulty] }}</el-tag>
                  </template>
                </el-table-column>
                <el-table-column label="操作" width="70" fixed="right">
                  <template #default="{ $index }">
                    <el-button text type="danger" size="small" @click="pendingQuestions.splice($index, 1)">删除</el-button>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </el-form>
        </div>

        <div v-else class="workspace-body template-mode">
          <div class="template-grid">
            <div class="template-card">
              <h4>导入字段说明</h4>
              <el-descriptions :column="1" border size="small" class="field-desc">
                <el-descriptions-item label="title"><code>题目标题</code> 必填，最长200字</el-descriptions-item>
                <el-descriptions-item label="content"><code>题目内容</code> 必填</el-descriptions-item>
                <el-descriptions-item label="question_type"><code>题型</code> single_choice / multiple_choice / fill_blank / essay</el-descriptions-item>
                <el-descriptions-item label="difficulty"><code>难度</code> easy / medium / hard</el-descriptions-item>
                <el-descriptions-item label="subject"><code>科目</code> 必填，如 Python、数学、英语</el-descriptions-item>
                <el-descriptions-item label="options"><code>选项</code> 数组格式 ["A.xxx","B.xxx","C.xxx","D.xxx"]，填空题可不填</el-descriptions-item>
                <el-descriptions-item label="correct_answer"><code>正确答案</code> 必填</el-descriptions-item>
                <el-descriptions-item label="explanation"><code>解析</code> 可选</el-descriptions-item>
              </el-descriptions>
            </div>
            <div class="template-card">
              <h4>JSON 示例</h4>
              <pre class="code-block">{{ templateExample }}</pre>
              <h4>CSV 表头示例</h4>
              <pre class="code-block">title,content,question_type,difficulty,subject,options,correct_answer,explanation
Python基础,以下哪个方法可以在列表末尾添加元素？,single_choice,easy,Python,"A.insert();B.append();C.extend();D.add()",B,append()</pre>
              <div class="workspace-actions template-actions">
                <button type="button" class="hero-action primary stretch" @click="downloadTemplate('json')">下载 JSON 模板</button>
                <button type="button" class="hero-action secondary stretch" @click="downloadTemplate('csv')">下载 CSV 模板</button>
              </div>
            </div>
          </div>
        </div>
      </div>

      <aside class="workspace-side section-card">
        <div class="side-head">
          <h3>已导入资料</h3>
          <button type="button" class="inline-link" @click="loadMaterials">查看最新</button>
        </div>

        <div v-if="materials.length === 0 && !loadingMaterials" class="side-empty">
          暂无课程资料
        </div>
        <div v-else class="side-list" v-loading="loadingMaterials">
          <article v-for="item in recentMaterials" :key="item.id" class="side-item">
            <div class="side-item-icon">文</div>
            <div class="side-item-copy">
              <p>{{ item.title }}</p>
              <div class="side-item-meta">
                <span>{{ formatRelativeMaterialTime(item.created_at) }}</span>
                <span v-if="item.chunk_count">{{ item.chunk_count }} 片段</span>
                <span>{{ item.subject }}</span>
              </div>
            </div>
            <el-tag size="small" effect="plain">{{ item.source_type }}</el-tag>
          </article>
        </div>
      </aside>
    </section>

    <section id="knowledge-search" class="search-shell section-card">
      <div class="search-head">
        <div class="search-head-icon">AI</div>
        <div>
          <h3>AI 知识检索</h3>
          <p>用自然语言提问，从知识库中精准召回内容，再继续讲解或生成配套资源。</p>
        </div>
      </div>

      <div class="search-input-row">
        <div class="search-input-wrap">
          <el-select v-model="knowledgeSearch.subject" placeholder="科目（可选）" clearable>
            <el-option v-for="s in allSubjects" :key="s" :label="s" :value="s" />
          </el-select>
          <el-input
            v-model="knowledgeSearch.query"
            placeholder="例如：递归终止条件、Huffman 编码、洛必达法则、氧化还原"
            @keyup.enter="runKnowledgeSearch"
            clearable
          />
        </div>
        <button
          type="button"
          class="hero-action primary"
          @click="runKnowledgeSearch"
          :disabled="!knowledgeSearch.query.trim() || searchingKnowledge"
        >
          {{ searchingKnowledge ? '检索中...' : '搜索' }}
        </button>
      </div>

      <div v-if="knowledgeResults.length" class="search-result-list">
        <article v-for="item in knowledgeResults" :key="item.chunk_id" class="search-result-card">
          <div class="search-result-top">
            <div>
              <div class="result-chip-row">
                <span class="result-chip">{{ item.subject }}</span>
                <span class="result-source">{{ item.title }}</span>
              </div>
              <p>{{ item.chapter || '未分章' }}</p>
            </div>
            <div class="result-actions">
              <button type="button" class="mini-link" @click="openTutorWithChunk(item)">去 AI 辅导</button>
              <button type="button" class="mini-link" @click="openResourceWithChunk(item)">生成配套资源</button>
            </div>
          </div>
          <div class="chunk-text">{{ item.content }}</div>
          <div class="tag-wrap">
            <span v-for="kw in item.keywords" :key="kw" class="keyword-pill">{{ kw }}</span>
          </div>
        </article>
      </div>
      <div v-else-if="knowledgeSearched && !searchingKnowledge" class="side-empty">
        没有检索到匹配片段，换个关键词再试试
      </div>
      <div v-else class="search-suggestions">
        <button
          v-for="q in searchSuggestions"
          :key="q"
          type="button"
          class="suggestion-pill"
          @click="applySuggestion(q)"
        >
          {{ q }}
        </button>
      </div>
    </section>

    <section id="history" class="history-shell section-card">
      <div class="history-head">
        <div>
          <h3>导入历史</h3>
          <p>查看所有资料与题目导入记录，快速确认来源、状态与导入结果。</p>
        </div>
        <button type="button" class="inline-link" @click="loadHistory">全部记录</button>
      </div>

      <div class="history-table-wrap">
        <table v-if="importHistory.length" class="history-table">
          <thead>
            <tr>
              <th>资料名称</th>
              <th>导入时间</th>
              <th>状态</th>
              <th class="align-right">导入结果</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="record in importHistory" :key="record.id">
              <td>
                <div class="history-name-cell">
                  <div class="history-file-icon">档</div>
                  <div>
                    <strong>{{ record.file_name || 'JSON批量导入' }}</strong>
                    <p>{{ historySourceLabel(record.source) }}</p>
                  </div>
                </div>
              </td>
              <td>{{ formatTime(record.created_at) }}</td>
              <td>
                <span class="history-status" :class="record.status === 'completed' ? 'ok' : 'warn'">
                  {{ record.status === 'completed' ? '完成' : '处理中/失败' }}
                </span>
              </td>
              <td class="align-right">
                <span class="history-count">
                  {{ record.success_count }}/{{ record.total_count }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
        <div v-else-if="!loadingHistory" class="side-empty">暂无导入记录</div>
      </div>
    </section>

    <el-dialog v-model="materialDetailVisible" :title="selectedMaterial?.title" width="820px" top="6vh">
      <div v-if="selectedMaterial" class="material-detail">
        <div class="tag-wrap detail-tags">
          <el-tag v-for="chapter in (selectedMaterial.chapters || []).slice(0, 12)" :key="chapter.title" effect="plain">
            {{ chapter.title }}
          </el-tag>
        </div>
        <el-collapse>
          <el-collapse-item
            v-for="chunk in (selectedMaterial.chunks || []).slice(0, 20)"
            :key="chunk.id"
            :title="`${chunk.chunk_index + 1}. ${chunk.chapter_title || '全文'}`"
          >
            <p class="chunk-text">{{ chunk.content }}</p>
            <div class="tag-wrap">
              <el-tag v-for="kw in chunk.keywords" :key="kw" size="small" type="info" effect="plain">{{ kw }}</el-tag>
            </div>
          </el-collapse-item>
        </el-collapse>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'

const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const activeTab = ref('material')
const totalQuestions = ref(0)
const importing = ref(false)
const loadingHistory = ref(false)
const materialImporting = ref(false)
const loadingMaterials = ref(false)
const searchingKnowledge = ref(false)
const knowledgeSearched = ref(false)

const selectedFile = ref(null)
const previewData = ref([])
const materialFile = ref(null)
const materialForm = ref({ subject: '', title: '', sourceUrl: '' })
const materials = ref([])
const materialDetailVisible = ref(false)
const selectedMaterial = ref(null)
const knowledgeResults = ref([])
const knowledgeSearch = ref({ subject: '', query: '' })

const jsonText = ref('')
const jsonParseError = ref('')
const jsonQuestionCount = computed(() => {
  if (!jsonText.value.trim()) return 0
  try {
    const data = JSON.parse(jsonText.value)
    return Array.isArray(data) ? data.length : (Array.isArray(data.questions) ? data.questions.length : 0)
  } catch {
    return 0
  }
})

const manualForm = ref({
  title: '', content: '', question_type: 'single_choice',
  difficulty: 'medium', subject: '', correct_answer: '',
  optionsRaw: '', explanation: ''
})
const pendingQuestions = ref([])
const allSubjects = ref([])
const importHistory = ref([])

const totalChunks = computed(() => materials.value.reduce((sum, item) => sum + Number(item.chunk_count || 0), 0))
const materialSubjectCount = computed(() => new Set(materials.value.map(item => item.subject).filter(Boolean)).size)
const latestMaterialTime = computed(() => {
  if (!materials.value.length) return '暂无'
  return formatDateOnly(materials.value[0].created_at)
})
const recentMaterials = computed(() => materials.value.slice(0, 4))
const importModes = [
  { value: 'material', label: '导入资料', title: '资料导入', desc: '上传 PDF、Markdown、TXT 等课程资料并自动切分知识片段。' },
  { value: 'file', label: '题目文件', title: '题目文件导入', desc: '批量上传 JSON 或 CSV 题目文件，快速预览后再确认入库。' },
  { value: 'json', label: '粘贴 JSON', title: 'JSON 题目导入', desc: '直接粘贴结构化题目数据，适合脚本生成或批量搬运。' },
  { value: 'manual', label: '手动添加', title: '手动录入题目', desc: '逐题补录题库内容，支持先缓存到待导入列表再统一提交。' },
  { value: 'template', label: '查看模板', title: '导入模板与格式说明', desc: '核对字段要求、下载模板并按标准格式整理题目数据。' }
]
const currentMode = computed(() => importModes.find(item => item.value === activeTab.value) || importModes[0])
const quickCards = computed(() => ([
  { key: 'material', abbr: '导', label: '导入资料', desc: '上传 PDF、Word、Markdown 等格式', tone: 'tone-blue' },
  { key: 'search', abbr: '搜', label: '知识检索', desc: '用自然语言搜索知识片段', tone: 'tone-violet' },
  { key: 'template', abbr: '模', label: '模板库', desc: '查看题目 JSON 与 CSV 模板', tone: 'tone-green' },
  { key: 'history', abbr: '历', label: '导入历史', desc: '查看所有历史导入记录', tone: 'tone-amber' }
]))
const statsCards = computed(() => ([
  { abbr: '资', label: '课程资料', value: `${materials.value.length} 份`, tone: 'tone-blue' },
  { abbr: '片', label: '知识片段', value: `${totalChunks.value} 条`, tone: 'tone-violet' },
  { abbr: '科', label: '覆盖科目', value: `${materialSubjectCount.value} 门`, tone: 'tone-green' },
  { abbr: '库', label: '当前题库', value: `${totalQuestions.value} 题`, tone: 'tone-amber' }
]))
const searchSuggestions = [
  '什么是矩阵的特征值？',
  'TCP 三次握手流程',
  '有机化学反应机理总结',
  '英语阅读技巧'
]

const diffTag = (d) => ({ easy: 'success', medium: 'warning', hard: 'danger' }[d] || 'info')
const diffText = { easy: '简单', medium: '中等', hard: '困难' }

const templateExample = '{\n  "questions": [\n    {\n      "title": "Python：变量命名",\n      "content": "以下哪个是合法的变量名？",\n      "question_type": "single_choice",\n      "difficulty": "easy",\n      "subject": "Python",\n      "options": ["A. 2name", "B. _name", "C. class", "D. my-name"],\n      "correct_answer": "B",\n      "explanation": "变量名可以下划线开头但不能以数字开头"\n    }\n  ]\n}'

const validateManual = computed(() =>
  manualForm.value.title && manualForm.value.content &&
  manualForm.value.subject && manualForm.value.correct_answer
)

onMounted(async () => {
  await Promise.all([loadTotalQuestions(), loadSubjects(), loadHistory(), loadMaterials()])
})

async function loadTotalQuestions() {
  try {
    const allRes = await fetch('/api/questions?skip=0&limit=999')
    if (allRes.ok) {
      const data = await allRes.json()
      totalQuestions.value = Array.isArray(data) ? data.length : 0
    }
  } catch {}
}

async function loadSubjects() {
  try {
    const data = await api.getSubjects()
    allSubjects.value = data.subjects || []
    if (!materialForm.value.subject && allSubjects.value.length) materialForm.value.subject = allSubjects.value[0]
  } catch {}
}

async function loadMaterials() {
  loadingMaterials.value = true
  try {
    const data = await api.getMaterials(user.value.id)
    materials.value = data.materials || []
  } catch {} finally {
    loadingMaterials.value = false
  }
}

function handleMaterialFileChange(uploadFile) {
  materialFile.value = uploadFile.raw
  if (!materialForm.value.title) {
    materialForm.value.title = uploadFile.name.replace(/\.(md|markdown|txt|pdf)$/i, '')
  }
}

async function doMaterialImport() {
  if (!materialFile.value || !materialForm.value.subject) return
  materialImporting.value = true
  try {
    const result = await api.importMaterial(
      materialFile.value,
      user.value.id,
      materialForm.value.subject,
      materialForm.value.title,
      materialForm.value.sourceUrl
    )
    ElMessage.success(result.message || '课程资料已导入')
    materialFile.value = null
    materialForm.value.title = ''
    materialForm.value.sourceUrl = ''
    await Promise.all([loadMaterials(), loadHistory()])
  } catch {
    ElMessage.error('课程资料导入失败')
  } finally {
    materialImporting.value = false
  }
}

async function showMaterialDetail(item) {
  try {
    const detail = await api.getMaterialDetail(item.id, user.value.id)
    selectedMaterial.value = detail
    materialDetailVisible.value = true
  } catch {
    ElMessage.error('资料详情加载失败')
  }
}

async function removeMaterial(item) {
  try {
    await api.deleteMaterial(item.id, user.value.id)
    ElMessage.success('课程资料已删除')
    await loadMaterials()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '删除失败')
  }
}

async function runKnowledgeSearch() {
  if (!knowledgeSearch.value.query.trim()) return
  searchingKnowledge.value = true
  knowledgeSearched.value = true
  try {
    const data = await api.searchKnowledge({
      user_id: user.value.id,
      q: knowledgeSearch.value.query.trim(),
      subject: knowledgeSearch.value.subject || undefined,
      limit: 8
    })
    knowledgeResults.value = data.results || []
  } catch {
    knowledgeResults.value = []
    ElMessage.error('知识检索失败')
  } finally {
    searchingKnowledge.value = false
  }
}

function openTutorWithMaterial(item) {
  router.push({
    path: '/tutor',
    query: {
      source: 'material',
      subject: item.subject || '',
      context: `我想围绕课程资料《${item.title}》继续学习，请结合相关知识片段给我讲解。`
    }
  })
}

function openTutorWithChunk(item) {
  router.push({
    path: '/tutor',
    query: {
      source: 'knowledge-search',
      subject: item.subject || '',
      context: `请基于以下课程资料片段继续讲解：${item.title} / ${item.chapter || '未分章'}\n${item.content}`,
      prompt: `请先解释这个知识点，再告诉我容易错在哪里：${knowledgeSearch.value.query.trim()}`
    }
  })
}

function openResourceWithChunk(item) {
  router.push({
    path: '/resources',
    query: {
      source: 'knowledge-search',
      subject: item.subject || '',
      topic: knowledgeSearch.value.query.trim() || item.chapter || item.title,
      type: 'lecture_doc'
    }
  })
}

async function loadHistory() {
  loadingHistory.value = true
  try {
    const data = await api.getImportHistory(user.value.id)
    importHistory.value = data.records || []
  } catch {} finally {
    loadingHistory.value = false
  }
}

function handleFileChange(uploadFile) {
  selectedFile.value = uploadFile
  const reader = new FileReader()
  reader.onload = (e) => {
    const text = e.target.result
    try {
      const data = JSON.parse(text)
      previewData.value = Array.isArray(data) ? data : (data.questions || [])
      if (previewData.value.length === 0) ElMessage.warning('文件中没有有效的题目数据')
    } catch {
      const lines = text.split('\n').filter((l) => l.trim())
      ElMessage.info('CSV文件已加载，约 ' + (lines.length - 1) + ' 条数据（点击确认导入）')
      previewData.value = lines.slice(1, 11).map(function(line, i) {
        return {
          title: line.split(',')[0] || ('第' + (i + 1) + '题'),
          subject: '未知',
          difficulty: 'medium',
          question_type: 'unknown'
        }
      })
    }
  }
  reader.readAsText(uploadFile.raw)
}

async function doFileImport() {
  if (!selectedFile.value) return
  importing.value = true
  try {
    const formData = new FormData()
    formData.append('file', selectedFile.value.raw)
    formData.append('user_id', user.value.id)
    const res = await fetch('/api/import/file', { method: 'POST', body: formData })
    const result = await res.json()
    if (res.ok) {
      ElMessage.success(result.message)
      selectedFile.value = null
      previewData.value = []
      await Promise.all([loadTotalQuestions(), loadHistory()])
    } else {
      ElMessage.error(result.detail || '导入失败')
    }
  } catch (e) {
    ElMessage.error('导入失败: ' + e.message)
  } finally {
    importing.value = false
  }
}

function loadTemplateToEditor() {
  jsonText.value = templateExample
}

function setActiveTab(tab) {
  activeTab.value = tab
}

function handleQuickCard(key) {
  if (key === 'search') {
    scrollToSection('knowledge-search')
    return
  }
  if (key === 'history') {
    scrollToSection('history')
    return
  }
  setActiveTab(key)
}

function scrollToSection(id) {
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function applySuggestion(value) {
  knowledgeSearch.value.query = value
  knowledgeSearched.value = false
}

async function doJsonImport() {
  if (!jsonText.value.trim()) { ElMessage.warning('请输入JSON数据'); return }
  let questions = []
  try {
    const data = JSON.parse(jsonText.value)
    questions = Array.isArray(data) ? data : (data.questions || [])
  } catch (e) {
    ElMessage.error('JSON格式错误: ' + e.message); return
  }
  if (questions.length === 0) { ElMessage.warning('没有有效的题目数据'); return }
  importing.value = true
  try {
    const result = await api.importQuestions({ questions }, user.value.id)
    ElMessage.success(result.message)
    jsonText.value = ''
    await Promise.all([loadTotalQuestions(), loadHistory()])
  } catch {
    ElMessage.error('导入失败')
  } finally {
    importing.value = false
  }
}

function addManualQuestion() {
  let opts = null
  if (manualForm.value.optionsRaw) {
    opts = manualForm.value.optionsRaw.split('\n').map(function(s) { return s.trim() }).filter(Boolean)
  }
  pendingQuestions.value.push({
    title: manualForm.value.title,
    content: manualForm.value.content,
    question_type: manualForm.value.question_type,
    difficulty: manualForm.value.difficulty,
    subject: manualForm.value.subject,
    options: opts,
    correct_answer: manualForm.value.correct_answer,
    explanation: manualForm.value.explanation || ''
  })
  const keepSubject = manualForm.value.subject
  const keepType = manualForm.value.question_type
  manualForm.value = {
    title: '', content: '', question_type: keepType,
    difficulty: 'medium', subject: keepSubject, correct_answer: '',
    optionsRaw: '', explanation: ''
  }
  ElMessage.success('已添加第 ' + pendingQuestions.value.length + ' 道题')
}

async function doBatchImport() {
  if (pendingQuestions.value.length === 0) return
  importing.value = true
  try {
    const result = await api.importQuestions({ questions: pendingQuestions.value }, user.value.id)
    ElMessage.success('成功导入 ' + result.success_count + ' 道题')
    pendingQuestions.value = []
    await Promise.all([loadTotalQuestions(), loadHistory()])
  } catch {
    ElMessage.error('批量导入失败')
  } finally {
    importing.value = false
  }
}

function downloadTemplate(format) {
  let content, filename, type
  if (format === 'json') {
    content = templateExample
    filename = 'questions_template.json'
    type = 'application/json'
  } else {
    content = 'title,content,question_type,difficulty,subject,options,correct_answer,explanation\n示例标题,示例内容,single_choice,easy,Python,"A.选项A;B.选项B;C.选项C;D.选项D",B,解析内容'
    filename = 'questions_template.csv'
    type = 'text/csv'
  }
  const blob = new Blob([content], { type: type })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

function historySourceLabel(source) {
  if (source === 'json_file') return 'JSON 导入'
  if (source === 'csv_file') return 'CSV 导入'
  if (source === 'materials') return '课程资料'
  return '手动导入'
}

function formatTime(dateStr) {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleString('zh-CN')
}

function formatDateOnly(dateStr) {
  if (!dateStr) return '暂无'
  return new Date(dateStr).toLocaleDateString('zh-CN')
}

function formatRelativeMaterialTime(dateStr) {
  if (!dateStr) return '刚刚'
  const diff = Date.now() - new Date(dateStr).getTime()
  const hours = Math.floor(diff / (1000 * 60 * 60))
  if (hours < 1) return '刚刚'
  if (hours < 24) return `${hours}小时前`
  const days = Math.floor(hours / 24)
  if (days < 7) return `${days}天前`
  return formatDateOnly(dateStr)
}
</script>

<style scoped>
.import-page {
  gap: 24px;
}

.tool-hero,
.quick-card,
.stats-card,
.workspace-panel,
.workspace-side,
.search-shell,
.history-shell {
  position: relative;
}

.tool-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  min-height: 132px;
  padding: 32px;
  overflow: hidden;
  border-color: rgba(111, 133, 168, 0.12);
  background: linear-gradient(120deg, rgba(238, 243, 252, 0.95) 0%, rgba(232, 237, 250, 0.96) 60%, rgba(237, 232, 249, 0.96) 100%);
}

.tool-hero-copy,
.workspace-head,
.search-head,
.history-head,
.side-head {
  position: relative;
  z-index: 1;
}

.hero-label,
.workspace-head p,
.search-head p,
.history-head p,
.side-item-meta,
.result-source,
.search-result-top p,
.side-empty {
  color: var(--ink-soft);
}

.tool-hero-copy h2 {
  margin: 8px 0 6px;
  max-width: 18ch;
  font-size: clamp(2rem, 1.78rem + 0.7vw, 2.65rem);
  line-height: 1.12;
}

.tool-hero-copy p {
  margin: 0;
  max-width: 40ch;
  line-height: 1.72;
}

.hero-label {
  font-size: 0.82rem;
  font-weight: 700;
  letter-spacing: 0.08em;
}

.tool-hero-actions,
.workspace-actions,
.editor-actions,
.result-actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.hero-action,
.workspace-tab,
.quick-card,
.inline-link,
.mini-link,
.suggestion-pill {
  appearance: none;
  border: 0;
  font: inherit;
}

.hero-action {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 44px;
  padding: 0 20px;
  border-radius: 14px;
  transition:
    background-color var(--motion-fast) var(--ease-standard),
    color var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-fast) var(--ease-standard),
    transform var(--motion-fast) var(--ease-standard);
}

.hero-action.primary {
  color: #fff;
  background: linear-gradient(145deg, var(--brand-500), var(--brand-700));
  box-shadow: 0 14px 26px rgba(88, 109, 143, 0.18);
}

.hero-action.secondary {
  color: var(--brand-700);
  background: rgba(255, 255, 255, 0.84);
  box-shadow: inset 0 0 0 1px rgba(111, 133, 168, 0.14);
}

.hero-action.compact {
  min-height: 38px;
  padding-inline: 14px;
}

.hero-action.stretch {
  width: 100%;
}

.hero-action:hover,
.workspace-tab:hover,
.quick-card:hover,
.suggestion-pill:hover {
  transform: translateY(-1px);
}

.hero-orb {
  position: absolute;
  border-radius: 999px;
  pointer-events: none;
}

.hero-orb-large {
  top: -34px;
  right: 136px;
  width: 168px;
  height: 168px;
  opacity: 0.18;
  background: radial-gradient(circle, rgba(111, 133, 168, 1), transparent 68%);
}

.hero-orb-small {
  right: 42px;
  bottom: -18px;
  width: 108px;
  height: 108px;
  opacity: 0.12;
  background: radial-gradient(circle, rgba(167, 139, 250, 1), transparent 70%);
}

.quick-card-grid,
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.quick-card,
.stats-card,
.workspace-panel,
.workspace-side,
.search-shell,
.history-shell {
  padding: 24px;
}

.quick-card {
  display: grid;
  gap: 12px;
  min-height: 158px;
  text-align: left;
  cursor: pointer;
}

.quick-card p,
.stats-card strong,
.workspace-head h3,
.search-head h3,
.history-head h3,
.side-head h3,
.side-item-copy p,
.history-name-cell strong {
  margin: 0;
  color: var(--ink-strong);
}

.quick-card span,
.stats-card span,
.history-name-cell p,
.history-table td,
.history-table th {
  font-size: 0.88rem;
}

.quick-card-icon,
.stats-card-icon,
.search-head-icon,
.side-item-icon,
.history-file-icon {
  display: grid;
  place-items: center;
  width: 42px;
  height: 42px;
  border-radius: 14px;
  font-size: 0.92rem;
  font-weight: 700;
}

.tone-blue {
  color: #4769a2;
  background: rgba(111, 133, 168, 0.12);
}

.tone-violet {
  color: #755dc2;
  background: rgba(140, 120, 210, 0.12);
}

.tone-green {
  color: #607d67;
  background: rgba(96, 125, 103, 0.12);
}

.tone-amber {
  color: #aa8252;
  background: rgba(170, 130, 82, 0.12);
}

.stats-card {
  display: flex;
  align-items: center;
  gap: 16px;
  min-height: 90px;
}

.stats-card span {
  display: block;
  margin-bottom: 4px;
}

.stats-card strong {
  font-size: 1.45rem;
  line-height: 1;
}

.workspace-shell {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(320px, 0.84fr);
  gap: 20px;
}

.workspace-panel,
.workspace-side {
  min-width: 0;
}

.workspace-head,
.history-head,
.search-head,
.side-head,
.preview-banner,
.search-result-top {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
}

.workspace-head {
  margin-bottom: 20px;
}

.workspace-head h3,
.search-head h3,
.history-head h3,
.side-head h3 {
  font-size: 1.14rem;
}

.workspace-head p,
.search-head p,
.history-head p {
  margin: 6px 0 0;
  line-height: 1.7;
}

.workspace-tab-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  justify-content: flex-end;
}

.workspace-tab {
  min-height: 40px;
  padding: 0 14px;
  color: var(--ink-soft);
  background: rgba(255, 255, 255, 0.82);
  border-radius: 14px;
  box-shadow: inset 0 0 0 1px rgba(111, 133, 168, 0.12);
  transition:
    background-color var(--motion-fast) var(--ease-standard),
    color var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-fast) var(--ease-standard),
    transform var(--motion-fast) var(--ease-standard);
}

.workspace-tab.active {
  color: var(--brand-700);
  background: rgba(111, 133, 168, 0.1);
  box-shadow: inset 0 0 0 1px rgba(111, 133, 168, 0.2);
}

.workspace-body,
.import-form-stack,
.side-list,
.search-result-list,
.template-grid {
  display: grid;
  gap: 16px;
}

.tool-upload :deep(.el-upload) {
  width: 100%;
}

.tool-upload :deep(.el-upload-dragger) {
  width: 100%;
  padding: 0;
  border-radius: 24px;
  border: 2px dashed rgba(111, 133, 168, 0.2);
  background: rgba(247, 242, 236, 0.56);
}

.upload-shell {
  display: grid;
  justify-items: center;
  gap: 14px;
  padding: 34px 20px;
}

.upload-mark {
  display: grid;
  width: 44px;
  height: 44px;
  place-items: center;
  color: var(--brand-700);
  font-weight: 700;
  border-radius: 14px;
  background: rgba(111, 133, 168, 0.1);
}

.upload-text {
  text-align: center;
}

.upload-text p {
  margin: 0;
}

.upload-hint {
  margin-top: 6px !important;
  font-size: 0.8rem;
}

.preview-shell,
.template-card,
.search-result-card {
  padding: 18px;
  border-radius: 20px;
  border: 1px solid rgba(111, 133, 168, 0.12);
  background: rgba(255, 255, 255, 0.7);
}

.preview-banner {
  margin-bottom: 12px;
  align-items: center;
}

.editor-toolbar {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.json-textarea :deep(textarea),
.code-block {
  font-family: Consolas, 'SFMono-Regular', Monaco, monospace;
  font-size: 13px;
  line-height: 1.7;
}

.parse-error {
  color: var(--danger-500);
  font-size: 13px;
}

.parse-success {
  color: var(--success-500);
  font-size: 13px;
}

.manual-grid.two,
.template-grid,
.search-input-wrap {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.template-mode .template-grid {
  align-items: start;
}

.template-card h4 {
  margin: 0 0 12px;
}

.field-desc code {
  padding: 2px 6px;
  background: rgba(247, 242, 236, 0.92);
  border-radius: 6px;
}

.code-block {
  margin: 0;
  padding: 16px;
  color: #cdd6f4;
  background: #1e1e2e;
  border-radius: 12px;
  overflow-x: auto;
  white-space: pre-wrap;
}

.template-actions {
  margin-top: 14px;
}

.side-head {
  align-items: center;
  margin-bottom: 14px;
}

.inline-link,
.mini-link {
  padding: 0;
  color: var(--brand-700);
  background: transparent;
  cursor: pointer;
}

.side-list {
  gap: 12px;
}

.side-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px;
  border-radius: 18px;
  background: rgba(247, 242, 236, 0.52);
}

.side-item-copy {
  min-width: 0;
  flex: 1;
}

.side-item-copy p {
  margin-bottom: 4px;
  font-size: 0.92rem;
}

.side-item-meta {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  font-size: 0.78rem;
}

.search-shell {
  display: grid;
  gap: 18px;
}

.search-head {
  justify-content: flex-start;
}

.search-input-row {
  display: flex;
  gap: 14px;
  align-items: center;
}

.search-input-wrap {
  flex: 1;
}

.search-head-icon {
  width: 46px;
  height: 46px;
}

.search-result-list {
  gap: 14px;
}

.result-chip-row {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  align-items: center;
}

.result-chip,
.keyword-pill,
.suggestion-pill,
.history-status {
  display: inline-flex;
  align-items: center;
  min-height: 28px;
  padding: 0 10px;
  border-radius: 999px;
}

.result-chip,
.keyword-pill,
.suggestion-pill {
  color: var(--brand-700);
  background: rgba(111, 133, 168, 0.1);
}

.search-result-top p {
  margin: 6px 0 0;
  font-size: 0.8rem;
}

.chunk-text {
  margin: 14px 0;
  color: var(--ink-default);
  line-height: 1.82;
  white-space: pre-wrap;
}

.tag-wrap,
.search-suggestions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.suggestion-pill {
  cursor: pointer;
  background: rgba(247, 242, 236, 0.86);
}

.history-shell {
  display: grid;
  gap: 18px;
}

.history-table-wrap {
  overflow-x: auto;
}

.history-table {
  width: 100%;
  border-collapse: collapse;
}

.history-table thead tr {
  background: rgba(247, 242, 236, 0.68);
}

.history-table th,
.history-table td {
  padding: 14px 16px;
  text-align: left;
  border-bottom: 1px solid rgba(111, 117, 128, 0.08);
}

.align-right {
  text-align: right !important;
}

.history-name-cell {
  display: flex;
  align-items: center;
  gap: 12px;
}

.history-name-cell p {
  margin: 4px 0 0;
}

.history-status.ok {
  color: var(--success-500);
  background: rgba(96, 125, 103, 0.12);
}

.history-status.warn {
  color: var(--warning-500);
  background: rgba(170, 130, 82, 0.12);
}

.history-count {
  font-weight: 700;
  color: var(--ink-strong);
}

.material-detail .tag-wrap {
  margin-bottom: 14px;
}

.detail-tags {
  margin-bottom: 14px;
}

.more-hint {
  margin: 8px 0 0;
  color: var(--ink-soft);
  text-align: center;
}

@media (max-width: 980px) {
  .quick-card-grid,
  .stats-grid,
  .manual-grid.two,
  .template-grid,
  .search-input-wrap,
  .workspace-shell {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .workspace-shell {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .tool-hero,
  .tool-hero-actions,
  .workspace-head,
  .workspace-tab-row,
  .search-input-row,
  .search-result-top,
  .history-head,
  .editor-toolbar,
  .editor-actions,
  .preview-banner,
  .workspace-actions,
  .result-actions {
    flex-direction: column;
    align-items: stretch;
  }

  .tool-hero,
  .quick-card-grid,
  .stats-grid,
  .manual-grid.two,
  .template-grid,
  .search-input-wrap {
    grid-template-columns: 1fr;
  }

  .tool-hero,
  .quick-card,
  .stats-card,
  .workspace-panel,
  .workspace-side,
  .search-shell,
  .history-shell {
    padding: 18px;
  }

  .search-input-row > .hero-action,
  .search-input-wrap .el-select,
  .search-input-wrap .el-input,
  .hero-action.stretch {
    width: 100%;
  }
}
</style>
