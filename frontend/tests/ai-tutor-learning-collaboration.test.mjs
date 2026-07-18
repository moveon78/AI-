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
  assert.match(
    source,
    /@click="focusMessageForFollowup\(msg,\s*prompt\)"/,
    '快捷追问应同时传入所属回答和追问提示'
  )
  const followupFocus = methodBody('focusMessageForFollowup')
  assert.match(followupFocus, /inputMsg\.value\s*=\s*prompt/, '快捷追问应把提示写入输入框')
  assert.doesNotMatch(followupFocus, /inputMsg\.value\s*=\s*message\.content/, '快捷追问不得把 AI 回答正文写入输入框')

  assert.match(source, /const snapshotSubjectReady\s*=\s*ref\(false\)/, '科目初始化完成前不应触发快照监听')
  assert.match(
    source,
    /watch\(selectedSubject,\s*\(\)\s*=>\s*\{\s*if\s*\(snapshotSubjectReady\.value\)\s*loadLearningSnapshot\(\)\s*\}\)/,
    '切换科目应在初始科目就绪后刷新学习快照'
  )
  assert.match(source, /snapshotSubjectReady\.value\s*=\s*true\s*\n\s*await loadLearningSnapshot\(\)/, '首次快照应在科目初始化完成后仅加载一次')
  assert.match(source, /const learningSnapshotRequestId\s*=\s*ref\(0\)/, '学习快照应维护请求序号')
  assert.match(snapshotLoader, /const requestId\s*=\s*\+\+learningSnapshotRequestId\.value/, '每次快照请求应递增序号')
  assert.match(snapshotLoader, /if\s*\(requestId\s*!==\s*learningSnapshotRequestId\.value\)\s*return[\s\S]*?learningSnapshot\.value\s*=/, '旧快照请求不得覆盖较新的结果')
  assert.match(snapshotLoader, /learningSnapshot\.value\s*=/, '学习快照加载后应更新状态')
  assert.match(methodBody('sendTutorMessage'), /finally\s*\{[\s\S]*?loadLearningSnapshot\(\)/, '每次 AI 回答结束后应刷新学习快照')

  assert.match(source, /const hasCollaborationContent\s*=\s*computed\(\(\)\s*=>/, '应提供协同内容计算属性')
  assert.match(source, /contextNote\.value\.trim\(\)/, '非空上下文本身应构成协同内容')
  assert.match(source, /const manualCollaborationOpen\s*=\s*ref\(false\)/, '应维护用户显式打开协同面板的状态')
  assert.match(
    source,
    /const collaborationPanelVisible\s*=\s*computed\(\(\)\s*=>\s*contextOpen\.value\s*&&\s*\(hasCollaborationContent\.value\s*\|\|\s*manualCollaborationOpen\.value\)\)/,
    '用户显式打开时，即使自动协同内容为空也应显示面板'
  )
  assert.match(
    source,
    /<aside\b(?=[^>]*class="[^"]*\btutor-context-panel\b[^"]*")(?=[^>]*v-if="collaborationPanelVisible")[^>]*>[\s\S]*?v-model="contextNote"/,
    '显式打开的桌面协同面板应提供上下文编辑入口'
  )
  const contextToggle = methodBody('toggleContext')
  assert.match(contextToggle, /if\s*\(collaborationPanelVisible\.value\)\s*\{[\s\S]*?contextOpen\.value\s*=\s*false[\s\S]*?manualCollaborationOpen\.value\s*=\s*false[\s\S]*?\}\s*else\s*\{[\s\S]*?contextOpen\.value\s*=\s*true[\s\S]*?manualCollaborationOpen\.value\s*=\s*true/, '关闭手动协同面板后应恢复自动隐藏，重新打开则显式显示')
})

test('AI 辅导在协同面板隐藏时将桌面工作区扩展为单列', () => {
  assert.match(
    source,
    /<section\b(?=[^>]*class="tutor-workspace")(?=[^>]*:class="\{\s*'without-collaboration'\s*:\s*!collaborationPanelVisible\s*\}")[^>]*>/,
    '工作区应在协同面板未显示时标记为无协同状态'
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
  const practiceCenter = methodBody('openPracticeCenter')
  assert.match(practiceCenter, /category\s*:\s*firstWeakTopic\(learningSnapshot\.value\)\s*\|\|\s*undefined/, '专项练习应传递题库识别的 category')
  assert.doesNotMatch(practiceCenter, /\btopic\s*:/, '专项练习不得传递未消费的 topic')
  assertNavigationMethod('openReviewCenter', '/practice-center')
  assert.match(methodBody('openReviewCenter'), /query\s*:\s*\{\s*tab\s*:\s*'history'\s*\}/, '复盘入口应跳到历史复盘标签')
  assertNavigationMethod('openLearningPlan', '/learning-plan')
  assertNavigationMethod('openLearningAnalytics', '/analytics')
  assertNavigationMethod('openKnowledgeGraph', '/knowledge-graph')
  assert.match(methodBody('openLearningAnalytics'), /router\.push\(\s*['"]\/analytics['"]\s*\)/, '学情分析跳转不得携带未消费的 query')
  assert.match(methodBody('openKnowledgeGraph'), /router\.push\(\s*['"]\/knowledge-graph['"]\s*\)/, '知识图谱跳转不得携带未消费的 query')

  console.log('AI tutor learning collaboration contract: PASS')
})
