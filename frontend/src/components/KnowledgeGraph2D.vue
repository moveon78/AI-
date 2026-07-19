<template>
  <section class="graph2d-shell" aria-label="二维课程知识图谱">
    <div class="graph2d-note">二维结构图 · 点击节点查看详情，章节节点可展开或收起其知识点</div>
    <div class="graph2d-scroll">
      <svg class="graph2d-canvas" :viewBox="`0 0 ${canvas.width} ${canvas.height}`" role="img">
        <defs>
          <filter id="graph2d-shadow" x="-25%" y="-25%" width="150%" height="150%">
            <feDropShadow dx="0" dy="5" stdDeviation="6" flood-color="#405372" flood-opacity=".13" />
          </filter>
        </defs>
        <path
          v-for="link in renderedLinks"
          :key="`${link.source}-${link.target}`"
          :d="link.path"
          class="graph2d-link"
          :class="{ 'is-muted': activeNodeId && !link.isRelated, 'is-active': link.isRelated }"
          :stroke="link.color"
        />
        <g
          v-for="node in positionedNodes"
          :key="node.id"
          class="graph2d-node"
          :class="[`type-${node.type}`, { 'is-active': node.id === activeNodeId, 'is-muted': activeNodeId && !node.isRelated }]"
          :transform="`translate(${node.x}, ${node.y})`"
          tabindex="0"
          role="button"
          @click="$emit('select', node.raw)"
          @keydown.enter.prevent="$emit('select', node.raw)"
        >
          <rect :x="-node.width / 2" y="-24" :width="node.width" height="48" rx="12" filter="url(#graph2d-shadow)" />
          <circle :cx="-node.width / 2 + 16" cy="0" r="5" />
          <text x="-18" y="5">{{ node.label }}</text>
        </g>
        <text v-if="!positionedNodes.length" x="550" y="300" text-anchor="middle" class="graph2d-empty">暂无可展示的知识节点</text>
      </svg>
    </div>
  </section>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  nodes: { type: Array, default: () => [] },
  links: { type: Array, default: () => [] },
  activeNodeId: { type: String, default: '' }
})

defineEmits(['select'])

const typeOrder = { root: 0, chapter: 1, topic: 2, practice: 3, path: 3 }
const typeColor = { root: '#4f87d6', chapter: '#36a176', topic: '#5b84e8', practice: '#d18b18', path: '#8b74eb' }

const activeRelations = computed(() => {
  if (!props.activeNodeId) return new Set()
  const ids = new Set([props.activeNodeId])
  props.links.forEach((link) => {
    if (link.source === props.activeNodeId) ids.add(link.target)
    if (link.target === props.activeNodeId) ids.add(link.source)
  })
  return ids
})

const canvas = computed(() => {
  const rows = Math.max(6, ...Object.values(groupedNodes.value).map(items => items.length))
  return { width: 1120, height: Math.max(620, rows * 82 + 130) }
})

const groupedNodes = computed(() => props.nodes.reduce((result, node) => {
  const column = typeOrder[node.type] ?? 2
  if (!result[column]) result[column] = []
  result[column].push(node)
  return result
}, {}))

const positionedNodes = computed(() => {
  const xByColumn = [115, 355, 625, 900]
  const output = []
  Object.entries(groupedNodes.value).forEach(([columnKey, nodes]) => {
    const column = Number(columnKey)
    const gap = Math.max(72, (canvas.value.height - 110) / Math.max(nodes.length, 1))
    nodes.forEach((node, index) => {
      const label = String(node.label || '未命名节点')
      output.push({
        id: node.id,
        raw: node,
        label: label.length > 15 ? `${label.slice(0, 14)}…` : label,
        x: xByColumn[column] || 625,
        y: 65 + gap * (index + .5),
        width: Math.min(190, Math.max(112, label.length * 15 + 38)),
        type: node.type || 'topic',
        isRelated: activeRelations.value.has(node.id)
      })
    })
  })
  return output
})

const renderedLinks = computed(() => {
  const positions = new Map(positionedNodes.value.map(node => [node.id, node]))
  return props.links.map((link) => {
    const source = positions.get(link.source)
    const target = positions.get(link.target)
    if (!source || !target) return null
    const startX = source.x + source.width / 2
    const endX = target.x - target.width / 2
    const middle = (startX + endX) / 2
    return {
      ...link,
      color: link.color || typeColor[target.type] || '#95a4ba',
      isRelated: activeRelations.value.has(link.source) && activeRelations.value.has(link.target),
      path: `M ${startX} ${source.y} C ${middle} ${source.y}, ${middle} ${target.y}, ${endX} ${target.y}`
    }
  }).filter(Boolean)
})
</script>

<style scoped>
.graph2d-shell { position: relative; min-height: 680px; overflow: hidden; border: 1px solid rgba(214, 221, 234, .82); border-radius: 20px; background: radial-gradient(circle at 34% 18%, #f8fbff 0, #f6f8fc 42%, #eef2f8 100%); }
.graph2d-note { position: absolute; z-index: 1; top: 16px; left: 18px; padding: 7px 10px; color: #62718a; font-size: 12px; border: 1px solid rgba(213, 222, 236, .9); border-radius: 10px; background: rgba(255,255,255,.82); backdrop-filter: blur(8px); }
.graph2d-scroll { width: 100%; height: 680px; overflow: auto; }
.graph2d-canvas { display: block; min-width: 900px; width: 100%; min-height: 680px; }
.graph2d-link { fill: none; stroke-width: 2; opacity: .58; transition: opacity .2s ease, stroke-width .2s ease; }
.graph2d-link.is-muted { opacity: .12; }.graph2d-link.is-active { stroke-width: 3; opacity: 1; }
.graph2d-node { cursor: pointer; outline: none; transition: opacity .2s ease; }.graph2d-node rect { fill: rgba(255,255,255,.96); stroke: #dce5f1; stroke-width: 1.2; }.graph2d-node circle { fill: #5b84e8; }.graph2d-node text { fill: #35445b; font-size: 13px; font-weight: 650; }.graph2d-node.type-root circle { fill: #4f87d6; }.graph2d-node.type-chapter circle { fill: #36a176; }.graph2d-node.type-practice circle { fill: #d18b18; }.graph2d-node.type-path circle { fill: #8b74eb; }.graph2d-node.is-muted { opacity: .28; }.graph2d-node.is-active rect { stroke: #4d78e8; stroke-width: 2.3; fill: #f8fbff; }.graph2d-node:focus rect, .graph2d-node:hover rect { stroke: #4d78e8; stroke-width: 1.8; }.graph2d-empty { fill: #8794a8; font-size: 15px; }
@media (max-width: 960px) { .graph2d-shell, .graph2d-scroll, .graph2d-canvas { min-height: 580px; height: 580px; } }
</style>
