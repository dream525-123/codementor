<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'

const router = useRouter()
const rows = ref([])
const loading = ref(true)
const error = ref('')

function scoreColor(score) {
  if (score >= 85) return '#22a06b'
  if (score >= 70) return '#2b5cff'
  if (score >= 50) return '#d97706'
  return '#e5484d'
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    rows.value = await api.listReviews()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

async function remove(e, id) {
  e.stopPropagation()
  if (!confirm(`确定删除第 ${id} 条评审记录吗?`)) return
  try {
    await api.deleteReview(id)
    await load()
  } catch (err) {
    error.value = err.message
  }
}

onMounted(load)
</script>

<template>
  <main class="container">
    <div class="card">
      <div class="form-row" style="justify-content: space-between; margin-bottom: 6px">
        <h2 style="margin: 0">📁 历史评审记录</h2>
        <button class="btn btn-sm btn-ghost" @click="load">↻ 刷新</button>
      </div>

      <div v-if="loading" class="empty-state"><div class="big">⏳</div>加载中…</div>
      <div v-else-if="error" class="alert-error">{{ error }}</div>
      <div v-else-if="!rows.length" class="empty-state">
        <div class="big">🗂️</div>
        <p>还没有评审记录,去<a href="/" style="color: var(--primary); font-weight: 700">提交第一份代码</a>吧</p>
      </div>

      <table v-else class="table">
        <thead>
          <tr>
            <th>#</th><th>时间</th><th>作业</th><th>语言</th><th>总分</th>
            <th>问题数</th><th>模式</th><th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in rows" :key="r.id" @click="router.push(`/report/${r.id}`)">
            <td>{{ r.id }}</td>
            <td style="color: var(--muted); font-size: 13px">{{ r.created_at.replace('T', ' ') }}</td>
            <td style="font-weight: 700">{{ r.title || r.filename || '未命名' }}</td>
            <td><span class="chip">{{ r.language_display }}</span></td>
            <td class="score-cell" :style="{ color: scoreColor(r.overall) }">{{ r.overall }}</td>
            <td>{{ r.issue_count }}</td>
            <td>
              <span class="chip" :class="r.mode === 'mock' ? 'sev-medium' : 'sev-low'">
                {{ r.mode === 'mock' ? 'Mock' : 'API' }}
              </span>
            </td>
            <td class="no-print">
              <button class="btn btn-sm btn-danger-ghost" @click="remove($event, r.id)">删除</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </main>
</template>
