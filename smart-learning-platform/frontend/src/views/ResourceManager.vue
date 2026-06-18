<template>
  <div class="page-stack resource-manager-page">
    <section class="manager-hero section-card">
      <div class="manager-hero-grid">
        <article>
          <span class="section-kicker">资源管理</span>
          <h2>把导入、模板、检索和历史都收进这里，不打断学习主线。</h2>
          <p>
            学习资源页只保留“继续学习”的内容，这里则负责课程资料导入、题目导入、知识检索与模板管理等运营工具。
          </p>
        </article>

        <aside class="hero-actions">
          <el-button type="primary" @click="router.push('/resources')">
            返回学习资源
          </el-button>
          <el-button plain @click="router.push('/tutor')">
            去 AI 辅导
          </el-button>
        </aside>
      </div>
    </section>

    <MaterialImport />
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import MaterialImport from './MaterialImport.vue'

const router = useRouter()
</script>

<style scoped>
.resource-manager-page {
  gap: 22px;
}

.manager-hero {
  padding: 28px;
}

.manager-hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 18px;
  align-items: center;
}

.manager-hero h2 {
  margin: 10px 0;
  font-size: clamp(2rem, 1.7rem + 0.6vw, 2.6rem);
  line-height: 1.08;
  letter-spacing: -0.04em;
}

.manager-hero p {
  margin: 0;
  color: var(--ink-soft);
  line-height: 1.78;
  max-width: 58ch;
}

.hero-actions {
  display: grid;
  gap: 10px;
}

@media (max-width: 760px) {
  .manager-hero {
    padding: 18px;
  }

  .manager-hero-grid {
    grid-template-columns: 1fr;
  }
}
</style>
