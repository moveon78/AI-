import assert from 'node:assert/strict'
import test from 'node:test'
import { readFileSync } from 'node:fs'

const hub = readFileSync(new URL('../src/views/ResourceHub.vue', import.meta.url), 'utf8')
const api = readFileSync(new URL('../src/api.js', import.meta.url), 'utf8')

test('resource workbench uses a compact state-aware generator and preserves the six resource types', () => {
  assert.match(hub, /根据当前学习状态生成资源/)
  assert.match(hub, /getResourceContext/)
  assert.match(hub, /expected_minutes/)
  for (const type of ['lecture_doc', 'mind_map', 'code_example', 'reading_material', 'animation_script', 'presentation_deck']) {
    assert.match(hub, new RegExp(`value: '${type}'`))
  }
  assert.doesNotMatch(hub, /resource-hero-stats/)
  assert.doesNotMatch(hub, /打开工具区/)
})

test('resource generator can use either official or the current user question bank', () => {
  assert.match(hub, /题库范围/)
  assert.match(hub, /question_bank_scope/)
  assert.match(hub, /question_bank_id/)
  assert.match(hub, /questionBankOptions/)
})

test('resource workbench keeps two learning states and offers required type-specific actions', () => {
  for (const label of ['进行中', '已完成', '开始学习', '继续学习', '收藏', '加入复盘', '查看引用来源']) {
    assert.match(hub, new RegExp(label))
  }
  for (const label of ['展开结构', '收起结构', '查看关联知识', '查看知识详解', '查看知识探索树', '查看知识图谱']) {
    assert.match(hub, new RegExp(label))
  }
  for (const label of ['复制代码', '查看运行说明', '重新生成', '开始演示', '上一步', '下一步', '重新播放']) {
    assert.match(hub, new RegExp(label))
  }
  assert.match(hub, /动画演示方案/)
  assert.doesNotMatch(hub, /<video/)
})

test('resource workbench keeps AI chat context compact and rejects Mermaid error SVGs', () => {
  assert.match(hub, /AI 对话：已读取最近辅导要点/)
  assert.doesNotMatch(hub, /AI 对话：\{\{ resourceContext\.recent_tutor_summary \}\}/)
  assert.match(hub, /mermaid\.parse\(code/)
  assert.match(hub, /suppressErrorRendering: true/)
  assert.match(hub, /extractEmbeddedResourceContent/)
  assert.match(hub, /mindMapOutline/)
})

test('resource APIs expose persisted state-aware context and progress updates', () => {
  assert.match(api, /getResourceContext: \(userId, params\) => api\.get\(`\/resources\/context\/\$\{userId\}`/)
  assert.match(api, /updateResourceProgress/)
})

test('resource workbench manages generated resources through a recycle bin instead of losing them immediately', () => {
  assert.match(hub, /回收站/)
  assert.match(hub, /恢复资源/)
  assert.match(hub, /彻底删除/)
  assert.match(hub, /moveResourceToTrash/)
  assert.match(api, /restoreResource/)
  assert.match(api, /permanentlyDeleteResource/)
})

test('animation resources normalize escaped or nested payloads before rendering steps', () => {
  assert.match(hub, /normalizeAnimationContent/)
  assert.match(hub, /animationSteps/)
  assert.match(hub, /String\.fromCharCode/)
})

test('resource workbench generates and downloads editable PPT learning decks', () => {
  assert.match(hub, /presentation_deck/)
  assert.match(hub, /下载 PPT/)
  assert.match(hub, /downloadPresentation/)
  assert.match(api, /downloadPresentation/)
})

test('resource generation keeps a saved resource successful when the follow-up context refresh fails', () => {
  assert.match(hub, /ElMessage\.success\(`\$\{typeMeta\(resource\.resource_type\)\.label\}已生成`\)/)
  assert.match(hub, /await loadResourceContext\(resource\.subject \|\| '', false, false\)/)
  assert.match(hub, /刷新失败不影响已保存的资源。/)
  assert.match(api, /getResourceContext: \(userId, params\) => api\.get\(`\/resources\/context\/\$\{userId\}`, withSilentError\(\{ params \}\)\)/)
})

test('resource cards use one learning action and compact type categories', () => {
  assert.match(hub, /resourceCategory/)
  assert.match(hub, /filteredResources/)
  assert.doesNotMatch(hub, /@click="openResource\(resource, false\)">查看<\/button>/)
  assert.match(hub, /@click\.stop="openResource\(resource, true\)"/)
})

test('PPT resources offer persistent templates and an enlarged in-page preview', () => {
  assert.match(hub, /presentationTemplate/)
  assert.match(hub, /简约蓝/)
  assert.match(hub, /薄荷绿/)
  assert.match(hub, /深色科技/)
  assert.match(hub, /暖色课堂/)
  assert.match(hub, /presentationPreviewVisible/)
  assert.match(hub, /全屏预览/)
})
