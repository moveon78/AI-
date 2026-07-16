<template>
  <div class="page-stack analytics-page">
    <section class="section-card analytics-hero">
      <SectionHeader
        kicker="学习分析"
        title="用数据看清进度与短板"
        description="集中查看正确率、科目进度与薄弱点，再决定下一步练什么。"
      >
        <template #action>
          <div class="hero-actions">
            <button type="button" class="btn-primary" @click="router.push('/practice-center')">
              去做练习
            </button>
            <button type="button" class="btn-secondary" @click="router.push('/profile')">
              学情诊断
            </button>
          </div>
        </template>
      </SectionHeader>

      <MetricStrip :items="summaryMetrics" />
    </section>

    <Progress />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'
import Progress from './Progress.vue'
import SectionHeader from '../components/ui/SectionHeader.vue'
import MetricStrip from '../components/ui/MetricStrip.vue'

const router = useRouter()
const user = ref(JSON.parse(localStorage.getItem('user') || '{}'))
const stats = ref({
  total_questions: 0,
  correct_count: 0,
  accuracy: 0,
  subject_stats: {}
})

const summaryMetrics = computed(() => [
  { label: '累计练习', value: stats.value.total_questions || 0, unit: '题' },
  { label: '正确率', value: Number(stats.value.accuracy || 0).toFixed(1), unit: '%' },
  { label: '正确题数', value: stats.value.correct_count || 0, unit: '' },
  {
    label: '涉及科目',
    value: Object.keys(stats.value.subject_stats || {}).length,
    unit: '门'
  }
])

onMounted(async () => {
  try {
    stats.value = await api.getPracticeStatistics(user.value.id)
  } catch (error) {
    console.error(error)
  }
})
</script>

<style scoped>
.analytics-page {
  gap: 16px;
}

.analytics-hero {
  padding: 22px 24px;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

@media (max-width: 760px) {
  .analytics-hero {
    padding: 16px;
  }

  .hero-actions {
    width: 100%;
  }

  .hero-actions .btn-primary,
  .hero-actions .btn-secondary {
    flex: 1;
  }
}
</style>
