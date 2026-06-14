import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'

import DashboardView from './views/DashboardView.vue'
import LeakDetectionView from './views/LeakDetectionView.vue'
import PressureMgmtView from './views/PressureMgmtView.vue'

const routes = [
  { path: '/', name: 'Dashboard', component: DashboardView },
  { path: '/leak', name: 'LeakDetection', component: LeakDetectionView },
  { path: '/pressure', name: 'PressureMgmt', component: PressureMgmtView }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.mount('#app')
