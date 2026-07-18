<template>
  <main class="landing">
    <header class="top">
      <div class="brand">
        <span class="mark">学</span>
        <strong>智能学习</strong>
      </div>
      <div class="top-actions">
        <button type="button" class="link" @click="goLogin">登录</button>
        <button type="button" class="btn-primary" @click="goRegister">开始学习</button>
      </div>
    </header>

    <section class="hero">
      <div class="hero-copy">
        <p class="eyebrow">AI 个性化学习平台</p>
        <h1>告诉我你想学什么，剩下的交给路径与辅导</h1>
        <p class="lede">
          选科目、生成阶段路径、每天只做一个明确动作——学讲解、练薄弱点、或向 AI 追问。
          不用在功能菜单里兜圈子。
        </p>
        <div class="hero-cta">
          <button type="button" class="btn-primary lg" @click="goRegister">免费开始</button>
          <button type="button" class="btn-secondary lg" @click="goLogin">已有账号</button>
        </div>
      </div>

      <aside class="hero-card" aria-hidden="true">
        <div class="mini-path">
          <span class="mini-label">示例路径 · Python</span>
          <ol>
            <li class="done"><i>✓</i><span>Python 基础</span></li>
            <li class="current"><i>2</i><span>函数与模块 · 今日任务</span></li>
            <li><i>3</i><span>面向对象</span></li>
            <li><i>4</i><span>异常与文件</span></li>
          </ol>
          <div class="mini-task">
            <em>今日</em>
            <strong>巩固：列表操作与异常处理</strong>
            <span class="fake-btn">开始练习</span>
          </div>
        </div>
      </aside>
    </section>

    <section class="features">
      <article v-for="item in features" :key="item.title" class="feature">
        <span class="feature-icon">{{ item.icon }}</span>
        <h3>{{ item.title }}</h3>
        <p>{{ item.desc }}</p>
      </article>
    </section>

    <section class="flow">
      <h2>一条清晰主线</h2>
      <div class="flow-steps">
        <div v-for="(step, i) in flowSteps" :key="step" class="flow-step">
          <span>{{ i + 1 }}</span>
          <p>{{ step }}</p>
        </div>
      </div>
    </section>

    <footer class="foot">
      <button type="button" class="btn-primary lg" @click="goRegister">创建我的学习计划</button>
    </footer>
  </main>
</template>

<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()

const features = [
  {
    icon: '①',
    title: '系统路径',
    desc: '根据科目与画像自动生成分阶段学习路线，知道现在学什么、下一步去哪。'
  },
  {
    icon: '②',
    title: '智能讲解',
    desc: '按当前阶段生成讲义、代码示例，卡住时直接 AI 追问，带上下文答疑。'
  },
  {
    icon: '③',
    title: '薄弱点巩固',
    desc: '练习与评估自动沉淀错题，今日任务优先推送需要巩固的知识点。'
  }
]

const flowSteps = [
  '选择科目与目标',
  'AI 生成阶段路径',
  '完成今日唯一任务',
  '评估推进到下一站'
]

function goLogin() {
  router.push({ path: '/login', query: { mode: 'login' } })
}

function goRegister() {
  router.push({ path: '/login', query: { mode: 'register' } })
}
</script>

<style scoped>
.landing {
  min-height: 100vh;
  background:
    radial-gradient(900px 480px at 10% -10%, rgba(var(--brand-rgb), 0.16), transparent 55%),
    radial-gradient(700px 420px at 90% 0%, rgba(255, 180, 120, 0.12), transparent 50%),
    var(--page-shell);
}

.top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  max-width: 1080px;
  margin: 0 auto;
  padding: 20px 24px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
}

.mark {
  display: grid;
  width: 32px;
  height: 32px;
  place-items: center;
  border-radius: 8px;
  background: linear-gradient(145deg, var(--brand-500), var(--brand-700));
  color: #fff;
  font-size: 0.85rem;
  font-weight: 700;
}

.brand strong {
  font-size: 0.95rem;
  font-weight: 650;
  color: var(--ink-strong);
}

.top-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.link {
  border: 0;
  background: transparent;
  color: var(--brand-600);
  font-weight: 600;
  font-size: 0.875rem;
  cursor: pointer;
  padding: 8px 12px;
  border-radius: 8px;
}

.link:hover {
  background: var(--brand-tint);
}

.btn-primary,
.btn-secondary {
  border: 0;
  border-radius: 10px;
  font-weight: 600;
  font-size: 0.875rem;
  cursor: pointer;
  padding: 10px 16px;
  transition: transform 160ms ease, box-shadow 160ms ease;
}

.btn-primary {
  background: linear-gradient(145deg, var(--brand-500), var(--brand-700));
  color: #fff;
  box-shadow: 0 8px 20px rgba(var(--brand-rgb), 0.28);
}

.btn-primary:hover {
  transform: translateY(-1px);
}

.btn-secondary {
  background: rgba(255, 255, 255, 0.7);
  color: var(--ink-default);
  border: 1px solid var(--line-default);
}

.btn-primary.lg,
.btn-secondary.lg {
  min-height: 48px;
  padding: 0 22px;
  font-size: 0.95rem;
}

.hero {
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(280px, 0.9fr);
  gap: 40px;
  max-width: 1080px;
  margin: 24px auto 0;
  padding: 0 24px 48px;
  align-items: center;
}

.eyebrow {
  margin: 0 0 12px;
  color: var(--brand-600);
  font-size: 0.8rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.hero-copy h1 {
  margin: 0;
  font-size: clamp(1.75rem, 1.4rem + 1.4vw, 2.6rem);
  line-height: 1.2;
  letter-spacing: -0.03em;
  color: var(--ink-strong);
  text-wrap: balance;
}

.lede {
  margin: 16px 0 0;
  max-width: 42ch;
  color: var(--ink-soft);
  font-size: 1rem;
  line-height: 1.7;
}

.hero-cta {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 28px;
}

.hero-card {
  border-radius: 20px;
  border: 0.5px solid var(--glass-stroke, rgba(255, 255, 255, 0.55));
  background: var(--glass-veil, linear-gradient(155deg, rgba(255, 255, 255, 0.55), rgba(255, 255, 255, 0.28))),
    var(--glass-fill, rgba(255, 255, 255, 0.55));
  box-shadow: var(--glass-highlight, inset 0 1px 0 rgba(255, 255, 255, 0.85)),
    var(--glass-shadow-float, 0 8px 32px rgba(24, 48, 34, 0.12));
  backdrop-filter: blur(16px) saturate(160%);
  -webkit-backdrop-filter: blur(16px) saturate(160%);
  padding: 22px;
}

.mini-label {
  display: block;
  margin-bottom: 14px;
  color: var(--ink-faint);
  font-size: 0.75rem;
  font-weight: 650;
  letter-spacing: 0.04em;
}

.mini-path ol {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 8px;
}

.mini-path li {
  display: grid;
  grid-template-columns: 28px 1fr;
  gap: 10px;
  align-items: center;
  padding: 10px 12px;
  border-radius: 12px;
  color: var(--ink-soft);
  font-size: 0.875rem;
}

.mini-path li i {
  display: grid;
  width: 28px;
  height: 28px;
  place-items: center;
  border-radius: 8px;
  background: var(--surface-muted);
  font-style: normal;
  font-size: 0.75rem;
  font-weight: 700;
}

.mini-path li.done {
  color: var(--success-500);
}

.mini-path li.done i {
  background: var(--success-soft);
}

.mini-path li.current {
  background: linear-gradient(90deg, rgba(var(--brand-rgb), 0.14), rgba(var(--brand-rgb), 0.04));
  color: var(--ink-strong);
  font-weight: 600;
}

.mini-path li.current i {
  background: linear-gradient(145deg, var(--brand-500), var(--brand-700));
  color: #fff;
}

.mini-task {
  margin-top: 16px;
  padding: 14px;
  border-radius: 14px;
  background: linear-gradient(135deg, rgba(var(--brand-rgb), 0.12), rgba(255, 255, 255, 0.5));
  border: 1px solid rgba(var(--brand-rgb), 0.15);
}

.mini-task em {
  display: block;
  font-style: normal;
  font-size: 0.7rem;
  font-weight: 700;
  color: var(--brand-600);
  letter-spacing: 0.04em;
}

.mini-task strong {
  display: block;
  margin: 6px 0 12px;
  font-size: 0.9rem;
  color: var(--ink-strong);
}

.fake-btn {
  display: inline-flex;
  padding: 8px 14px;
  border-radius: 8px;
  background: var(--brand-600);
  color: #fff;
  font-size: 0.8rem;
  font-weight: 600;
}

.features {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  max-width: 1080px;
  margin: 0 auto;
  padding: 0 24px 48px;
}

.feature {
  padding: 22px;
  border-radius: 16px;
  border: 0.5px solid var(--glass-stroke-soft, rgba(16, 32, 24, 0.08));
  background: var(--glass-inset, rgba(255, 255, 255, 0.42));
  box-shadow: var(--glass-highlight-soft, inset 0 1px 0 rgba(255, 255, 255, 0.65));
  backdrop-filter: none;
  -webkit-backdrop-filter: none;
}

.feature-icon {
  display: grid;
  width: 36px;
  height: 36px;
  place-items: center;
  border-radius: 10px;
  background: var(--brand-soft);
  color: var(--brand-700);
  font-weight: 700;
  font-size: 0.85rem;
}

.feature h3 {
  margin: 14px 0 8px;
  font-size: 1.05rem;
  color: var(--ink-strong);
}

.feature p {
  margin: 0;
  color: var(--ink-soft);
  font-size: 0.9rem;
  line-height: 1.65;
}

.flow {
  max-width: 1080px;
  margin: 0 auto;
  padding: 0 24px 48px;
}

.flow h2 {
  margin: 0 0 20px;
  font-size: 1.25rem;
  color: var(--ink-strong);
}

.flow-steps {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.flow-step {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 16px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.5);
  border: 1px solid var(--line-soft);
}

.flow-step span {
  display: grid;
  width: 28px;
  height: 28px;
  flex-shrink: 0;
  place-items: center;
  border-radius: 50%;
  background: var(--brand-600);
  color: #fff;
  font-size: 0.8rem;
  font-weight: 700;
}

.flow-step p {
  margin: 4px 0 0;
  font-size: 0.875rem;
  color: var(--ink-default);
  line-height: 1.45;
}

.foot {
  display: flex;
  justify-content: center;
  padding: 8px 24px 64px;
}

@media (max-width: 900px) {
  .hero {
    grid-template-columns: 1fr;
    gap: 28px;
  }
  .features,
  .flow-steps {
    grid-template-columns: 1fr;
  }
}
</style>
