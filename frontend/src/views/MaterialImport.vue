<template>
  <div class="page-stack import-page">
    <section class="import-header">
      <el-card class="import-overview-card">
        <div class="header-row">
          <div>
            <h2>学习资料与题库工具</h2>
            <p>在这里导入课程讲义、笔记、PDF 和题目文件，再继续搜索资料片段、生成配套讲解或维护导入历史。</p>
          </div>
          <el-tag type="info" size="large">当前题库：{{ totalQuestions }} 题</el-tag>
        </div>

        <div class="knowledge-stats">
          <div class="stat-box">
            <span>课程资料</span>
            <strong>{{ materials.length }}</strong>
          </div>
          <div class="stat-box">
            <span>知识片段</span>
            <strong>{{ totalChunks }}</strong>
          </div>
          <div class="stat-box">
            <span>覆盖科目</span>
            <strong>{{ materialSubjectCount }}</strong>
          </div>
          <div class="stat-box">
            <span>最近导入</span>
            <strong>{{ latestMaterialTime }}</strong>
          </div>
        </div>
      </el-card>
    </section>

    <section class="import-tabs">
        <el-radio-group v-model="activeTab" size="large" class="import-tab-switcher">
        <el-radio-button value="material">导入课程资料</el-radio-button>
        <el-radio-button value="file">上传题目文件</el-radio-button>
        <el-radio-button value="json">粘贴题目JSON</el-radio-button>
        <el-radio-button value="manual">手动添加题目</el-radio-button>
        <el-radio-button value="template">查看导入模板</el-radio-button>
      </el-radio-group>
    </section>

    <section v-if="activeTab === 'material'" class="import-section">
      <el-card class="import-main-card">
        <div class="knowledge-layout">
          <div class="knowledge-form import-form-panel">
            <h3>导入课程资料</h3>
            <p class="muted">支持 Markdown、TXT、PDF。系统会自动识别章节、抽取知识点并切分为可搜索片段，方便后续继续讲解、整理资源和做练习。</p>
            <el-form label-position="top">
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
                :auto-upload="false"
                :limit="1"
                accept=".md,.markdown,.txt,.pdf"
                :on-change="handleMaterialFileChange"
                :on-remove="() => { materialFile = null }"
              >
                <el-icon :size="44" color="#c0c4cc"><UploadFilled /></el-icon>
                <div class="upload-text">
                  <p>拖入课程资料，或 <em>点击选择文件</em></p>
                  <p class="upload-hint">建议导入一门完整课程的讲义、章节笔记或教材摘要</p>
                </div>
              </el-upload>
              <div class="action-row">
                <el-button type="primary" @click="doMaterialImport" :loading="materialImporting" :disabled="!materialFile || !materialForm.subject">
                  导入知识库
                </el-button>
                <el-button plain @click="loadMaterials" :loading="loadingMaterials">刷新列表</el-button>
              </div>
            </el-form>
          </div>

          <div class="knowledge-list import-result-panel">
            <div class="section-head">
              <h3>已导入课程资料</h3>
              <el-tag type="primary" effect="plain">{{ materials.length }} 份</el-tag>
            </div>
            <el-empty v-if="materials.length === 0 && !loadingMaterials" description="暂无课程资料" :image-size="70" />
            <div v-else class="material-list" v-loading="loadingMaterials">
              <article v-for="item in materials" :key="item.id" class="material-card">
                <div class="material-title">
                  <strong>{{ item.title }}</strong>
                  <el-tag size="small" type="info">{{ item.source_type }}</el-tag>
                </div>
                <div class="material-meta">
                  <span>{{ item.subject }}</span>
                  <span>{{ item.chunk_count }} 个知识片段</span>
                  <span>{{ formatTime(item.created_at) }}</span>
                </div>
                <div class="tag-wrap">
                  <el-tag v-for="point in (item.knowledge_points || []).slice(0, 8)" :key="point" size="small" effect="plain">
                    {{ point }}
                  </el-tag>
                </div>
                <div class="material-actions">
                  <el-button plain type="primary" @click="showMaterialDetail(item)">查看片段</el-button>
                  <el-button text type="primary" @click="openTutorWithMaterial(item)">去 AI 辅导</el-button>
                  <el-button text type="danger" @click="removeMaterial(item)">删除</el-button>
                </div>
              </article>
            </div>
          </div>
        </div>
      </el-card>

      <el-card class="import-main-card">
        <div class="section-head">
          <div>
            <h3>知识库检索演示</h3>
            <p>这里可以直接搜索你已经导入的资料片段，再继续去讲解、去生成配套资源或核对内容来源。</p>
          </div>
          <el-tag effect="plain" type="success">资料片段搜索</el-tag>
        </div>

        <div class="search-bar">
          <el-select v-model="knowledgeSearch.subject" placeholder="科目（可选）" clearable>
            <el-option v-for="s in allSubjects" :key="s" :label="s" :value="s" />
          </el-select>
          <el-input
            v-model="knowledgeSearch.query"
            placeholder="例如：递归终止条件、Huffman 编码、洛必达法则、氧化还原"
            @keyup.enter="runKnowledgeSearch"
            clearable
          />
          <el-button type="primary" @click="runKnowledgeSearch" :loading="searchingKnowledge" :disabled="!knowledgeSearch.query.trim()">
            检索知识库
          </el-button>
        </div>

        <div v-if="knowledgeResults.length" class="knowledge-result-list">
          <article v-for="item in knowledgeResults" :key="item.chunk_id" class="knowledge-result-card">
            <div class="knowledge-result-head">
              <div>
                <strong>{{ item.title }}</strong>
                <p>{{ item.subject }} · {{ item.chapter || '未分章' }}</p>
              </div>
              <div class="result-actions">
                <el-button size="small" type="primary" plain @click="openTutorWithChunk(item)">去 AI 辅导</el-button>
                <el-button size="small" text @click="openResourceWithChunk(item)">生成配套资源</el-button>
              </div>
            </div>
            <p class="chunk-text">{{ item.content }}</p>
            <div class="tag-wrap">
              <el-tag v-for="kw in item.keywords" :key="kw" size="small" type="info" effect="plain">{{ kw }}</el-tag>
            </div>
          </article>
        </div>
        <el-empty v-else-if="knowledgeSearched && !searchingKnowledge" description="没有检索到匹配片段，换个关键词再试试" />
      </el-card>
    </section>

    <section v-if="activeTab === 'file'" class="import-section">
      <el-card class="import-main-card">
        <el-upload
          ref="fileUpload"
          drag
          :auto-upload="false"
          :limit="1"
          accept=".json,.csv"
          :on-change="handleFileChange"
          :on-remove="() => { selectedFile = null; previewData = [] }"
        >
          <el-icon :size="48" color="#c0c4cc"><UploadFilled /></el-icon>
          <div class="upload-text">
            <p>将文件拖到此处，或 <em>点击上传</em></p>
            <p class="upload-hint">支持 .json 和 .csv 格式，单次最多500道题</p>
          </div>
        </el-upload>

        <div v-if="previewData.length > 0" class="preview-area">
          <div class="preview-header">
            <span><strong>预览：</strong>{{ selectedFile?.name }} — 共 {{ previewData.length }} 道题</span>
            <el-button type="primary" size="default" @click="doFileImport" :loading="importing">确认导入</el-button>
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
          <p v-if="previewData.length > 10" class="more-hint">... 还有 {{ previewData.length - 10 }} 道题</p>
        </div>
      </el-card>
    </section>

    <section v-if="activeTab === 'json'" class="import-section">
      <el-card class="import-main-card">
        <div class="json-editor-area">
          <div class="editor-toolbar">
            <span>粘贴JSON格式的题目数据</span>
            <div>
              <el-button size="small" plain @click="loadTemplateToEditor">加载模板</el-button>
              <el-button size="small" type="primary" @click="doJsonImport" :loading="importing">导入</el-button>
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
      </el-card>
    </section>

    <section v-if="activeTab === 'manual'" class="import-section">
      <el-card class="import-main-card">
        <el-form :model="manualForm" label-width="100px" label-position="top">
          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item label="题目标题 *">
                <el-input v-model="manualForm.title" placeholder="如：Python基础：列表操作" />
              </el-form-item>
            </el-col>
            <el-col :span="6">
              <el-form-item label="科目 *">
                <el-select v-model="manualForm.subject" placeholder="选择/输入科目" filterable allow-create>
                  <el-option v-for="s in allSubjects" :key="s" :label="s" :value="s" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="6">
              <el-form-item label="难度 *">
                <el-select v-model="manualForm.difficulty">
                  <el-option label="简单 (easy)" value="easy" />
                  <el-option label="中等 (medium)" value="medium" />
                  <el-option label="困难 (hard)" value="hard" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>

          <el-form-item label="题目内容 *">
            <el-input v-model="manualForm.content" type="textarea" :rows="3" placeholder="输入完整的题目内容..." />
          </el-form-item>

          <el-row :gutter="16">
            <el-col :span="8">
              <el-form-item label="题型 *">
                <el-select v-model="manualForm.question_type">
                  <el-option label="单选题" value="single_choice" />
                  <el-option label="多选题" value="multiple_choice" />
                  <el-option label="判断题" value="true_false" />
                  <el-option label="填空题" value="fill_blank" />
                  <el-option label="简答题" value="short_answer" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="16">
              <el-form-item label="正确答案 *">
                <el-input v-model="manualForm.correct_answer" placeholder="单选填字母(如B)，多选用逗号分隔(如A,C)，填空填答案" />
              </el-form-item>
            </el-col>
          </el-row>

          <el-form-item label="选项（选择题必填，每行一个）">
            <el-input v-model="manualForm.optionsRaw" type="textarea" :rows="2" placeholder="A. 选项一&#10;B. 选项二&#10;C. 选项三&#10;D. 选项四" />
          </el-form-item>

          <el-form-item v-if="['fill_blank', 'short_answer'].includes(manualForm.question_type)" label="答案配置（JSON）">
            <el-input v-model="manualForm.answerConfigRaw" type="textarea" :rows="3" :placeholder="manualForm.question_type === 'fill_blank' ? '{&quot;blanks&quot;:[{&quot;answers&quot;:[&quot;CPU&quot;]}]}' : '{&quot;reference_answer&quot;:&quot;...&quot;,&quot;rubric&quot;:[{&quot;point&quot;:&quot;评分点&quot;,&quot;score&quot;:2}],&quot;total_score&quot;:2}'" />
          </el-form-item>
          <el-form-item v-if="manualForm.question_type === 'fill_blank'" label="题型配置（JSON，可选）">
            <el-input v-model="manualForm.typeConfigRaw" placeholder='例如：{"ignore_spaces":true,"numeric_tolerance":0.01}' />
          </el-form-item>

          <el-form-item label="答案解析">
            <el-input v-model="manualForm.explanation" type="textarea" :rows="2" placeholder="可选，填写答案解析..." />
          </el-form-item>

          <el-form-item>
            <el-button type="primary" @click="addManualQuestion" :disabled="!validateManual">添加到待导入列表</el-button>
            <el-tag v-if="pendingQuestions.length > 0" type="info" size="large">待导入：{{ pendingQuestions.length }} 题</el-tag>
            <el-button v-if="pendingQuestions.length > 0" plain @click="doBatchImport" :loading="importing">批量导入全部</el-button>
            <el-button v-if="pendingQuestions.length > 0" text @click="pendingQuestions = []">清空列表</el-button>
          </el-form-item>
        </el-form>

        <div v-if="pendingQuestions.length > 0" class="pending-list">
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
      </el-card>
    </section>

    <section v-if="activeTab === 'template'" class="import-section">
      <el-card class="import-main-card">
        <h3>导入格式说明</h3>
        <el-descriptions :column="1" border size="small" class="field-desc">
          <el-descriptions-item label="title"><code>题目标题</code> 必填，最长200字</el-descriptions-item>
          <el-descriptions-item label="content"><code>题目内容</code> 必填</el-descriptions-item>
          <el-descriptions-item label="question_type"><code>题型</code> single_choice / multiple_choice / true_false / fill_blank / short_answer</el-descriptions-item>
          <el-descriptions-item label="difficulty"><code>难度</code> easy / medium / hard</el-descriptions-item>
          <el-descriptions-item label="subject"><code>科目</code> 必填，如 Python、数学、英语</el-descriptions-item>
          <el-descriptions-item label="options"><code>选项</code> 数组格式 ["A.xxx","B.xxx","C.xxx","D.xxx"]，填空题可不填</el-descriptions-item>
          <el-descriptions-item label="correct_answer"><code>正确答案</code> 必填</el-descriptions-item>
          <el-descriptions-item label="answer_config"><code>答案配置</code> 填空题配置 blanks；简答题配置 reference_answer、rubric、total_score</el-descriptions-item>
          <el-descriptions-item label="explanation"><code>解析</code> 可选</el-descriptions-item>
        </el-descriptions>

        <h4 style="margin-top:20px;">JSON 示例</h4>
        <pre class="code-block">{{ templateExample }}</pre>

        <h4 style="margin-top:16px;">CSV 表头示例</h4>
        <pre class="code-block">title,content,question_type,difficulty,subject,options,correct_answer,explanation
Python基础,以下哪个方法可以在列表末尾添加元素？,single_choice,easy,Python,"A.insert();B.append();C.extend();D.add()",B,append()</pre>

        <div style="margin-top:16px;">
          <el-button type="primary" @click="downloadTemplate('json')">下载JSON模板</el-button>
          <el-button plain @click="downloadTemplate('csv')">下载CSV模板</el-button>
        </div>
      </el-card>
    </section>

    <section class="history-section">
      <el-card class="import-main-card">
        <div class="section-head">
          <h3>导入历史</h3>
          <el-button text size="small" @click="loadHistory" :loading="loadingHistory">刷新</el-button>
        </div>
        <el-empty v-if="importHistory.length === 0 && !loadingHistory" description="暂无导入记录" :image-size="60" />
        <el-timeline v-else>
          <el-timeline-item
            v-for="record in importHistory"
            :key="record.id"
            :timestamp="formatTime(record.created_at)"
            placement="top"
            :type="record.status === 'completed' ? 'primary' : 'danger'"
          >
            <el-card shadow="never" class="history-card">
              <div class="history-info">
                <strong>{{ record.file_name || 'JSON批量导入' }}</strong>
                <el-tag size="small" :type="record.source === 'csv_file' ? 'success' : ''">
                  {{ record.source === 'json_file' ? 'JSON' : record.source === 'csv_file' ? 'CSV' : record.source === 'materials' ? '课程资料' : '手动' }}
                </el-tag>
                <span class="stat">
                  共{{ record.total_count }}项 · 成功<em class="ok">{{ record.success_count }}</em> · 失败<em class="err">{{ record.failed_count }}</em>
                </span>
                <span v-if="record.subjects_covered && record.subjects_covered.length" class="subjects">
                  科目：<el-tag v-for="s in record.subjects_covered" :key="s" size="small" effect="plain">{{ s }}</el-tag>
                </span>
              </div>
            </el-card>
          </el-timeline-item>
        </el-timeline>
      </el-card>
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
  optionsRaw: '', typeConfigRaw: '', answerConfigRaw: '', explanation: ''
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
  let typeConfig = null
  let answerConfig = null
  if (manualForm.value.typeConfigRaw.trim()) {
    try { typeConfig = JSON.parse(manualForm.value.typeConfigRaw) } catch { ElMessage.warning('题型配置必须是有效 JSON'); return }
  }
  if (manualForm.value.answerConfigRaw.trim()) {
    try { answerConfig = JSON.parse(manualForm.value.answerConfigRaw) } catch { ElMessage.warning('答案配置必须是有效 JSON'); return }
  }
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
    type_config: typeConfig,
    answer_config: answerConfig,
    correct_answer: manualForm.value.correct_answer,
    explanation: manualForm.value.explanation || ''
  })
  const keepSubject = manualForm.value.subject
  const keepType = manualForm.value.question_type
  manualForm.value = {
    title: '', content: '', question_type: keepType,
    difficulty: 'medium', subject: keepSubject, correct_answer: '',
    optionsRaw: '', typeConfigRaw: '', answerConfigRaw: '', explanation: ''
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

function formatTime(dateStr) {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleString('zh-CN')
}

function formatDateOnly(dateStr) {
  if (!dateStr) return '暂无'
  return new Date(dateStr).toLocaleDateString('zh-CN')
}
</script>

<style scoped>
.import-page {
  gap: 16px;
}

.header-row { display: flex; align-items: flex-start; justify-content: space-between; flex-wrap: wrap; gap: 12px; }
.header-row h2 { margin: 0; font-size: 20px; }
.header-row p { margin: 4px 0 0; color: var(--color-muted); line-height: 1.65; max-width: 64ch; }
.knowledge-stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin-top: 14px;
}
.stat-box {
  min-height: 82px;
  padding: 14px;
  background: rgba(248, 250, 255, 0.82);
  border: 1px solid rgba(214, 221, 234, 0.62);
  border-radius: 18px;
}
.stat-box span {
  display: block;
  color: var(--color-muted);
  font-size: 12px;
}
.stat-box strong {
  display: block;
  margin-top: 6px;
  font-size: 21px;
}
.import-tabs { margin-bottom: 2px; }
.import-tab-switcher {
  width: 100%;
  max-width: 100%;
  overflow-x: auto;
  scrollbar-width: none;
}
.import-tab-switcher::-webkit-scrollbar {
  display: none;
}
.upload-text p { margin: 6px 0 0; color: #666; font-size: 14px; }
.upload-text em { color: #2563eb; font-style: normal; }
.upload-hint { font-size: 12px !important; color: #999 !important; margin-top: 4px !important; }
.preview-area { margin-top: 16px; border-top: 1px solid var(--color-border); padding-top: 14px; }
.preview-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.more-hint { text-align: center; color: var(--color-muted); font-size: 13px; margin-top: 8px; }
.json-editor-area .editor-toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.json-textarea :deep(textarea) { font-family: monospace; font-size: 13px; line-height: 1.6; }
.parse-error { color: #f56c6c; font-size: 13px; margin-top: 6px; }
.parse-success { color: #67c23a; font-size: 13px; margin-top: 6px; }
.pending-list { margin-top: 16px; border-top: 1px solid var(--color-border); padding-top: 12px; }
.field-desc { margin-top: 12px; }
.field-desc code { background: #f0f0f0; padding: 2px 6px; border-radius: 4px; font-size: 13px; }
.code-block { background: #1e1e2e; color: #cdd6f4; padding: 16px; border-radius: 8px; font-family: monospace; font-size: 13px; overflow-x: auto; white-space: pre-wrap; line-height: 1.7; }
.section-head { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }
.section-head h3 { margin: 0; }
.section-head p { margin: 4px 0 0; color: var(--color-muted); line-height: 1.7; }
.history-card { padding: 8px 12px; }
.history-info { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.history-info strong { font-size: 14px; }
.stat { font-size: 13px; color: #666; }
.stat em.ok { color: #67c23a; font-style: normal; font-weight: bold; }
.stat em.err { color: #f56c6c; font-style: normal; font-weight: bold; }
.subjects { display: flex; gap: 4px; align-items: center; }
.muted { color: var(--color-muted); line-height: 1.7; margin: 0 0 14px; }
.knowledge-layout { display: grid; grid-template-columns: minmax(320px, 0.78fr) minmax(0, 1fr); gap: 14px; align-items: start; }
.knowledge-form h3, .knowledge-list h3 { margin: 0 0 8px; }
.import-form-panel,
.import-result-panel {
  min-width: 0;
}
.action-row { display: flex; gap: 10px; margin-top: 14px; align-items: center; flex-wrap: wrap; }
.material-list { display: grid; gap: 12px; }
.material-card,
.knowledge-result-card {
  padding: 14px;
  border: 1px solid rgba(214, 221, 234, 0.62);
  border-radius: 18px;
  background: rgba(248, 250, 255, 0.82);
}
.material-title, .material-meta, .material-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.material-title { justify-content: space-between; }
.material-meta { margin: 8px 0; color: var(--color-muted); font-size: 13px; }
.material-actions { justify-content: flex-end; margin-top: 8px; }
.tag-wrap { display: flex; flex-wrap: wrap; gap: 6px; }
.detail-tags { margin-bottom: 14px; }
.chunk-text { white-space: pre-wrap; line-height: 1.8; color: #374151; }
.search-bar {
  display: flex;
  gap: 10px;
  align-items: center;
  margin: 14px 0;
  flex-wrap: wrap;
}
.search-bar .el-select {
  width: 160px;
}
.search-bar .el-input {
  flex: 1 1 300px;
}
.knowledge-result-list {
  display: grid;
  gap: 12px;
}
.knowledge-result-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: flex-start;
}
.knowledge-result-head strong {
  display: block;
}
.knowledge-result-head p {
  margin: 6px 0 0;
  color: var(--color-muted);
  font-size: 13px;
}
.result-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
@media (max-width: 980px) {
  .knowledge-stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .knowledge-layout {
    grid-template-columns: 1fr;
  }
}
@media (max-width: 760px) {
  .header-row,
  .preview-header,
  .knowledge-result-head,
  .search-bar,
  .result-actions,
  .action-row {
    flex-direction: column;
    align-items: stretch;
  }
  .knowledge-layout { grid-template-columns: 1fr; }
  .knowledge-stats { grid-template-columns: 1fr; }
  .search-bar .el-select,
  .search-bar .el-input,
  .search-bar .el-button {
    width: 100%;
  }
}
</style>
