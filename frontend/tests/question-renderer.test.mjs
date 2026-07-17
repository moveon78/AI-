import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import test from 'node:test'

const root = new URL('../src/components/questions/', import.meta.url)
const read = (file) => readFileSync(new URL(file, root), 'utf8')

test('统一题目渲染器覆盖五种题型', () => {
  const source = read('QuestionRenderer.vue')
  for (const type of ['single_choice', 'multiple_choice', 'true_false', 'fill_blank', 'short_answer']) {
    assert.match(source, new RegExp(type))
  }
})

test('五种题型均有独立且轻量的作答组件', () => {
  for (const file of ['SingleChoiceQuestion.vue', 'MultipleChoiceQuestion.vue', 'TrueFalseQuestion.vue', 'FillBlankQuestion.vue', 'ShortAnswerQuestion.vue']) {
    assert.ok(existsSync(new URL(file, root)), `${file} should exist`)
  }
})

test('练习页将 answer_data 提交给统一接口', () => {
  const source = readFileSync(new URL('../src/views/Practice.vue', import.meta.url), 'utf8')
  assert.match(source, /QuestionRenderer/)
  assert.match(source, /answer_data:\s*answerData\.value/)
})
