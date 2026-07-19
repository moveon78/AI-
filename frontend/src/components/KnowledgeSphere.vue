<template>
  <div class="sphere-shell">
    <div ref="canvasHost" class="sphere-canvas"></div>
    <div class="sphere-overlay top">
      <div>
        <strong>{{ title }}</strong>
        <p>{{ subtitle }}</p>
      </div>
      <el-tag effect="dark" type="primary">{{ nodes.length + galaxyNodes.length }} 个知识星体</el-tag>
    </div>

    <div class="sphere-overlay bottom">
      <div class="legend-block">
        <div class="legend">
          <span v-for="item in legendItems" :key="item.type">
            <i :style="{ background: item.color }"></i>{{ item.label }}
          </span>
        </div>
        <div class="legend status-legend">
          <span v-for="item in statusLegend" :key="item.key">
          <i :style="{ background: item.color }"></i>{{ item.label }}
        </span>
        </div>
      </div>
      <div class="hint">拖拽可旋转，滚轮可缩放，点击节点查看知识详情</div>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'

const props = defineProps({
  nodes: {
    type: Array,
    default: () => []
  },
  links: {
    type: Array,
    default: () => []
  },
  galaxyNodes: {
    type: Array,
    default: () => []
  },
  galaxyLinks: {
    type: Array,
    default: () => []
  },
  title: {
    type: String,
    default: '知识图谱球体'
  },
  subtitle: {
    type: String,
    default: '围绕核心课程构建的立体知识结构'
  },
  activeNodeId: {
    type: String,
    default: ''
  },
  autoRotate: {
    type: Boolean,
    default: true
  },
  resetToken: {
    type: Number,
    default: 0
  }
})

const emit = defineEmits(['select', 'hover'])

const canvasHost = ref(null)
const legendItems = computed(() => [
  { type: 'root', label: '课程核心', color: '#f8fafc' },
  { type: 'chapter', label: '章节结构', color: '#60a5fa' },
  { type: 'topic', label: '知识点', color: '#34d399' },
  { type: 'practice', label: '练习专题', color: '#f59e0b' },
  { type: 'path', label: '学习阶段', color: '#a78bfa' }
])
const statusLegend = computed(() => [
  { key: 'unstarted', label: '未开始', color: '#64748b' },
  { key: 'weak', label: '需回补', color: '#f97316' },
  { key: 'building', label: '练习中', color: '#38bdf8' },
  { key: 'strong', label: '掌握较好', color: '#22c55e' }
])

let scene
let camera
let renderer
let controls
let graphGroup
let animationFrame = 0
let stars
const nodeMeshes = new Map()
const labelSprites = new Map()
const linkObjects = new Map()
const raycaster = new THREE.Raycaster()
const pointer = new THREE.Vector2()
let hoveredNodeId = ''

onMounted(() => {
  initScene()
  buildGraph()
  animate()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  renderer?.domElement?.removeEventListener('pointermove', onPointerMove)
  renderer?.domElement?.removeEventListener('click', onPointerClick)
  renderer?.domElement?.removeEventListener('pointerleave', clearHoveredNode)
  cancelAnimationFrame(animationFrame)
  controls?.dispose()
  renderer?.dispose()
  scene?.clear()
})

watch(() => [props.nodes, props.links, props.galaxyNodes, props.galaxyLinks], () => {
  buildGraph()
}, { deep: true })

watch(() => props.activeNodeId, () => {
  updateVisualFocus()
})

watch(() => props.autoRotate, (value) => {
  if (controls) controls.autoRotate = value
})

watch(() => props.resetToken, () => {
  resetView()
})

function initScene() {
  const host = canvasHost.value
  const width = host.clientWidth || 900
  const height = host.clientHeight || 620

  scene = new THREE.Scene()
  scene.background = new THREE.Color('#07111f')
  scene.fog = new THREE.Fog('#07111f', 13, 25)

  camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100)
  camera.position.set(0, 0, 11.5)

  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  renderer.setSize(width, height)
  host.innerHTML = ''
  host.appendChild(renderer.domElement)

  const ambient = new THREE.AmbientLight('#c7dcff', 1.8)
  const key = new THREE.PointLight('#7499ff', 42, 42, 2)
  key.position.set(7, 5, 10)
  const rim = new THREE.PointLight('#b46cff', 28, 42, 2)
  rim.position.set(-8, -5, -6)
  scene.add(ambient, key, rim)

  graphGroup = new THREE.Group()
  scene.add(graphGroup)

  stars = createStars()
  scene.add(stars)

  const shellGeometry = new THREE.SphereGeometry(4.7, 42, 42)
  const shellMaterial = new THREE.MeshBasicMaterial({
    color: '#c4d6ef',
    transparent: true,
    opacity: 0.32,
    wireframe: true
  })
  const shell = new THREE.Mesh(shellGeometry, shellMaterial)
  graphGroup.add(shell)

  const core = new THREE.Mesh(
    new THREE.SphereGeometry(1.28, 24, 24),
    new THREE.MeshPhongMaterial({
      color: '#eff6ff',
      emissive: '#78a1ff',
      emissiveIntensity: 0.38,
      shininess: 120
    })
  )
  graphGroup.add(core)
  graphGroup.add(createGalaxyOrbit())

  controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = true
  controls.dampingFactor = 0.06
  controls.autoRotate = props.autoRotate
  controls.autoRotateSpeed = 0.85
  controls.minDistance = 7
  controls.maxDistance = 16

  renderer.domElement.addEventListener('pointermove', onPointerMove)
  renderer.domElement.addEventListener('click', onPointerClick)
  renderer.domElement.addEventListener('pointerleave', clearHoveredNode)
}

function createStars() {
  const geometry = new THREE.BufferGeometry()
  const positions = []
  for (let i = 0; i < 520; i += 1) {
    positions.push(
      THREE.MathUtils.randFloatSpread(34),
      THREE.MathUtils.randFloatSpread(24),
      THREE.MathUtils.randFloatSpread(24)
    )
  }
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3))
  const material = new THREE.PointsMaterial({
    color: '#b7cfff',
    size: 0.05,
    transparent: true,
    opacity: 0.65
  })
  return new THREE.Points(geometry, material)
}

function createGalaxyOrbit() {
  const group = new THREE.Group()
  ;[
    { radius: 4.85, color: '#5f92ff', tilt: 0.34 },
    { radius: 6.45, color: '#bb7cff', tilt: -0.48 },
    { radius: 7.7, color: '#5ce1c7', tilt: 0.72 }
  ].forEach((orbit) => {
    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(orbit.radius, 0.012, 8, 100),
      new THREE.MeshBasicMaterial({ color: orbit.color, transparent: true, opacity: 0.26 })
    )
    ring.rotation.x = Math.PI / 2 + orbit.tilt
    ring.rotation.z = orbit.tilt * 0.6
    group.add(ring)
  })
  return group
}

function buildGraph() {
  if (!graphGroup) return

  for (const [_, mesh] of nodeMeshes.entries()) {
    mesh.geometry?.dispose()
    mesh.material?.dispose()
    graphGroup.remove(mesh)
  }
  nodeMeshes.clear()

  for (const [_, sprite] of labelSprites.entries()) {
    sprite.material?.map?.dispose?.()
    sprite.material?.dispose?.()
    graphGroup.remove(sprite)
  }
  labelSprites.clear()
  linkObjects.clear()

  const removable = graphGroup.children.filter((child) => child.userData?.generated)
  removable.forEach((child) => {
    child.geometry?.dispose?.()
    child.material?.dispose?.()
    graphGroup.remove(child)
  })

  const allNodes = [...props.nodes, ...props.galaxyNodes]
  const allLinks = [...props.links, ...props.galaxyLinks]
  const nodeMap = new Map()
  allNodes.forEach((node) => nodeMap.set(node.id, node))
  allNodes.forEach((node, index) => {
    const mesh = createNodeMesh(node, index, allNodes.length)
    nodeMeshes.set(node.id, mesh)
    graphGroup.add(mesh)
    const sprite = createLabelSprite(node, mesh.position)
    labelSprites.set(node.id, sprite)
    graphGroup.add(sprite)
  })

  allLinks.forEach((link) => {
    const source = nodeMap.get(link.source)
    const target = nodeMap.get(link.target)
    const sourceMesh = nodeMeshes.get(link.source)
    const targetMesh = nodeMeshes.get(link.target)
    if (!source || !target || !sourceMesh || !targetMesh) return

    const line = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints([sourceMesh.position.clone(), targetMesh.position.clone()]),
      new THREE.LineBasicMaterial({
        color: link.color || '#4b6f9d',
        transparent: true,
        opacity: link.inter_galaxy ? 0.62 : 0.22
      })
    )
    line.userData = { generated: true, source: link.source, target: link.target, baseOpacity: link.inter_galaxy ? 0.62 : 0.22, inter_galaxy: Boolean(link.inter_galaxy) }
    linkObjects.set(`${link.source}->${link.target}`, line)
    graphGroup.add(line)
  })

  updateRootLabelPositions()
  updateVisualFocus()
}

function createNodeMesh(node, index, total) {
  const baseRadius = node.type === 'root' ? 0.36 : node.type === 'galaxy' ? 0.31 : node.type === 'chapter' ? 0.24 : 0.18
  const strength = Number(node.strength || 0.5)
  const radius = baseRadius * (0.92 + strength * 0.38)
  const nodeColor = getNodeColor(node.type)
  const statusColor = getStatusColor(node.status)
  const baseIntensity = node.type === 'root' ? 0.48 : 0.12 + strength * 0.34
  const geometry = new THREE.SphereGeometry(radius, 20, 20)
  const material = new THREE.MeshPhongMaterial({
    color: nodeColor,
    emissive: statusColor,
    emissiveIntensity: baseIntensity,
    shininess: 90,
    transparent: true,
    opacity: 1
  })
  const mesh = new THREE.Mesh(geometry, material)
  const position = node.position || (node.type === 'galaxy'
    ? galaxyPosition(Number(node.galaxy_index || index), Math.max(1, props.galaxyNodes.length))
    : fibonacciPosition(index, total, node.type === 'root' ? 0 : 4.8))
  mesh.position.set(position.x, position.y, position.z)
  mesh.userData = { node, baseIntensity }

  if (node.type !== 'root') {
    const halo = new THREE.Mesh(
      new THREE.SphereGeometry(radius * 1.55, 16, 16),
      new THREE.MeshBasicMaterial({
        color: statusColor,
        transparent: true,
        opacity: node.type === 'galaxy' ? 0.24 : 0.08 + strength * 0.08
      })
    )
    halo.userData.generated = true
    mesh.add(halo)
  }

  return mesh
}

function galaxyPosition(index, total) {
  const angle = (index / total) * Math.PI * 2 + 0.55
  const radius = 6.5 + (index % 2) * 1.05
  return {
    x: Math.cos(angle) * radius,
    y: Math.sin(angle * 1.7) * 1.6,
    z: Math.sin(angle) * radius * 0.7
  }
}

function createLabelSprite(node, position) {
  const isRoot = node.type === 'root'
  const fullLabel = String(node.label || '')
  const label = isRoot ? fullLabel : fullLabel.slice(0, 20)
  const canvas = document.createElement('canvas')
  canvas.width = isRoot ? 1536 : 512
  canvas.height = isRoot ? 160 : 128
  const ctx = canvas.getContext('2d')
  if (!ctx) {
    const fallback = new THREE.Sprite(new THREE.SpriteMaterial({ color: '#ffffff' }))
    fallback.position.set(position.x, position.y + 0.42, position.z)
    return fallback
  }

  const statusColor = getStatusColor(node.status)
  ctx.clearRect(0, 0, canvas.width, canvas.height)
  const badgeY = isRoot ? 20 : 18
  const badgeHeight = isRoot ? 120 : 92
  roundRect(ctx, 8, badgeY, canvas.width - 16, badgeHeight, isRoot ? 38 : 30, 'rgba(8, 17, 31, 0.82)', 'rgba(148, 163, 184, 0.3)')
  ctx.fillStyle = statusColor
  ctx.beginPath()
  ctx.arc(isRoot ? 52 : 34, canvas.height / 2, isRoot ? 14 : 10, 0, Math.PI * 2)
  ctx.fill()

  ctx.fillStyle = '#eff5ff'
  const fontSize = isRoot ? Math.max(30, Math.min(46, Math.floor(1250 / Math.max(label.length, 1)))) : 28
  ctx.font = `600 ${fontSize}px "Microsoft YaHei", sans-serif`
  ctx.textBaseline = 'middle'
  ctx.fillText(label, isRoot ? 86 : 56, canvas.height / 2)

  const texture = new THREE.CanvasTexture(canvas)
  texture.needsUpdate = true
  const material = new THREE.SpriteMaterial({
    map: texture,
    transparent: true,
    depthWrite: false
  })
  material.depthTest = false
  const sprite = new THREE.Sprite(material)
  const strength = Number(node.strength || 0.5)
  sprite.scale.set(isRoot ? 5.8 : 2.3 + strength * 0.7, isRoot ? 0.74 : 0.58 + strength * 0.16, 1)
  sprite.position.set(position.x, position.y + 0.5 + strength * 0.2, position.z)
  sprite.renderOrder = isRoot ? 10 : 1
  sprite.userData = { nodeId: node.id, isRoot, baseScaleX: sprite.scale.x, baseScaleY: sprite.scale.y }
  return sprite
}

function updateRootLabelPositions() {
  if (!camera || !graphGroup) return
  labelSprites.forEach((sprite) => {
    if (!sprite.userData?.isRoot) return
    const rootMesh = nodeMeshes.get(sprite.userData.nodeId)
    if (!rootMesh) return
    const rootWorldPosition = rootMesh.getWorldPosition(new THREE.Vector3())
    const viewerDirection = camera.position.clone().sub(rootWorldPosition).normalize()
    const labelWorldPosition = rootWorldPosition.add(viewerDirection.multiplyScalar(1.48))
    sprite.position.copy(graphGroup.worldToLocal(labelWorldPosition))
  })
}

function roundRect(ctx, x, y, width, height, radius, fill, stroke) {
  ctx.beginPath()
  ctx.moveTo(x + radius, y)
  ctx.lineTo(x + width - radius, y)
  ctx.quadraticCurveTo(x + width, y, x + width, y + radius)
  ctx.lineTo(x + width, y + height - radius)
  ctx.quadraticCurveTo(x + width, y + height, x + width - radius, y + height)
  ctx.lineTo(x + radius, y + height)
  ctx.quadraticCurveTo(x, y + height, x, y + height - radius)
  ctx.lineTo(x, y + radius)
  ctx.quadraticCurveTo(x, y, x + radius, y)
  ctx.closePath()
  ctx.fillStyle = fill
  ctx.fill()
  ctx.strokeStyle = stroke
  ctx.lineWidth = 2
  ctx.stroke()
}

function fibonacciPosition(index, total, radius) {
  if (radius === 0) return { x: 0, y: 0, z: 0 }
  const offset = 2 / total
  const increment = Math.PI * (3 - Math.sqrt(5))
  const y = ((index * offset) - 1) + (offset / 2)
  const r = Math.sqrt(1 - y * y)
  const phi = index * increment
  return {
    x: Math.cos(phi) * r * radius,
    y: y * radius,
    z: Math.sin(phi) * r * radius
  }
}

function getNodeColor(type) {
  const palette = {
    root: '#eff6ff',
    chapter: '#7da8ff',
    topic: '#71c8c3',
    practice: '#f0b04c',
    path: '#9fa7ff',
    galaxy: '#d7a3ff'
  }
  return palette[type] || '#94a3b8'
}

function getStatusColor(status) {
  const palette = {
    unstarted: '#64748b',
    weak: '#e08a52',
    building: '#71a7ff',
    strong: '#4fbe84'
  }
  return palette[status] || '#94a3b8'
}

function getRelatedNodeIds() {
  const activeId = props.activeNodeId || hoveredNodeId
  if (!activeId) return new Set()
  const relatedNodeIds = new Set([activeId])
  ;[...props.links, ...props.galaxyLinks].forEach((link) => {
    if (link.source === activeId) relatedNodeIds.add(link.target)
    if (link.target === activeId) relatedNodeIds.add(link.source)
  })
  return relatedNodeIds
}

function shouldShowLabel(nodeId) {
  const node = [...props.nodes, ...props.galaxyNodes].find(item => item.id === nodeId)
  if (!node) return false
  const relatedNodeIds = getRelatedNodeIds()
  return ['root', 'chapter', 'galaxy'].includes(node.type) || node.is_focus || relatedNodeIds.has(nodeId) || hoveredNodeId === nodeId
}

function updateVisualFocus() {
  const activeId = props.activeNodeId || hoveredNodeId
  const relatedNodeIds = getRelatedNodeIds()
  const hasFocus = Boolean(activeId)
  nodeMeshes.forEach((mesh, id) => {
    const { node, baseIntensity } = mesh.userData
    const isActive = activeId === id
    const isRelated = relatedNodeIds.has(id)
    mesh.scale.setScalar(isActive ? 1.32 : isRelated ? 1.1 : 1)
    mesh.material.emissiveIntensity = isActive ? Math.max(0.78, baseIntensity + 0.24) : isRelated ? Math.max(0.4, baseIntensity) : baseIntensity
    mesh.material.opacity = hasFocus && !isRelated ? 0.2 : (!hasFocus && !['root', 'chapter'].includes(node.type) && !node.is_focus ? 0.58 : 1)
  })
  labelSprites.forEach((sprite, id) => {
    const isActive = activeId === id
    const baseX = sprite.userData?.baseScaleX || 2.4
    const baseY = sprite.userData?.baseScaleY || 0.7
    sprite.scale.set(isActive ? baseX * 1.1 : baseX, isActive ? baseY * 1.08 : baseY, 1)
    sprite.visible = shouldShowLabel(id)
    sprite.material.opacity = hasFocus && !relatedNodeIds.has(id) ? 0.18 : 1
  })
  linkObjects.forEach((line) => {
    const isDirectPath = relatedNodeIds.has(line.userData.source) && relatedNodeIds.has(line.userData.target)
    line.material.opacity = hasFocus ? (isDirectPath ? 0.92 : 0.07) : line.userData.baseOpacity
  })
}

function onPointerMove(event) {
  const host = canvasHost.value
  const rect = host.getBoundingClientRect()
  pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1
  pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1
  raycaster.setFromCamera(pointer, camera)
  const intersects = raycaster.intersectObjects(getInteractiveNodeMeshes(), true)
  host.style.cursor = intersects.length ? 'pointer' : 'grab'
  const nextHoveredNodeId = resolveNodeFromIntersection(intersects[0])?.id || ''
  if (nextHoveredNodeId !== hoveredNodeId) {
    hoveredNodeId = nextHoveredNodeId
    emit('hover', hoveredNodeId)
    updateVisualFocus()
  }
}

function clearHoveredNode() {
  if (!hoveredNodeId) return
  hoveredNodeId = ''
  emit('hover', '')
  updateVisualFocus()
}

function onPointerClick(event) {
  const host = canvasHost.value
  const rect = host.getBoundingClientRect()
  pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1
  pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1
  raycaster.setFromCamera(pointer, camera)
  const intersects = raycaster.intersectObjects(getInteractiveNodeMeshes(), true)
  if (!intersects.length) return
  const node = resolveNodeFromIntersection(intersects[0])
  if (node) emit('select', node)
}

function resolveNodeFromIntersection(intersection) {
  let object = intersection?.object
  while (object) {
    if (object.userData?.node) return object.userData.node
    object = object.parent
  }
  return null
}

function getInteractiveNodeMeshes() {
  return [...nodeMeshes.values()].filter(isNodeFacingViewer)
}

function isNodeFacingViewer(mesh) {
  if (!mesh || !camera || !graphGroup) return false
  if (mesh.userData?.node?.type === 'root') return true

  const graphCenter = graphGroup.getWorldPosition(new THREE.Vector3())
  const nodeDirection = mesh.getWorldPosition(new THREE.Vector3()).sub(graphCenter).normalize()
  const viewerDirection = camera.position.clone().sub(graphCenter).normalize()
  return nodeDirection.dot(viewerDirection) > 0
}

function handleResize() {
  const host = canvasHost.value
  if (!host || !renderer || !camera) return
  const width = host.clientWidth || 900
  const height = host.clientHeight || 620
  camera.aspect = width / height
  camera.updateProjectionMatrix()
  renderer.setSize(width, height)
}

function resetView() {
  if (!camera || !controls) return
  camera.position.set(0, 0, 11.5)
  controls.target.set(0, 0, 0)
  controls.autoRotate = props.autoRotate
  graphGroup?.rotation.set(0, 0, 0)
  controls.update()
}

function animate() {
  animationFrame = requestAnimationFrame(animate)
  if (stars) {
    stars.rotation.y += 0.0009
    stars.rotation.x += 0.00035
  }
  controls?.update()
  updateRootLabelPositions()
  renderer?.render(scene, camera)
}
</script>

<style scoped>
.sphere-shell {
  position: relative;
  min-height: 620px;
  overflow: hidden;
  border: 1px solid rgba(151, 185, 255, 0.35);
  border-radius: 30px;
  background:
    radial-gradient(circle at 18% 16%, rgba(72, 112, 235, 0.34), transparent 26%),
    radial-gradient(circle at 82% 26%, rgba(190, 109, 255, 0.22), transparent 30%),
    radial-gradient(circle at 60% 92%, rgba(59, 213, 190, 0.14), transparent 27%),
    linear-gradient(155deg, #07111f 0%, #0a1830 52%, #101633 100%);
  box-shadow: 0 24px 54px rgba(2, 8, 23, 0.28);
}

.sphere-canvas {
  width: 100%;
  height: 620px;
}

.sphere-overlay {
  position: absolute;
  left: 24px;
  right: 24px;
  display: flex;
  justify-content: space-between;
  gap: 18px;
  pointer-events: none;
}

.sphere-overlay.top {
  top: 22px;
  align-items: flex-start;
}

.sphere-overlay.top strong {
  display: block;
  color: #eff6ff;
  font-size: 18px;
}

.sphere-overlay.top p {
  margin: 6px 0 0;
  color: rgba(215, 229, 255, 0.74);
  line-height: 1.7;
}

.sphere-overlay.bottom {
  bottom: 18px;
  align-items: flex-end;
}

.legend-block {
  display: grid;
  gap: 10px;
}

.legend {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  color: rgba(221, 233, 255, 0.82);
  font-size: 12px;
}

.legend span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 10px;
  background: rgba(12, 27, 53, 0.68);
  border: 1px solid rgba(171, 195, 255, 0.25);
  border-radius: 999px;
  box-shadow: 0 12px 24px rgba(2, 8, 23, 0.22);
  backdrop-filter: blur(10px);
}

.status-legend span {
  background: rgba(20, 35, 63, 0.72);
}

.legend i {
  display: inline-block;
  width: 9px;
  height: 9px;
  border-radius: 50%;
}

.hint {
  padding: 8px 10px;
  color: rgba(221, 233, 255, 0.78);
  font-size: 12px;
  background: rgba(12, 27, 53, 0.72);
  border: 1px solid rgba(171, 195, 255, 0.25);
  border-radius: 999px;
  box-shadow: 0 12px 24px rgba(2, 8, 23, 0.22);
  backdrop-filter: blur(10px);
}

@media (max-width: 760px) {
  .sphere-shell,
  .sphere-canvas {
    min-height: 520px;
    height: 520px;
  }

  .sphere-overlay {
    left: 16px;
    right: 16px;
    flex-direction: column;
  }
}
</style>
