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
