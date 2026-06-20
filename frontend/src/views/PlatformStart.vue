<template>
  <main class="platform-start">
    <div class="page-glow glow-left"></div>
    <div class="page-glow glow-right"></div>
    <div class="page-pattern"></div>

    <header class="start-topbar">
      <button type="button" class="brand-lockup" @click="selectPlatform('undergraduate')">
        <span class="brand-mark">学</span>
        <span class="brand-copy">
          <strong>智能刷题学习平台</strong>
          <small>AI Learning Studio</small>
        </span>
      </button>

      <div class="topbar-actions">
        <button type="button" class="nav-button secondary" @click="goToLogin">
          登录
        </button>
        <button type="button" class="nav-button primary" @click="scrollToCards">
          先看平台能力
        </button>
      </div>
    </header>

    <section class="start-stage">
      <div class="hero-copy">
        <span class="eyebrow">身份选择</span>
        <h1>先选择你的平台身份，再进入对应工作台。</h1>
        <p>本科生和研究生会先进入引导页，帮你收束入口与学习目标；教师端直接进入教学资料工作台，不显示这套引导。</p>
      </div>

      <div ref="cardsRef" class="role-grid">
        <button
          v-for="platform in platforms"
          :key="platform.id"
          type="button"
          class="role-card"
          :class="[platform.tone, { selected: selectedPlatform === platform.id }]"
          @click="selectPlatform(platform.id)"
        >
          <div class="role-card-top">
            <div class="role-icon">
              <el-icon><component :is="platform.icon" /></el-icon>
            </div>
            <span v-if="selectedPlatform === platform.id" class="selected-badge">已选择</span>
          </div>

          <div class="role-copy">
            <h3>{{ platform.label }}</h3>
            <p>{{ platform.description }}</p>
          </div>

          <div class="role-stats">
            <article v-for="item in platform.stats" :key="item.label">
              <strong>{{ item.value }}</strong>
              <span>{{ item.label }}</span>
            </article>
          </div>

          <div class="role-tags">
            <span v-for="tag in platform.tags" :key="tag">{{ tag }}</span>
          </div>

          <span class="role-hint">{{ platform.hint }}</span>
        </button>
      </div>

      <div class="confirm-strip">
        <div class="confirm-copy">
          <div class="confirm-icon">
            <el-icon><component :is="activePlatform.icon" /></el-icon>
          </div>
          <div>
            <strong>已选择：{{ activePlatform.label }}</strong>
            <p>{{ activePlatform.confirmText }}</p>
          </div>
        </div>

        <button type="button" class="confirm-button" @click="enterPlatform">
          {{ activePlatform.buttonLabel }}
          <span>›</span>
        </button>
      </div>

      <div class="hint-strip">
        <el-icon><Setting /></el-icon>
        <span>身份入口后续可继续扩展；当前已补上本科生、研究生和教师三类平台的基础入口。</span>
      </div>
    </section>
  </main>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const cardsRef = ref(null)
const selectedPlatform = ref('undergraduate')

const platforms = [
  {
    id: 'undergraduate',
    label: '本科生学习工作台',
    description: '面向课程学习、题库练习、错题复盘和学习路径规划，延续你当前已经搭好的学生工作台。',
    tags: ['题库练习', '学习规划', 'AI 辅导', '课程图谱', '学习评估'],
    stats: [
      { value: '现有主站', label: '立即可用' },
      { value: '完整闭环', label: '工作台状态' }
    ],
    hint: '点击后进入现有本科生工作台流程',
    confirmText: '会进入当前已经落地的学生端工作台；如果还没登录，会先进入引导页。',
    buttonLabel: '进入本科生工作台',
    tone: 'tone-blue',
    icon: 'Reading'
  },
  {
    id: 'graduate',
    label: '研究生专业学习工作台',
    description: '面向专业课程学习、知识体系沉淀和能力进阶；当前先接入基础工作台，复用已有学习资源、图谱和 AI 辅导能力。',
    tags: ['专业学习', '资料沉淀', '能力进阶', 'AI 讲解', '后续扩展'],
    stats: [
      { value: '引导保留', label: '入口状态' },
      { value: '基础框架', label: '工作台状态' }
    ],
    hint: '会先进入引导页，再进入研究生专业学习工作台',
    confirmText: '会先进入研究生身份引导，登录后进入研究生专业学习工作台。',
    buttonLabel: '进入研究生平台',
    tone: 'tone-teal',
    icon: 'Opportunity'
  },
  {
    id: 'teacher',
    label: '教师备课与教学资料生成平台',
    description: '面向备课资料生成、教案草稿、课堂导入、知识讲解和教学资源沉淀；当前直接进入教师工作台，不显示引导。',
    tags: ['教学资源', '题库素材', '课程图谱', '教学路径', 'AI 教学助手'],
    stats: [
      { value: '免引导', label: '入口形式' },
      { value: '基础框架', label: '工作台状态' }
    ],
    hint: '教师端暂不出现图中的引导界面',
    confirmText: '教师端不会进入学生引导页，当前直接进入教师备课与教学资料生成平台。',
    buttonLabel: '进入教师平台',
    tone: 'tone-green',
    icon: 'Briefcase'
  }
]

const activePlatform = computed(() => platforms.find((item) => item.id === selectedPlatform.value) || platforms[0])

function selectPlatform(id) {
  selectedPlatform.value = id
}

function goToLogin() {
  router.push({
    path: '/login',
    query: {
      platform: selectedPlatform.value
    }
  })
}

function scrollToCards() {
  cardsRef.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function enterPlatform() {
  const user = JSON.parse(localStorage.getItem('user') || 'null')
  if (selectedPlatform.value === 'undergraduate') {
    if (user?.id) {
      router.push('/home')
      return
    }
    router.push({
      path: '/login',
      query: {
        platform: 'undergraduate',
        redirect: '/home'
      }
    })
    return
  }

  if (selectedPlatform.value === 'graduate') {
    if (user?.id) {
      router.push('/graduate/dashboard')
      return
    }
    router.push({
      path: '/login',
      query: {
        platform: 'graduate',
        redirect: '/graduate/dashboard'
      }
    })
    return
  }

  if (user?.id) {
    router.push('/teacher/dashboard')
    return
  }

  router.push({
    path: '/login',
    query: {
      platform: 'teacher',
      redirect: '/teacher/dashboard'
    }
  })
}
</script>

<style scoped>
.platform-start {
  --page-bg: #f7f1ea;
  --page-bg-soft: #eee5da;
  --surface: rgba(255, 252, 249, 0.92);
  --line-soft: rgba(33, 36, 42, 0.08);
  --text-main: #20252d;
  --text-soft: #6d7481;
  --text-mute: #939aa5;
  --accent: #6f85a8;
  --accent-hover: #5c7396;
  position: relative;
  min-height: 100vh;
  overflow: hidden;
  padding: 26px 0 56px;
  background: linear-gradient(180deg, var(--page-bg) 0%, var(--page-bg-soft) 100%);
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

.start-topbar,
.start-stage {
  position: relative;
  z-index: 1;
  width: min(1180px, calc(100vw - 48px));
  margin: 0 auto;
}

.start-topbar {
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
  color: var(--text-main);
  font-size: 1.75rem;
  line-height: 1.1;
  letter-spacing: -0.03em;
}

.brand-copy small {
  color: #5b79a0;
  font-size: 1rem;
  letter-spacing: 0.18em;
  text-transform: uppercase;
}

.topbar-actions {
  display: flex;
  gap: 12px;
}

.nav-button,
.confirm-button {
  appearance: none;
  border: none;
  cursor: pointer;
  transition: transform 180ms ease, box-shadow 180ms ease, background 180ms ease;
}

.nav-button {
  min-height: 50px;
  padding: 0 28px;
  border-radius: 999px;
  font-size: 1rem;
  font-weight: 700;
}

.nav-button.secondary {
  background: rgba(255, 255, 255, 0.84);
  color: var(--text-main);
  border: 1px solid rgba(33, 36, 42, 0.08);
}

.nav-button.primary,
.confirm-button {
  background: linear-gradient(145deg, #7895bc, #607ea8);
  color: #fff;
  box-shadow: 0 16px 30px rgba(94, 117, 162, 0.24);
}

.start-stage {
  padding-top: 64px;
}

.hero-copy {
  display: grid;
  gap: 16px;
  justify-items: center;
  text-align: center;
  margin-bottom: 34px;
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

.hero-copy h1 {
  margin: 0;
  color: var(--text-main);
  font-size: clamp(2.5rem, 2rem + 1vw, 4rem);
  line-height: 1.08;
  letter-spacing: -0.05em;
}

.hero-copy p {
  max-width: 760px;
  margin: 0;
  color: var(--text-soft);
  font-size: 1.08rem;
  line-height: 1.9;
}

.role-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 22px;
}

.role-card {
  position: relative;
  display: grid;
  gap: 18px;
  align-content: start;
  padding: 28px 24px 24px;
  border-radius: 24px;
  border: 1.5px solid rgba(33, 36, 42, 0.08);
  background: rgba(255, 255, 255, 0.88);
  box-shadow: 0 18px 38px rgba(34, 37, 41, 0.08);
  text-align: left;
}

.role-card.selected {
  transform: translateY(-2px);
}

.role-card.tone-blue.selected {
  border-color: #b8d0e8;
  background: linear-gradient(168deg, #eef4fa 0%, #ffffff 60%);
  box-shadow: 0 22px 42px rgba(94, 133, 174, 0.16);
}

.role-card.tone-teal.selected {
  border-color: #a8d0d5;
  background: linear-gradient(168deg, #eaf4f5 0%, #ffffff 60%);
  box-shadow: 0 22px 42px rgba(90, 152, 160, 0.16);
}

.role-card.tone-green.selected {
  border-color: #a8d4b8;
  background: linear-gradient(168deg, #ebf5ef 0%, #ffffff 60%);
  box-shadow: 0 22px 42px rgba(103, 157, 123, 0.16);
}

.role-card-top {
  display: flex;
  justify-content: space-between;
  align-items: start;
}

.role-icon {
  display: grid;
  place-items: center;
  width: 50px;
  height: 50px;
  border-radius: 16px;
  background: rgba(238, 244, 250, 0.94);
  color: #6281a9;
  font-size: 1.35rem;
}

.tone-teal .role-icon {
  background: rgba(234, 244, 245, 0.94);
  color: #5b97a0;
}

.tone-green .role-icon {
  background: rgba(235, 245, 239, 0.94);
  color: #669d7c;
}

.selected-badge {
  display: inline-flex;
  align-items: center;
  min-height: 28px;
  padding: 0 12px;
  border-radius: 999px;
  background: rgba(99, 122, 166, 0.14);
  color: #5f7fa8;
  font-size: 0.78rem;
  font-weight: 700;
}

.role-copy h3 {
  margin: 0 0 10px;
  color: var(--text-main);
  font-size: 1.08rem;
  line-height: 1.45;
}

.role-copy p,
.confirm-copy p,
.hint-strip span {
  margin: 0;
  color: var(--text-soft);
  font-size: 0.9rem;
  line-height: 1.78;
}

.role-stats {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  overflow: hidden;
  border-radius: 14px;
  border: 1px solid rgba(33, 36, 42, 0.08);
  background: rgba(250, 250, 248, 0.92);
}

.role-stats article {
  padding: 14px 12px;
  text-align: center;
}

.role-stats article + article {
  border-left: 1px solid rgba(33, 36, 42, 0.08);
}

.role-stats strong {
  display: block;
  color: var(--text-main);
  font-size: 1rem;
  line-height: 1;
}

.role-stats span {
  display: block;
  margin-top: 6px;
  color: var(--text-mute);
  font-size: 0.76rem;
}

.role-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.role-tags span {
  display: inline-flex;
  align-items: center;
  min-height: 30px;
  padding: 0 12px;
  border-radius: 12px;
  background: rgba(240, 245, 250, 0.9);
  color: #55769f;
  font-size: 0.78rem;
  border: 1px solid rgba(33, 36, 42, 0.06);
}

.tone-teal .role-tags span {
  background: rgba(234, 244, 245, 0.9);
  color: #4f8c95;
}

.tone-green .role-tags span {
  background: rgba(235, 245, 239, 0.9);
  color: #5c8d70;
}

.role-hint {
  color: var(--text-mute);
  font-size: 0.76rem;
}

.confirm-strip,
.hint-strip {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-top: 26px;
  padding: 18px 22px;
  border-radius: 22px;
  background: var(--surface);
  border: 1px solid rgba(33, 36, 42, 0.08);
  box-shadow: 0 12px 26px rgba(34, 37, 41, 0.06);
}

.confirm-copy {
  display: flex;
  align-items: center;
  gap: 16px;
}

.confirm-icon {
  display: grid;
  place-items: center;
  width: 42px;
  height: 42px;
  border-radius: 14px;
  background: rgba(238, 244, 250, 0.94);
  color: #6281a9;
  font-size: 1.2rem;
}

.confirm-copy strong {
  display: block;
  margin-bottom: 4px;
  color: var(--text-main);
  font-size: 0.96rem;
}

.confirm-button {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  min-height: 50px;
  padding: 0 24px;
  border-radius: 16px;
  font-size: 0.94rem;
  font-weight: 700;
}

.confirm-button span {
  font-size: 1.2rem;
  line-height: 1;
}

.hint-strip {
  justify-content: center;
  background: transparent;
  border-style: dashed;
  box-shadow: none;
}

.hint-strip :deep(.el-icon) {
  color: var(--text-mute);
}

.nav-button:hover,
.confirm-button:hover,
.role-card:hover {
  transform: translateY(-2px);
}

@media (max-width: 1080px) {
  .role-grid {
    grid-template-columns: 1fr;
  }

  .confirm-strip {
    flex-direction: column;
    align-items: stretch;
  }
}

@media (max-width: 720px) {
  .platform-start {
    padding-top: 18px;
  }

  .start-topbar {
    flex-direction: column;
    align-items: stretch;
  }

  .topbar-actions {
    justify-content: stretch;
  }

  .topbar-actions button {
    flex: 1;
  }

  .brand-copy strong {
    font-size: 1.35rem;
  }

  .hero-copy h1 {
    font-size: 2.2rem;
  }

  .confirm-copy {
    align-items: start;
  }
}
</style>
