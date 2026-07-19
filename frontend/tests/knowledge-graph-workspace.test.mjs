import assert from 'node:assert/strict'
import test from 'node:test'
import { existsSync, readFileSync } from 'node:fs'

const graph = readFileSync(new URL('../src/views/KnowledgeGraph.vue', import.meta.url), 'utf8')
const sphere = readFileSync(new URL('../src/components/KnowledgeSphere.vue', import.meta.url), 'utf8')

test('knowledge graph keeps the 3D sphere as its central workspace with a compact control toolbar', () => {
  assert.match(graph, /<KnowledgeSphere/)
  assert.match(graph, /课程选择/)
  assert.match(graph, /搜索知识点/)
  assert.match(graph, /节点类型/)
  assert.match(graph, /掌握状态/)
  assert.match(graph, /自动旋转/)
  assert.match(graph, /聚焦当前章节/)
  assert.match(graph, /复位图谱/)
  assert.match(graph, /visibleGraphNodes/)
  assert.match(graph, /expandedChapterIds/)
})

test('3D sphere dims unrelated paths and only reveals labels for core, chapters and focused nodes', () => {
  assert.match(sphere, /autoRotate/)
  assert.match(sphere, /resetToken/)
  assert.match(sphere, /relatedNodeIds/)
  assert.match(sphere, /hoveredNodeId/)
  assert.match(sphere, /opacity/)
})

test('node details are a single collapsible panel with learning-module links and one primary action', () => {
  assert.match(graph, /v-if="activeNode"/)
  assert.match(graph, /前置知识/)
  assert.match(graph, /后续知识/)
  assert.match(graph, /关联题目/)
  assert.match(graph, /主要操作/)
  assert.match(graph, /primaryNodeAction/)
})

test('knowledge graph offers an explicit 3D and 2D switch while keeping 3D as the default', () => {
  assert.match(graph, /const viewMode = ref\('3d'\)/)
  assert.match(graph, />3D 图谱</)
  assert.match(graph, />2D 图谱</)
  assert.match(graph, /<KnowledgeGraph2D/)
  assert.ok(existsSync(new URL('../src/components/KnowledgeGraph2D.vue', import.meta.url)))
})

test('knowledge graph keeps filters and actions in wrapping toolbar groups so controls never clip', () => {
  assert.match(graph, /toolbar-filter-controls/)
  assert.match(graph, /toolbar-action-controls/)
  assert.match(graph, /\.toolbar-controls \{ display: flex; flex-wrap: wrap;/)
  assert.match(graph, /white-space: nowrap/)
})

test('material graph derives chapter-owned concepts and filters generic keyword noise', () => {
  assert.match(graph, /function deriveChapterTopics/)
  assert.match(graph, /function isMeaningfulTopic/)
  assert.match(graph, /chapter_title/)
  assert.match(graph, /通用词/)
})
