import { resolveKnowledgeModel } from './knowledgeModels.mjs'

export function resolveTutorModel(status = {}, savedModel = '') {
  const configured = (status.spark_models || [])
    .filter(item => item?.configured)
    .map(item => item.id)
  if (savedModel === 'hybrid' && configured.includes('lite') && configured.includes('spark-x')) {
    return 'hybrid'
  }
  if (!savedModel && configured.includes('lite') && configured.includes('spark-x')) {
    return 'hybrid'
  }
  return resolveKnowledgeModel(status, savedModel)
}

export function withTutorModel(payload, model) {
  return { ...payload, processing_model: model }
}
