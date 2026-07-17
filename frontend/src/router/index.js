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
import LearningAnalytics from '../views/LearningAnalytics.vue'
import KnowledgeExploration from '../views/KnowledgeExploration.vue'
import ReviewSession from '../views/ReviewSession.vue'

const routes = [
  { path: '/', redirect: '/login' },
  {
    path: '/login', name: 'Login', component: Login
  },
  {
    path: '/home', name: 'Home', component: Home,
    meta: { requiresAuth: true, title: '学习首页', subtitle: '看清当前任务、进度与下一步' }
  },
  {
    path: '/practice-center', name: 'PracticeCenter', component: PracticeCenter,
    meta: { requiresAuth: true, title: '练习中心', subtitle: '做题、复盘与练习进度' }
  },
  {
    path: '/practice/:id', name: 'Practice', component: Practice,
    meta: { requiresAuth: true, title: '答题练习', subtitle: '专注作答，提交后查看解析' }
  },
  {
    path: '/learning-plan', name: 'LearningPlanView', component: LearningPlanView,
    meta: { requiresAuth: true, title: '学习路径', subtitle: '当前阶段与下一步学习内容' }
  },
  {
    path: '/knowledge-graph', name: 'KnowledgeGraph', component: KnowledgeGraph,
    meta: { requiresAuth: true, title: '知识图谱', subtitle: '查看知识点关联结构' }
  },
  {
    path: '/knowledge-exploration/:questionId', name: 'KnowledgeExploration', component: KnowledgeExploration,
    meta: { requiresAuth: true, fullScreen: true, title: '知识探索', subtitle: '沿着问题分支，把知识真正吃透' }
  },
  {
    path: '/review/:taskId', name: 'ReviewSession', component: ReviewSession,
    meta: { requiresAuth: true, fullScreen: true, title: '专注复盘', subtitle: '回忆、核对、安排下一次复习' }
  },
  {
    path: '/resources/manage', name: 'ResourceManager', component: ResourceManager,
    meta: { requiresAuth: true, title: '学习工具', subtitle: '导入资料与维护题库' }
  },
  {
    path: '/profile', name: 'ProfileChat', component: ProfileChat,
    meta: { requiresAuth: true, title: '个人中心', subtitle: '学情诊断与学习画像' }
  },
  {
    path: '/tutor', name: 'AITutor', component: AITutor,
    meta: { requiresAuth: true, title: 'AI 辅导', subtitle: '针对当前卡点即时讲解' }
  },
  {
    path: '/resources', name: 'ResourceHub', component: ResourceHub,
    meta: { requiresAuth: true, title: '学习资源', subtitle: '讲义、练习与代码示例' }
  },
  {
    path: '/analytics', name: 'LearningAnalytics', component: LearningAnalytics,
    meta: { requiresAuth: true, title: '学习分析', subtitle: '正确率、科目进度与薄弱点' }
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
    redirect: to => ({ path: '/analytics', query: { ...to.query } })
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
