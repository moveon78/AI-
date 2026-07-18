import test from 'node:test'
import assert from 'node:assert/strict'

import {
  knowledgeModelLabel,
  knowledgeModelPreferenceKey,
  resolveKnowledgeModel
} from '../src/utils/knowledgeModels.mjs'

const status = {
  default_spark_model: 'lite',
  spark_models: [
    { id: 'hybrid', configured: true },
    { id: 'lite', configured: true },
    { id: 'spark-x', configured: true }
  ]
}

test('model choice defaults to hybrid and preserves a configured user choice', () => {
  assert.equal(resolveKnowledgeModel(status, ''), 'hybrid')
  assert.equal(resolveKnowledgeModel(status, 'spark-x'), 'spark-x')
})

test('unconfigured saved model falls back without consuming an unavailable model', () => {
  assert.equal(
    resolveKnowledgeModel({
      default_spark_model: 'lite',
      spark_models: [
        { id: 'lite', configured: false },
        { id: 'spark-x', configured: true }
      ]
    }, 'lite'),
    'spark-x'
  )
})

test('model preference and labels are stable per user', () => {
  assert.equal(knowledgeModelPreferenceKey(3), 'knowledge-spark-model-v2:3')
  assert.equal(knowledgeModelLabel('lite'), 'Lite')
  assert.equal(knowledgeModelLabel('spark-x'), 'X2')
  assert.equal(knowledgeModelLabel('hybrid'), '智能混合')
})
