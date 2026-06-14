<template>
  <div id="app-root">
    <nav class="nav-bar">
      <h1 class="logo">供水管网漏损检测系统</h1>
      <div class="nav-links">
        <router-link to="/">管网总览</router-link>
        <router-link to="/leak">漏损检测</router-link>
        <router-link to="/pressure">压力管理</router-link>
      </div>
    </nav>
    <main class="main-content">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useNetworkStore } from './stores/network'

const networkStore = useNetworkStore()

onMounted(() => {
  networkStore.loadDemo()
})
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  background: #f0f2f5;
}

#app-root {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.nav-bar {
  background: #1a1a2e;
  color: white;
  padding: 0 24px;
  height: 56px;
  display: flex;
  align-items: center;
  gap: 32px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.15);
}

.logo {
  font-size: 16px;
  font-weight: 600;
  white-space: nowrap;
}

.nav-links {
  display: flex;
  gap: 8px;
}

.nav-links a {
  color: rgba(255,255,255,0.7);
  text-decoration: none;
  padding: 8px 16px;
  border-radius: 6px;
  font-size: 14px;
  transition: all 0.2s;
}

.nav-links a:hover {
  background: rgba(255,255,255,0.1);
  color: white;
}

.nav-links a.router-link-active {
  background: #4361ee;
  color: white;
}

.main-content {
  flex: 1;
  padding: 16px;
}
</style>
