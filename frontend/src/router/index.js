import { createRouter, createWebHistory } from 'vue-router'
import Login from '../views/Login.vue'
import Home from '../views/Home.vue'
import Practice from '../views/Practice.vue'
import ProfileChat from '../views/ProfileChat.vue'
import AITutor from '../views/AITutor.vue'
import ResourceHub from '../views/ResourceHub.vue'
import PracticeCenter from '../views/PracticeCenter.vue'
import LearningPlanView from '../views/LearningPlanView.vue'
import KnowledgeGraph from '../views/KnowledgeGraph.vue'
import ResourceManager from '../views/ResourceManager.vue'

const routes = [
  { path: '/', redirect: '/login' },
  {
    path: '/login', name: 'Login', component: Login
  },
  {
    path: '/home', name: 'Home', component: Home,
    meta: { requiresAuth: true, title: '学习首页', subtitle: '先看当前阶段、下一步动作和今天最该推进的内容' }
  },
  {
    path: '/practice-center', name: 'PracticeCenter', component: PracticeCenter,
    meta: { requiresAuth: true, title: '练习中心', subtitle: '按同一条练习闭环完成做题、复盘、追问和进度查看' }
  },
  {
    path: '/practice/:id', name: 'Practice', component: Practice,
    meta: { requiresAuth: true, title: '答题练习', subtitle: '专注作答，提交后查看解析和 AI 分析' }
  },
  {
    path: '/learning-plan', name: 'LearningPlanView', component: LearningPlanView,
    meta: { requiresAuth: true, title: '学习规划', subtitle: '看清路线、当前阶段和下一步先学什么' }
  },
  {
    path: '/knowledge-graph', name: 'KnowledgeGraph', component: KnowledgeGraph,
    meta: { requiresAuth: true, title: '知识图谱', subtitle: '把当前主题放回知识结构里看清关联，再回到学习主线' }
  },
  {
    path: '/resources/manage', name: 'ResourceManager', component: ResourceManager,
    meta: { requiresAuth: true, title: '学习工具', subtitle: '导入资料、搜索片段、维护题库和处理学习资料' }
  },
  {
    path: '/profile', name: 'ProfileChat', component: ProfileChat,
    meta: { requiresAuth: true, title: '学习档案', subtitle: '查看画像、诊断结论与后续学习偏好建议' }
  },
  {
    path: '/tutor', name: 'AITutor', component: AITutor,
    meta: { requiresAuth: true, title: 'AI辅导', subtitle: '直接提问当前卡点，获得分步骤讲解和继续追问' }
  },
  {
    path: '/resources', name: 'ResourceHub', component: ResourceHub,
    meta: { requiresAuth: true, title: '学习资源', subtitle: '只看当前阶段最该继续的讲义、练习、代码和拓展内容' }
  },
  {
    path: '/questions',
    redirect: to => ({ path: '/practice-center', query: { ...to.query, tab: 'bank' } })
  },
  {
    path: '/history',
    redirect: to => ({ path: '/practice-center', query: { ...to.query, tab: 'history' } })
  },
  {
    path: '/progress',
    redirect: to => ({ path: '/practice-center', query: { ...to.query, tab: 'progress' } })
  },
  {
    path: '/recommendations',
    redirect: to => ({ path: '/home', query: { ...to.query } })
  },
  {
    path: '/learning-path',
    redirect: to => ({ path: '/learning-plan', query: { ...to.query } })
  },
  {
    path: '/import',
    redirect: to => ({ path: '/resources/manage', query: { ...to.query } })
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
