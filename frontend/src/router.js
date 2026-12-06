import { createRouter, createWebHistory } from 'vue-router'
import SubmitView from './views/SubmitView.vue'
import ReportView from './views/ReportView.vue'
import HistoryView from './views/HistoryView.vue'
import ClassBoardView from './views/ClassBoardView.vue'
import AssignmentsView from './views/AssignmentsView.vue'
import FeedbackView from './views/FeedbackView.vue'
import AiUsageView from './views/AiUsageView.vue'

export default createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'submit', component: SubmitView },
    { path: '/report/:id', name: 'report', component: ReportView },
    { path: '/history', name: 'history', component: HistoryView },
    { path: '/class', name: 'class', component: ClassBoardView },
    { path: '/assignments', name: 'assignments', component: AssignmentsView },
    { path: '/feedback', name: 'feedback', component: FeedbackView },
    { path: '/ai-usage', name: 'ai-usage', component: AiUsageView },
  ],
})
