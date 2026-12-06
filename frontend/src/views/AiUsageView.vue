<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api'

const usage = ref(null)
const loading = ref(true)
const error = ref('')
const detail = ref(null)

async function load() {
  loading.value = true
  error.value = ''
  try {
    usage.value = await api.aiUsage()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

async function openDetail(id) {
  try {
    detail.value = await api.aiCallDetail(id)
  } catch (err) {
    error.value = err.message
  }
}

const KIND_TEXT = { review: '主评审', second_opinion: '双评校验', coach: '带我修' }

onMounted(load)
</script>

<template>
  <main class="container">
    <div class="card">
      <div class="form-row" style="justify-content: space-between; margin-bottom: 6px">
        <h2 style="margin: 0">🧾 AI 调用台账 <span class="chip" style="margin-left: 6px">真实模型调用留痕</span></h2>
        <button class="btn btn-sm btn-ghost" @click="load">↻ 刷新</button>
      </div>
      <p class="drop-hint">
        每一次模型调用的请求数、Token 消耗、响应耗时与完整 Prompt→Response 对照都在此留痕 —— 这是"真的用了平台 AI 能力"的直接证据
      </p>

      <div v-if="loading" class="empty-state"><div class="big">⏳</div>加载中…</div>
      <div v-else-if="error" class="alert-error">{{ error }}</div>

      <template v-else-if="usage">
        <div v-if="usage.mode === 'mock'" class="alert-error" style="margin: 10px 0">
          当前为 Mock 规则口径,尚无真实模型调用。在 backend/.env 填入 LLM_API_KEY 并重启服务后,
          本页将实时生成调用台账(次数 / Token / 耗时 / Prompt→Response 全程留痕)。
        </div>

        <div class="stat-row">
          <div class="stat-box"><div class="stat-num">{{ usage.stats.calls }}</div><div class="stat-label">真实调用次数</div></div>
          <div class="stat-box"><div class="stat-num">{{ usage.stats.tokens.toLocaleString() }}</div><div class="stat-label">Token 消耗</div></div>
          <div class="stat-box"><div class="stat-num">{{ usage.stats.avg_ms }}</div><div class="stat-label">平均响应(ms)</div></div>
          <div class="stat-box"><div class="stat-num">{{ (usage.stats.prompt_chars / 1000).toFixed(1) }}k</div><div class="stat-label">累计输入字符</div></div>
        </div>

        <div v-if="usage.stats.by_model.length" class="card" style="margin: 14px 0; padding: 14px 16px">
          <label class="label">按模型统计</label>
          <div v-for="m in usage.stats.by_model" :key="m.model" class="dist-row">
            <span class="dim-name" style="min-width: 180px">{{ m.model }}</span>
            <div class="dim-bar">
              <div class="dim-fill" :style="{ width: (m.calls / usage.stats.calls) * 100 + '%' }" />
            </div>
            <span class="dim-score" style="color: var(--muted); min-width: 130px">{{ m.calls }} 次 · {{ m.tokens }} tk</span>
          </div>
        </div>

        <table v-if="usage.calls.length" class="table">
          <thead>
            <tr><th>#</th><th>时间</th><th>调用类型</th><th>模型</th><th>Token</th><th>耗时</th><th>输入/输出字符</th><th></th></tr>
          </thead>
          <tbody>
            <tr v-for="c in usage.calls" :key="c.id">
              <td>{{ c.id }}</td>
              <td style="color: var(--muted); font-size: 13px">{{ c.created_at.replace('T', ' ') }}</td>
              <td><span class="chip" :class="'type-' + (c.kind === 'review' ? 'maintainability' : c.kind === 'coach' ? 'performance' : 'security')">
                {{ KIND_TEXT[c.kind] || c.kind }}</span></td>
              <td style="font-family: var(--mono); font-size: 12.5px">{{ c.model }}</td>
              <td class="score-cell">{{ c.tokens }}</td>
              <td>{{ c.elapsed_ms }}ms</td>
              <td style="font-family: var(--mono); font-size: 12.5px">{{ c.prompt_chars }} → {{ c.response_chars }}</td>
              <td><button class="btn btn-sm btn-ghost" @click="openDetail(c.id)">对照</button></td>
            </tr>
          </tbody>
        </table>
        <div v-else-if="usage.mode === 'api'" class="empty-state"><div class="big">🧾</div>还没有调用记录,提交一份代码即可生成</div>

        <Teleport to="body">
          <div v-if="detail" class="overlay" @click.self="detail = null">
            <div class="overlay-box" style="text-align: left; max-width: 920px; max-height: 80vh; overflow: auto">
              <div class="overlay-title">调用 #{{ detail.id }} · {{ KIND_TEXT[detail.kind] || detail.kind }} · {{ detail.model }}</div>
              <label class="label" style="margin-top: 10px">→ Prompt(发送给模型)</label>
              <pre class="io-pre" style="max-height: 200px">{{ detail.prompt_text || '(Mock 口径,无 Prompt)' }}</pre>
              <label class="label" style="margin-top: 10px">← Response(模型原始输出)</label>
              <pre class="io-pre" style="max-height: 200px">{{ detail.response_text || '(Mock 口径,无 Response)' }}</pre>
              <div style="margin-top: 14px; text-align: center">
                <button class="btn btn-sm" @click="detail = null">关闭</button>
              </div>
            </div>
          </div>
        </Teleport>
      </template>
    </div>
  </main>
</template>
