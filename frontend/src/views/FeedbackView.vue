<script setup>
import { ref } from 'vue'
import { api } from '../api'

const name = ref('')
const role = ref('本科生')
const q1 = ref('')
const q2 = ref('')
const q3 = ref('')
const done = ref(false)
const busy = ref(false)
const error = ref('')

async function submit() {
  if (busy.value) return
  if (q1.value.trim().length < 2 || q2.value.trim().length < 2 || q3.value.trim().length < 5) {
    error.value = '三个问题都需要填写(一句话评价至少 5 个字)'
    return
  }
  error.value = ''
  busy.value = true
  try {
    await api.submitFeedback({
      name: name.value || null,
      role: role.value || null,
      q1_useful: q1.value,
      q2_confusing: q2.value,
      q3_quote: q3.value,
    })
    done.value = true
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <main class="container">
    <div class="card" style="max-width: 760px; margin: 0 auto">
      <h2 style="margin: 0 0 6px">📝 码鉴试用反馈(2 分钟)</h2>
      <p class="drop-hint">
        你刚刚体验了「码鉴」——一个编程作业 AI 评审平台(真机运行测试 + AI 逐行批注)。
        请按真实感受填写,你的原话会出现在作品介绍页。
      </p>

      <div v-if="done" class="empty-state">
        <div class="big">✅</div>
        <p>反馈已提交,感谢你的帮助!</p>
        <button class="btn btn-sm btn-ghost" @click="done = false">再填一份</button>
      </div>

      <template v-else>
        <div class="form-row" style="margin-bottom: 12px">
          <div style="width: 180px">
            <label class="label">姓名(可选,也可匿名)</label>
            <input v-model="name" class="input" placeholder="匿名亦可" />
          </div>
          <div style="width: 220px">
            <label class="label">身份</label>
            <select v-model="role" class="select">
              <option>本科生</option>
              <option>研究生</option>
              <option>教师</option>
              <option>其他</option>
            </select>
          </div>
        </div>

        <label class="label">① 哪个功能对你最有用?为什么?</label>
        <textarea v-model="q1" class="textarea" style="min-height: 76px"
          placeholder="例如:真机测试卡一眼看出哪个用例挂了 / 查重直接标出雷同行 / 带我修的提示…" />

        <label class="label" style="margin-top: 12px">② 哪里让你看不懂、或有疑问 / 建议?</label>
        <textarea v-model="q2" class="textarea" style="min-height: 76px"
          placeholder="真实感受即可,吐槽也欢迎" />

        <label class="label" style="margin-top: 12px">③ 一句话评价(会展示在作品介绍中,请用你的原话)</label>
        <textarea v-model="q3" class="textarea" style="min-height: 60px"
          placeholder="例如:以前问 ChatGPT 只有干巴巴的文字,现在能看到测试真的跑起来,哪里错一目了然" />

        <button class="btn btn-primary" style="margin-top: 16px; width: 100%" :disabled="busy" @click="submit">
          {{ busy ? '提交中…' : '提交反馈' }}
        </button>
        <div v-if="error" class="alert-error" style="margin-top: 12px">{{ error }}</div>
      </template>
    </div>
  </main>
</template>
