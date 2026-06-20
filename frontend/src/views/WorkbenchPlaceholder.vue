<template>
  <main class="placeholder-page">
    <div class="page-glow glow-left"></div>
    <div class="page-glow glow-right"></div>
    <div class="page-pattern"></div>

    <section class="placeholder-shell">
      <header class="placeholder-topbar">
        <button type="button" class="brand-lockup" @click="router.push('/start')">
          <span class="brand-mark">学</span>
          <span class="brand-copy">
            <strong>智能刷题学习平台</strong>
            <small>{{ platformName }}</small>
          </span>
        </button>

        <div class="topbar-actions">
          <button type="button" class="nav-button secondary" @click="router.push('/start')">返回平台选择</button>
          <button v-if="showGuideEntry" type="button" class="nav-button primary" @click="goToGuide">
            进入引导页
          </button>
        </div>
      </header>

      <article class="placeholder-card">
        <span class="eyebrow">{{ platformName }}</span>
        <h1>{{ title }}</h1>
        <p>{{ description }}</p>

        <div class="info-grid">
          <article v-for="item in cards" :key="item.label" class="info-card">
            <strong>{{ item.value }}</strong>
            <span>{{ item.label }}</span>
          </article>
        </div>

        <div class="cta-row">
          <button type="button" class="cta-button primary" @click="router.push('/start')">
            回到开始页
          </button>
          <button v-if="showGuideEntry" type="button" class="cta-button secondary" @click="goToGuide">
            先走引导流程
          </button>
        </div>
      </article>
    </section>
  </main>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()

const platform = computed(() => route.meta.platform || 'graduate')
const showGuideEntry = computed(() => platform.value === 'graduate')

const platformName = computed(() => {
  if (platform.value === 'teacher') return '教师工作台'
  return '研究生工作台'
})

const title = computed(() => {
  if (platform.value === 'teacher') return '教师教学资料工作台正在接入中。'
  return '研究生专业学习工作台正在接入中。'
})

const description = computed(() => {
  if (platform.value === 'teacher') {
    return '当前先保留教师端独立入口，不展示学生端引导。后续这里会接入教学资料整理、题库素材查看与教学资源生成能力。'
  }
  return '当前先保留研究生端专属入口和引导流程。后续这里会接入更偏专业学习、知识沉淀与能力进阶的工作台。'
})

const cards = computed(() => {
  if (platform.value === 'teacher') {
    return [
      { value: '无引导', label: '入口形式' },
      { value: '后续接入', label: '工作台状态' },
      { value: '教学资源', label: '重点方向' }
    ]
  }
  return [
    { value: '保留引导', label: '入口形式' },
    { value: '后续接入', label: '工作台状态' },
    { value: '专业学习', label: '重点方向' }
  ]
})

function goToGuide() {
  router.push({
    path: '/login',
    query: {
      platform: 'graduate',
      redirect: '/graduate/dashboard'
    }
  })
}
</script>

<style scoped>
.placeholder-page {
  position: relative;
  min-height: 100vh;
  overflow: hidden;
  padding: 28px 0 56px;
  background: linear-gradient(180deg, #f7f1ea 0%, #eee5da 100%);
}

.page-glow,
.page-pattern {
  position: absolute;
  pointer-events: none;
}

.page-glow {
  width: 520px;
  height: 520px;
  filter: blur(56px);
  opacity: 0.56;
}

.glow-left {
  top: -180px;
  left: -160px;
  background: radial-gradient(circle, rgba(219, 210, 196, 0.96), transparent 64%);
}

.glow-right {
  right: -140px;
  bottom: -220px;
  background: radial-gradient(circle, rgba(202, 212, 228, 0.88), transparent 66%);
}

.page-pattern {
  inset: 0;
  opacity: 0.34;
  background-image:
    linear-gradient(rgba(32, 37, 45, 0.03) 1px, transparent 1px),
    linear-gradient(90deg, rgba(32, 37, 45, 0.03) 1px, transparent 1px);
  background-size: 88px 88px;
}

.placeholder-shell {
  position: relative;
  z-index: 1;
  width: min(1080px, calc(100vw - 48px));
  margin: 0 auto;
}

.placeholder-topbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
}

.brand-lockup {
  display: inline-flex;
  align-items: center;
  gap: 16px;
  border: none;
  background: transparent;
  padding: 0;
  cursor: pointer;
}

.brand-mark {
  display: grid;
  place-items: center;
  width: 54px;
  height: 54px;
  border-radius: 18px;
  background: linear-gradient(145deg, #7693ba, #5f7ea8);
  color: #fff;
  font-size: 1.45rem;
  font-weight: 800;
  box-shadow: 0 18px 36px rgba(94, 117, 162, 0.22);
}

.brand-copy {
  display: grid;
  gap: 3px;
  text-align: left;
}

.brand-copy strong {
  color: #20252d;
  font-size: 1.5rem;
  line-height: 1.1;
}

.brand-copy small {
  color: #5b79a0;
  font-size: 0.94rem;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}

.topbar-actions,
.cta-row {
  display: flex;
  gap: 12px;
}

.nav-button,
.cta-button {
  min-height: 48px;
  padding: 0 22px;
  border-radius: 999px;
  border: 1px solid rgba(33, 36, 42, 0.08);
  font-size: 0.94rem;
  font-weight: 700;
  cursor: pointer;
}

.nav-button.secondary,
.cta-button.secondary {
  background: rgba(255, 255, 255, 0.84);
  color: #20252d;
}

.nav-button.primary,
.cta-button.primary {
  border: none;
  background: linear-gradient(145deg, #7895bc, #607ea8);
  color: #fff;
  box-shadow: 0 16px 30px rgba(94, 117, 162, 0.24);
}

.placeholder-card {
  margin-top: 72px;
  padding: 52px 46px;
  border-radius: 36px;
  background: rgba(255, 252, 249, 0.92);
  border: 1px solid rgba(33, 36, 42, 0.08);
  box-shadow: 0 26px 56px rgba(34, 37, 41, 0.1);
  text-align: center;
}

.eyebrow {
  display: inline-flex;
  padding: 8px 14px;
  border-radius: 999px;
  background: rgba(238, 242, 255, 0.86);
  color: #5a769b;
  font-size: 0.84rem;
  font-weight: 700;
  letter-spacing: 0.08em;
}

.placeholder-card h1 {
  margin: 22px 0 18px;
  color: #20252d;
  font-size: clamp(2.1rem, 1.9rem + 0.8vw, 3.3rem);
  line-height: 1.12;
  letter-spacing: -0.05em;
}

.placeholder-card p {
  max-width: 720px;
  margin: 0 auto;
  color: #6d7481;
  font-size: 1rem;
  line-height: 1.9;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin-top: 34px;
}

.info-card {
  padding: 22px 18px;
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.78);
  border: 1px solid rgba(33, 36, 42, 0.08);
}

.info-card strong {
  display: block;
  color: #20252d;
  font-size: 1.1rem;
}

.info-card span {
  display: block;
  margin-top: 8px;
  color: #8c94a0;
  font-size: 0.82rem;
}

.cta-row {
  justify-content: center;
  margin-top: 34px;
}

@media (max-width: 860px) {
  .placeholder-topbar,
  .topbar-actions,
  .cta-row {
    flex-direction: column;
  }

  .info-grid {
    grid-template-columns: 1fr;
  }

  .placeholder-card {
    padding: 36px 24px;
  }
}
</style>
