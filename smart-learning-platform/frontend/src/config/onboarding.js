export const GUIDED_STORAGE_KEY = 'smart-learning-guided-intake'

export const onboardingGoals = [
  {
    value: 'score',
    label: '提分冲刺',
    description: '把首页行动收束到刷题、错题复盘和近期评估，优先提升正确率。',
    illustration: 'score',
    tone: 'gold',
    route: '/practice-center',
    homeTitle: '把下一轮练习聚焦到最能提分的题型',
    homeDescription: '首页会优先给你推送近期题库、练习入口和与正确率相关的下一步建议。'
  },
  {
    value: 'advance',
    label: '系统进阶',
    description: '先建立路径、阶段与知识结构，让学习不是零散刷题。',
    illustration: 'advance',
    tone: 'sage',
    route: '/learning-plan',
    homeTitle: '先搭好你的学习主线，再向下推进',
    homeDescription: '登录后会更强调学习路径、阶段目标与课程资源沉淀，帮助你形成完整结构。'
  },
  {
    value: 'understand',
    label: '真正理解',
    description: '用 AI 讲解、追问与知识点拆解，帮助你把原理真正想明白。',
    illustration: 'understand',
    tone: 'mist',
    route: '/tutor',
    homeTitle: '把解释、追问和知识拆解放在更靠前的位置',
    homeDescription: '登录后会优先引导你进入 AI 辅导与画像诊断，让平台更像一位学习导师。'
  },
  {
    value: 'momentum',
    label: '保持状态',
    description: '围绕轻量日练、节奏提醒和学习进度，帮你持续保持手感。',
    illustration: 'momentum',
    tone: 'soft',
    route: '/practice-center',
    homeTitle: '把节奏感维持住，让学习持续发生',
    homeDescription: '登录后会更突出学习进度、连续推进建议和轻量入口，避免中断后难以回来。'
  }
]

export function getGoalByValue(value) {
  return onboardingGoals.find((item) => item.value === value) || onboardingGoals[0]
}

export function buildGuidedIntakeSummary(value) {
  const goal = getGoalByValue(value)
  return {
    goal: goal.value,
    label: goal.label,
    route: goal.route,
    homeTitle: goal.homeTitle,
    homeDescription: goal.homeDescription
  }
}

export function buildGuidedProfileMessage(goalValue) {
  const goal = getGoalByValue(goalValue)
  return [
    `我的当前学习目标是：${goal.label}`,
    goal.description,
    '请基于这个目标优先调整首页的建议、学习路径的起点以及后续的 AI 引导重点。',
    '如果需要在刷题、路径、辅导和节奏之间做取舍，请优先服务这个目标。'
  ].join('。')
}
