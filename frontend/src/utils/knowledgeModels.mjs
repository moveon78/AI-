export function knowledgeModelPreferenceKey(userId) {
  return `knowledge-spark-model-v2:${userId || 'guest'}`
}

export function resolveKnowledgeModel(status = {}, savedModel = '') {
  const configured = (status.spark_models || [])
    .filter((item) => item?.configured)
    .map((item) => item.id)
  if (configured.includes(savedModel)) return savedModel
  if (configured.includes('hybrid')) return 'hybrid'
  if (configured.includes(status.default_spark_model)) return status.default_spark_model
  if (configured.includes('lite')) return 'lite'
  return configured[0] || ''
}

export function knowledgeModelLabel(model) {
  if (model === 'hybrid') return '智能混合'
  if (model === 'lite') return 'Lite'
  if (model === 'spark-x-flash') return 'X2-Flash'
  if (model === 'spark-x') return 'X2'
  return model || '未选择'
}
