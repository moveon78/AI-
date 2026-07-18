import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

const source = readFileSync(new URL('../src/views/AITutor.vue', import.meta.url), 'utf8')

const assertNavigationMethod = (name, destination) => {
  const escapedDestination = destination.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const method = new RegExp(
    `function ${name}\\([^)]*\\)\\s*\\{(?:(?!\\nfunction\\s)[\\s\\S])*?router\\.push\\(\\s*(?:['\"]${escapedDestination}['\"]|\\{[\\s\\S]*?path\\s*:\\s*['\"]${escapedDestination}['\"])`,
    's'
  )

  assert.match(source, method, `${name} 应跳转到 ${destination}`)
}

test('AI 辅导学习协同遵守动态建议、内容门控和跨模块跳转契约', () => {
  assert.match(
    source,
    /const suggestedPrompts\s*=\s*computed\(\(\)\s*=>\s*buildSuggestedPrompts\(learningSnapshot\.value\)\s*\)/,
    '建议提问应由当前学习快照生成'
  )

  assert.match(
    source,
    /<div\b(?=[^>]*v-if="!hasUserMessages")(?=[^>]*class="chat-empty")[^>]*>[\s\S]*?v-for="(?:\([^)]*\)|\w+)\s+in\s+suggestedPrompts\.slice\(0,\s*4\)"/,
    '空对话建议应最多展示四项'
  )
  assert.match(
    source,
    /<template\s+v-if="msg\.role\s*===\s*'assistant'[^>]*>[\s\S]*?v-for="(?:\([^)]*\)|\w+)\s+in\s+[^"\n]+\.slice\(0,\s*4\)"/,
    '每轮 AI 回答后的建议应最多展示四项'
  )

  assert.match(
    source,
    /const hasCollaborationContent\s*=\s*computed\(\(\)\s*=>/,
    '应提供协同内容计算属性'
  )
  assert.match(
    source,
    /<aside\b(?=[^>]*class="[^"]*\btutor-context-panel\b[^"]*")(?=[^>]*v-show="contextOpen\s*&&\s*hasCollaborationContent")[^>]*>/,
    '桌面协同面板应同时依赖打开状态和协同内容'
  )

  assertNavigationMethod('openPracticeCenter', '/practice-center')
  assertNavigationMethod('openReview', '/practice-center')
  assertNavigationMethod('openLearningPlan', '/learning-plan')
  assertNavigationMethod('openLearningAnalytics', '/analytics')
  assertNavigationMethod('openKnowledgeGraph', '/knowledge-graph')

  console.log('AI tutor learning collaboration contract: PASS')
})
