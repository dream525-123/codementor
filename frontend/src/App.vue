<script setup>
import { onMounted, ref } from 'vue'
import { api } from './api'

const llmMode = ref(null)

onMounted(async () => {
  try {
    const h = await api.health()
    llmMode.value = h.llm_mode === 'api'
      ? { cls: 'api', text: `AI 已连接 · ${h.model}` }
      : { cls: 'mock', text: 'Mock 演示模式' }
  } catch {
    llmMode.value = null
  }
})
</script>

<template>
  <header class="navbar">
    <div class="container navbar-inner">
      <RouterLink to="/" class="logo">
        <span class="logo-mark">鉴</span>
        码鉴
        <span class="logo-sub">AI 代码评审</span>
      </RouterLink>
      <nav class="nav-links">
        <RouterLink to="/">评审工作台</RouterLink>
        <RouterLink to="/assignments">作业管理</RouterLink>
        <RouterLink to="/class">班级看板</RouterLink>
        <RouterLink to="/ai-usage">AI 调用记录</RouterLink>
        <RouterLink to="/history">历史记录</RouterLink>
      </nav>
      <span v-if="llmMode" class="mode-pill" :class="llmMode.cls">{{ llmMode.text }}</span>
    </div>
  </header>

  <RouterView />

  <footer class="footer">
    码鉴 CodeMentor · 武汉大学数智马拉松参赛作品 · 让每一份作业都得到专业级的评审反馈
    <div><RouterLink to="/feedback" style="color: var(--primary)">试用反馈收集(同学入口)</RouterLink></div>
  </footer>
</template>
