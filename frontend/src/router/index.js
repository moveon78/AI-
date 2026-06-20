import { createRouter, createWebHistory } from 'vue-router'
import Login from '../views/Login.vue'
import PlatformStart from '../views/PlatformStart.vue'
import Home from '../views/Home.vue'
import Practice from '../views/Practice.vue'
import ProfileChat from '../views/ProfileChat.vue'
import AITutor from '../views/AITutor.vue'
import ResourceHub from '../views/ResourceHub.vue'
import PracticeCenter from '../views/PracticeCenter.vue'
import LearningPlanView from '../views/LearningPlanView.vue'
import KnowledgeGraph from '../views/KnowledgeGraph.vue'
import ResourceManager from '../views/ResourceManager.vue'
import GraduateDashboard from '../views/graduate/GraduateDashboard.vue'
import GraduateSectionPage from '../views/graduate/GraduateSectionPage.vue'
import TeacherDashboard from '../views/teacher/TeacherDashboard.vue'
import TeacherSectionPage from '../views/teacher/TeacherSectionPage.vue'

const routes = [
  { path: '/', redirect: '/start' },
  {
    path: '/start', name: 'PlatformStart', component: PlatformStart
  },
  {
    path: '/login', name: 'Login', component: Login
  },
  {
    path: '/graduate',
    redirect: '/graduate/dashboard'
  },
  {
    path: '/graduate/dashboard',
    name: 'GraduateDashboard',
    component: GraduateDashboard,
    meta: {
      appLayout: true,
      workspace: 'graduate',
      title: '研究生论文与专业研究平台',
      subtitle: '围绕论文选题、开题报告、结构设计、文献摘要和专业知识体系，组织研究生阶段的研究空间'
    }
  },
  {
    path: '/graduate/paper-assistant',
    name: 'GraduatePaperAssistant',
    component: GraduateSectionPage,
    meta: {
      appLayout: true,
      workspace: 'graduate',
      gradPageKey: 'paperAssistant',
      title: '论文辅助',
      subtitle: '先把当前论文任务、研究卡点和下一步推进内容收束到一条主线上'
    }
  },
  {
    path: '/graduate/topic-assistant',
    name: 'GraduateTopicAssistant',
    component: GraduateSectionPage,
    meta: {
      appLayout: true,
      workspace: 'graduate',
      gradPageKey: 'topicAssistant',
      title: '论文选题助手',
      subtitle: '围绕专业方向、兴趣主题和研究价值先生成可继续论证的选题建议'
    }
  },
  {
    path: '/graduate/proposal-assistant',
    name: 'GraduateProposalAssistant',
    component: GraduateSectionPage,
    meta: {
      appLayout: true,
      workspace: 'graduate',
      gradPageKey: 'proposalAssistant',
      title: '开题报告辅助',
      subtitle: '先把研究背景、意义、内容、方法和进度安排搭成稳定骨架'
    }
  },
  {
    path: '/graduate/structure-generator',
    name: 'GraduateStructureGenerator',
    component: GraduateSectionPage,
    meta: {
      appLayout: true,
      workspace: 'graduate',
      gradPageKey: 'structureGenerator',
      title: '论文结构生成',
      subtitle: '根据题目和研究任务快速搭建论文章节结构与写作思路'
    }
  },
  {
    path: '/graduate/writing-optimizer',
    name: 'GraduateWritingOptimizer',
    component: GraduateSectionPage,
    meta: {
      appLayout: true,
      workspace: 'graduate',
      gradPageKey: 'writingOptimizer',
      title: '论文表达优化',
      subtitle: '针对已有段落做学术化、逻辑化和规范化表达优化'
    }
  },
  {
    path: '/graduate/literature-summary',
    name: 'GraduateLiteratureSummary',
    component: GraduateSectionPage,
    meta: {
      appLayout: true,
      workspace: 'graduate',
      gradPageKey: 'literatureSummary',
      title: '文献速读摘要',
      subtitle: '快速提炼研究问题、方法、结论和对当前研究的启发'
    }
  },
  {
    path: '/graduate/knowledge-graph',
    name: 'GraduateKnowledgeGraph',
    component: GraduateSectionPage,
    meta: {
      appLayout: true,
      workspace: 'graduate',
      gradPageKey: 'knowledgeGraph',
      title: '专业知识图谱',
      subtitle: '把研究方向、方法与关键概念重新放回专业知识结构中查看'
    }
  },
  {
    path: '/graduate/resources',
    name: 'GraduateResources',
    component: GraduateSectionPage,
    meta: {
      appLayout: true,
      workspace: 'graduate',
      gradPageKey: 'resources',
      title: '研究资源中心',
      subtitle: '统一沉淀论文资料、研究笔记、速读摘要和 AI 生成内容'
    }
  },
  {
    path: '/graduate/learning-path',
    name: 'GraduateLearningPath',
    component: GraduateSectionPage,
    meta: {
      appLayout: true,
      workspace: 'graduate',
      gradPageKey: 'learningPath',
      title: '研究学习路径',
      subtitle: '围绕选题、开题、结构与表达建立研究生阶段的路径推进视图'
    }
  },
  {
    path: '/graduate/tutor',
    name: 'GraduateTutor',
    component: GraduateSectionPage,
    meta: {
      appLayout: true,
      workspace: 'graduate',
      gradPageKey: 'tutor',
      title: 'AI 研究辅导',
      subtitle: '针对论文方法、结构安排、表达问题和研究卡点做研究型追问'
    }
  },
  {
    path: '/graduate/assessment',
    name: 'GraduateAssessment',
    component: GraduateSectionPage,
    meta: {
      appLayout: true,
      workspace: 'graduate',
      gradPageKey: 'assessment',
      title: '研究能力评估',
      subtitle: '轻量回看研究推进状态、资料沉淀情况和下一步建议'
    }
  },
  {
    path: '/graduate/question-bank',
    name: 'GraduateQuestionBank',
    component: GraduateSectionPage,
    meta: {
      appLayout: true,
      workspace: 'graduate',
      gradPageKey: 'questionBank',
      title: '专业题库',
      subtitle: '题库能力只保留在更多工具区，不作为研究生端主入口'
    }
  },
  {
    path: '/graduate/history',
    name: 'GraduateHistory',
    component: GraduateSectionPage,
    meta: {
      appLayout: true,
      workspace: 'graduate',
      gradPageKey: 'history',
      title: '专业学习记录',
      subtitle: '查看论文资料沉淀、阶段动作和辅助学习记录'
    }
  },
  {
    path: '/graduate/progress',
    name: 'GraduateProgress',
    component: GraduateSectionPage,
    meta: {
      appLayout: true,
      workspace: 'graduate',
      gradPageKey: 'progress',
      title: '专业能力进度',
      subtitle: '轻量查看研究推进、资料沉淀和能力成长进度'
    }
  },
  {
    path: '/teacher',
    redirect: '/teacher/dashboard'
  },
  {
    path: '/teacher/dashboard',
    name: 'TeacherDashboard',
    component: TeacherDashboard,
    meta: {
      appLayout: true,
      workspace: 'teacher',
      title: '教师备课与教学资料生成平台',
      subtitle: '快速生成备课资料，沉淀可复用教学资源'
    }
  },
  {
    path: '/teacher/prep-materials',
    name: 'TeacherPrepMaterials',
    component: TeacherSectionPage,
    meta: {
      appLayout: true,
      workspace: 'teacher',
      teacherPageKey: 'prepMaterials',
      title: '备课资料',
      subtitle: '围绕课程主题快速生成完整备课资料'
    }
  },
  {
    path: '/teacher/lesson-draft',
    name: 'TeacherLessonDraft',
    component: TeacherSectionPage,
    meta: {
      appLayout: true,
      workspace: 'teacher',
      teacherPageKey: 'lessonDraft',
      title: '教案草稿',
      subtitle: '快速生成教学目标、重点难点和课堂流程'
    }
  },
  {
    path: '/teacher/class-intro',
    name: 'TeacherClassIntro',
    component: TeacherSectionPage,
    meta: {
      appLayout: true,
      workspace: 'teacher',
      teacherPageKey: 'classIntro',
      title: '课堂导入',
      subtitle: '根据课程主题快速生成开场内容'
    }
  },
  {
    path: '/teacher/knowledge-explanation',
    name: 'TeacherKnowledgeExplanation',
    component: TeacherSectionPage,
    meta: {
      appLayout: true,
      workspace: 'teacher',
      teacherPageKey: 'knowledgeExplanation',
      title: '知识讲解',
      subtitle: '生成简洁可讲的知识点讲解稿'
    }
  },
  {
    path: '/teacher/resources',
    name: 'TeacherResources',
    component: TeacherSectionPage,
    meta: {
      appLayout: true,
      workspace: 'teacher',
      teacherPageKey: 'resources',
      title: '教学资源',
      subtitle: '统一沉淀备课资料、讲解素材和课程参考'
    }
  },
  {
    path: '/teacher/my-materials',
    name: 'TeacherMyMaterials',
    component: TeacherSectionPage,
    meta: {
      appLayout: true,
      workspace: 'teacher',
      teacherPageKey: 'myMaterials',
      title: '我的资料',
      subtitle: '查看已保存的备课资料和课堂辅助内容'
    }
  },
  {
    path: '/teacher/course-graph',
    name: 'TeacherCourseGraph',
    component: TeacherSectionPage,
    meta: {
      appLayout: true,
      workspace: 'teacher',
      teacherPageKey: 'courseGraph',
      title: '课程图谱',
      subtitle: '查看课程主题与知识点之间的结构关系'
    }
  },
  {
    path: '/teacher/question-bank',
    name: 'TeacherQuestionBank',
    component: TeacherSectionPage,
    meta: {
      appLayout: true,
      workspace: 'teacher',
      teacherPageKey: 'questionBank',
      title: '题库素材',
      subtitle: '查看课堂练习素材与题目方向'
    }
  },
  {
    path: '/teacher/in-class-exercises',
    name: 'TeacherInClassExercises',
    component: TeacherSectionPage,
    meta: {
      appLayout: true,
      workspace: 'teacher',
      teacherPageKey: 'inClassExercises',
      title: '随堂练习',
      subtitle: '快速生成课堂中的识别题、理解题和应用题'
    }
  },
  {
    path: '/teacher/class-questions',
    name: 'TeacherClassQuestions',
    component: TeacherSectionPage,
    meta: {
      appLayout: true,
      workspace: 'teacher',
      teacherPageKey: 'classQuestions',
      title: '课堂提问',
      subtitle: '生成导入提问、理解检查提问和收束提问'
    }
  },
  {
    path: '/teacher/blackboard-structure',
    name: 'TeacherBlackboardStructure',
    component: TeacherSectionPage,
    meta: {
      appLayout: true,
      workspace: 'teacher',
      teacherPageKey: 'blackboardStructure',
      title: '板书结构',
      subtitle: '根据课程内容快速生成板书主干与层级'
    }
  },
  {
    path: '/teacher/ai-assistant',
    name: 'TeacherAIAssistant',
    component: TeacherSectionPage,
    meta: {
      appLayout: true,
      workspace: 'teacher',
      teacherPageKey: 'aiAssistant',
      title: 'AI 助手',
      subtitle: '围绕备课、讲解、练习和互动继续追问'
    }
  },
  {
    path: '/teacher/teaching-path',
    name: 'TeacherTeachingPath',
    component: TeacherSectionPage,
    meta: {
      appLayout: true,
      workspace: 'teacher',
      teacherPageKey: 'teachingPath',
      title: '教学路径',
      subtitle: '查看课程从导入到讲解与练习的教学路径参考'
    }
  },
  {
    path: '/graduate-workbench',
    redirect: '/graduate/dashboard'
  },
  {
    path: '/teacher-workbench',
    redirect: '/teacher/dashboard'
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
  if ((to.meta.requiresAuth || to.meta.appLayout) && !user) {
    const platform = to.meta.workspace || 'undergraduate'
    next({
      path: '/login',
      query: {
        platform,
        redirect: to.fullPath
      }
    })
  } else {
    next()
  }
})

export default router
