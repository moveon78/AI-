<template>
  <div class="page-stack graduate-section-page">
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
          <span class="count-chip">{{ currentStageLabel }}</span>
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
            保存到资源中心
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
              复制文本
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
          <strong>等待生成结果</strong>
          <p>先填写左侧关键信息，再生成当前论文辅助内容。</p>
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
            <button type="button" class="primary-btn compact-btn" @click="router.push('/graduate/resources')">
              查看资源中心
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
              <p>{{ item.content_preview || '已保存一份可继续使用的生成结果。' }}</p>
            </button>
          </div>
          <div v-else class="mini-empty">
            <span>还没有历史记录</span>
          </div>
        </section>

        <section class="section-card side-card">
          <h3>相关资源</h3>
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

    <section v-else-if="page.kind === 'hub'" class="hub-grid">
      <article class="section-card hub-main">
        <div class="card-head">
          <div>
            <h3>论文辅助入口</h3>
            <p>当前先把选题、开题、结构、表达和文献摘要接成一条最小可用主线。</p>
          </div>
        </div>

        <div class="hub-card-grid">
          <button
            v-for="item in paperToolCards"
            :key="item.path"
            type="button"
            class="hub-card"
            @click="router.push(item.path)"
          >
            <div class="hub-card-top">
              <span class="hub-badge">{{ item.badge }}</span>
              <span class="count-chip soft">{{ item.count }} 条历史</span>
            </div>
            <div class="hub-card-body">
              <strong>{{ item.title }}</strong>
              <p>{{ item.copy }}</p>
            </div>
            <div class="hub-card-foot">
              <small>{{ item.hint }}</small>
              <span class="hub-arrow">进入</span>
            </div>
          </button>
        </div>
      </article>

      <aside class="hub-side">
        <section class="section-card side-card">
          <h3>最近生成</h3>
          <div class="history-list">
            <button
              v-for="item in recentGraduateResources"
              :key="item.id"
              type="button"
              class="history-card"
              @click="router.push('/graduate/resources')"
            >
              <strong>{{ item.title }}</strong>
              <span>{{ typeLabel(item.resource_type) }} · {{ formatDate(item.created_at) }}</span>
              <p>{{ item.content_preview || '已保存到研究资源中心。' }}</p>
            </button>
          </div>
          <div v-if="!recentGraduateResources.length" class="mini-empty">
            <span>生成后会自动沉淀到资源中心</span>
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
            <span class="saved-stage">{{ item.topic || item.stage || '研究资料' }}</span>
          </article>
        </div>
      </article>

      <aside class="board-side">
        <section class="section-card side-card">
          <h3>资源分类</h3>
          <div class="mini-list">
            <article v-for="item in page.overviewCards" :key="item.title" class="mini-item">
              <strong>{{ item.title }}</strong>
              <p>{{ item.copy }}</p>
            </article>
          </div>
        </section>

        <section class="section-card side-card">
          <h3>下一步建议</h3>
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
const pageKey = computed(() => route.meta.gradPageKey || 'paperAssistant')

const RESEARCH_RESOURCE_TYPES = [
  'thesis_topic',
  'proposal_outline',
  'paper_outline',
  'academic_rewrite',
  'literature_summary'
]

const RESOURCE_LABELS = {
  thesis_topic: '选题助手',
  proposal_outline: '开题辅助',
  paper_outline: '结构生成',
  academic_rewrite: '表达优化',
  literature_summary: '速读摘要'
}

const starterResources = [
  {
    id: 'starter-1',
    resource_type: 'thesis_topic',
    title: '人工智能方向选题观察清单',
    content_preview: '先从研究对象、应用场景、方法路径和数据来源四个角度收束选题方向。',
    stage: '选题',
    createdAt: '平台起步资料'
  },
  {
    id: 'starter-2',
    resource_type: 'proposal_outline',
    title: '开题报告骨架模板',
    content_preview: '按研究背景、研究意义、研究内容、研究方法和进度安排五部分组织开题框架。',
    stage: '开题',
    createdAt: '平台起步资料'
  },
  {
    id: 'starter-3',
    resource_type: 'literature_summary',
    title: '文献速读提炼模板',
    content_preview: '阅读文献时优先记录研究问题、方法、结论和可借鉴内容，减少无效摘抄。',
    stage: '文献速读',
    createdAt: '平台起步资料'
  }
]

const difficultyOptions = [
  { label: '轻量起步', value: 'easy' },
  { label: '中等推进', value: 'medium' },
  { label: '有挑战', value: 'hard' }
]

function joinNonEmpty(parts, separator = '｜') {
  return parts.map(item => String(item || '').trim()).filter(Boolean).join(separator)
}

function buildMarkdownContext(title, values, sectionTitles, extra = []) {
  const lines = values
    .map(item => `${item.label}：${item.value || '未提供'}`)
    .join('\n')
  return [
    '请生成研究生论文辅助内容。',
    '请把 content 字段写成 Markdown，不要输出原始 JSON。',
    `请严格使用以下二级标题：${sectionTitles.join('、')}。`,
    '每个部分只写与当前任务直接相关的内容，表达简洁，不要空话。',
    ...extra,
    '输入信息如下：',
    lines
  ].join('\n')
}

const pageConfigs = {
  paperAssistant: {
    kind: 'hub',
    kicker: '论文辅助',
    heading: '论文辅助',
    description: '先从选题、开题、结构、表达和文献摘要里挑一个当前最需要推进的入口。',
    actions: [
      { label: '研究资源中心', path: '/graduate/resources', primary: true },
      { label: '研究学习路径', path: '/graduate/learning-path', primary: false }
    ]
  },
  topicAssistant: {
    kind: 'tool',
    resourceType: 'thesis_topic',
    kicker: '论文选题',
    heading: '选题助手',
    description: '生成选题建议与可行性分析。',
    inputTitle: '选题输入',
    inputDescription: '保留四个必要字段，先把研究方向说清楚。',
    generateLabel: '生成选题建议',
    outputTitle: '选题结果',
    outputDescription: '结果会按块展示，并自动保存到研究资源中心。',
    actions: [
      { label: '资源中心', path: '/graduate/resources', primary: false },
      { label: '开题辅助', path: '/graduate/proposal-assistant', primary: true }
    ],
    fields: [
      { key: 'majorDirection', label: '专业方向', type: 'text', placeholder: '如：人工智能与教育技术' },
      { key: 'interestTopic', label: '兴趣主题', type: 'text', placeholder: '如：个性化学习支持' },
      { key: 'researchBasis', label: '研究基础', type: 'textarea', rows: 5, placeholder: '简要写已有课程、项目或资料基础' },
      { key: 'expectedDifficulty', label: '期望难度', type: 'select', placeholder: '选择难度', options: difficultyOptions }
    ],
    promptChips: ['人工智能 + 教育技术', '数据分析 + 专业应用', '大模型 + 个性化学习'],
    sectionTitles: ['选题建议', '研究背景', '可行性分析', '可能创新点', '后续研究建议'],
    quickLinks: [
      { label: '开题辅助', copy: '继续生成开题背景与方法。', path: '/graduate/proposal-assistant' },
      { label: '结构生成', copy: '把选题扩成论文结构。', path: '/graduate/structure-generator' },
      { label: '资源中心', copy: '查看已保存的选题建议。', path: '/graduate/resources' }
    ],
    buildPayload(values) {
      const topic = joinNonEmpty([values.majorDirection, values.interestTopic], '｜') || '研究生论文选题'
      return {
        topic,
        difficulty: values.expectedDifficulty || 'medium',
        subject: values.majorDirection || 'graduate-research',
        context: buildMarkdownContext(
          '论文选题助手',
          [
            { label: '专业方向', value: values.majorDirection },
            { label: '兴趣主题', value: values.interestTopic },
            { label: '研究基础', value: values.researchBasis },
            { label: '期望难度', value: difficultyLabel(values.expectedDifficulty) }
          ],
          this.sectionTitles,
          ['请给出 2 到 3 个可继续论证的方向，但整体保持精炼。']
        )
      }
    }
  },
  proposalAssistant: {
    kind: 'tool',
    resourceType: 'proposal_outline',
    kicker: '开题报告',
    heading: '开题辅助',
    description: '生成开题骨架与技术路线。',
    inputTitle: '开题输入',
    inputDescription: '围绕题目、方向、对象和目标组织输入。',
    generateLabel: '生成开题框架',
    outputTitle: '开题结果',
    outputDescription: '生成后会按开题常用模块分块展示。',
    actions: [
      { label: '资源中心', path: '/graduate/resources', primary: false },
      { label: '结构生成', path: '/graduate/structure-generator', primary: true }
    ],
    fields: [
      { key: 'paperTitle', label: '论文题目', type: 'text', placeholder: '输入当前论文题目' },
      { key: 'majorDirection', label: '专业方向', type: 'text', placeholder: '输入专业方向' },
      { key: 'researchObject', label: '研究对象', type: 'text', placeholder: '如：大学生学习行为数据' },
      { key: 'researchGoal', label: '研究目标', type: 'textarea', rows: 5, placeholder: '简要写希望解决的问题和目标' }
    ],
    promptChips: ['开题背景与意义', '研究内容与方法', '技术路线与进度安排'],
    sectionTitles: ['选题背景', '研究意义', '研究内容', '研究方法', '技术路线', '进度安排'],
    quickLinks: [
      { label: '结构生成', copy: '继续把开题扩成论文结构。', path: '/graduate/structure-generator' },
      { label: '速读摘要', copy: '先补相关文献提炼。', path: '/graduate/literature-summary' },
      { label: '资源中心', copy: '查看已保存的开题结果。', path: '/graduate/resources' }
    ],
    buildPayload(values) {
      const topic = values.paperTitle || joinNonEmpty([values.majorDirection, values.researchObject], '｜') || '研究生开题报告'
      return {
        topic,
        difficulty: 'medium',
        subject: values.majorDirection || 'graduate-research',
        context: buildMarkdownContext(
          '开题报告辅助',
          [
            { label: '论文题目', value: values.paperTitle },
            { label: '专业方向', value: values.majorDirection },
            { label: '研究对象', value: values.researchObject },
            { label: '研究目标', value: values.researchGoal }
          ],
          this.sectionTitles
        )
      }
    }
  },
  structureGenerator: {
    kind: 'tool',
    resourceType: 'paper_outline',
    kicker: '论文结构',
    heading: '结构生成',
    description: '生成论文大纲与写作顺序建议。',
    inputTitle: '结构输入',
    inputDescription: '保留题目、方向和研究内容简述即可。',
    generateLabel: '生成论文结构',
    outputTitle: '结构结果',
    outputDescription: '结果区会拆成大纲、章节与写作建议几个块。',
    actions: [
      { label: '表达优化', path: '/graduate/writing-optimizer', primary: true },
      { label: '资源中心', path: '/graduate/resources', primary: false }
    ],
    fields: [
      { key: 'paperTitle', label: '论文题目', type: 'text', placeholder: '输入论文题目' },
      { key: 'researchDirection', label: '研究方向', type: 'text', placeholder: '输入研究方向' },
      { key: 'researchSummary', label: '研究内容简述', type: 'textarea', rows: 6, placeholder: '简要写研究对象、问题与方法' }
    ],
    promptChips: ['章节结构与重点', '论文大纲与写作顺序', '研究内容扩成章节'],
    sectionTitles: ['论文大纲', '章节结构', '每章写作重点', '写作顺序建议'],
    quickLinks: [
      { label: '表达优化', copy: '继续优化章节表达。', path: '/graduate/writing-optimizer' },
      { label: '开题辅助', copy: '回看开题内容与方法。', path: '/graduate/proposal-assistant' },
      { label: '资源中心', copy: '查看已保存的结构结果。', path: '/graduate/resources' }
    ],
    buildPayload(values) {
      const topic = values.paperTitle || joinNonEmpty([values.researchDirection, values.researchSummary], '｜') || '研究生论文结构'
      return {
        topic,
        difficulty: 'medium',
        subject: values.researchDirection || 'graduate-research',
        context: buildMarkdownContext(
          '论文结构生成',
          [
            { label: '论文题目', value: values.paperTitle },
            { label: '研究方向', value: values.researchDirection },
            { label: '研究内容简述', value: values.researchSummary }
          ],
          this.sectionTitles
        )
      }
    }
  },
  writingOptimizer: {
    kind: 'tool',
    resourceType: 'academic_rewrite',
    kicker: '论文表达',
    heading: '表达优化',
    description: '只做学术表达优化，不做查重表述。',
    inputTitle: '优化输入',
    inputDescription: '保留待优化段落和优化目标两个关键信息。',
    generateLabel: '生成优化结果',
    outputTitle: '优化结果',
    outputDescription: '结果区会展示优化后文本、修改说明和表达建议。',
    actions: [
      { label: '资源中心', path: '/graduate/resources', primary: false },
      { label: '返回结构页', path: '/graduate/structure-generator', primary: true }
    ],
    fields: [
      { key: 'paragraph', label: '论文段落', type: 'textarea', rows: 8, placeholder: '粘贴需要优化的一段论文内容' },
      {
        key: 'optimizeGoal',
        label: '优化目标',
        type: 'select',
        placeholder: '选择优化目标',
        options: [
          { label: '学术化', value: '学术化' },
          { label: '简洁化', value: '简洁化' },
          { label: '逻辑增强', value: '逻辑增强' }
        ]
      }
    ],
    promptChips: ['摘要学术化', '段落简洁化', '逻辑衔接增强'],
    sectionTitles: ['优化后文本', '修改说明', '表达建议'],
    quickLinks: [
      { label: '结构生成', copy: '先看结构再改表达。', path: '/graduate/structure-generator' },
      { label: '资源中心', copy: '查看已保存的优化记录。', path: '/graduate/resources' },
      { label: '研究辅导', copy: '继续追问表达逻辑。', path: '/graduate/tutor' }
    ],
    buildPayload(values) {
      const topic = `${values.optimizeGoal || '学术化'}表达优化`
      return {
        topic,
        difficulty: 'medium',
        subject: 'graduate-research',
        context: buildMarkdownContext(
          '论文表达优化',
          [
            { label: '论文段落', value: values.paragraph },
            { label: '优化目标', value: values.optimizeGoal }
          ],
          this.sectionTitles,
          ['不要出现“规避查重”“降重”等表述，只强调学术表达优化、逻辑清晰和规范性。']
        )
      }
    }
  },
  literatureSummary: {
    kind: 'tool',
    resourceType: 'literature_summary',
    kicker: '文献速读',
    heading: '速读摘要',
    description: '快速提炼问题、方法和可借鉴内容。',
    inputTitle: '文献输入',
    inputDescription: '保留标题、摘要片段和阅读目标三个必要字段。',
    generateLabel: '生成速读摘要',
    outputTitle: '速读结果',
    outputDescription: '结果会拆成一句话总结、问题、方法、结论与借鉴内容。',
    actions: [
      { label: '开题辅助', path: '/graduate/proposal-assistant', primary: true },
      { label: '资源中心', path: '/graduate/resources', primary: false }
    ],
    fields: [
      { key: 'paperTitle', label: '文献标题', type: 'text', placeholder: '输入文献标题' },
      { key: 'content', label: '摘要或正文片段', type: 'textarea', rows: 8, placeholder: '粘贴摘要或关键正文片段' },
      { key: 'readingGoal', label: '阅读目标', type: 'text', placeholder: '如：提炼研究方法与可借鉴点' }
    ],
    promptChips: ['提炼研究问题', '提炼研究方法', '提炼可借鉴内容'],
    sectionTitles: ['一句话总结', '研究问题', '研究方法', '核心结论', '可借鉴内容'],
    quickLinks: [
      { label: '开题辅助', copy: '把文献结论补进开题。', path: '/graduate/proposal-assistant' },
      { label: '选题助手', copy: '把文献启发回到选题。', path: '/graduate/topic-assistant' },
      { label: '资源中心', copy: '查看已保存的速读记录。', path: '/graduate/resources' }
    ],
    buildPayload(values) {
      const topic = values.paperTitle || values.readingGoal || '研究文献速读'
      return {
        topic,
        difficulty: 'medium',
        subject: 'graduate-research',
        context: buildMarkdownContext(
          '文献速读摘要',
          [
            { label: '文献标题', value: values.paperTitle },
            { label: '摘要或正文片段', value: values.content },
            { label: '阅读目标', value: values.readingGoal }
          ],
          this.sectionTitles
        )
      }
    }
  },
  knowledgeGraph: {
    kind: 'overview',
    kicker: '专业图谱',
    heading: '专业图谱',
    description: '把研究方向、方法与概念重新放回知识结构里查看。',
    mainTitle: '当前图谱入口',
    mainDescription: '图谱页先服务于研究方向梳理，不跳到练习和教师资料工具。',
    actions: [
      { label: '选题助手', path: '/graduate/topic-assistant', primary: true },
      { label: '资源中心', path: '/graduate/resources', primary: false }
    ],
    overviewCards: [
      { eyebrow: '研究方向', title: '主题与场景映射', copy: '帮助判断当前选题涉及的主题、方法和应用边界。' },
      { eyebrow: '研究方法', title: '方法与变量梳理', copy: '把研究方法挂回图谱中，避免结构与方法脱节。' },
      { eyebrow: '下一步', title: '回到论文主线', copy: '图谱看完后继续回到开题、结构或资源沉淀。' }
    ],
    statusItems: [
      { title: '当前目标', copy: '先把研究主题放回知识结构，再判断缺少哪块理论或方法支撑。' },
      { title: '推荐动作', copy: '选题后先看图谱，再回到开题和结构页继续推进。' }
    ],
    quickLinks: [
      { label: '研究学习路径', copy: '查看研究阶段推进。', path: '/graduate/learning-path' },
      { label: '选题助手', copy: '继续收束研究方向。', path: '/graduate/topic-assistant' },
      { label: '资源中心', copy: '查看当前已保存资料。', path: '/graduate/resources' }
    ]
  },
  resources: {
    kind: 'resource-board',
    kicker: '研究资源',
    heading: '资源中心',
    description: '统一沉淀论文资料、研究笔记和速读结果。',
    mainTitle: '研究资源中心',
    mainDescription: '论文辅助的生成结果会优先落到这里，方便继续查看和复用。',
    actions: [
      { label: '论文辅助', path: '/graduate/paper-assistant', primary: true },
      { label: '文献速读', path: '/graduate/literature-summary', primary: false }
    ],
    overviewCards: [
      { title: '选题与开题', copy: '保存选题建议、开题背景、研究内容和技术路线。' },
      { title: '结构与表达', copy: '保存论文结构、章节重点和表达优化记录。' },
      { title: '文献提炼', copy: '保存速读摘要、核心结论和可借鉴内容。' }
    ],
    quickLinks: [
      { label: '选题助手', copy: '继续补充选题方向。', path: '/graduate/topic-assistant' },
      { label: '开题辅助', copy: '继续扩写开题内容。', path: '/graduate/proposal-assistant' },
      { label: '结构生成', copy: '继续扩成章节结构。', path: '/graduate/structure-generator' }
    ]
  },
  learningPath: {
    kind: 'overview',
    kicker: '研究路径',
    heading: '研究路径',
    description: '围绕选题、开题、结构和表达建立阶段推进视图。',
    mainTitle: '阶段推进总览',
    mainDescription: '当前先按研究型任务组织路径，不把题库和做题记录放到首页主入口。',
    actions: [
      { label: '论文辅助', path: '/graduate/paper-assistant', primary: true },
      { label: '资源中心', path: '/graduate/resources', primary: false }
    ],
    overviewCards: [
      { eyebrow: '阶段 01', title: '选题收束', copy: '先明确研究问题、场景和可行性。' },
      { eyebrow: '阶段 02', title: '开题搭建', copy: '补齐背景、意义、内容、方法和计划。' },
      { eyebrow: '阶段 03', title: '结构与表达', copy: '先搭结构，再逐步做表达优化。' }
    ],
    statusItems: [
      { title: '当前建议', copy: '先把主线结果保存到资源中心，再按路径继续推进。' },
      { title: '后续动作', copy: '选题稳定后再集中做结构和表达，效率会更高。' }
    ],
    quickLinks: [
      { label: '开题辅助', copy: '继续当前关键阶段。', path: '/graduate/proposal-assistant' },
      { label: '结构生成', copy: '把阶段结果扩成结构。', path: '/graduate/structure-generator' },
      { label: '资源中心', copy: '查看阶段资料沉淀。', path: '/graduate/resources' }
    ]
  },
  tutor: {
    kind: 'overview',
    kicker: 'AI 研究辅导',
    heading: '研究辅导',
    description: '当前保留研究型追问入口，适合围绕方法、结构和表达继续追问。',
    mainTitle: '研究辅导入口',
    mainDescription: '如果当前问题已经明确，优先先去对应论文页生成；需要追问时再回到这里。',
    actions: [
      { label: '选题助手', path: '/graduate/topic-assistant', primary: true },
      { label: '开题辅助', path: '/graduate/proposal-assistant', primary: false }
    ],
    overviewCards: [
      { eyebrow: '选题问题', title: '先去选题页', copy: '如果是方向、可行性和创新点问题，优先走选题助手。' },
      { eyebrow: '方法问题', title: '先去开题页', copy: '如果是研究内容、方法和技术路线问题，优先走开题辅助。' },
      { eyebrow: '表达问题', title: '先去表达页', copy: '如果是段落表达问题，优先走表达优化。' }
    ],
    statusItems: [
      { title: '当前定位', copy: '研究辅导更适合补追问，而不是替代五个论文工具页。' },
      { title: '推荐动作', copy: '先生成，再带着结果回来追问，会更高效。' }
    ],
    quickLinks: [
      { label: '表达优化', copy: '处理段落表达问题。', path: '/graduate/writing-optimizer' },
      { label: '速读摘要', copy: '处理文献理解问题。', path: '/graduate/literature-summary' },
      { label: '资源中心', copy: '查看已生成的研究资料。', path: '/graduate/resources' }
    ]
  },
  assessment: {
    kind: 'overview',
    kicker: '能力评估',
    heading: '能力评估',
    description: '轻量回看当前研究推进状态与资料沉淀情况。',
    mainTitle: '当前评估视图',
    mainDescription: '当前先做轻量评估框架，不额外增加复杂评分模型。',
    actions: [
      { label: '研究路径', path: '/graduate/learning-path', primary: true },
      { label: '论文辅助', path: '/graduate/paper-assistant', primary: false }
    ],
    overviewCards: [
      { eyebrow: '选题能力', title: '方向已建立', copy: '下一步更适合补论证和资料支撑。' },
      { eyebrow: '资料沉淀', title: '基础沉淀中', copy: '建议持续保存开题、结构和速读结果。' },
      { eyebrow: '写作准备', title: '待继续推进', copy: '结构和表达更适合在选题稳定后集中推进。' }
    ],
    statusItems: [
      { title: '最近结果', copy: '当前主线已建立，适合继续推进选题与开题准备。' },
      { title: '建议动作', copy: '先把已生成资料沉淀完整，再逐步进入写作阶段。' }
    ],
    quickLinks: [
      { label: '选题助手', copy: '继续优化选题质量。', path: '/graduate/topic-assistant' },
      { label: '资源中心', copy: '查看资料沉淀是否足够。', path: '/graduate/resources' },
      { label: '结构生成', copy: '继续推进写作结构。', path: '/graduate/structure-generator' }
    ]
  },
  questionBank: {
    kind: 'overview',
    kicker: '更多工具',
    heading: '专业题库',
    description: '题库能力保留在更多工具里，不作为研究主线首页入口。',
    mainTitle: '专业题库入口',
    mainDescription: '当前先保留轻量入口，适合作为论文主线之外的补充工具。',
    actions: [
      { label: '研究首页', path: '/graduate/dashboard', primary: true },
      { label: '学习记录', path: '/graduate/history', primary: false }
    ],
    overviewCards: [
      { eyebrow: '入口定位', title: '补充工具', copy: '适合作为辅助训练，不干扰论文主线首页结构。' },
      { eyebrow: '后续方向', title: '专业知识巩固', copy: '可结合研究方向做理论或方法回看。' },
      { eyebrow: '当前状态', title: '轻量保留', copy: '本轮只保留入口，不扩展复杂题库业务。' }
    ],
    statusItems: [
      { title: '当前说明', copy: '研究生端首页不突出刷题功能，题库只作为补充工具保留。' },
      { title: '推荐动作', copy: '先推进论文主线，再按需回到这里补基础。' }
    ],
    quickLinks: [
      { label: '研究路径', copy: '回到研究主线。', path: '/graduate/learning-path' },
      { label: '学习记录', copy: '查看补充学习记录。', path: '/graduate/history' },
      { label: '能力进度', copy: '查看补充能力进度。', path: '/graduate/progress' }
    ]
  },
  history: {
    kind: 'overview',
    kicker: '更多工具',
    heading: '学习记录',
    description: '查看研究生端资料沉淀和阶段推进记录。',
    mainTitle: '当前记录视图',
    mainDescription: '先承接论文辅助和研究资源沉淀，不把记录页做成复杂管理后台。',
    actions: [
      { label: '资源中心', path: '/graduate/resources', primary: true },
      { label: '能力进度', path: '/graduate/progress', primary: false }
    ],
    overviewCards: [
      { eyebrow: '资料记录', title: '论文资料沉淀记录', copy: '记录选题、开题、结构和速读结果的保存情况。' },
      { eyebrow: '研究动作', title: '阶段推进记录', copy: '帮助回看什么时候完成了选题、开题与资料补充。' },
      { eyebrow: '辅助记录', title: '补充工具记录', copy: '保留题库、进度等辅助动作的基础记录。' }
    ],
    statusItems: [
      { title: '当前建议', copy: '优先保证论文主线记录完整，再补其他工具类记录。' },
      { title: '近期重点', copy: '把本周生成资料沉淀为可回看的记录。' }
    ],
    quickLinks: [
      { label: '资源中心', copy: '查看已保存资料。', path: '/graduate/resources' },
      { label: '选题助手', copy: '继续补本周主线。', path: '/graduate/topic-assistant' },
      { label: '能力进度', copy: '查看当前推进状态。', path: '/graduate/progress' }
    ]
  },
  progress: {
    kind: 'overview',
    kicker: '更多工具',
    heading: '能力进度',
    description: '轻量查看研究推进、资料沉淀和能力成长进度。',
    mainTitle: '当前能力进度',
    mainDescription: '当前先聚焦研究任务进度，而不是做题进度导向。',
    actions: [
      { label: '能力评估', path: '/graduate/assessment', primary: true },
      { label: '研究首页', path: '/graduate/dashboard', primary: false }
    ],
    overviewCards: [
      { eyebrow: '主线推进', title: '选题与开题进行中', copy: '当前重点仍是完成选题论证和开题骨架建立。' },
      { eyebrow: '资料沉淀', title: '资源逐步积累', copy: '资源中心里的资料数量可以作为阶段推进的重要参考。' },
      { eyebrow: '写作准备', title: '结构与表达待深化', copy: '结构和表达建议在中后段持续推进。' }
    ],
    statusItems: [
      { title: '当前定位', copy: '研究进度页是辅助入口，不替代论文主线首页。' },
      { title: '建议动作', copy: '结合评估页和资源页，一起判断下一步先补哪块。' }
    ],
    quickLinks: [
      { label: '能力评估', copy: '回看当前状态。', path: '/graduate/assessment' },
      { label: '研究路径', copy: '查看下一阶段动作。', path: '/graduate/learning-path' },
      { label: '资源中心', copy: '检查资料沉淀。', path: '/graduate/resources' }
    ]
  }
}

const page = computed(() => pageConfigs[pageKey.value] || pageConfigs.paperAssistant)

const defaultFieldValues = computed(() => {
  const values = {}
  for (const field of page.value.fields || []) {
    values[field.key] = field.defaultValue || ''
  }
  return values
})

const formState = reactive({})
const allResources = ref([])
const profileData = ref(null)
const generating = ref(false)
const currentResource = ref(null)
const resultSections = ref([])

const canGenerate = computed(() => {
  if (!page.value.fields?.length) return false
  const firstField = page.value.fields[0]
  return Boolean(String(formState[firstField.key] || '').trim())
})

const currentStageLabel = computed(() => ({
  thesis_topic: '选题',
  proposal_outline: '开题',
  paper_outline: '结构',
  academic_rewrite: '表达',
  literature_summary: '速读'
}[page.value.resourceType] || '研究阶段'))

const historyRecords = computed(() => {
  if (!page.value.resourceType) return []
  return allResources.value
    .filter(item => item.resource_type === page.value.resourceType)
    .slice(0, 6)
})

const recentGraduateResources = computed(() => {
  return allResources.value
    .filter(item => RESEARCH_RESOURCE_TYPES.includes(item.resource_type))
    .slice(0, 4)
})

const displayResources = computed(() => {
  const saved = allResources.value.filter(item => RESEARCH_RESOURCE_TYPES.includes(item.resource_type))
  return saved.length ? saved : starterResources
})

const saveStatusTitle = computed(() => {
  if (currentResource.value?.id) return '本次结果已保存'
  return '生成后自动保存'
})

const saveStatusCopy = computed(() => {
  if (currentResource.value?.id) {
    return `已保存为「${currentResource.value.title || page.value.heading}」，可直接在研究资源中心继续查看。`
  }
  return '当前这五个论文工具页会在生成时自动写入研究资源中心，无需额外建立复杂表结构。'
})

const paperToolCards = computed(() => [
  {
    badge: '选题',
    title: '论文选题助手',
    copy: '输入专业方向、兴趣主题与研究基础，生成选题建议。',
    path: '/graduate/topic-assistant',
    count: countByType('thesis_topic'),
    hint: '先收束方向和价值'
  },
  {
    badge: '开题',
    title: '开题报告辅助',
    copy: '围绕题目、对象和目标快速搭起开题骨架。',
    path: '/graduate/proposal-assistant',
    count: countByType('proposal_outline'),
    hint: '把背景、方法和进度补齐'
  },
  {
    badge: '结构',
    title: '论文结构生成',
    copy: '生成论文大纲、章节结构和写作顺序建议。',
    path: '/graduate/structure-generator',
    count: countByType('paper_outline'),
    hint: '把题目扩成章节主线'
  },
  {
    badge: '表达',
    title: '论文表达优化',
    copy: '对已有段落做学术化、简洁化或逻辑增强。',
    path: '/graduate/writing-optimizer',
    count: countByType('academic_rewrite'),
    hint: '直接优化现有段落'
  },
  {
    badge: '文献',
    title: '文献速读摘要',
    copy: '快速提炼研究问题、方法、结论与可借鉴内容。',
    path: '/graduate/literature-summary',
    count: countByType('literature_summary'),
    hint: '先提炼再回到选题和开题'
  }
])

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
    const data = await api.getUserResources(user.value.id, { limit: 100 })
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
  return RESOURCE_LABELS[type] || String(type || '研究资料')
}

function difficultyLabel(value) {
  return difficultyOptions.find(item => item.value === value)?.label || '中等推进'
}

function countByType(type) {
  return allResources.value.filter(item => item.resource_type === type).length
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
    ElMessage.success('已生成并保存到研究资源中心')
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
  ElMessage.success('当前结果已保存在研究资源中心')
  router.push('/graduate/resources')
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
  const text = resultSections.value
    .map(item => `${item.title}\n${item.text}`)
    .join('\n\n')
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success('结果已复制')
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
.graduate-section-page,
.tool-side,
.saved-list,
.mini-list,
.overview-cards,
.field-stack,
.history-list,
.hub-card-grid {
  display: grid;
  gap: 18px;
}

.page-hero,
.input-card,
.output-card,
.side-card,
.board-main,
.overview-main,
.hub-main {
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

.hub-grid,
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
.hub-card,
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
.hub-card,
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
.hub-card,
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
.hub-card,
.link-card {
  padding: 18px;
}

.output-block strong,
.mini-item strong,
.overview-card strong,
.saved-card strong,
.history-card strong,
.hub-card strong,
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
.hub-card,
.link-card {
  text-align: left;
}

.history-card span,
.saved-top small,
.saved-stage,
.hub-card span,
.overview-card span {
  color: var(--ink-faint);
  font-size: 0.76rem;
}

.history-card span {
  display: block;
  margin-top: 8px;
}

.history-card p,
.hub-card p {
  margin: 10px 0 0;
  font-size: 0.84rem;
}

.hub-card-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  margin-top: 18px;
}

.hub-card {
  display: grid;
  gap: 16px;
  min-height: 196px;
  padding: 20px;
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.96), rgba(245, 240, 234, 0.92)),
    rgba(255, 255, 255, 0.84);
  box-shadow:
    0 18px 32px rgba(34, 37, 41, 0.05),
    inset 0 1px 0 rgba(255, 255, 255, 0.72);
}

.hub-card-top,
.hub-card-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.hub-card-body {
  display: grid;
  gap: 8px;
  align-content: start;
}

.hub-badge,
.hub-arrow {
  display: inline-flex;
  align-items: center;
  min-height: 30px;
  padding: 0 12px;
  border-radius: 999px;
  font-size: 0.76rem;
  font-weight: 700;
}

.hub-badge {
  background: rgba(111, 133, 168, 0.12);
  color: var(--brand-700);
}

.hub-card-foot small {
  color: var(--ink-faint);
  font-size: 0.76rem;
  line-height: 1.55;
}

.hub-arrow {
  border: 1px solid rgba(111, 133, 168, 0.16);
  background: rgba(248, 250, 255, 0.92);
  color: var(--brand-700);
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
.hub-card:hover,
.link-card:hover {
  transform: translateY(-1px);
}

@media (max-width: 1260px) {
  .tool-grid,
  .hub-grid,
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

  .overview-cards,
  .hub-card-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .page-hero,
  .input-card,
  .output-card,
  .side-card,
  .board-main,
  .overview-main,
  .hub-main {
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
