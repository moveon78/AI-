import { createRouter, createWebHistory } from 'vue-router'
import Login from '../views/Login.vue'
import Home from '../views/Home.vue'
import Practice from '../views/Practice.vue'
import ProfileChat from '../views/ProfileChat.vue'
import AITutor from '../views/AITutor.vue'
import ResourceHub from '../views/ResourceHub.vue'
import PracticeCenter from '../views/PracticeCenter.vue'
import LearningPlanView from '../views/LearningPlanView.vue'
import ResourceManager from '../views/ResourceManager.vue'

const routes = [
  { path: '/', redirect: '/login' },
  {
    path: '/login', name: 'Login', component: Login
  },
  {
    path: '/home', name: 'Home', component: Home,
    meta: { requiresAuth: true, title: '学习首页', subtitle: '只看现在最该推进的学习任务与下一步动作' }
  },
  {
    path: '/practice-center', name: 'PracticeCenter', component: PracticeCenter,
    meta: { requiresAuth: true, title: '练习中心', subtitle: '在同一页面完成刷题、复盘历史与查看进度' }
  },
  {
    path: '/practice/:id', name: 'Practice', component: Practice,
    meta: { requiresAuth: true, title: '答题练习', subtitle: '专注作答，提交后查看解析和 AI 分析' }
  },
  {
    path: '/learning-plan', name: 'LearningPlanView', component: LearningPlanView,
    meta: { requiresAuth: true, title: '学习规划', subtitle: '把学习路径与知识结构收束到一个规划视角里' }
  },
  {
    path: '/resources/manage', name: 'ResourceManager', component: ResourceManager,
    meta: { requiresAuth: true, title: '资源管理', subtitle: '导入资料、检索知识片段与维护资源管理工具' }
  },
  {
    path: '/profile', name: 'ProfileChat', component: ProfileChat,
    meta: { requiresAuth: true, title: '学习档案', subtitle: '查看画像、诊断结论与后续学习偏好建议' }
  },
  {
    path: '/tutor', name: 'AITutor', component: AITutor,
    meta: { requiresAuth: true, title: 'AI 智能辅导', subtitle: '多模态即时答疑，流式输出' }
  },
  {
    path: '/resources', name: 'ResourceHub', component: ResourceHub,
    meta: { requiresAuth: true, title: '学习资源', subtitle: '继续学习中的资源优先，管理工具下沉到次级入口' }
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
    redirect: to => ({ path: '/learning-plan', query: { ...to.query, view: 'path' } })
  },
  {
    path: '/knowledge-graph',
    redirect: to => ({ path: '/learning-plan', query: { ...to.query, view: 'graph' } })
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
