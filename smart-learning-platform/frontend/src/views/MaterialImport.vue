<template>
  <div class="page-stack">
    <!-- 页面头部 -->
    <section class="import-header">
      <el-card>
        <div class="header-row">
          <div>
            <h2>学习资料导入</h2>
            <p>支持 JSON / CSV 格式批量导入题目，或使用在线编辑器手动录入</p>
          </div>
          <el-tag type="info" size="large">当前题库：{{ totalQuestions }} 题</el-tag>
        </div>
      </el-card>
    </section>

    <!-- 导入方式选择 -->
    <section class="import-tabs">
      <el-radio-group v-model="activeTab" size="large">
        <el-radio-button value="file">文件上传导入</el-radio-button>
        <el-radio-button value="json">JSON文本导入</el-radio-button>
        <el-radio-button value="manual">手动添加题目</el-radio-button>
        <el-radio-button value="template">查看导入模板</el-radio-button>
      </el-radio-group>
    </section>

    <!-- 方式1: 文件上传 -->
    <section v-if="activeTab === 'file'" class="import-section">
      <el-card>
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

        <!-- 文件预览 -->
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

    <!-- 方式2: JSON文本导入 -->
    <section v-if="activeTab === 'json'" class="import-section">
      <el-card>
        <div class="json-editor-area">
          <div class="editor-toolbar">
            <span>粘贴JSON格式的题目数据</span>
            <div>
              <el-button size="small" @click="loadTemplateToEditor">加载模板</el-button>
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

    <!-- 方式3: 手动添加 -->
    <section v-if="activeTab === 'manual'" class="import-section">
      <el-card>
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
                  <el-option label="填空题" value="fill_blank" />
                  <el-option label="简答题" value="essay" />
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

          <el-form-item label="答案解析">
            <el-input v-model="manualForm.explanation" type="textarea" :rows="2" placeholder="可选，填写答案解析..." />
          </el-form-item>

          <el-form-item>
            <el-button type="primary" @click="addManualQuestion" :disabled="!validateManual">添加到待导入列表</el-button>
            <el-tag v-if="pendingQuestions.length > 0" type="info" size="large">待导入：{{ pendingQuestions.length }} 题</el-tag>
            <el-button v-if="pendingQuestions.length > 0" type="success" @click="doBatchImport" :loading="importing">批量导入全部</el-button>
            <el-button v-if="pendingQuestions.length > 0" @click="pendingQuestions = []">清空列表</el-button>
          </el-form-item>
        </el-form>

        <!-- 待导入列表 -->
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

    <!-- 方式4: 模板说明 -->
    <section v-if="activeTab === 'template'" class="import-section">
      <el-card>
        <h3>导入格式说明</h3>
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

        <h4 style="margin-top:20px;">JSON 示例</h4>
        <pre class="code-block">{{ templateExample }}</pre>

        <h4 style="margin-top:16px;">CSV 表头示例</h4>
        <pre class="code-block">title,content,question_type,difficulty,subject,options,correct_answer,explanation
Python基础,以下哪个方法可以在列表末尾添加元素？,single_choice,easy,Python,"A.insert();B.append();C.extend();D.add()",B,append()</pre>

        <div style="margin-top:16px;">
          <el-button type="primary" @click="downloadTemplate('json')">下载JSON模板</el-button>
          <el-button @click="downloadTemplate('csv')">下载CSV模板</el-button>
        </div>
      </el-card>
    </section>

    <!-- 导入历史 -->
    <section class="history-section">
      <el-card>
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
                  {{ record.source === 'json_file' ? 'JSON' : record.source === 'csv_file' ? 'CSV' : '手动' }}
                </el-tag>
                <span class="stat">
                  共{{ record.total_count }}题 · 成功<em class="ok">{{ record.success_count }}</em> · 失败<em class="err">{{ record.failed_count }}</em>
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
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '../api'

const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const activeTab = ref('file')
const totalQuestions = ref(0)
const importing = ref(false)
const loadingHistory = ref(false)

const selectedFile = ref(null)
const previewData = ref([])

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

const diffTag = (d) => ({ easy: 'success', medium: 'warning', hard: 'danger' }[d] || 'info')
const diffText = { easy: '简单', medium: '中等', hard: '困难' }

const templateExample = '{\n  "questions": [\n    {\n      "title": "Python：变量命名",\n      "content": "以下哪个是合法的变量名？",\n      "question_type": "single_choice",\n      "difficulty": "easy",\n      "subject": "Python",\n      "options": ["A. 2name", "B. _name", "C. class", "D. my-name"],\n      "correct_answer": "B",\n      "explanation": "变量名可以下划线开头但不能以数字开头"\n    }\n  ]\n}'

const validateManual = computed(() =>
  manualForm.value.title && manualForm.value.content &&
  manualForm.value.subject && manualForm.value.correct_answer
)

onMounted(async () => {
  await Promise.all([loadTotalQuestions(), loadSubjects(), loadHistory()])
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
  } catch {}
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
  var questions = []
  try {
    var data = JSON.parse(jsonText.value)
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
  } catch (e) {
    ElMessage.error('导入失败')
  } finally {
    importing.value = false
  }
}

function addManualQuestion() {
  var opts = null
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
  var keepSubject = manualForm.value.subject
  var keepType = manualForm.value.question_type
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
  } catch (e) {
    ElMessage.error('批量导入失败')
  } finally {
    importing.value = false
  }
}

function downloadTemplate(format) {
  var content, filename, type
  if (format === 'json') {
    content = templateExample
    filename = 'questions_template.json'
    type = 'application/json'
  } else {
    content = 'title,content,question_type,difficulty,subject,options,correct_answer,explanation\n示例标题,示例内容,single_choice,easy,Python,"A.选项A;B.选项B;C.选项C;D.选项D",B,解析内容'
    filename = 'questions_template.csv'
    type = 'text/csv'
  }
  var blob = new Blob([content], { type: type })
  var url = URL.createObjectURL(blob)
  var a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

function formatTime(dateStr) {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleString('zh-CN')
}
</script>

<style scoped>
.header-row { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px; }
.header-row h2 { margin: 0; font-size: 22px; }
.header-row p { margin: 4px 0 0; color: var(--color-muted); }
.import-tabs { margin-bottom: 16px; }
.upload-text p { margin: 6px 0 0; color: #666; font-size: 14px; }
.upload-text em { color: #2563eb; font-style: normal; }
.upload-hint { font-size: 12px !important; color: #999 !important; margin-top: 4px !important; }
.preview-area { margin-top: 20px; border-top: 1px solid var(--color-border); padding-top: 16px; }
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
.section-head { display: flex; justify-content: space-between; align-items: center; }
.section-head h3 { margin: 0; }
.history-card { padding: 8px 12px; }
.history-info { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.history-info strong { font-size: 14px; }
.stat { font-size: 13px; color: #666; }
.stat em.ok { color: #67c23a; font-style: normal; font-weight: bold; }
.stat em.err { color: #f56c6c; font-style: normal; font-weight: bold; }
.subjects { display: flex; gap: 4px; align-items: center; }
@media (max-width: 760px) {
  .header-row { flex-direction: column; align-items: stretch; }
}
</style>
