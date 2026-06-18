<template>
  <main class="onboarding-page">
    <div class="page-glow glow-left"></div>
    <div class="page-glow glow-right"></div>
    <div class="page-pattern"></div>

    <header class="page-topbar">
      <button type="button" class="brand-lockup" @click="resetGuide">
        <span class="brand-mark">学</span>
        <span class="brand-copy">
          <strong>智能刷题学习平台</strong>
          <small>AI Learning Studio</small>
        </span>
      </button>

      <div class="topbar-actions">
        <button type="button" class="nav-button secondary" @click="$emit('login')">登录</button>
        <button type="button" class="nav-button primary" @click="togglePreview">
          {{ previewVisible ? '收起平台能力' : '先看平台能力' }}
        </button>
      </div>
    </header>

    <section class="onboarding-stage">
      <StepProgress
        :current-label="stepLabel"
        :total="totalSteps"
        :disable-back="currentIndex === 0"
        @back="previousStep"
      />

      <transition name="panel-fade" mode="out-in">
        <section :key="currentStep.id" class="dialog-panel">
          <div class="panel-inner">
            <div class="copy-block">
              <span class="eyebrow">{{ currentStep.eyebrow }}</span>
              <h1>{{ currentStep.title }}</h1>
              <p>{{ currentStep.description }}</p>
            </div>

            <div v-if="currentStep.id === 'goal'" class="option-grid" role="list" aria-label="学习目标选项">
              <OptionCard
                v-for="goal in goals"
                :key="goal.value"
                :label="goal.label"
                :description="goal.description"
                :illustration="goal.illustration"
                :tone="goal.tone"
                :selected="selectedGoal === goal.value"
                @select="selectGoal(goal.value)"
              />
            </div>

            <div v-else class="welcome-cta-copy">
              <div class="welcome-note">
                <strong>我会先帮你收束方向，再决定首页入口、推荐重点和第一步学习路线。</strong>
              </div>
            </div>

            <div class="cta-row">
              <button
                type="button"
                class="cta-button"
                :disabled="currentStep.id === 'goal' && !selectedGoal"
                @click="nextStep"
              >
                {{ ctaLabel }}
              </button>
            </div>
          </div>
        </section>
      </transition>
    </section>

    <transition name="preview-fade">
      <section v-if="previewVisible" class="capability-strip">
        <article v-for="item in capabilityCards" :key="item.title" class="capability-card">
          <span>{{ item.eyebrow }}</span>
          <strong>{{ item.title }}</strong>
          <p>{{ item.text }}</p>
        </article>
      </section>
    </transition>
  </main>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import OptionCard from './OptionCard.vue'
import StepProgress from './StepProgress.vue'
import { onboardingGoals } from '../../config/onboarding'

const props = defineProps({
  modelValue: {
    type: Object,
    required: true
  }
})

const emit = defineEmits(['update:modelValue', 'login', 'continue'])

const previewVisible = ref(false)
const currentIndex = ref(0)

const steps = [
  {
    id: 'welcome',
    eyebrow: '初始引导',
    badge: '你的学习向导已准备好',
    mood: 'guide',
    title: '你好，我会成为你的学习向导。',
    description: '先不用自己找功能入口。告诉我你为什么学习、希望平台先帮你解决什么，我会为你生成一个更贴合的起点。'
  },
  {
    id: 'goal',
    eyebrow: '学习目标',
    badge: '先回答一个最关键的问题',
    mood: 'observe',
    title: '你现在最想解决什么问题？',
    description: '先告诉我你的学习动机，我会据此决定后面的引导重点，并在登录后优先安排对应的首页入口与学习模块。'
  },
  {
    id: 'summary',
    eyebrow: '准备就绪',
    badge: '我已经知道该先带你去哪里',
    mood: 'assist',
    title: '很好，我们先从这个方向开始。',
    description: '继续后我会保留你的选择，并在登录后把首页建议、第一步入口和后续学习主线都朝这个方向收束。'
  }
]

const capabilityCards = [
  {
    eyebrow: 'AI 学习引导',
    title: '像导师一样带你进入下一步',
    text: '不是把功能摊开给你，而是先判断你当下最需要刷题、路径、理解还是节奏支持。'
  },
  {
    eyebrow: '学习路径联动',
    title: '路径、题库和资源会互相接续',
    text: '你在首页做出的每一步都会回到学习主线，不会成为孤立操作。'
  },
  {
    eyebrow: '学情反馈',
    title: '平台看见的不只是这次做对没',
    text: '系统会持续结合学习画像、练习记录和阶段目标来调整建议。'
  }
]

const goals = onboardingGoals
const totalSteps = steps.length

const currentStep = computed(() => steps[currentIndex.value])
const selectedGoal = computed(() => props.modelValue.goal || '')
const stepLabel = computed(() => currentIndex.value + 1)
const ctaLabel = computed(() => {
  if (currentStep.value.id === 'welcome') return '开始设置'
  if (currentStep.value.id === 'goal') return selectedGoal.value ? '继续' : '请选择一个方向'
  return '继续登录或注册'
})

watch(
  () => props.modelValue.goal,
  (value) => {
    if (value && currentIndex.value === 1) {
      previewVisible.value = false
    }
  }
)

function togglePreview() {
  previewVisible.value = !previewVisible.value
}

function selectGoal(value) {
  emit('update:modelValue', {
    ...props.modelValue,
    goal: value
  })
}

function nextStep() {
  if (currentStep.value.id === 'goal' && !selectedGoal.value) return
  if (currentStep.value.id === 'summary') {
    emit('continue')
    return
  }
  currentIndex.value += 1
}

function previousStep() {
  if (!currentIndex.value) return
  currentIndex.value -= 1
}

function resetGuide() {
  currentIndex.value = 0
  previewVisible.value = false
}
</script>

<style scoped>
.onboarding-page {
  --page-bg: #f7f1ea;
  --page-bg-soft: #eee5da;
  --surface: rgba(255, 251, 246, 0.8);
  --surface-strong: rgba(255, 252, 249, 0.94);
  --text-main: #20252d;
  --text-soft: #6d7481;
  --line-soft: rgba(33, 36, 42, 0.08);
  --accent: #6f85a8;
  --accent-hover: #586d8f;
  --shadow-soft: 0 16px 34px rgba(34, 37, 41, 0.08);
  --shadow-strong: 0 24px 54px rgba(34, 37, 41, 0.12);
  position: relative;
  min-height: 100vh;
  overflow: hidden;
  padding: 26px 0 60px;
  color: var(--text-main);
  background:
    linear-gradient(180deg, var(--page-bg) 0%, var(--page-bg-soft) 100%);
}

.page-glow,
.page-pattern {
  position: absolute;
  inset: auto;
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
  mask-image: linear-gradient(180deg, rgba(0, 0, 0, 0.2), rgba(0, 0, 0, 0.92) 25%, rgba(0, 0, 0, 0.9) 75%, rgba(0, 0, 0, 0.16));
}

.page-topbar,
.onboarding-stage,
.capability-strip {
  position: relative;
  z-index: 1;
  width: min(1080px, calc(100% - 40px));
  margin: 0 auto;
}

.page-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  min-height: 72px;
  padding: 0 4px;
}

.brand-lockup {
  display: inline-flex;
  align-items: center;
  gap: 14px;
  padding: 0;
  color: inherit;
  background: transparent;
  border: 0;
}

.brand-mark {
  display: grid;
  width: 48px;
  height: 48px;
  place-items: center;
  color: white;
  border-radius: 18px;
  background:
    radial-gradient(circle at 28% 26%, rgba(255, 255, 255, 0.3), transparent 36%),
    linear-gradient(145deg, #8ca0bf, #586d8f);
  box-shadow: 0 14px 34px rgba(88, 109, 143, 0.22);
  font-size: 1.02rem;
  font-weight: 800;
}

.brand-copy {
  display: grid;
  text-align: left;
}

.brand-copy strong {
  font-size: 1.04rem;
  line-height: 1.2;
}

.brand-copy small {
  margin-top: 4px;
  color: var(--text-soft);
  font-size: 0.76rem;
  line-height: 1.2;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.topbar-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.nav-button,
.cta-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 48px;
  padding: 0 22px;
  border-radius: 999px;
  font-weight: 700;
  transition:
    transform 180ms cubic-bezier(0.2, 0.8, 0.2, 1),
    background 220ms cubic-bezier(0.22, 1, 0.36, 1),
    border-color 180ms cubic-bezier(0.2, 0.8, 0.2, 1),
    box-shadow 220ms cubic-bezier(0.22, 1, 0.36, 1);
}

.nav-button:hover,
.cta-button:hover:not(:disabled) {
  transform: translateY(-2px);
}

.nav-button:focus-visible,
.cta-button:focus-visible,
.brand-lockup:focus-visible {
  outline: none;
  box-shadow: 0 0 0 4px rgba(94, 127, 113, 0.14);
}

.nav-button.secondary {
  color: var(--text-main);
  background: rgba(255, 255, 255, 0.6);
  border: 1px solid rgba(33, 36, 42, 0.08);
}

.nav-button.primary,
.cta-button {
  color: white;
  background: linear-gradient(180deg, #8095b7 0%, #6f85a8 100%);
  border: 1px solid rgba(111, 133, 168, 0.85);
  box-shadow: 0 14px 28px rgba(111, 133, 168, 0.22);
}

.nav-button.primary:hover,
.cta-button:hover:not(:disabled) {
  background: linear-gradient(180deg, #7187aa 0%, #586d8f 100%);
}

.onboarding-stage {
  display: grid;
  gap: 30px;
  align-content: start;
  min-height: calc(100vh - 112px);
  padding-top: 54px;
}

.dialog-panel {
  display: grid;
  place-items: center;
}

.panel-inner {
  display: grid;
  justify-items: center;
  gap: 28px;
  width: min(960px, 100%);
  min-height: calc(100vh - 246px);
  padding: 34px 34px 40px;
  border: 1px solid rgba(255, 255, 255, 0.8);
  border-radius: 40px;
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.78), rgba(247, 241, 234, 0.66)),
    var(--surface);
  box-shadow: 0 28px 64px rgba(34, 37, 41, 0.08);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
}

.copy-block {
  display: grid;
  justify-items: center;
  gap: 14px;
  text-align: center;
}

.eyebrow {
  color: var(--accent);
  font-size: 0.82rem;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.copy-block h1 {
  margin: 0;
  max-width: 760px;
  font-size: clamp(2.15rem, 1.75rem + 1vw, 2.9rem);
  line-height: 1.16;
  letter-spacing: -0.04em;
}

.copy-block p {
  margin: 0;
  max-width: 640px;
  color: var(--text-soft);
  font-size: clamp(0.98rem, 0.92rem + 0.2vw, 1.05rem);
  line-height: 1.72;
}

.welcome-cta-copy {
  width: min(620px, 100%);
}

.welcome-note {
  padding: 20px 22px;
  color: var(--text-main);
  background: rgba(255, 255, 255, 0.72);
  border: 1px solid var(--line-soft);
  border-radius: 28px;
  box-shadow: var(--shadow-soft);
  text-align: center;
  line-height: 1.72;
}

.option-grid {
  display: grid;
  width: 100%;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 18px;
}

.cta-row {
  display: flex;
  justify-content: center;
  width: 100%;
  margin-top: 4px;
}

.cta-button {
  min-width: 220px;
  height: 50px;
  font-size: 1rem;
}

.cta-button:disabled {
  color: rgba(255, 255, 255, 0.84);
  background: linear-gradient(180deg, #a5b8b0 0%, #8ea39a 100%);
  border-color: rgba(142, 163, 154, 0.8);
  box-shadow: none;
  cursor: not-allowed;
  transform: none;
}

.capability-strip {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin-top: 20px;
}

.capability-card {
  display: grid;
  gap: 10px;
  padding: 22px 22px 20px;
  border: 1px solid rgba(16, 36, 64, 0.08);
  border-radius: 26px;
  background: rgba(255, 255, 255, 0.8);
  box-shadow: var(--shadow-soft);
}

.capability-card span {
  color: var(--accent);
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.capability-card strong {
  font-size: 1rem;
  line-height: 1.4;
}

.capability-card p {
  margin: 0;
  color: var(--text-soft);
  line-height: 1.72;
}

.panel-fade-enter-active,
.panel-fade-leave-active,
.preview-fade-enter-active,
.preview-fade-leave-active {
  transition:
    opacity 240ms cubic-bezier(0.2, 0.8, 0.2, 1),
    transform 240ms cubic-bezier(0.2, 0.8, 0.2, 1);
}

.panel-fade-enter-from,
.panel-fade-leave-to,
.preview-fade-enter-from,
.preview-fade-leave-to {
  opacity: 0;
  transform: translateY(8px);
}

@media (max-width: 1100px) {
  .option-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 760px) {
  .page-topbar,
  .onboarding-stage,
  .capability-strip {
    width: min(100%, calc(100% - 24px));
  }

  .page-topbar {
    flex-direction: column;
    align-items: flex-start;
  }

  .topbar-actions,
  .topbar-actions .nav-button,
  .cta-button {
    width: 100%;
  }

  .panel-inner {
    min-height: auto;
    padding: 26px 18px 28px;
    border-radius: 28px;
  }

  .onboarding-stage {
    min-height: auto;
    padding-top: 36px;
  }

  .option-grid,
  .capability-strip {
    grid-template-columns: 1fr;
  }

  .copy-block h1 {
    font-size: clamp(2rem, 1.7rem + 1vw, 2.45rem);
  }
}

@media (prefers-reduced-motion: reduce) {
  .nav-button,
  .cta-button {
    transition: none !important;
    transform: none !important;
  }
}
</style>
