<template>
  <div class="page-stack teacher-section-page">
    <section class="section-card page-hero">
      <div class="hero-shell">
        <div>
          <span class="section-kicker">{{ page.kicker }}</span>
          <h2>{{ page.heading }}</h2>
          <p>{{ page.description }}</p>
        </div>

        <div class="hero-actions">
          <button
            v-for="action in page.actions"
            :key="action.label"
            type="button"
            :class="action.primary ? 'primary-btn' : 'secondary-btn'"
            @click="router.push(action.path)"
          >
            {{ action.label }}
          </button>
        </div>
      </div>
    </section>

    <section v-if="page.kind === 'tool'" class="tool-grid">
      <article class="section-card input-card">
        <div class="card-head">
          <div>
            <h3>{{ page.inputTitle }}</h3>
            <p>{{ page.inputDescription }}</p>
          </div>
          <span class="count-chip">{{ currentMode }}</span>
        </div>

        <div class="field-stack">
          <label
            v-for="field in page.fields"
            :key="field.key"
            class="field-item"
          >
            <span>{{ field.label }}</span>

            <el-select
              v-if="field.type === 'select'"
              v-model="formState[field.key]"
              :placeholder="field.placeholder"
            >
              <el-option
                v-for="option in field.options"
                :key="option.value"
                :label="option.label"
                :value="option.value"
              />
            </el-select>

            <el-input
              v-else-if="field.type === 'textarea'"
              v-model.trim="formState[field.key]"
              type="textarea"
              :rows="field.rows || 6"
              resize="vertical"
              :placeholder="field.placeholder"
            />

            <el-input
              v-else
              v-model.trim="formState[field.key]"
              :placeholder="field.placeholder"
            />
          </label>
        </div>

        <div class="chip-row">
          <button
            v-for="prompt in page.promptChips"
            :key="prompt"
            type="button"
            class="prompt-chip"
            @click="applyPrompt(prompt)"
          >
            {{ prompt }}
          </button>
        </div>

        <div class="button-row">
          <button
            type="button"
            class="primary-btn"
            :disabled="generating || !canGenerate"
            @click="generateResult"
          >
            {{ generating ? '生成中...' : page.generateLabel }}
          </button>
          <button type="button" class="secondary-btn" @click="saveResult">
            保存到我的资料
          </button>
        </div>
      </article>

      <article class="section-card output-card">
        <div class="card-head">
          <div>
            <h3>{{ page.outputTitle }}</h3>
            <p>{{ page.outputDescription }}</p>
          </div>
          <div class="result-actions">
            <span class="count-chip soft">{{ resultSections.length }} 段</span>
            <button type="button" class="mini-btn" @click="copyResult">
              复制内容
            </button>
          </div>
        </div>

        <div v-if="resultSections.length" class="output-list">
          <section v-for="item in resultSections" :key="item.title" class="output-block">
            <strong>{{ item.title }}</strong>
            <p>{{ item.text }}</p>
          </section>
        </div>
        <div v-else class="empty-state">
          <strong>等待生成资料</strong>
          <p>先补齐左侧关键字段，再生成当前备课内容。</p>
        </div>
      </article>

      <aside class="tool-side">
        <section class="section-card side-card save-card">
          <h3>保存状态</h3>
          <strong class="save-title">{{ saveStatusTitle }}</strong>
          <p>{{ saveStatusCopy }}</p>
          <div class="save-actions">
            <button type="button" class="secondary-btn compact-btn" @click="saveResult">
              保存入口
            </button>
            <button type="button" class="primary-btn compact-btn" @click="router.push('/teacher/my-materials')">
              查看我的资料
            </button>
          </div>
        </section>

        <section class="section-card side-card">
          <div class="card-head compact-head">
            <h3>历史记录</h3>
            <span class="count-chip soft">{{ historyRecords.length }}</span>
          </div>

          <div v-if="historyRecords.length" class="history-list">
            <button
              v-for="item in historyRecords"
              :key="item.id"
              type="button"
              class="history-card"
              @click="loadHistoryRecord(item)"
            >
              <strong>{{ item.title }}</strong>
              <span>{{ typeLabel(item.resource_type) }} · {{ formatDate(item.created_at) }}</span>
              <p>{{ item.content_preview || '已保存一份可继续使用的教学资料。' }}</p>
            </button>
          </div>
          <div v-else class="mini-empty">
            <span>还没有历史记录</span>
          </div>
        </section>

        <section class="section-card side-card">
          <h3>相关入口</h3>
          <div class="link-list">
            <button
              v-for="item in page.quickLinks"
              :key="item.label"
              type="button"
              class="link-card"
              @click="router.push(item.path)"
            >
              <strong>{{ item.label }}</strong>
              <span>{{ item.copy }}</span>
            </button>
          </div>
        </section>
      </aside>
    </section>

    <section v-else-if="page.kind === 'resource-board'" class="board-grid">
      <article class="section-card board-main">
        <div class="card-head">
          <div>
            <h3>{{ page.mainTitle }}</h3>
            <p>{{ page.mainDescription }}</p>
          </div>
          <span class="count-chip">{{ displayResources.length }} 份资料</span>
        </div>

        <div class="saved-list">
          <article v-for="item in displayResources" :key="item.id" class="saved-card">
            <div class="saved-top">
              <span class="feature-badge">{{ typeLabel(item.resource_type || item.source) }}</span>
              <small>{{ item.created_at ? formatDate(item.created_at) : item.createdAt }}</small>
            </div>
            <strong>{{ item.title }}</strong>
            <p>{{ item.content_preview || item.summary }}</p>
            <span class="saved-stage">{{ item.topic || item.stage || '教学资料' }}</span>
          </article>
        </div>
      </article>

      <aside class="board-side">
        <section class="section-card side-card">
          <h3>资料分类</h3>
          <div class="mini-list">
            <article v-for="item in page.overviewCards" :key="item.title" class="mini-item">
              <strong>{{ item.title }}</strong>
              <p>{{ item.copy }}</p>
            </article>
          </div>
        </section>

        <section class="section-card side-card">
          <h3>相关入口</h3>
          <div class="link-list">
            <button
              v-for="item in page.quickLinks"
              :key="item.label"
              type="button"
              class="link-card"
              @click="router.push(item.path)"
            >
              <strong>{{ item.label }}</strong>
              <span>{{ item.copy }}</span>
            </button>
          </div>
        </section>
      </aside>
    </section>

    <section v-else class="overview-grid">
      <article class="section-card overview-main">
        <div class="card-head">
          <div>
            <h3>{{ page.mainTitle }}</h3>
            <p>{{ page.mainDescription }}</p>
          </div>
        </div>

        <div class="overview-cards">
          <article v-for="item in page.overviewCards" :key="item.title" class="overview-card">
            <span>{{ item.eyebrow }}</span>
            <strong>{{ item.title }}</strong>
            <p>{{ item.copy }}</p>
          </article>
        </div>
      </article>

      <aside class="overview-side">
        <section class="section-card side-card">
          <h3>当前状态</h3>
          <div class="mini-list">
            <article v-for="item in page.statusItems" :key="item.title" class="mini-item">
              <strong>{{ item.title }}</strong>
              <p>{{ item.copy }}</p>
            </article>
          </div>
        </section>

        <section class="section-card side-card">
          <h3>相关入口</h3>
          <div class="link-list">
            <button
              v-for="item in page.quickLinks"
              :key="item.label"
              type="button"
              class="link-card"
              @click="router.push(item.path)"
            >
              <strong>{{ item.label }}</strong>
              <span>{{ item.copy }}</span>
            </button>
          </div>
        </section>
      </aside>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../../api'

const route = useRoute()
const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const pageKey = computed(() => route.meta.teacherPageKey || 'prepMaterials')

const TEACHING_RESOURCE_TYPES = [
  'lesson_prep',
  'lesson_plan',
  'class_intro',
  'knowledge_script',
  'classroom_exercise',
  'class_question',
  'blackboard_structure'
]

const RESOURCE_LABELS = {
  lesson_prep: '备课资料',
  lesson_plan: '教案草稿',
  class_intro: '课堂导入',
  knowledge_script: '知识讲解',
  classroom_exercise: '随堂练习',
  class_question: '课堂提问',
  blackboard_structure: '板书结构'
}

const starterResources = [
  {
    id: 'teacher-starter-1',
    resource_type: 'lesson_prep',
    title: 'Python 基础语法备课框架',
    content_preview: '先按教学目标、重点难点、课堂流程和活动安排四个部分组织一节课。',
    stage: '备课资料',
    createdAt: '平台起步资料'
  },
  {
    id: 'teacher-starter-2',
    resource_type: 'class_intro',
    title: '课堂导入模板',
    content_preview: '课堂导入优先保留一个场景、一个问题和一句过渡话术，避免过长。',
    stage: '课堂导入',
    createdAt: '平台起步资料'
  },
  {
    id: 'teacher-starter-3',
    resource_type: 'classroom_exercise',
    title: '随堂练习组织模板',
    content_preview: '练习按基础识别、理解判断和简单应用三层组织，更适合课堂即时反馈。',
    stage: '随堂练习',
    createdAt: '平台起步资料'
  }
]

const audienceOptions = [
  { label: '大一新生', value: '大一新生' },
  { label: '高年级本科', value: '高年级本科' },
  { label: '研究生课程', value: '研究生课程' },
  { label: '通识课堂', value: '通识课堂' }
]

const periodOptions = [
  { label: '1 课时', value: '1 课时' },
  { label: '2 课时', value: '2 课时' },
  { label: '3 课时', value: '3 课时' }
]

const difficultyOptions = [
  { label: '基础', value: 'easy' },
  { label: '标准', value: 'medium' },
  { label: '进阶', value: 'hard' }
]

function joinNonEmpty(parts, separator = '｜') {
  return parts.map(item => String(item || '').trim()).filter(Boolean).join(separator)
}

function buildMarkdownContext(title, values, sectionTitles, extra = []) {
  const lines = values
    .map(item => `${item.label}：${item.value || '未提供'}`)
    .join('\n')
  return [
    '请生成教师备课与教学资料内容。',
    '请把 content 字段写成 Markdown，不要输出原始 JSON。',
    `请严格使用以下二级标题：${sectionTitles.join('、')}。`,
    '内容要适合教师直接备课使用，避免空泛叙述和后台化术语。',
    ...extra,
    '输入信息如下：',
    lines
  ].join('\n')
}

const pageConfigs = {
  prepMaterials: {
    kind: 'tool',
    resourceType: 'lesson_prep',
    kicker: '备课资料',
    heading: '备课资料',
    description: '先围绕课程主题生成完整备课资料，这是教师端的主操作入口。',
    inputTitle: '备课输入',
    inputDescription: '控制在四个字段内，直接生成可继续使用的一节课资料。',
    generateLabel: '生成备课资料',
    outputTitle: '备课结果',
    outputDescription: '结果会按备课概要、重点、流程和活动分块展示。',
    actions: [
      { label: '我的资料', path: '/teacher/my-materials', primary: false },
      { label: '教案草稿', path: '/teacher/lesson-draft', primary: true }
    ],
    fields: [
      { key: 'courseTopic', label: '课程主题', type: 'text', placeholder: '如：Python 基础语法' },
      { key: 'audience', label: '授课对象', type: 'select', placeholder: '选择授课对象', options: audienceOptions },
      { key: 'periodPlan', label: '课时安排', type: 'select', placeholder: '选择课时', options: periodOptions },
      { key: 'teachingGoals', label: '教学目标', type: 'textarea', rows: 5, placeholder: '简要写本节课希望学生掌握什么' }
    ],
    promptChips: ['Python 基础语法备课', '变量与数据类型备课', '循环结构课堂备课'],
    sectionTitles: ['备课概要', '教学重点', '教学难点', '教学流程', '课堂活动', '课后任务'],
    quickLinks: [
      { label: '教案草稿', copy: '把备课资料继续压缩成课堂流程。', path: '/teacher/lesson-draft' },
      { label: '课堂导入', copy: '单独补开场设计。', path: '/teacher/class-intro' },
      { label: '我的资料', copy: '查看已保存备课资料。', path: '/teacher/my-materials' }
    ],
    buildPayload(values) {
      const topic = values.courseTopic || '教师备课资料'
      return {
        topic,
        difficulty: 'medium',
        subject: values.courseTopic || 'teaching-prep',
        context: buildMarkdownContext(
          '备课资料生成',
          [
            { label: '课程主题', value: values.courseTopic },
            { label: '授课对象', value: values.audience },
            { label: '课时安排', value: values.periodPlan },
            { label: '教学目标', value: values.teachingGoals }
          ],
          this.sectionTitles
        )
      }
    }
  },
  lessonDraft: {
    kind: 'tool',
    resourceType: 'lesson_plan',
    kicker: '教案草稿',
    heading: '教案草稿',
    description: '快速生成教学目标、重难点和课堂过程骨架。',
    inputTitle: '教案输入',
    inputDescription: '保留课程名称、主题、课时和对象四个核心字段。',
    generateLabel: '生成教案草稿',
    outputTitle: '教案结果',
    outputDescription: '结果区按教学目标、过程和反思几个模块展示。',
    actions: [
      { label: '备课资料', path: '/teacher/prep-materials', primary: false },
      { label: '我的资料', path: '/teacher/my-materials', primary: true }
    ],
    fields: [
      { key: 'courseName', label: '课程名称', type: 'text', placeholder: '如：程序设计基础' },
      { key: 'teachingTopic', label: '教学主题', type: 'text', placeholder: '如：变量与数据类型' },
      { key: 'classHours', label: '课时', type: 'select', placeholder: '选择课时', options: periodOptions },
      { key: 'audience', label: '授课对象', type: 'select', placeholder: '选择授课对象', options: audienceOptions }
    ],
    promptChips: ['教学目标与流程', '重难点与练习', '一节课教案骨架'],
    sectionTitles: ['教学目标', '教学重难点', '教学过程', '课堂练习', '教学反思'],
    quickLinks: [
      { label: '知识讲解', copy: '继续补知识点讲稿。', path: '/teacher/knowledge-explanation' },
      { label: '随堂练习', copy: '继续补课堂练习。', path: '/teacher/in-class-exercises' },
      { label: '我的资料', copy: '查看已保存教案。', path: '/teacher/my-materials' }
    ],
    buildPayload(values) {
      const topic = joinNonEmpty([values.courseName, values.teachingTopic], '｜') || '教案草稿'
      return {
        topic,
        difficulty: 'medium',
        subject: values.courseName || values.teachingTopic || 'teaching-plan',
        context: buildMarkdownContext(
          '教案草稿生成',
          [
            { label: '课程名称', value: values.courseName },
            { label: '教学主题', value: values.teachingTopic },
            { label: '课时', value: values.classHours },
            { label: '授课对象', value: values.audience }
          ],
          this.sectionTitles
        )
      }
    }
  },
  classIntro: {
    kind: 'tool',
    resourceType: 'class_intro',
    kicker: '课堂导入',
    heading: '课堂导入',
    description: '快速生成情境、问题和案例式导入内容。',
    inputTitle: '导入输入',
    inputDescription: '只保留主题、基础和导入风格三项关键信息。',
    generateLabel: '生成课堂导入',
    outputTitle: '导入结果',
    outputDescription: '结果会按三种导入方式和导入话术拆分展示。',
    actions: [
      { label: '教案草稿', path: '/teacher/lesson-draft', primary: false },
      { label: '我的资料', path: '/teacher/my-materials', primary: true }
    ],
    fields: [
      { key: 'teachingTopic', label: '教学主题', type: 'text', placeholder: '如：变量与数据类型' },
      { key: 'studentFoundation', label: '学生基础', type: 'textarea', rows: 4, placeholder: '简要写学生已掌握到什么程度' },
      {
        key: 'introStyle',
        label: '导入风格',
        type: 'select',
        placeholder: '选择导入风格',
        options: [
          { label: '情境型', value: '情境型' },
          { label: '问题型', value: '问题型' },
          { label: '案例型', value: '案例型' }
        ]
      }
    ],
    promptChips: ['生活场景导入', '问题式导入', '案例式导入'],
    sectionTitles: ['情境导入', '问题导入', '案例导入', '导入话术'],
    quickLinks: [
      { label: '课堂提问', copy: '补导入后的提问设计。', path: '/teacher/class-questions' },
      { label: '知识讲解', copy: '导入后继续补讲解稿。', path: '/teacher/knowledge-explanation' },
      { label: '我的资料', copy: '查看已保存导入内容。', path: '/teacher/my-materials' }
    ],
    buildPayload(values) {
      const topic = values.teachingTopic || '课堂导入设计'
      return {
        topic,
        difficulty: 'easy',
        subject: values.teachingTopic || 'class-intro',
        context: buildMarkdownContext(
          '课堂导入设计',
          [
            { label: '教学主题', value: values.teachingTopic },
            { label: '学生基础', value: values.studentFoundation },
            { label: '导入风格', value: values.introStyle }
          ],
          this.sectionTitles
        )
      }
    }
  },
  knowledgeExplanation: {
    kind: 'tool',
    resourceType: 'knowledge_script',
    kicker: '知识讲解',
    heading: '知识讲解',
    description: '围绕一个知识点生成课堂可直接使用的讲解稿。',
    inputTitle: '讲解输入',
    inputDescription: '只保留知识点、学科、难度和讲解风格四项信息。',
    generateLabel: '生成讲解稿',
    outputTitle: '讲解结果',
    outputDescription: '结果区会展示解释、重点、易错点和示例讲解。',
    actions: [
      { label: '板书结构', path: '/teacher/blackboard-structure', primary: false },
      { label: '我的资料', path: '/teacher/my-materials', primary: true }
    ],
    fields: [
      { key: 'knowledgePoint', label: '知识点', type: 'text', placeholder: '如：变量与数据类型' },
      { key: 'subject', label: '学科', type: 'text', placeholder: '如：Python / 数学 / 物理' },
      { key: 'difficulty', label: '难度', type: 'select', placeholder: '选择难度', options: difficultyOptions },
      {
        key: 'explanationStyle',
        label: '讲解风格',
        type: 'select',
        placeholder: '选择讲解风格',
        options: [
          { label: '通俗讲解', value: '通俗讲解' },
          { label: '逻辑推进', value: '逻辑推进' },
          { label: '例子带入', value: '例子带入' }
        ]
      }
    ],
    promptChips: ['定义 + 例子', '重点与易错点', '课堂可讲稿'],
    sectionTitles: ['通俗解释', '重点提示', '易错点', '示例讲解'],
    quickLinks: [
      { label: '随堂练习', copy: '为讲解稿配课堂练习。', path: '/teacher/in-class-exercises' },
      { label: '板书结构', copy: '继续补板书主干。', path: '/teacher/blackboard-structure' },
      { label: '我的资料', copy: '查看已保存讲解稿。', path: '/teacher/my-materials' }
    ],
    buildPayload(values) {
      const topic = values.knowledgePoint || '知识点讲解稿'
      return {
        topic,
        difficulty: values.difficulty || 'medium',
        subject: values.subject || values.knowledgePoint || 'knowledge-script',
        context: buildMarkdownContext(
          '知识点讲解稿',
          [
            { label: '知识点', value: values.knowledgePoint },
            { label: '学科', value: values.subject },
            { label: '难度', value: difficultyLabel(values.difficulty) },
            { label: '讲解风格', value: values.explanationStyle }
          ],
          this.sectionTitles
        )
      }
    }
  },
  inClassExercises: {
    kind: 'tool',
    resourceType: 'classroom_exercise',
    kicker: '随堂练习',
    heading: '随堂练习',
    description: '根据知识点快速生成课堂可直接使用的练习题与答案。',
    inputTitle: '练习输入',
    inputDescription: '控制在知识点、题型、难度和数量四个字段内。',
    generateLabel: '生成随堂练习',
    outputTitle: '练习结果',
    outputDescription: '结果按练习题、参考答案和简要解析分块展示。',
    actions: [
      { label: '题库素材', path: '/teacher/question-bank', primary: false },
      { label: '我的资料', path: '/teacher/my-materials', primary: true }
    ],
    fields: [
      { key: 'knowledgePoint', label: '知识点', type: 'text', placeholder: '如：变量与数据类型' },
      {
        key: 'questionType',
        label: '题型',
        type: 'select',
        placeholder: '选择题型',
        options: [
          { label: '选择题为主', value: '选择题为主' },
          { label: '填空 / 判断', value: '填空 / 判断' },
          { label: '简单应用题', value: '简单应用题' }
        ]
      },
      { key: 'difficulty', label: '难度', type: 'select', placeholder: '选择难度', options: difficultyOptions },
      {
        key: 'quantity',
        label: '数量',
        type: 'select',
        placeholder: '选择数量',
        options: [
          { label: '3 题', value: '3 题' },
          { label: '5 题', value: '5 题' },
          { label: '8 题', value: '8 题' }
        ]
      }
    ],
    promptChips: ['基础识别题', '理解判断题', '课堂即时应用题'],
    sectionTitles: ['练习题', '参考答案', '简要解析'],
    quickLinks: [
      { label: '课堂提问', copy: '练习前后补提问设计。', path: '/teacher/class-questions' },
      { label: '题库素材', copy: '查看现有题型方向。', path: '/teacher/question-bank' },
      { label: '我的资料', copy: '查看已保存练习稿。', path: '/teacher/my-materials' }
    ],
    buildPayload(values) {
      const topic = values.knowledgePoint || '随堂练习生成'
      return {
        topic,
        difficulty: values.difficulty || 'medium',
        subject: values.knowledgePoint || 'classroom-exercise',
        context: buildMarkdownContext(
          '随堂练习生成',
          [
            { label: '知识点', value: values.knowledgePoint },
            { label: '题型', value: values.questionType },
            { label: '难度', value: difficultyLabel(values.difficulty) },
            { label: '数量', value: values.quantity }
          ],
          this.sectionTitles,
          ['请用课堂练习的形式输出，题干清晰，答案和解析要能直接给教师使用。']
        )
      }
    }
  },
  classQuestions: {
    kind: 'tool',
    resourceType: 'class_question',
    kicker: '课堂提问',
    heading: '课堂提问',
    description: '围绕主题生成基础、启发、讨论和追问问题。',
    inputTitle: '提问输入',
    inputDescription: '只保留教学主题、提问目标和难度三个核心字段。',
    generateLabel: '生成课堂提问',
    outputTitle: '提问结果',
    outputDescription: '结果区按基础、启发、讨论和追问问题拆分展示。',
    actions: [
      { label: '课堂导入', path: '/teacher/class-intro', primary: false },
      { label: '我的资料', path: '/teacher/my-materials', primary: true }
    ],
    fields: [
      { key: 'teachingTopic', label: '教学主题', type: 'text', placeholder: '如：变量与数据类型' },
      { key: 'questionGoal', label: '提问目标', type: 'textarea', rows: 4, placeholder: '如：检查理解 / 引发讨论 / 课堂收束' },
      { key: 'difficulty', label: '难度', type: 'select', placeholder: '选择难度', options: difficultyOptions }
    ],
    promptChips: ['导入提问', '理解检查提问', '课堂收束提问'],
    sectionTitles: ['基础问题', '启发式问题', '讨论问题', '追问问题'],
    quickLinks: [
      { label: '课堂导入', copy: '把提问放回课堂开场。', path: '/teacher/class-intro' },
      { label: '随堂练习', copy: '提问后继续补课堂练习。', path: '/teacher/in-class-exercises' },
      { label: '我的资料', copy: '查看已保存提问稿。', path: '/teacher/my-materials' }
    ],
    buildPayload(values) {
      const topic = values.teachingTopic || '课堂提问生成'
      return {
        topic,
        difficulty: values.difficulty || 'medium',
        subject: values.teachingTopic || 'class-question',
        context: buildMarkdownContext(
          '课堂提问生成',
          [
            { label: '教学主题', value: values.teachingTopic },
            { label: '提问目标', value: values.questionGoal },
            { label: '难度', value: difficultyLabel(values.difficulty) }
          ],
          this.sectionTitles
        )
      }
    }
  },
  blackboardStructure: {
    kind: 'tool',
    resourceType: 'blackboard_structure',
    kicker: '板书结构',
    heading: '板书结构',
    description: '根据教学主题快速生成板书主干与展示顺序。',
    inputTitle: '板书输入',
    inputDescription: '保留教学主题、知识点和展示形式三个必要字段。',
    generateLabel: '生成板书结构',
    outputTitle: '板书结果',
    outputDescription: '结果会拆成标题、一级结构、二级要点和展示顺序。',
    actions: [
      { label: '知识讲解', path: '/teacher/knowledge-explanation', primary: false },
      { label: '我的资料', path: '/teacher/my-materials', primary: true }
    ],
    fields: [
      { key: 'teachingTopic', label: '教学主题', type: 'text', placeholder: '如：Python 基础语法' },
      { key: 'knowledgePoints', label: '知识点', type: 'textarea', rows: 4, placeholder: '简要写本节课的几个核心知识点' },
      {
        key: 'displayFormat',
        label: '展示形式',
        type: 'select',
        placeholder: '选择展示形式',
        options: [
          { label: '纲要式', value: '纲要式' },
          { label: '流程式', value: '流程式' },
          { label: '对比式', value: '对比式' }
        ]
      }
    ],
    promptChips: ['概念层级板书', '流程型板书', '对比型板书'],
    sectionTitles: ['板书标题', '一级结构', '二级要点', '课堂展示顺序'],
    quickLinks: [
      { label: '知识讲解', copy: '按板书主干继续补讲解稿。', path: '/teacher/knowledge-explanation' },
      { label: '课程图谱', copy: '回看课程结构关系。', path: '/teacher/course-graph' },
      { label: '我的资料', copy: '查看已保存板书结构。', path: '/teacher/my-materials' }
    ],
    buildPayload(values) {
      const topic = values.teachingTopic || '板书结构生成'
      return {
        topic,
        difficulty: 'medium',
        subject: values.teachingTopic || 'blackboard-structure',
        context: buildMarkdownContext(
          '板书结构生成',
          [
            { label: '教学主题', value: values.teachingTopic },
            { label: '知识点', value: values.knowledgePoints },
            { label: '展示形式', value: values.displayFormat }
          ],
          this.sectionTitles,
          ['请优先输出适合课堂展示的主干结构，不要堆叠过多细节。']
        )
      }
    }
  },
  resources: {
    kind: 'resource-board',
    kicker: '教学资源',
    heading: '教学资源',
    description: '统一沉淀备课资料、教案、导入、练习、提问和板书内容。',
    mainTitle: '教学资源中心',
    mainDescription: '当前先承接教师端生成结果，不扩展学生管理、班级管理或作业批改后台。',
    actions: [
      { label: '生成资料', path: '/teacher/prep-materials', primary: true },
      { label: '我的资料', path: '/teacher/my-materials', primary: false }
    ],
    overviewCards: [
      { title: '备课资料', copy: '保存完整备课资料和教案草稿。' },
      { title: '课堂辅助', copy: '保存导入、讲解、提问、练习和板书结果。' },
      { title: '复用资料', copy: '后续继续作为教师备课的可复用内容池。' }
    ],
    quickLinks: [
      { label: '备课资料', copy: '继续生成本次课堂主资料。', path: '/teacher/prep-materials' },
      { label: '课程图谱', copy: '查看课程结构关系。', path: '/teacher/course-graph' },
      { label: 'AI 助手', copy: '继续追问备课问题。', path: '/teacher/ai-assistant' }
    ]
  },
  myMaterials: {
    kind: 'resource-board',
    kicker: '我的资料',
    heading: '我的资料',
    description: '查看已保存的备课资料、导入、练习、提问和板书结构。',
    mainTitle: '已保存资料',
    mainDescription: '教师端生成结果会优先沉淀到这里，便于下次继续修改与复用。',
    actions: [
      { label: '生成资料', path: '/teacher/prep-materials', primary: true },
      { label: '教学资源', path: '/teacher/resources', primary: false }
    ],
    overviewCards: [
      { title: '教案与备课', copy: '集中查看完整备课资料与教案草稿。' },
      { title: '课堂内容', copy: '集中查看导入、讲解稿、提问和练习。' },
      { title: '板书结构', copy: '沉淀板书主干和课堂展示顺序。' }
    ],
    quickLinks: [
      { label: '教案草稿', copy: '继续补课堂流程。', path: '/teacher/lesson-draft' },
      { label: '随堂练习', copy: '继续补课堂练习。', path: '/teacher/in-class-exercises' },
      { label: '板书结构', copy: '继续补板书主干。', path: '/teacher/blackboard-structure' }
    ]
  },
  courseGraph: {
    kind: 'overview',
    kicker: '课程图谱',
    heading: '课程图谱',
    description: '当前只保留教学结构参考入口，不扩展复杂课程管理后台。',
    mainTitle: '课程结构入口',
    mainDescription: '用于回看课程主题、知识点关系和课堂讲解顺序，帮助教师组织一节课的结构。',
    actions: [
      { label: '知识讲解', path: '/teacher/knowledge-explanation', primary: true },
      { label: '板书结构', path: '/teacher/blackboard-structure', primary: false }
    ],
    overviewCards: [
      { eyebrow: '用途', title: '梳理知识顺序', copy: '先看主题和知识点关系，再决定先讲什么、后练什么。' },
      { eyebrow: '联动', title: '连接讲解与板书', copy: '适合和知识讲解稿、板书结构页一起使用。' },
      { eyebrow: '边界', title: '不做后台系统', copy: '这里只做结构参考，不加入学生、成绩或班级能力分析。' }
    ],
    statusItems: [
      { title: '当前定位', copy: '服务教师备课结构梳理，不跳到学生管理或考试管理。' },
      { title: '推荐动作', copy: '看完图谱后回到知识讲解或板书结构页继续生成。' }
    ],
    quickLinks: [
      { label: '知识讲解', copy: '继续补课堂讲解稿。', path: '/teacher/knowledge-explanation' },
      { label: '板书结构', copy: '继续补板书主干。', path: '/teacher/blackboard-structure' },
      { label: '教学资源', copy: '查看已沉淀教学资料。', path: '/teacher/resources' }
    ]
  },
  questionBank: {
    kind: 'overview',
    kicker: '题库素材',
    heading: '题库素材',
    description: '保留课堂练习素材入口，不扩展考试管理和大型组卷系统。',
    mainTitle: '练习素材入口',
    mainDescription: '更适合作为教师课堂练习和提问设计的参考入口，帮助快速收束题型方向。',
    actions: [
      { label: '随堂练习', path: '/teacher/in-class-exercises', primary: true },
      { label: '课堂提问', path: '/teacher/class-questions', primary: false }
    ],
    overviewCards: [
      { eyebrow: '用途', title: '课堂即时练习参考', copy: '优先服务当堂识别题、理解题和简易应用题。' },
      { eyebrow: '联动', title: '配合练习页生成', copy: '先看题型方向，再回到随堂练习页生成可用内容。' },
      { eyebrow: '边界', title: '不扩展考试功能', copy: '不会出现考试管理、成绩管理或复杂组卷入口。' }
    ],
    statusItems: [
      { title: '当前定位', copy: '这里只做教师备课时的轻量题型素材参考。' },
      { title: '推荐动作', copy: '先定题型，再去随堂练习页生成课堂内容。' }
    ],
    quickLinks: [
      { label: '随堂练习', copy: '继续生成课堂练习。', path: '/teacher/in-class-exercises' },
      { label: '课堂提问', copy: '配套生成提问设计。', path: '/teacher/class-questions' },
      { label: '我的资料', copy: '查看已保存练习资料。', path: '/teacher/my-materials' }
    ]
  },
  aiAssistant: {
    kind: 'overview',
    kicker: 'AI 助手',
    heading: 'AI 助手',
    description: '围绕备课资料、讲解、练习和提问继续追问，不扩展复杂业务。',
    mainTitle: 'AI 教学助手入口',
    mainDescription: '当你已经生成主资料后，可以在这里继续追问导入、讲解表达、练习组织或课堂互动问题。',
    actions: [
      { label: '备课资料', path: '/teacher/prep-materials', primary: true },
      { label: '我的资料', path: '/teacher/my-materials', primary: false }
    ],
    overviewCards: [
      { eyebrow: '追问方向', title: '导入与开场', copy: '继续追问课堂开场怎么更自然、怎么更快进入主题。' },
      { eyebrow: '追问方向', title: '讲解与练习', copy: '继续追问讲解顺序、练习节奏和课堂回收方式。' },
      { eyebrow: '追问方向', title: '板书与互动', copy: '继续追问板书主干、提问节奏和课堂互动表达。' }
    ],
    statusItems: [
      { title: '当前定位', copy: '只做教师端备课辅助，不接学生、班级和成绩场景。' },
      { title: '推荐动作', copy: '先生成一份主资料，再回来做更细的追问。' }
    ],
    quickLinks: [
      { label: '课堂导入', copy: '继续打磨课堂开场。', path: '/teacher/class-intro' },
      { label: '知识讲解', copy: '继续打磨讲解稿。', path: '/teacher/knowledge-explanation' },
      { label: '板书结构', copy: '继续打磨板书主干。', path: '/teacher/blackboard-structure' }
    ]
  },
  teachingPath: {
    kind: 'overview',
    kicker: '教学路径',
    heading: '教学路径',
    description: '轻量查看一节课从导入到讲解与练习的教学路径参考。',
    mainTitle: '教学路径参考',
    mainDescription: '当前只作为教师备课节奏参考，不扩展成复杂教学流程配置系统。',
    actions: [
      { label: '教案草稿', path: '/teacher/lesson-draft', primary: true },
      { label: '板书结构', path: '/teacher/blackboard-structure', primary: false }
    ],
    overviewCards: [
      { eyebrow: '阶段 01', title: '导入与问题建立', copy: '先用导入和基础提问让学生进入课堂主题。' },
      { eyebrow: '阶段 02', title: '讲解与示例展开', copy: '用讲解稿和板书结构支撑课堂主干。' },
      { eyebrow: '阶段 03', title: '练习与课堂回收', copy: '用随堂练习和追问问题回收重点。' }
    ],
    statusItems: [
      { title: '当前定位', copy: '只做教师备课路径参考，不做学生管理或课堂考核后台。' },
      { title: '推荐动作', copy: '结合教案、练习和板书页一起看，最容易组织完整一节课。' }
    ],
    quickLinks: [
      { label: '教案草稿', copy: '把路径变成课堂流程。', path: '/teacher/lesson-draft' },
      { label: '随堂练习', copy: '按路径补课堂练习。', path: '/teacher/in-class-exercises' },
      { label: '课堂提问', copy: '按路径补互动问题。', path: '/teacher/class-questions' }
    ]
  }
}

const profileData = ref(null)
const allResources = ref([])
const currentResource = ref(null)
const resultSections = ref([])
const generating = ref(false)
const formState = reactive({})

const page = computed(() => pageConfigs[pageKey.value] || pageConfigs.prepMaterials)

const currentMode = computed(() => {
  const map = {
    prepMaterials: '备课主线',
    lessonDraft: '教案草稿',
    classIntro: '课堂导入',
    knowledgeExplanation: '知识讲解',
    inClassExercises: '随堂练习',
    classQuestions: '课堂提问',
    blackboardStructure: '板书结构'
  }
  return map[pageKey.value] || '教学资料'
})

const defaultFieldValues = computed(() => {
  const entries = (page.value.fields || []).map(field => [field.key, field.defaultValue ?? ''])
  return Object.fromEntries(entries)
})

const canGenerate = computed(() => {
  if (page.value.kind !== 'tool') return true
  return Object.values(formState).some(value => String(value || '').trim())
})

const historyRecords = computed(() => {
  if (!page.value.resourceType) return []
  return allResources.value
    .filter(item => item.resource_type === page.value.resourceType)
    .slice(0, 6)
})

const displayResources = computed(() => {
  const saved = allResources.value.filter(item => TEACHING_RESOURCE_TYPES.includes(item.resource_type))
  return saved.length ? saved : starterResources
})

const saveStatusTitle = computed(() => {
  if (currentResource.value?.id) return '本次结果已保存'
  return '生成后自动保存'
})

const saveStatusCopy = computed(() => {
  if (currentResource.value?.id) {
    return `已保存为「${currentResource.value.title || page.value.heading}」，可直接在“我的资料”继续查看。`
  }
  return '当前教师端生成页会在生成时自动写入现有资源中心，无需新建独立资料表。'
})

onMounted(async () => {
  resetFormState()
  await Promise.all([loadProfileData(), loadResources()])
})

watch(pageKey, async () => {
  resetFormState()
  currentResource.value = null
  resultSections.value = []
  await loadResources()
})

function resetFormState() {
  Object.keys(formState).forEach(key => delete formState[key])
  Object.entries(defaultFieldValues.value).forEach(([key, value]) => {
    formState[key] = value
  })
}

async function loadProfileData() {
  if (!user.value?.id) return
  try {
    const data = await api.getProfile(user.value.id)
    if (data.exists) profileData.value = data.profile
  } catch {}
}

async function loadResources() {
  if (!user.value?.id) return
  try {
    const data = await api.getUserResources(user.value.id, { limit: 120 })
    allResources.value = (data.resources || []).map(normalizeResource)
  } catch {
    allResources.value = []
  }
}

function normalizeResource(resource = {}) {
  return {
    ...resource,
    content: normalizeContentValue(resource.content),
    content_preview: normalizeContentValue(resource.content_preview || resource.content).slice(0, 120)
  }
}

function normalizeContentValue(value) {
  if (Array.isArray(value) || (value && typeof value === 'object')) {
    return JSON.stringify(value, null, 2)
  }
  return String(value || '').trim()
}

function typeLabel(type) {
  return RESOURCE_LABELS[type] || String(type || '教学资料')
}

function difficultyLabel(value) {
  return difficultyOptions.find(item => item.value === value)?.label || '标准'
}

function applyPrompt(prompt) {
  const field = page.value.fields?.find(item => item.type === 'textarea') || page.value.fields?.[1] || page.value.fields?.[0]
  if (!field) return
  formState[field.key] = prompt
}

async function generateResult() {
  if (!page.value.resourceType) return
  if (!user.value?.id) {
    ElMessage.warning('请先登录后再生成内容')
    return
  }

  const payload = page.value.buildPayload(formState)
  generating.value = true
  try {
    const resource = await api.generateResource({
      resource_type: page.value.resourceType,
      topic: payload.topic,
      user_id: user.value.id,
      profile: profileData.value,
      difficulty: payload.difficulty,
      subject: payload.subject,
      context: payload.context
    })
    currentResource.value = normalizeResource(resource)
    resultSections.value = extractSections(currentResource.value.content, page.value.sectionTitles)
    await loadResources()
    ElMessage.success('已生成并保存到我的教学资料')
  } catch {
    ElMessage.error('生成失败，请稍后重试')
  } finally {
    generating.value = false
  }
}

function saveResult() {
  if (!currentResource.value?.id) {
    ElMessage.warning('请先生成结果，生成时会自动保存')
    return
  }
  ElMessage.success('当前结果已保存在我的教学资料')
  router.push('/teacher/my-materials')
}

async function loadHistoryRecord(item) {
  if (!user.value?.id || !item?.id) return
  try {
    const detail = await api.getResourceDetail(item.id, user.value.id)
    currentResource.value = normalizeResource({ ...item, ...detail })
    resultSections.value = extractSections(currentResource.value.content, page.value.sectionTitles)
    ElMessage.success('已载入历史记录')
  } catch {
    currentResource.value = normalizeResource(item)
    resultSections.value = extractSections(currentResource.value.content, page.value.sectionTitles)
  }
}

async function copyResult() {
  if (!resultSections.value.length) {
    ElMessage.warning('当前还没有可复制的结果')
    return
  }
  const text = resultSections.value.map(item => `${item.title}\n${item.text}`).join('\n\n')
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success('内容已复制')
  } catch {
    ElMessage.warning('复制失败，请手动选择内容')
  }
}

function extractSections(content, titles = []) {
  const normalized = normalizeContentValue(content)
  const objectPayload = tryParseJson(normalized)
  if (objectPayload && !Array.isArray(objectPayload)) {
    const mapped = titles
      .map(title => ({
        title,
        text: normalizeContentValue(objectPayload[title])
      }))
      .filter(item => item.text)
    if (mapped.length) return mapped
  }

  const buckets = new Map()
  let activeTitle = ''
  for (const line of normalized.split(/\r?\n/)) {
    const matchedTitle = matchSectionTitle(line, titles)
    if (matchedTitle) {
      activeTitle = matchedTitle
      if (!buckets.has(activeTitle)) buckets.set(activeTitle, [])
      continue
    }
    if (!activeTitle) continue
    buckets.get(activeTitle).push(line)
  }

  const sections = titles
    .map(title => ({
      title,
      text: (buckets.get(title) || []).join('\n').trim()
    }))
    .filter(item => item.text)

  if (sections.length) return sections
  return [{ title: titles[0] || '生成结果', text: normalized }]
}

function matchSectionTitle(line, titles) {
  const normalized = String(line || '')
    .trim()
    .replace(/^#+\s*/, '')
    .replace(/^\d+[、.)．]\s*/, '')
    .replace(/^\*\*\s*/, '')
    .replace(/\*\*$/, '')
    .replace(/：$/, '')
    .trim()

  return titles.find(title => normalized === title)
}

function tryParseJson(value) {
  if (typeof value !== 'string') return null
  const text = value.trim()
  if (!text.startsWith('{')) return null
  try {
    return JSON.parse(text)
  } catch {
    return null
  }
}

function formatDate(value) {
  if (!value) return '刚刚'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return String(value)
  return date.toLocaleDateString('zh-CN')
}
</script>

<style scoped>
.teacher-section-page,
.tool-side,
.saved-list,
.mini-list,
.overview-cards,
.field-stack,
.history-list {
  display: grid;
  gap: 18px;
}

.page-hero,
.input-card,
.output-card,
.side-card,
.board-main,
.overview-main {
  padding: 30px;
}

.hero-shell {
  display: flex;
  align-items: end;
  justify-content: space-between;
  gap: 20px;
}

.hero-shell h2,
.card-head h3 {
  margin: 10px 0 0;
  color: var(--ink-strong);
  letter-spacing: -0.04em;
}

.hero-shell h2 {
  font-size: clamp(1.95rem, 1.72rem + 0.72vw, 2.65rem);
  line-height: 1.14;
}

.hero-shell p,
.card-head p,
.output-block p,
.mini-item p,
.overview-card p,
.saved-card p,
.link-card span,
.history-card p,
.empty-state p {
  color: var(--ink-soft);
  line-height: 1.72;
}

.hero-actions,
.button-row,
.chip-row,
.save-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.tool-grid {
  display: grid;
  grid-template-columns: minmax(320px, 0.9fr) minmax(360px, 1.05fr) 300px;
  gap: 20px;
  align-items: start;
}

.board-grid,
.overview-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 20px;
  align-items: start;
}

.card-head {
  display: flex;
  align-items: start;
  justify-content: space-between;
  gap: 16px;
}

.compact-head {
  margin-bottom: 2px;
}

.count-chip,
.feature-badge {
  display: inline-flex;
  align-items: center;
  min-height: 30px;
  padding: 0 12px;
  border-radius: 999px;
  background: rgba(238, 242, 255, 0.9);
  color: var(--brand-700);
  font-size: 0.76rem;
  font-weight: 700;
  white-space: nowrap;
}

.count-chip.soft {
  background: rgba(245, 244, 240, 0.92);
  color: var(--ink-soft);
}

.field-item,
.field-item :deep(.el-textarea),
.field-item :deep(.el-select),
.field-item :deep(.el-input) {
  width: 100%;
}

.field-item {
  display: grid;
  gap: 8px;
}

.field-item span {
  color: var(--ink-faint);
  font-size: 0.78rem;
  font-weight: 700;
  letter-spacing: 0.04em;
}

.prompt-chip,
.primary-btn,
.secondary-btn,
.mini-btn,
.history-card,
.link-card {
  transition:
    transform var(--motion-fast) var(--ease-standard),
    box-shadow var(--motion-fast) var(--ease-standard),
    border-color var(--motion-fast) var(--ease-standard);
}

.prompt-chip,
.secondary-btn,
.mini-btn,
.history-card,
.link-card {
  border: 1px solid rgba(84, 88, 96, 0.08);
  background: rgba(255, 255, 255, 0.84);
  color: var(--ink-default);
}

.prompt-chip {
  min-height: 36px;
  padding: 0 14px;
  border-radius: 999px;
  font-size: 0.82rem;
}

.primary-btn,
.secondary-btn {
  min-height: 46px;
  padding: 0 22px;
  border-radius: 999px;
  font-weight: 700;
}

.compact-btn {
  min-height: 40px;
  width: 100%;
}

.mini-btn {
  min-height: 34px;
  padding: 0 12px;
  border-radius: 999px;
  font-size: 0.76rem;
  font-weight: 700;
}

.primary-btn {
  border: none;
  background: var(--brand-600);
  color: #fff;
  box-shadow: 0 14px 24px rgba(94, 117, 162, 0.2);
}

.result-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.output-list,
.link-list {
  display: grid;
  gap: 14px;
  margin-top: 18px;
}

.output-block,
.mini-item,
.overview-card,
.saved-card,
.history-card,
.link-card {
  border: 1px solid rgba(84, 88, 96, 0.08);
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.78);
  box-shadow: 0 10px 22px rgba(34, 37, 41, 0.04);
}

.output-block,
.mini-item,
.overview-card,
.saved-card,
.history-card,
.link-card {
  padding: 18px;
}

.output-block strong,
.mini-item strong,
.overview-card strong,
.saved-card strong,
.history-card strong,
.link-card strong,
.empty-state strong,
.save-title {
  display: block;
  color: var(--ink-strong);
  font-size: 0.98rem;
}

.save-card p {
  margin: 10px 0 0;
}

.history-card,
.link-card {
  text-align: left;
}

.history-card span,
.saved-top small,
.saved-stage,
.overview-card span {
  color: var(--ink-faint);
  font-size: 0.76rem;
}

.history-card span {
  display: block;
  margin-top: 8px;
}

.history-card p {
  margin: 10px 0 0;
  font-size: 0.84rem;
}

.saved-top {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.saved-stage {
  display: inline-flex;
  align-items: center;
  min-height: 28px;
  margin-top: 10px;
  padding: 0 10px;
  border-radius: 999px;
  background: rgba(245, 244, 240, 0.92);
  border: 1px solid rgba(84, 88, 96, 0.08);
}

.overview-cards {
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin-top: 18px;
}

.overview-card span {
  display: block;
  margin-bottom: 8px;
  font-weight: 700;
  letter-spacing: 0.08em;
}

.empty-state,
.mini-empty {
  display: grid;
  place-items: center;
  padding: 28px;
  text-align: center;
}

.empty-state {
  min-height: 280px;
}

.mini-empty {
  min-height: 100px;
}

.prompt-chip:hover,
.primary-btn:hover,
.secondary-btn:hover,
.mini-btn:hover,
.history-card:hover,
.link-card:hover {
  transform: translateY(-1px);
}

@media (max-width: 1260px) {
  .tool-grid,
  .board-grid,
  .overview-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 980px) {
  .hero-shell,
  .card-head {
    flex-direction: column;
    align-items: start;
  }

  .overview-cards {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .page-hero,
  .input-card,
  .output-card,
  .side-card,
  .board-main,
  .overview-main {
    padding: 22px;
  }

  .hero-actions,
  .button-row,
  .save-actions {
    width: 100%;
    flex-direction: column;
  }

  .primary-btn,
  .secondary-btn,
  .mini-btn,
  .link-card {
    width: 100%;
  }
}
</style>
