<template>
  <el-drawer
    :model-value="modelValue"
    title="生成学习资源"
    direction="rtl"
    size="min(420px, 94vw)"
    destroy-on-close
    @update:model-value="$emit('update:modelValue', $event)"
  >
    <div class="gen-form">
      <p class="gen-hint">围绕当前主题生成讲解、导图、习题或代码案例，生成后会出现在资料库中。</p>

      <section v-if="contextTokens.length" class="generation-context" aria-label="生成依据">
        <div class="generation-context-head">
          <strong>生成依据</strong>
          <span>仅使用当前用户的学习记录</span>
        </div>
        <div class="context-token-list">
          <span
            v-for="item in contextTokens"
            :key="item.label"
            class="context-token"
            :class="item.tone"
          >
            {{ item.label }}<template v-if="item.value">：{{ item.value }}</template>
          </span>
        </div>
      </section>

      <label class="field">
        <span>资源类型</span>
        <el-select v-model="localType" class="field-full">
          <el-option
            v-for="item in RESOURCE_TYPES"
            :key="item.value"
            :label="item.label"
            :value="item.value"
          />
        </el-select>
      </label>

      <label class="field">
        <span>资源依据</span>
        <el-select v-model="localBankKey" class="field-full" @change="onBankChange">
          <el-option
            v-for="item in questionBankOptions"
            :key="`${item.scope}:${item.id}`"
            :label="item.label"
            :value="`${item.scope}:${item.id}`"
          >
            <small>{{ item.question_count || 0 }} 题</small>
          </el-option>
        </el-select>
      </label>
      <p v-if="resourceContext?.source_path" class="context-hint">将结合 {{ resourceContext.source_path }} 的学习记录生成。</p>

      <label class="field">
        <span>科目</span>
        <el-select
          v-model="localSubject"
          filterable
          allow-create
          default-first-option
          placeholder="选择或输入科目"
          class="field-full"
        >
          <el-option v-for="s in subjects" :key="s" :label="s" :value="s" />
        </el-select>
      </label>

      <label class="field">
        <span>难度</span>
        <el-select v-model="localDifficulty" class="field-full">
          <el-option label="简单" value="easy" />
          <el-option label="中等" value="medium" />
          <el-option label="困难" value="hard" />
        </el-select>
      </label>

      <label class="field">
        <span>预计学习时长</span>
        <el-select v-model="localExpectedMinutes" class="field-full">
          <el-option label="5 分钟" :value="5" />
          <el-option label="15 分钟" :value="15" />
          <el-option label="30 分钟" :value="30" />
          <el-option label="45 分钟" :value="45" />
        </el-select>
      </label>

      <label class="field">
        <span>主题</span>
        <el-input
          v-model="localTopic"
          type="textarea"
          :rows="3"
          placeholder="例如：递归终止条件、列表推导式"
        />
      </label>

      <label v-if="localType === 'presentation_deck'" class="field">
        <span>PPT 模板</span>
        <el-select v-model="localTemplate" class="field-full">
          <el-option label="简约蓝" value="classic" />
          <el-option label="薄荷绿" value="mint" />
          <el-option label="深色科技" value="dark" />
          <el-option label="暖色课堂" value="warm" />
        </el-select>
      </label>

      <p v-if="documentId" class="doc-hint">
        将引用上传资料 #{{ documentId }} 作为生成上下文
      </p>

      <button
        type="button"
        class="btn-primary submit"
        :disabled="!canSubmit || loading"
        @click="submit"
      >
        {{ loading ? '生成中…' : `生成${typeLabel}` }}
      </button>
    </div>
  </el-drawer>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { RESOURCE_TYPES, typeMeta } from '../../utils/resourceHelpers.mjs'

const props = defineProps({
  modelValue: Boolean,
  loading: Boolean,
  subjects: { type: Array, default: () => [] },
  topic: { type: String, default: '' },
  subject: { type: String, default: '' },
  resourceType: { type: String, default: 'lecture_doc' },
  difficulty: { type: String, default: 'medium' },
  expectedMinutes: { type: Number, default: 15 },
  documentId: { type: [Number, String], default: null },
  resourceContext: { type: Object, default: null },
  bankKey: { type: String, default: 'all:all' }
})

const emit = defineEmits(['update:modelValue', 'submit', 'bank-change'])

const localType = ref(props.resourceType)
const localSubject = ref(props.subject)
const localDifficulty = ref(props.difficulty)
const localExpectedMinutes = ref(props.expectedMinutes)
const localTopic = ref(props.topic)
const localTemplate = ref('classic')
const localBankKey = ref(props.bankKey)

const questionBankOptions = computed(() => {
  const current = { id: 'all', scope: 'all', label: '当前学习状态', question_count: 0 }
  const options = props.resourceContext?.question_bank_options || []
  return [current, ...options]
})

function compactValues(items, field, limit = 3) {
  return (items || [])
    .map(item => typeof item === 'string' ? item : item?.[field])
    .map(item => String(item || '').trim())
    .filter(Boolean)
    .slice(0, limit)
    .join('、')
}

const contextTokens = computed(() => {
  const context = props.resourceContext || {}
  const tokens = []
  const subject = localSubject.value || context.subject
  const stage = context.current_stage?.name
  const weakPoints = compactValues(context.weak_points, 'topic')
  const wrongQuestions = compactValues(context.wrong_questions, 'topic', 2)
  const reviews = compactValues(context.reviews, 'title', 2)
  const sources = compactValues(context.available_sources, 'title', 2)

  if (subject) tokens.push({ label: '当前科目', value: subject, tone: 'neutral' })
  if (context.question_bank?.label) tokens.push({ label: '题库', value: context.question_bank.label, tone: 'source' })
  if (stage) tokens.push({ label: '学习阶段', value: stage, tone: 'neutral' })
  if (weakPoints) tokens.push({ label: '薄弱知识点', value: weakPoints, tone: 'warning' })
  if (wrongQuestions) tokens.push({ label: '近期错题', value: wrongQuestions, tone: 'danger' })
  if (reviews) tokens.push({ label: '待复盘', value: reviews, tone: 'neutral' })
  if (context.recent_tutor_summary) tokens.push({ label: 'AI 辅导：已读取最近要点', value: '', tone: 'ai' })
  if (sources) tokens.push({ label: '引用资料', value: sources, tone: 'source' })
  return tokens
})

watch(
  () => props.modelValue,
  (open) => {
    if (open) {
      localType.value = props.resourceType || 'lecture_doc'
      localSubject.value = props.subject || ''
      localDifficulty.value = props.difficulty || 'medium'
      localExpectedMinutes.value = Number(props.expectedMinutes) || 15
      localTopic.value = props.topic || ''
      localTemplate.value = 'classic'
      localBankKey.value = props.bankKey || 'all:all'
    }
  }
)

watch(() => props.bankKey, value => { localBankKey.value = value || 'all:all' })

const canSubmit = computed(
  () => Boolean(localTopic.value.trim() && localSubject.value.trim())
)

const typeLabel = computed(() => typeMeta(localType.value).label)

function submit() {
  if (!canSubmit.value || props.loading) return
  emit('submit', {
    resource_type: localType.value,
    subject: localSubject.value.trim(),
    difficulty: localDifficulty.value,
    expected_minutes: Number(localExpectedMinutes.value) || 15,
    topic: localTopic.value.trim(),
    presentation_template: localType.value === 'presentation_deck' ? localTemplate.value : undefined,
    question_bank_scope: localBankKey.value.split(':')[0] || 'all',
    question_bank_id: localBankKey.value.split(':').slice(1).join(':') || undefined
  })
}

function onBankChange(value) {
  const [scope, ...idParts] = String(value || 'all:all').split(':')
  emit('bank-change', { scope: scope || 'all', id: idParts.join(':') || null })
}
</script>

<style scoped>
.gen-form {
  display: grid;
  gap: 14px;
}

.gen-hint {
  margin: 0;
  color: var(--ink-soft);
  font-size: 0.82rem;
  line-height: 1.65;
}

.generation-context {
  display: grid;
  gap: 9px;
  padding: 11px;
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-sm);
  background: var(--surface-muted);
}

.generation-context-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
}

.generation-context-head strong {
  color: var(--ink-strong);
  font-size: .78rem;
}

.generation-context-head span {
  color: var(--ink-faint);
  font-size: .68rem;
}

.context-token-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.context-token {
  max-width: 100%;
  padding: 4px 7px;
  border: 1px solid var(--line-default);
  border-radius: 999px;
  color: var(--ink-soft);
  background: var(--surface-raised);
  font-size: .7rem;
  line-height: 1.35;
}

.context-token.warning { color: var(--warning-500); background: var(--warning-soft); border-color: transparent; }
.context-token.danger { color: var(--danger-500); background: var(--danger-soft); border-color: transparent; }
.context-token.source { color: var(--success-500); background: var(--success-soft); border-color: transparent; }
.context-token.ai { color: var(--brand-700); background: var(--brand-soft); border-color: transparent; }

.field {
  display: grid;
  gap: 6px;
}

.field > span {
  color: var(--ink-soft);
  font-size: 0.76rem;
  font-weight: 600;
}

.field-full {
  width: 100%;
}

.doc-hint {
  margin: 0;
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  background: var(--accent-soft);
  color: var(--accent-600);
  font-size: 0.76rem;
  line-height: 1.5;
}

.context-hint {
  margin: -4px 0 0;
  color: var(--ink-faint);
  font-size: .75rem;
  line-height: 1.55;
}

.submit {
  min-height: 42px;
  width: 100%;
  margin-top: 4px;
}
</style>
