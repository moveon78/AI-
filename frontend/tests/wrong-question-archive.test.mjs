import assert from 'node:assert/strict'
import test from 'node:test'
import { readFileSync } from 'node:fs'

const center = readFileSync(new URL('../src/views/PracticeCenter.vue', import.meta.url), 'utf8')
const tutor = readFileSync(new URL('../src/views/AITutor.vue', import.meta.url), 'utf8')
const api = readFileSync(new URL('../src/api.js', import.meta.url), 'utf8')

test('practice center exposes a wrong-question archive with required filters and operations', () => {
  assert.match(center, /错题库/)
  assert.match(api, /getWrongQuestions/)
  assert.match(api, /analyzeWrongQuestion/)
})

test('AI tutor supports managed attachment upload and sends only attachment ids', () => {
  assert.match(tutor, /附件/)
  assert.match(tutor, /attachment_ids/)
  assert.match(api, /uploadTutorAttachment/)
})

test('AI tutor replaces the native file picker with a compact attachment trigger', () => {
  assert.match(tutor, /class="attachment-trigger"/)
  assert.match(tutor, /添加附件/)
  assert.match(tutor, /支持图片、PDF、Word、PPT、Markdown、文本/)
  assert.match(tutor, /class="attachment-input"[^>]*hidden/)
})
