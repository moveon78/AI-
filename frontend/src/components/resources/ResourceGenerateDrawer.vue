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
        <span>主题</span>
        <el-input
          v-model="localTopic"
          type="textarea"
          :rows="3"
          placeholder="例如：递归终止条件、列表推导式"
        />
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
  documentId: { type: [Number, String], default: null }
})

const emit = defineEmits(['update:modelValue', 'submit'])

const localType = ref(props.resourceType)
const localSubject = ref(props.subject)
const localDifficulty = ref(props.difficulty)
const localTopic = ref(props.topic)

watch(
  () => props.modelValue,
  (open) => {
    if (open) {
      localType.value = props.resourceType || 'lecture_doc'
      localSubject.value = props.subject || ''
      localDifficulty.value = props.difficulty || 'medium'
      localTopic.value = props.topic || ''
    }
  }
)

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
    topic: localTopic.value.trim()
  })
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

.submit {
  min-height: 42px;
  width: 100%;
  margin-top: 4px;
}
</style>
