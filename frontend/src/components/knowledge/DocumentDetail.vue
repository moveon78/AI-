<template>
  <section class="detail">
    <div v-if="loading" class="empty-detail">正在读取资料…</div>
    <div v-else-if="!document" class="empty-detail">
      <EmptyState
        title="尚未选择资料"
        description="从左侧选择一份资料，查看 AI 生成的学习成果。"
      />
    </div>
    <template v-else>
      <header class="detail-head">
        <div class="detail-title">
          <span class="subject-label">{{ document.subject || 'AI 识别中' }}</span>
          <h2>{{ document.file_name }}</h2>
        </div>
        <div class="detail-actions">
          <button v-if="document.status === 'ready'" type="button" class="btn-text" @click="editingSubject = !editingSubject">
            修改科目
          </button>
          <button type="button" class="btn-secondary" @click="$emit('open', 'resources')">
            资源中心
          </button>
          <button type="button" class="btn-text" @click="$emit('open', 'graph')">
            知识图谱
          </button>
          <button type="button" class="btn-text" @click="$emit('open', 'practice')">
            开始练习
          </button>
        </div>
      </header>

      <SubjectConfirmation
        v-if="document.requires_subject_confirmation || editingSubject"
        :classification="document.classification"
        :current-subject="document.subject"
        :mode="document.requires_subject_confirmation ? 'confirm' : 'edit'"
        :loading="subjectLoading"
        @confirm="submitSubject"
        @cancel="editingSubject = false"
      />

      <ProcessingTimeline
        :job="document.job"
        :retrying="retryLoading"
        @retry="$emit('retry')"
      />

      <el-tabs v-model="tab" class="detail-tabs">
        <el-tab-pane label="学习概览" name="overview">
          <div class="overview-grid">
            <article class="summary-block">
              <h3>AI 概要</h3>
              <p>{{ document.summary || pendingText }}</p>
            </article>
            <article class="metric-block">
              <span><b>{{ document.chunks?.length || 0 }}</b>知识分段</span>
              <span><b>{{ document.resource_ids?.length || 0 }}</b>学习资源</span>
              <span><b>{{ document.question_ids?.length || 0 }}</b>练习题</span>
              <span><b>{{ document.graph_counts?.nodes || 0 }}</b>图谱节点</span>
            </article>
          </div>
          <div v-if="concepts.length" class="concepts">
            <h3>核心概念</h3>
            <div>
              <span v-for="item in concepts" :key="item">{{ item }}</span>
            </div>
          </div>
          <div v-if="objectives.length" class="objectives">
            <h3>学习目标</h3>
            <ol>
              <li v-for="item in objectives" :key="item">{{ item }}</li>
            </ol>
          </div>
        </el-tab-pane>

        <el-tab-pane label="知识分段" name="chunks">
          <div v-if="document.chunks?.length" class="chunk-list">
            <article v-for="chunk in document.chunks" :key="chunk.source_key || chunk.index">
              <span>分段 {{ chunk.index }}</span>
              <p>{{ chunk.content }}</p>
            </article>
          </div>
          <p v-else class="muted">处理完成后可查看可追溯的原文分段。</p>
        </el-tab-pane>

        <el-tab-pane label="生成成果" name="artifacts">
          <div class="artifact-list">
            <article>
              <div>
                <b>学习资源</b>
                <span>{{ document.resource_ids?.length || 0 }} 份已同步到资源中心</span>
              </div>
              <button type="button" class="btn-text" @click="$emit('open', 'resources')">
                前往
              </button>
            </article>
            <article>
              <div>
                <b>私有练习</b>
                <span>{{ document.question_ids?.length || 0 }} 题仅当前账号可见</span>
              </div>
              <button type="button" class="btn-text" @click="$emit('open', 'practice')">
                前往
              </button>
            </article>
            <article>
              <div>
                <b>知识图谱</b>
                <span>
                  {{ document.graph_counts?.nodes || 0 }} 个节点 ·
                  {{ document.graph_counts?.edges || 0 }} 条关系
                </span>
              </div>
              <button type="button" class="btn-text" @click="$emit('open', 'graph')">
                前往
              </button>
            </article>
            <article>
              <div>
                <b>Spark 用量</b>
                <span>{{ totalTokens }} tokens</span>
              </div>
            </article>
          </div>
        </el-tab-pane>
      </el-tabs>
    </template>
  </section>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import ProcessingTimeline from './ProcessingTimeline.vue'
import SubjectConfirmation from './SubjectConfirmation.vue'
import EmptyState from '../ui/EmptyState.vue'

const props = defineProps({
  document: { type: Object, default: null },
  loading: Boolean,
  subjectLoading: Boolean,
  retryLoading: Boolean
})

const emit = defineEmits(['retry', 'open', 'confirm-subject', 'update-subject'])

const tab = ref('overview')
const editingSubject = ref(false)
watch(() => props.document?.id, () => { editingSubject.value = false })
const concepts = computed(() => props.document?.analysis?.concepts || [])
const objectives = computed(() => props.document?.analysis?.learning_objectives || [])
const totalTokens = computed(() => props.document?.token_usage?.spark?.total_tokens || 0)
const pendingText = computed(() =>
  props.document?.job?.stage === 'failed'
    ? '本次处理未完成，可从断点重试。'
    : 'AI 正在阅读并整理这份资料。'
)

function submitSubject(subject) {
  if (props.document?.requires_subject_confirmation) emit('confirm-subject', subject)
  else emit('update-subject', subject)
}
</script>

<style scoped>
.detail {
  min-width: 0;
  min-height: 0;
}

.empty-detail {
  display: grid;
  place-items: center;
  min-height: 360px;
  color: var(--ink-faint);
  text-align: center;
  padding: 24px 12px;
}

.detail-head {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}

.subject-label {
  color: var(--accent-600);
  font-size: 0.74rem;
  font-weight: 700;
}

.detail-title h2 {
  margin: 5px 0 0;
  font-size: 1.15rem;
  line-height: 1.35;
  word-break: break-word;
}

.detail-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 6px;
  flex-shrink: 0;
}

.detail-tabs {
  margin-top: 16px;
}

.overview-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.5fr) minmax(180px, 0.8fr);
  gap: 12px;
}

.summary-block,
.metric-block,
.concepts,
.objectives,
.artifact-list article {
  border: 1px solid var(--line-default);
  border-radius: var(--radius-md);
  background: var(--surface-muted);
}

.summary-block {
  padding: 16px 18px;
}

.summary-block h3,
.concepts h3,
.objectives h3 {
  margin: 0 0 10px;
  font-size: 0.86rem;
}

.summary-block p {
  margin: 0;
  color: var(--ink-default);
  line-height: 1.75;
  white-space: pre-wrap;
  font-size: 0.84rem;
}

.metric-block {
  display: grid;
  grid-template-columns: 1fr 1fr;
  padding: 12px;
  gap: 6px;
}

.metric-block span {
  display: grid;
  gap: 2px;
  padding: 10px;
  color: var(--ink-faint);
  font-size: 0.66rem;
}

.metric-block b {
  color: var(--ink-strong);
  font: 700 1.1rem var(--font-mono);
}

.concepts,
.objectives {
  margin-top: 12px;
  padding: 16px;
}

.concepts > div {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.concepts span {
  padding: 5px 9px;
  border-radius: 6px;
  background: var(--accent-soft);
  color: var(--accent-600);
  font-size: 0.74rem;
}

.objectives ol {
  margin: 0;
  padding-left: 20px;
  color: var(--ink-default);
  line-height: 1.85;
  font-size: 0.84rem;
}

.chunk-list {
  display: grid;
  gap: 10px;
}

.chunk-list article {
  padding: 12px 14px;
  border-left: 2px solid var(--accent-500);
  background: var(--surface-muted);
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
}

.chunk-list span {
  color: var(--ink-faint);
  font: 600 0.68rem var(--font-mono);
}

.chunk-list p {
  margin: 7px 0 0;
  line-height: 1.75;
  color: var(--ink-default);
  white-space: pre-wrap;
  font-size: 0.8rem;
}

.artifact-list {
  display: grid;
  gap: 8px;
}

.artifact-list article {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
}

.artifact-list article > div {
  display: grid;
  gap: 4px;
  min-width: 0;
}

.artifact-list b {
  font-size: 0.82rem;
  color: var(--ink-strong);
}

.artifact-list span {
  color: var(--ink-soft);
  font-size: 0.76rem;
}

.muted {
  color: var(--ink-faint);
  font-size: 0.8rem;
}

@media (max-width: 760px) {
  .detail-head {
    flex-direction: column;
  }

  .overview-grid {
    grid-template-columns: 1fr;
  }
}
</style>
