import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

const readSource = (relativePath) => readFileSync(new URL(relativePath, import.meta.url), 'utf8')

test('学习分析提供维度与时间筛选、主趋势图和紧凑明细列表', () => {
  const source = readSource('../src/views/LearningAnalytics.vue')

  assert.match(source, /按科目/)
  assert.match(source, /按自建题库路径/)
  assert.match(source, /近 7 天/)
  assert.match(source, /近 30 天/)
  assert.match(source, /全部时间/)
  assert.match(source, /analytics-chart/)
  assert.match(source, /题库路径/)
  assert.match(source, /专项练习/)
})

test('AI 学情诊断按当前范围生成并保留规定四部分和复盘入口', () => {
  const source = readSource('../src/views/LearningAnalytics.vue')
  const apiSource = readSource('../src/api.js')

  assert.match(source, /generateLearningDiagnosis/)
  assert.match(source, /当前学习状态概述/)
  assert.match(source, /主要薄弱点/)
  assert.match(source, /薄弱原因分析/)
  assert.match(source, /下一步可执行建议/)
  assert.match(source, /加入复盘/)
  assert.match(source, /当前练习记录较少，分析结果仅供参考/)
  assert.match(apiSource, /getLearningAnalytics/)
  assert.match(apiSource, /getLearningDiagnosis/)
  assert.match(apiSource, /generateLearningDiagnosis/)
})
