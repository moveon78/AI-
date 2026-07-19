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

test('3D knowledge graph presents a course galaxy with on-demand cross-graph routes', () => {
  assert.match(graph, /跨课程航线/)
  assert.match(graph, /showGalaxyLinks/)
  assert.match(graph, /galaxyNeighbors/)
  assert.match(graph, /galaxyLinks/)
  assert.match(graph, /galaxy_course_id/)
  assert.match(sphere, /galaxyNodes/)
  assert.match(sphere, /galaxyLinks/)
  assert.match(sphere, /inter_galaxy/)
  assert.match(sphere, /createGalaxyOrbit/)
})

test('3D node clicks resolve a halo hit back to its owning knowledge node', () => {
  assert.match(sphere, /function resolveNodeFromIntersection/)
  assert.match(sphere, /object = object\.parent/)
  assert.match(sphere, /const node = resolveNodeFromIntersection\(intersects\[0\]\)/)
})

test('3D graph only raycasts nodes on the viewer-facing hemisphere', () => {
  assert.match(sphere, /function getInteractiveNodeMeshes/)
  assert.match(sphere, /function isNodeFacingViewer/)
  assert.match(sphere, /getInteractiveNodeMeshes\(\)/)
  assert.match(sphere, /dot\(viewerDirection\) > 0/)
})

test('course core uses a full, viewer-facing title label instead of being hidden by the sphere', () => {
  assert.match(sphere, /const isRoot = node\.type === 'root'/)
  assert.match(sphere, /const label = isRoot \? fullLabel : fullLabel\.slice\(0, 20\)/)
  assert.match(sphere, /function updateRootLabelPositions/)
  assert.match(sphere, /material\.depthTest = false/)
})

test('graph data excludes structural metadata labels before they become learning nodes', () => {
  assert.match(graph, /INVALID_TOPIC_PATTERN/)
  assert.match(graph, /display_\?name/)
  assert.match(graph, /display_\?value/)
  assert.match(graph, /addr/)
  assert.match(graph, /txt\|md\|markdown\|pdf/)
  assert.match(graph, /function isUsableAnnotationNode/)
  assert.match(graph, /isUsableAnnotationNode\(payload\)/)
})
