import assert from 'node:assert/strict'
import test from 'node:test'
import { readFileSync } from 'node:fs'

const profile = readFileSync(new URL('../src/views/ProfileChat.vue', import.meta.url), 'utf8')
const api = readFileSync(new URL('../src/api.js', import.meta.url), 'utf8')

test('personal center is a portrait workspace rather than a duplicate learning-analysis dashboard', () => {
  assert.match(profile, /继续完善画像/)
  assert.match(profile, /知识基础/)
  assert.match(profile, /认知风格/)
  assert.match(profile, /易错倾向/)
  assert.match(profile, /讲解偏好/)
  assert.match(profile, /资源偏好/)
  assert.match(profile, /学习时间/)
  assert.doesNotMatch(profile, /已练习题数/)
  assert.doesNotMatch(profile, /总体正确率/)
})

test('portrait diagnosis uses a single-question drawer and exposes management APIs', () => {
  assert.match(profile, /el-drawer/)
  assert.match(profile, /每次只回答一个问题/)
  assert.match(profile, /自动更新/)
  assert.match(profile, /导出画像数据/)
  assert.match(profile, /重置画像/)
  assert.match(api, /updateProfileDimension/)
  assert.match(api, /updateProfileSettings/)
  assert.match(api, /exportProfile/)
})

test('portrait export downloads a readable Markdown report instead of raw JSON', () => {
  assert.match(profile, /function buildPortraitMarkdown/)
  assert.match(profile, /# 学习画像报告/)
  assert.match(profile, /text\/markdown;charset=utf-8/)
  assert.match(profile, /学习画像-.*\.md/)
  assert.doesNotMatch(profile, /JSON\.stringify\(result, null, 2\)/)
})
