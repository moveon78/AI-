import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

const tutorSource = readFileSync(new URL('../src/views/AITutor.vue', import.meta.url), 'utf8')
const apiSource = readFileSync(new URL('../src/api.js', import.meta.url), 'utf8')

const methodBody = (name) => {
  const match = tutorSource.match(new RegExp(
    `(?:async\\s+)?function\\s+${name}\\([^)]*\\)\\s*\\{([\\s\\S]*?)(?=\\n(?:async\\s+)?function\\s+|\\n<\\/script>)`,
    's'
  ))
  assert.ok(match, `应定义 ${name} 函数`)
  return match[1]
}

test('AI 辅导将当前会话的完整问答归纳为知识卡片', () => {
  assert.match(apiSource, /createTutorKnowledgeCard\s*:\s*\(data\)\s*=>\s*api\.post\('\/tutor\/knowledge-cards',\s*data/, '应提供会话卡片创建 API')
  assert.match(apiSource, /getTutorKnowledgeCards\s*:\s*\(userId,\s*params\)\s*=>\s*api\.get\('\/tutor\/knowledge-cards'/, '应提供会话卡片列表 API')
  assert.match(apiSource, /deleteTutorKnowledgeCard\s*:\s*\(cardId,\s*userId\)\s*=>\s*api\.delete\(`\/tutor\/knowledge-cards\/\$\{cardId\}`/, '应提供会话卡片删除 API')

  assert.match(tutorSource, /const knowledgeCards\s*=\s*ref\(\[\]\)/, '应维护当前会话的卡片列表')
  assert.match(tutorSource, /const knowledgeCardsOpen\s*=\s*ref\(false\)/, '应维护总览抽屉状态')
  const creator = methodBody('createKnowledgeCardFromMessage')
  assert.match(creator, /messages\.value\s*\.filter\(item\s*=>\s*!item\.streaming\)/, '创建卡片应使用当前窗口全部已完成消息')
  assert.match(creator, /role\s*:\s*item\.role/, '创建卡片快照应携带提问与回答角色')
  assert.match(creator, /content\s*:\s*item\.content\s*\|\|\s*''/, '创建卡片快照应携带完整内容')
  assert.match(creator, /api\.createTutorKnowledgeCard\(/, '创建卡片应调用会话级接口')
  assert.match(creator, /conversation_key\s*:\s*conversationKeySnapshot\s*\|\|\s*null/, '创建时应冻结当前会话键')
})

test('AI 辅导右侧提供卡片总览抽屉与当前会话 Markdown 导出', () => {
  assert.match(tutorSource, /知识卡片一览/, '协同区域应出现知识卡片入口')
  assert.match(tutorSource, /@click="openKnowledgeCards"/, '知识卡片入口应打开总览')
  assert.match(tutorSource, /<el-drawer\b(?=[^>]*v-model="knowledgeCardsOpen")[^>]*class="knowledge-card-drawer"/, '应使用右侧抽屉展示卡片总览')
  assert.match(tutorSource, /v-for="card in knowledgeCards"/, '抽屉应展示当前会话所有卡片')
  assert.match(tutorSource, /@click="exportKnowledgeCards"/, '抽屉应提供导出入口')
  assert.match(tutorSource, /@click="deleteTutorKnowledgeCard\(card\)"/, '抽屉应允许删除单张卡片')

  const loader = methodBody('loadTutorKnowledgeCards')
  assert.match(loader, /const requestId\s*=\s*\+\+knowledgeCardsRequestId\.value/, '列表请求应有递增标记')
  assert.match(loader, /conversationKeySnapshot\s*!==\s*activeConversationKey\.value/, '旧会话请求不得覆盖当前卡片列表')
  assert.match(loader, /api\.getTutorKnowledgeCards\(/, '应按当前会话加载卡片')

  const exporter = methodBody('exportKnowledgeCards')
  assert.match(exporter, /new Blob\(/, '导出应在浏览器生成文件')
  assert.match(exporter, /text\/markdown/, '导出格式应为 Markdown')
  assert.match(exporter, /URL\.createObjectURL/, '导出应生成临时下载链接')
})
