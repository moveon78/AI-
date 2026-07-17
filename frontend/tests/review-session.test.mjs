import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

const readSource = (relativePath) => readFileSync(new URL(relativePath, import.meta.url), 'utf8')

test('复盘 Tab 使用复盘任务接口并提供今日开始入口', () => {
  const source = readSource('../src/views/History.vue')
  assert.match(source, /getReviewTasks/)
  assert.match(source, /开始今日复盘/)
  assert.match(source, /今日待复盘/)
})

test('专注复盘页面先核对答案再保存记忆评价', () => {
  const source = readSource('../src/views/ReviewSession.vue')
  assert.match(source, /checkReviewAnswer/)
  assert.match(source, /submitReview/)
  assert.match(source, /忘记了/)
  assert.match(source, /掌握/)
})

test('复盘页的纵向选项不继承全局胶囊背景', () => {
  const source = readSource('../src/views/ReviewSession.vue')
  assert.match(source, /\.review-options\s*\{[^}]*border-radius:\s*0[^}]*background:\s*transparent[^}]*box-shadow:\s*none/s)
})

test('开始复盘时加载专注复盘路由', () => {
  const source = readSource('../src/views/History.vue')
  assert.match(source, /window\.location\.assign\(`\/review\/\$\{task\.id\}`\)/)
})

test('题目解析和知识卡片提供加入复盘入口', () => {
  const questionSource = readSource('../src/views/QuestionBank.vue')
  const cardSource = readSource('../src/views/KnowledgeExploration.vue')
  assert.match(questionSource, /addToReview\('knowledge_detail'/)
  assert.match(cardSource, /addCurrentCardToReview/)
})
