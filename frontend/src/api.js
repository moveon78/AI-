import axios from 'axios'
import { ElMessage } from 'element-plus'

const api = axios.create({
  baseURL: '/api',
  timeout: 60000
})

function cleanJsonLikeText(text = '') {
  return String(text || '')
    .replace(/```json/gi, '')
    .replace(/```/g, '')
    .replace(/[“”]/g, '"')
    .replace(/[‘’]/g, '"')
    .replace(/：/g, ':')
    .trim()
}

function parseJsonLikeText(text) {
  const cleaned = cleanJsonLikeText(text)
  if (!cleaned) return null
  const candidates = [cleaned]
  for (const pattern of [/\[[\s\S]*\]/, /\{[\s\S]*\}/]) {
    const match = cleaned.match(pattern)
    if (match) candidates.unshift(match[0])
  }
  const expandedCandidates = []
  for (const candidate of candidates) {
    expandedCandidates.push(candidate)
    const repaired = candidate
      .replace(/""([A-Za-z0-9_\u4e00-\u9fff]+)"\s*:/g, '"$1":')
      .replace(/,(\s*[}\]])/g, '$1')
    if (repaired !== candidate) expandedCandidates.push(repaired)
  }
  for (const candidate of expandedCandidates) {
    try {
      return JSON.parse(candidate)
    } catch {}
  }
  return null
}

function normalizeStringList(value) {
  if (Array.isArray(value)) return value.map(item => String(item).trim()).filter(Boolean)
  if (typeof value === 'string' && value.trim()) {
    return value
      .split(/[\n,;；]/)
      .map(item => item.replace(/^[-*]\s*/, '').trim())
      .filter(Boolean)
  }
  return []
}

function normalizeLearningStage(stage, index) {
  let payload = stage
  if (typeof payload === 'string') {
    const parsed = parseJsonLikeText(payload)
    payload = parsed && typeof parsed === 'object' && !Array.isArray(parsed) ? parsed : { name: payload }
  }
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) return null
  const completionCriteria = payload.completion_criteria && typeof payload.completion_criteria === 'object'
    ? payload.completion_criteria
    : {}
  return {
    ...payload,
    id: String(payload.id || `stage-${index + 1}`),
    stage: Number(payload.stage || index + 1),
    name: String(payload.name || `阶段 ${index + 1}`).trim(),
    status: ['pending', 'active', 'completed'].includes(payload.status) ? payload.status : 'pending',
    sort_order: Number(payload.sort_order || index + 1),
    goal: String(payload.goal || '').trim(),
    goals: normalizeStringList(payload.goals),
    topics: normalizeStringList(payload.topics),
    resources: normalizeStringList(payload.resources),
    estimated_hours: Number(payload.estimated_hours || 0),
    prerequisites: normalizeStringList(payload.prerequisites),
    recommended_question_count: Number(payload.recommended_question_count || 0),
    completion_criteria: {
      min_questions: Number(completionCriteria.min_questions || payload.recommended_question_count || 0),
      min_accuracy: Number(completionCriteria.min_accuracy ?? 0.7)
    },
    tasks: Array.isArray(payload.tasks)
      ? payload.tasks.filter(item => item && typeof item === 'object').map((task, taskIndex) => ({
        ...task,
        id: String(task.id || `task-${index + 1}-${taskIndex + 1}`),
        title: String(task.title || task.name || '学习任务').trim(),
        target_count: Number(task.target_count || 0),
        completed: task.completed === true || task.completed === 'true' || task.completed === 1 || task.completed === '1'
      }))
      : []
  }
}

function normalizeLearningPath(path) {
  if (!path || typeof path !== 'object') return path

  let payload = { ...path }
  for (const field of ['description', 'title']) {
    const value = payload[field]
    if (typeof value !== 'string') continue
    const embedded = parseJsonLikeText(value)
    if (embedded && typeof embedded === 'object' && !Array.isArray(embedded) && (
      embedded.stages || embedded.title || embedded.description || embedded.total_estimated_hours
    )) {
      payload = {
        ...payload,
        title: embedded.title || payload.title,
        description: embedded.description || payload.description,
        stages: embedded.stages ?? payload.stages,
        total_estimated_hours: embedded.total_estimated_hours ?? payload.total_estimated_hours
      }
      break
    }
  }

  let stages = payload.stages
  if (typeof stages === 'string') {
    const parsed = parseJsonLikeText(stages)
    stages = Array.isArray(parsed) ? parsed : []
  }
  const normalizedStages = Array.isArray(stages)
    ? stages.map((stage, index) => normalizeLearningStage(stage, index)).filter(Boolean)
    : []

  const totalEstimatedHours = Number(payload.total_estimated_hours || 0) > 0
    ? Number(payload.total_estimated_hours || 0)
    : normalizedStages.reduce((sum, stage) => sum + Number(stage.estimated_hours || 0), 0)

  return {
    ...payload,
    title: String(payload.title || '学习路径').trim(),
    description: typeof payload.description === 'string' ? cleanJsonLikeText(payload.description) : '',
    stages: normalizedStages,
    total_estimated_hours: Number(totalEstimatedHours.toFixed(1))
  }
}

function withSilentError(config = {}) {
  return {
    ...config,
    __silentErrorToast: true
  }
}

api.interceptors.request.use(
  config => {
    const user = JSON.parse(localStorage.getItem('user') || '{}')
    if (user.id) {
      config.params = { ...config.params, user_id: user.id }
    }
    return config
  },
  error => Promise.reject(error)
)

api.interceptors.response.use(
  response => response.data,
  error => {
    const status = error.response?.status
    const rawDetail = error.response?.data?.detail
    const detailText = typeof rawDetail === 'string' ? rawDetail : ''
    let friendlyMessage = detailText || '请求失败'

    if (status === 429) {
      friendlyMessage = 'AI 服务暂时繁忙，请稍后重试'
    }

    if (!error.config?.__silentErrorToast) {
      ElMessage.error(friendlyMessage)
    }
    return Promise.reject(error)
  }
)

export default {
  register: (data) => api.post('/register', data),
  login: (data) => api.post('/login', data),
  getUser: (userId) => api.get(`/users/${userId}`),

  getQuestions: (params) => api.get('/questions', { params }),
  getQuestion: (id) => api.get(`/questions/${id}`),
  getQuestionFull: (id) => api.get(`/questions/${id}/full`),
  // 批量生成需要等待模型完整输出；覆盖默认 60 秒，和后端的专项超时保持一致。
  generateAIQuestions: (data) => api.post('/questions/generate', data, withSilentError({ timeout: 180000 })),
  getQuestionBanks: (userId) => api.get('/question-banks', { params: { user_id: userId } }),
  getQuestionBankTree: (userId) => api.get('/question-banks/tree', { params: { user_id: userId } }),
  createQuestionBank: (data) => api.post('/question-banks', data, withSilentError({ timeout: 180000 })),
  updateQuestionBank: (id, data) => api.patch(`/question-banks/${id}`, data),
  deleteQuestionBank: (id, userId) => api.delete(`/question-banks/${id}`, { params: { user_id: userId } }),
  getQuestionBankTrash: (userId) => api.get('/question-banks/trash', { params: { user_id: userId } }),
  restoreQuestionBank: (id, userId) => api.post(`/question-banks/${id}/restore`, { user_id: userId }),
  moveQuestionToBank: (id, data) => api.post(`/questions/${id}/move`, data),
  getSubjects: () => api.get('/subjects'),
  getQuestionCategories: () => api.get('/question-categories'),

  submitPractice: (data, userId) => api.post('/practice/submit', data, { params: { user_id: userId } }),
  getPracticeRecord: (recordId, userId) => api.get(`/practice/records/${recordId}`, { params: { user_id: userId } }),
  getPracticeHistory: (userId, params) => api.get(`/practice/history/${userId}`, { params }),
  getPracticeStatistics: (userId) => api.get(`/practice/statistics/${userId}`),
  getWrongQuestions: (userId, params) => api.get(`/wrong-questions/${userId}`, { params }),
  addWrongQuestionToReview: (wrongId, userId) => api.post(`/wrong-questions/${wrongId}/review`, null, { params: { user_id: userId } }),
  analyzeWrongQuestion: (wrongId, userId) => api.post(`/wrong-questions/${wrongId}/analyze`, null, { params: { user_id: userId } }),
  removeWrongQuestion: (wrongId, userId) => api.delete(`/wrong-questions/${wrongId}`, { params: { user_id: userId } }),
  getLearningAnalytics: (userId, params) => api.get(`/learning-analytics/${userId}`, { params }),
  getLearningDiagnosis: (userId, params) => api.get(`/learning-diagnoses/${userId}`, { params }),
  generateLearningDiagnosis: (userId, data) => api.post(`/learning-diagnoses/${userId}`, data, withSilentError({ timeout: 120000 })),
  getReviewTasks: (userId, scope = 'today') => api.get(`/reviews/${userId}`, { params: { scope } }),
  createReviewTask: (data) => api.post('/reviews', data),
  getReviewTask: (taskId, userId) => api.get(`/reviews/task/${taskId}`, { params: { user_id: userId } }),
  checkReviewAnswer: (taskId, data) => api.post(`/reviews/${taskId}/check`, data),
  submitReview: (taskId, data) => api.post(`/reviews/${taskId}/submit`, data),

  getLearningProgress: (userId) => api.get(`/progress/${userId}`),
  getRecommendations: (userId, subject) => api.post(`/recommendations/${userId}`, null, { params: { subject } }),
  explainQuestion: (questionId) => api.get(`/explain/${questionId}`, withSilentError()),

  // 多智能体API
  getProfile: (userId) => api.get(`/profile/${userId}`),
  initProfile: (userId) => api.post(`/profile/${userId}/init`),
  profileChat: (userId, message) => api.post(`/profile/${userId}/chat`, { message }),
  updateProfileDimension: (userId, dimension, data) => api.put(`/profile/${userId}/dimensions/${dimension}`, data),
  confirmProfileDimension: (userId, dimension) => api.post(`/profile/${userId}/dimensions/${dimension}/confirm`),
  updateProfileSettings: (userId, data) => api.patch(`/profile/${userId}/settings`, data),
  refreshProfile: (userId) => api.post(`/profile/${userId}/refresh`),
  exportProfile: (userId) => api.get(`/profile/${userId}/export`),
  resetProfile: (userId) => api.post(`/profile/${userId}/reset`),

  tutorStream: (data) => {
    const source = new EventSourcePolyfill ? new EventSourcePolyfill('/api/tutor/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    }) : null
    return source
  },
  tutorStreamFetch: async function* (data) {
    const response = await fetch('/api/tutor/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    })
    if (!response.ok) {
      let detail = '请求失败'
      try {
        const payload = await response.json()
        detail = payload?.detail || detail
      } catch {
        try {
          detail = (await response.text()) || detail
        } catch {}
      }
      if (response.status === 429) {
        detail = 'AI 服务暂时繁忙，请稍后重试'
      }
      throw new Error(detail)
    }
    if (!response.body) {
      throw new Error('当前环境不支持流式响应')
    }
    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''
      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6)
          if (data === '[DONE]') return
          try { yield JSON.parse(data) } catch {}
        }
      }
    }
  },

  getKnowledgeTree: (questionId, userId) => api.get(`/knowledge-trees/questions/${questionId}`, { params: { user_id: userId } }),
  getKnowledgeGraphAnnotations: (userId, courseKey) => api.get(`/knowledge-graph/${userId}/annotations`, { params: { course_key: courseKey } }),
  saveKnowledgeGraphAnnotation: (userId, data) => api.post(`/knowledge-graph/${userId}/annotations`, data),
  createKnowledgeCard: (data) => api.post('/knowledge-trees/cards', data, withSilentError()),
  createTutorKnowledgeCard: (data) => api.post('/tutor/knowledge-cards', data, withSilentError({ timeout: 120000 })),
  getTutorKnowledgeCards: (userId, params) => api.get('/tutor/knowledge-cards', { params: { user_id: userId, ...params } }),
  deleteTutorKnowledgeCard: (cardId, userId) => api.delete(`/tutor/knowledge-cards/${cardId}`, withSilentError({ params: { user_id: userId } })),
  getKnowledgeCard: (cardId, userId) => api.get(`/knowledge-cards/${cardId}`, { params: { user_id: userId } }),
  getKnowledgeCardMessages: (cardId, userId) => api.get(`/knowledge-cards/${cardId}/messages`, { params: { user_id: userId } }),
  updateKnowledgeCard: (cardId, data, userId) => api.patch(`/knowledge-cards/${cardId}`, data, { params: { user_id: userId } }),
  refreshKnowledgeCardSummary: (cardId, userId) => api.post(`/knowledge-cards/${cardId}/summary`, null, { params: { user_id: userId } }),
  updateKnowledgeTreeLastViewed: (questionId, cardId, userId) => api.post(
    `/knowledge-trees/questions/${questionId}/last-viewed`, { card_id: cardId }, { params: { user_id: userId } }
  ),
  deleteKnowledgeCard: (cardId, userId) => api.delete(`/knowledge-cards/${cardId}`, withSilentError({ params: { user_id: userId } })),
  knowledgeCardStream: async function* (cardId, data, userId) {
    const response = await fetch(`/api/knowledge-cards/${cardId}/messages?user_id=${encodeURIComponent(userId)}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    })
    if (!response.ok || !response.body) {
      let detail = '追问失败，请稍后重试'
      try { detail = (await response.json())?.detail || detail } catch {}
      throw new Error(detail)
    }
    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''
      for (const line of lines) {
        if (!line.startsWith('data: ')) continue
        const payload = line.slice(6)
        if (payload === '[DONE]') return
        try { yield JSON.parse(payload) } catch {}
      }
    }
  },
  ensureConversation: (userId, data) => api.post(`/conversations/${userId}/ensure`, data),
  getConversation: (userId, params) => api.get(`/conversations/${userId}`, { params }),
  getConversationList: (userId, params) => api.get(`/conversations/${userId}/list`, { params }),
  clearConversationHistory: (userId, params) => api.delete(`/conversations/${userId}`, withSilentError({ params })),
  uploadTutorAttachment: (file, userId, subject = '') => { const data = new FormData(); data.append('file', file); data.append('user_id', userId); data.append('subject', subject); return api.post('/tutor/attachments', data, { headers: { 'Content-Type': 'multipart/form-data' } }) },
  getTutorAttachments: (userId) => api.get(`/tutor/attachments/${userId}`),
  deleteTutorAttachment: (id, userId) => api.delete(`/tutor/attachments/${id}`, { params: { user_id: userId } }),

  generateResource: (data) => api.post('/resources/generate', data),
  getResourceContext: (userId, params) => api.get(`/resources/context/${userId}`, withSilentError({ params })),
  getUserResources: (userId, params) => api.get(`/resources/${userId}`, { params }),
  getResourceDetail: (resourceId, userId) => api.get(`/resources/detail/${resourceId}`, { params: { user_id: userId } }),
  downloadPresentation: (resourceId, userId) => api.get(`/resources/${resourceId}/presentation`, {
    params: { user_id: userId },
    responseType: 'blob'
  }),
  updateResourceProgress: (resourceId, data) => api.post(`/resources/${resourceId}/progress`, data, withSilentError()),
  deleteResource: (resourceId, userId) => api.delete(`/resources/${resourceId}`, withSilentError({ params: { user_id: userId } })),
  restoreResource: (resourceId, userId) => api.post(`/resources/${resourceId}/restore`, null, withSilentError({ params: { user_id: userId } })),
  permanentlyDeleteResource: (resourceId, userId) => api.delete(`/resources/${resourceId}/permanent`, withSilentError({ params: { user_id: userId } })),
  getWorkflowLogs: (workflowId, userId) => api.get(`/workflows/${workflowId}`, { params: { user_id: userId } }),

  planPath: async (data) => normalizeLearningPath(await api.post('/path/plan', data)),
  getDirectoryLearningPath: async (userId, directoryId) => normalizeLearningPath(
    await api.get(`/path/plan/${userId}`, withSilentError({ params: { directory_id: directoryId } }))
  ),
  reorderLearningPathStages: (pathId, data) => api.put(`/path/plan/${pathId}/stages/reorder`, data),
  createLearningPathTask: (pathId, data) => api.post(`/path/plan/${pathId}/tasks`, data),
  updateLearningPathTask: (pathId, taskId, data) => api.put(`/path/plan/${pathId}/tasks/${taskId}`, data),
  deleteLearningPathTask: (pathId, taskId, userId) => api.delete(
    `/path/plan/${pathId}/tasks/${taskId}`, { params: { user_id: userId } }
  ),
  getPaths: async (userId) => {
    const data = await api.get(`/path/${userId}`)
    return {
      ...data,
      paths: (data.paths || []).map(normalizeLearningPath)
    }
  },
  advancePath: (pathId, data) => api.post(`/path/${pathId}/advance`, data, withSilentError()),

  evaluateLearning: (data) => api.post('/evaluate', data),
  getEvaluations: (userId, params) => api.get(`/evaluations/${userId}`, { params }),

  // 学习资料导入
  importQuestions: (data, userId) => api.post('/import/questions', data, { params: { user_id: userId } }),
  importFile: (file, userId, subject = '', difficulty = '') => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('user_id', userId)
    if (subject) formData.append('subject', subject)
    if (difficulty) formData.append('difficulty', difficulty)
    return api.post('/import/file', formData, { headers: { 'Content-Type': 'multipart/form-data' } })
  },
  getImportHistory: (userId) => api.get(`/import/history/${userId}`),
  deleteImportRecord: (recordId, userId) => api.delete(`/import/${recordId}`, withSilentError({ params: { user_id: userId } })),
  getImportTemplate: () => api.get('/import/template'),

  importMaterial: (file, userId, subject, title = '', sourceUrl = '') => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('user_id', userId)
    formData.append('subject', subject)
    formData.append('title', title)
    formData.append('source_url', sourceUrl)
    return api.post('/materials/import', formData, { headers: { 'Content-Type': 'multipart/form-data' } })
  },
  getMaterials: (userId, params) => api.get(`/materials/${userId}`, { params }),
  getMaterialDetail: (materialId, userId) => api.get(`/materials/detail/${materialId}`, { params: { user_id: userId } }),
  deleteMaterial: (materialId, userId) => api.delete(`/materials/${materialId}`, withSilentError({ params: { user_id: userId } })),
  searchKnowledge: (params) => api.get('/knowledge/search', { params })
}
