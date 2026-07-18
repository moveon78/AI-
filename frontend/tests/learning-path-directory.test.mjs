import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const readSource = (relativePath) => fs.readFileSync(path.join(root, relativePath), 'utf8')

test('学习路径以题库目录为边界，父目录只有汇总，子目录显示时间线', () => {
  const source = readSource('src/views/LearningPath.vue')
  assert.match(source, /当前学习路线/)
  assert.match(source, /我的题库/)
  assert.match(source, /父目录总览/)
  assert.match(source, /继续当前练习/)
  assert.match(source, /展开知识点、资源与完成依据/)
  assert.match(source, /完成条件/)
})

test('学习路径 API 支持目录范围与任务编辑', () => {
  const source = readSource('src/api.js')
  assert.match(source, /getDirectoryLearningPath/)
  assert.match(source, /reorderLearningPathStages/)
  assert.match(source, /updateLearningPathTask/)
})

test('学习路径路由渲染目录驱动的新页面', () => {
  const source = readSource('src/router/index.js')
  assert.match(source, /import LearningPath from '..\/views\/LearningPath\.vue'/)
  assert.match(source, /path: '\/learning-plan',[\s\S]*component: LearningPath/)
})

test('继续当前练习会带着自建题库范围进入对应目录', () => {
  const source = readSource('src/views/LearningPath.vue')
  assert.match(source, /bank_scope:\s*'custom'/)
  assert.match(source, /bank_id:\s*String\(selectedDirectoryId\.value\)/)
})
