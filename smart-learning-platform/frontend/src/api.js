import axios from 'axios'
import { ElMessage } from 'element-plus'

const api = axios.create({
  baseURL: '/api',
  timeout: 60000
})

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
    ElMessage.error(error.response?.data?.detail || '请求失败')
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
  getSubjects: () => api.get('/subjects'),
  getQuestionCategories: () => api.get('/question-categories'),

  submitPractice: (data, userId) => api.post('/practice/submit', data, { params: { user_id: userId } }),
  getPracticeHistory: (userId, params) => api.get(`/practice/history/${userId}`, { params }),
  getPracticeStatistics: (userId) => api.get(`/practice/statistics/${userId}`),

  getLearningProgress: (userId) => api.get(`/progress/${userId}`),
  getRecommendations: (userId, subject) => api.post(`/recommendations/${userId}`, null, { params: { subject } }),
  explainQuestion: (questionId) => api.get(`/explain/${questionId}`),

  // 多智能体API
  getProfile: (userId) => api.get(`/profile/${userId}`),
  initProfile: (userId) => api.post(`/profile/${userId}/init`),
  profileChat: (userId, message) => api.post(`/profile/${userId}/chat`, { message }),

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

  generateResource: (data) => api.post('/resources/generate', data),
  getUserResources: (userId, params) => api.get(`/resources/${userId}`, { params }),
  getResourceDetail: (resourceId, userId) => api.get(`/resources/detail/${resourceId}`, { params: { user_id: userId } }),

  planPath: (data) => api.post('/path/plan', data),
  getPaths: (userId) => api.get(`/path/${userId}`),

  evaluateLearning: (data) => api.post('/evaluate', data),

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
  deleteImportRecord: (recordId, userId) => api.delete(`/import/${recordId}`, { params: { user_id: userId } }),
  getImportTemplate: () => api.get('/import/template')
}
