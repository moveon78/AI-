import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

const source = readFileSync(new URL('../src/views/AITutor.vue', import.meta.url), 'utf8')

const methodBody = (name) => {
  const match = source.match(new RegExp(
    `(?:async\\s+)?function\\s+${name}\\([^)]*\\)\\s*\\{([\\s\\S]*?)(?=\\n(?:async\\s+)?function\\s+|\\n<\\/script>)`,
    's'
  ))
  assert.ok(match, `应定义 ${name} 函数`)
  return match[1]
}

const assertNavigationMethod = (name, destination) => {
  const body = methodBody(name)
  const escapedDestination = destination.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  assert.match(
    body,
    new RegExp(`router\\.push\\(\\s*(?:['\"]${escapedDestination}['\"]|\\{[\\s\\S]*?path\\s*:\\s*['\"]${escapedDestination}['\"])`),
    `${name} 应跳转到 ${destination}`
  )
}

test('AI 辅导学习协同遵守动态快照、动态建议和内容门控契约', () => {
  assert.match(
    source,
    /const learningSnapshot\s*=\s*ref\(\{[\s\S]*?path\s*:\s*null[\s\S]*?\}\)/,
    '学习快照初始值应显式将路径设为 null'
  )

  const snapshotLoader = methodBody('loadLearningSnapshot')
  assert.match(snapshotLoader, /Promise\.allSettled\s*\(/, '学习快照应容忍辅助请求失败')
  assert.match(snapshotLoader, /api\.getLearningAnalytics\(user\.value\.id,\s*\{\s*dimension:\s*'subject',\s*range_key:\s*'30d'\s*\}\)/, '分析请求应只使用当前用户')
  assert.match(snapshotLoader, /api\.getLearningDiagnosis\(user\.value\.id,\s*\{\s*dimension:\s*'subject',\s*range_key:\s*'30d'\s*\}\)/, '诊断请求应只使用当前用户')
  assert.match(snapshotLoader, /api\.getReviewTasks\(user\.value\.id,\s*'today'\)/, '复盘请求应只使用当前用户')
  assert.match(snapshotLoader, /directoryId\s*\?\s*api\.getDirectoryLearningPath\(user\.value\.id,\s*directoryId\)\s*:\s*Promise\.resolve\(null\)/, '不存在目录时不应请求学习路径')

  assert.match(
    source,
    /const suggestedPrompts\s*=\s*computed\(\(\)\s*=>\s*buildSuggestedPrompts\(learningSnapshot\.value\)\)/,
    '建议提问应由当前学习快照生成'
  )
  const promptBuilder = methodBody('buildSuggestedPrompts')
  assert.match(promptBuilder, /new Set\(prompts(?:\.filter\([^)]*\))?\).*?\.slice\(0,\s*4\)/s, '建议提问应去重并最多保留四项')

  assert.match(
    source,
    /<div\b(?=[^>]*v-if="!hasUserMessages")(?=[^>]*class="chat-empty")[^>]*>[\s\S]*?v-for="(?:\([^)]*\)|\w+)\s+in\s+suggestedPrompts\.slice\(0,\s*4\)"/,
    '空对话建议应最多展示四项'
  )
  assert.match(
    source,
    /<template\s+v-if="msg\.role\s*===\s*'assistant'\s*&&\s*!msg\.streaming"[^>]*>[\s\S]*?<div\s+class="followup-list"[\s\S]*?v-for="prompt\s+in\s+messageFollowups\(msg\)\.slice\(0,\s*4\)"/,
    '每轮 AI 回答后的快捷追问应由接收消息的动态函数提供且最多四项'
  )

  assert.match(source, /watch\(selectedSubject,\s*\(\)\s*=>\s*loadLearningSnapshot\(\)\)/, '切换科目应刷新学习快照')
  assert.match(snapshotLoader, /learningSnapshot\.value\s*=/, '学习快照加载后应更新状态')
  assert.match(methodBody('sendTutorMessage'), /finally\s*\{[\s\S]*?loadLearningSnapshot\(\)/, '每次 AI 回答结束后应刷新学习快照')

  assert.match(source, /const hasCollaborationContent\s*=\s*computed\(\(\)\s*=>/, '应提供协同内容计算属性')
  assert.match(
    source,
    /<aside\b(?=[^>]*class="[^"]*\btutor-context-panel\b[^"]*")(?=[^>]*v-if="contextOpen\s*&&\s*hasCollaborationContent")[^>]*>/,
    '桌面协同面板应同时依赖打开状态和协同内容'
  )
})

test('AI 辅导在协同面板隐藏时将桌面工作区扩展为单列', () => {
  assert.match(
    source,
    /<section\b(?=[^>]*class="tutor-workspace")(?=[^>]*:class="\{\s*'without-collaboration'\s*:\s*!contextOpen\s*\|\|\s*!hasCollaborationContent\s*\}")[^>]*>/,
    '工作区应在协同面板关闭或没有内容时标记为无协同状态'
  )
  assert.match(
    source,
    /@media\s*\(min-width:\s*901px\)\s*\{\s*\.tutor-workspace\.without-collaboration\s*\{\s*grid-template-columns:\s*minmax\(0,\s*1fr\);\s*\}/,
    '无协同状态应仅在桌面端将工作区改为单列'
  )
  assert.match(
    source,
    /@media\s*\(max-width:\s*900px\)\s*\{\s*\.tutor-workspace\s*\{\s*grid-template-columns:\s*1fr;/,
    '900px 及以下应继续使用原有单列规则'
  )
})

test('AI 辅导的协同入口遵守跨模块跳转契约', () => {
  assertNavigationMethod('openPracticeCenter', '/practice-center')
  assertNavigationMethod('openReviewCenter', '/practice-center')
  assert.match(methodBody('openReviewCenter'), /query\s*:\s*\{\s*tab\s*:\s*'history'\s*\}/, '复盘入口应跳到历史复盘标签')
  assertNavigationMethod('openLearningPlan', '/learning-plan')
  assertNavigationMethod('openLearningAnalytics', '/analytics')
  assertNavigationMethod('openKnowledgeGraph', '/knowledge-graph')

  console.log('AI tutor learning collaboration contract: PASS')
})
