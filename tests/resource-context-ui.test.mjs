import assert from 'node:assert/strict'
import fs from 'node:fs'
import test from 'node:test'

const apiSource = fs.readFileSync(new URL('../frontend/src/api.js', import.meta.url), 'utf8')
const hubSource = fs.readFileSync(new URL('../frontend/src/views/ResourceHub.vue', import.meta.url), 'utf8')
const drawerSource = fs.readFileSync(new URL('../frontend/src/components/resources/ResourceGenerateDrawer.vue', import.meta.url), 'utf8')
const cardSource = fs.readFileSync(new URL('../frontend/src/components/resources/ResourceCard.vue', import.meta.url), 'utf8')

test('resource generation client loads the user-scoped learning context', () => {
  assert.match(apiSource, /getResourceContext/)
  assert.match(hubSource, /loadResourceContext/)
  assert.match(hubSource, /question_bank_scope/)
})

test('resource drawer exposes official and custom question-bank scope', () => {
  assert.match(drawerSource, /资源依据/)
  assert.match(drawerSource, /question_bank_scope/)
  assert.match(drawerSource, /questionBankOptions/)
})

test('resource generator explains the compact learning evidence it will use', () => {
  for (const label of ['生成依据', '当前科目', '学习阶段', '薄弱知识点', '近期错题', '待复盘', 'AI 辅导：已读取最近要点', '引用资料']) {
    assert.match(drawerSource, new RegExp(label))
  }
  assert.match(drawerSource, /contextTokens/)
  assert.match(drawerSource, /context-token/)
})

test('resource cards retain the generated path, knowledge points, reason and learning progress', () => {
  for (const field of ['source_path', 'related_knowledge_points', 'generation_reason', 'progress_percent']) {
    assert.match(cardSource, new RegExp(field))
  }
  assert.match(cardSource, /<el-progress/)
  assert.match(cardSource, /关联知识/)
  assert.match(cardSource, /生成依据/)
})

test('resource drawer keeps the requested learning duration in generation payloads', () => {
  assert.match(drawerSource, /预计学习时长/)
  assert.match(drawerSource, /expected_minutes/)
  assert.match(hubSource, /expected_minutes: payload\.expected_minutes/)
})

test('resource generation refreshes the visible learning evidence after saving', () => {
  assert.match(hubSource, /await Promise\.all\(\[loadResources\(\), loadResourceContext\(\)\]\)/)
  assert.match(hubSource, /ElMessage\.success\(`\$\{typeMeta\(payload\.resource_type\)\.label\}已生成！`\)/)
})

test('PPT download has an API path that reports download failures', () => {
  const detailSource = fs.readFileSync(new URL('../frontend/src/components/resources/ResourceDetailDialog.vue', import.meta.url), 'utf8')
  assert.match(apiSource, /downloadPresentation\s*:/)
  assert.match(apiSource, /permanentlyDeleteResource\s*:/)
  assert.match(detailSource, /await api\.downloadPresentation/)
})

test('animation resources normalize escaped payloads and expose step controls', () => {
  const detailSource = fs.readFileSync(new URL('../frontend/src/components/resources/ResourceDetailDialog.vue', import.meta.url), 'utf8')
  assert.match(detailSource, /normalizeAnimationContent/)
  assert.match(detailSource, /String\.fromCharCode/)
  assert.match(detailSource, /animationSteps/)
  assert.match(detailSource, /动画演示方案/)
  assert.match(detailSource, /上一步/)
  assert.match(detailSource, /下一步/)
})

test('mind maps validate Mermaid input and fall back to a readable outline', () => {
  const detailSource = fs.readFileSync(new URL('../frontend/src/components/resources/ResourceDetailDialog.vue', import.meta.url), 'utf8')
  assert.match(detailSource, /mermaid\.parse\(code, \{ suppressErrors: true \}\)/)
  assert.match(detailSource, /buildMindMapOutline/)
  assert.match(detailSource, /mindMapOutline/)
  assert.match(detailSource, /normalizeMindMapContent/)
})

test('resource details retain source learning actions without duplicating card buttons', () => {
  const detailSource = fs.readFileSync(new URL('../frontend/src/components/resources/ResourceDetailDialog.vue', import.meta.url), 'utf8')
  for (const label of ['收藏', '加入复盘', '查看引用来源', '复制代码', '查看运行说明', '查看关联知识', '查看知识详解', '查看知识探索树', '查看知识图谱']) {
    assert.match(detailSource, new RegExp(label))
  }
  assert.match(detailSource, /interaction_state/)
  assert.match(detailSource, /is_favorited/)
})
