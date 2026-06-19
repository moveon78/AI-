import { createRouter, createWebHistory } from 'vue-router'
import Login from '../views/Login.vue'
import Home from '../views/Home.vue'
import QuestionBank from '../views/QuestionBank.vue'
import Practice from '../views/Practice.vue'
import History from '../views/History.vue'
import Progress from '../views/Progress.vue'
import Recommendations from '../views/Recommendations.vue'
import ProfileChat from '../views/ProfileChat.vue'
import AITutor from '../views/AITutor.vue'
import LearningPath from '../views/LearningPath.vue'
import KnowledgeGraph from '../views/KnowledgeGraph.vue'
import ResourceHub from '../views/ResourceHub.vue'
import MaterialImport from '../views/MaterialImport.vue'

const routes = [
  { path: '/', redirect: '/login' },
  {
    path: '/login', name: 'Login', component: Login
  },
  {
    path: '/home', name: 'Home', component: Home,
    meta: { requiresAuth: true, title: '学习概览', subtitle: '查看练习数据、科目表现和下一步学习入口' }
  },
  {
    path: '/questions', name: 'QuestionBank', component: QuestionBank,
    meta: { requiresAuth: true, title: '题库浏览', subtitle: '按科目和难度筛选题目，快速进入练习' }
  },
  {
    path: '/practice/:id', name: 'Practice', component: Practice,
    meta: { requiresAuth: true, title: '答题练习', subtitle: '专注作答，提交后查看解析和 AI 分析' }
  },
  {
    path: '/history', name: 'History', component: History,
    meta: { requiresAuth: true, title: '练习历史', subtitle: '回看答题记录和 AI 反馈，定位复盘重点' }
  },
  {
    path: '/progress', name: 'Progress', component: Progress,
    meta: { requiresAuth: true, title: '学习进度', subtitle: '按科目追踪正确率、薄弱点和更新时间' }
  },
  {
    path: '/recommendations', name: 'Recommendations', component: Recommendations,
    meta: { requiresAuth: true, title: 'AI 学习推荐', subtitle: '基于练习数据生成个性化复习建议' }
  },
  {
    path: '/profile', name: 'ProfileChat', component: ProfileChat,
    meta: { requiresAuth: true, title: 'AI 学情诊断', subtitle: '对话式构建6维动态学习画像' }
  },
  {
    path: '/tutor', name: 'AITutor', component: AITutor,
    meta: { requiresAuth: true, title: 'AI 智能辅导', subtitle: '多模态即时答疑，流式输出' }
  },
  {
    path: '/learning-path', name: 'LearningPath', component: LearningPath,
    meta: { requiresAuth: true, title: '学习路径', subtitle: 'AI 规划的个性化学习路线图' }
  },
  {
    path: '/knowledge-graph', name: 'KnowledgeGraph', component: KnowledgeGraph,
    meta: { requiresAuth: true, title: '知识图谱', subtitle: '课程结构、知识点与练习专题的 3D 立体图谱' }
  },
  {
    path: '/resources', name: 'ResourceHub', component: ResourceHub,
    meta: { requiresAuth: true, title: '资源中心', subtitle: '多智能体生成的多模态学习资源' }
  },
  {
    path: '/import', name: 'MaterialImport', component: MaterialImport,
    meta: { requiresAuth: true, title: '资料导入', subtitle: '批量导入题目和学习资料（JSON/CSV/手动）' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const user = localStorage.getItem('user')
  if (to.meta.requiresAuth && !user) {
    next('/login')
  } else {
    next()
  }
})

export default router
