import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

const readSource = (relativePath) => readFileSync(new URL(relativePath, import.meta.url), 'utf8')

test('知识探索的每个分支都显示原题上下文', () => {
  const source = readSource('../src/views/KnowledgeExploration.vue')

  assert.match(source, /class="question-context"/)
  assert.match(source, /question\?\.title/)
  assert.match(source, /question\?\.content/)
})

test('题后追问弹窗可以展示传入的原题', () => {
  const source = readSource('../src/components/QuestionFollowupDialog.vue')

  assert.match(source, /questionTitle/)
  assert.match(source, /questionContent/)
})

test('知识树返回练习时保留作答记录编号', () => {
  const source = readSource('../src/views/KnowledgeExploration.vue')

  assert.match(source, /route\.query\.return_to === 'practice'/)
  assert.match(source, /name:\s*'Practice'/)
  assert.match(source, /record_id:\s*recordId/)
})

test('知识树在桌面端占据页面左右各半的工作区', () => {
  const source = readSource('../src/views/KnowledgeExploration.vue')

  assert.match(source, /\.workspace\s*\{\s*grid-template-columns:\s*minmax\(0,1fr\)\s+minmax\(0,1fr\)/)
})

test('知识树聊天记录在卡片内滚动，并提供顶部和最新记录按钮', () => {
  const source = readSource('../src/views/KnowledgeExploration.vue')

  assert.match(source, /class="history-scroll-controls"/)
  assert.match(source, /scrollMessages\('top'\)/)
  assert.match(source, /scrollMessages\('bottom'\)/)
  assert.match(source, /\.messages\s*\{[^}]*min-height:\s*0/s)
  assert.match(source, /\.messages\s*\{[^}]*overflow-y:\s*auto/s)
  assert.match(source, /\.workspace\s*\{[^}]*height:\s*calc\(100vh - 76px\)/s)
})

test('知识树与聊天卡片共享工作区高度，并优先给聊天记录留出空间', () => {
  const pageSource = readSource('../src/views/KnowledgeExploration.vue')
  const canvasSource = readSource('../src/components/knowledge-exploration/KnowledgeTreeCanvas.vue')

  assert.match(pageSource, /\.tree-column\s*\{[^}]*display:\s*flex[^}]*min-height:\s*0/s)
  assert.match(pageSource, /\.tree-column\s*:deep\(\.tree-panel\)\s*\{[^}]*height:\s*100%/s)
  assert.match(pageSource, /\.messages\s*\{[^}]*flex:\s*1\s+1\s+0/s)
  assert.match(pageSource, /\.question-context\s*\{[^}]*display:\s*flex/s)
  assert.match(canvasSource, /\.tree-panel\s*\{[^}]*grid-template-rows:\s*auto\s+minmax\(0,1fr\)\s+auto/s)
})

test('全局侧边栏提供独立滚动和顶部、底部快捷按钮', () => {
  const source = readSource('../src/layouts/AppLayout.vue')

  assert.match(source, /ref="sidebarScrollArea"/)
  assert.match(source, /class="sidebar-scroll-controls"/)
  assert.match(source, /scrollSidebar\('top'\)/)
  assert.match(source, /scrollSidebar\('bottom'\)/)
  assert.match(source, /\.sidebar-scroll-area\s*\{[^}]*overflow-y:\s*auto/s)
})

test('题库提供自建题库入口，并可选择是否预生成 AI 题目', () => {
  const source = readSource('../src/views/QuestionBank.vue')

  assert.match(source, /新建题库/)
  assert.match(source, /v-model="customBankForm\.generate_initial_questions"/)
  assert.match(source, /api\.createQuestionBank/)
  assert.match(source, /api\.getQuestionBanks/)
})

test('题库将系统题库与我的题库作为一级分类展示', () => {
  const source = readSource('../src/views/QuestionBank.vue')

  assert.match(source, /系统题库/)
  assert.match(source, /我的题库/)
  assert.match(source, /class="custom-bank-list"/)
  assert.match(source, /bankScope/)
})

test('我的题库使用目录树、面包屑和回收站管理入口', () => {
  const source = readSource('../src/views/QuestionBank.vue')

  assert.match(source, /el-tree/)
  assert.match(source, /class="bank-breadcrumb"/)
  assert.match(source, /回收站/)
  assert.match(source, /api\.getQuestionBankTree/)
  assert.match(source, /api\.moveQuestionToBank/)
})

test('从自建题库练习后返回时保留当前目录', () => {
  const bankSource = readSource('../src/views/QuestionBank.vue')
  const practiceSource = readSource('../src/views/Practice.vue')

  assert.match(bankSource, /bank_scope/)
  assert.match(bankSource, /bank_id/)
  assert.match(practiceSource, /returnToPracticeCenter/)
  assert.match(practiceSource, /route\.query\.bank_id/)
})
