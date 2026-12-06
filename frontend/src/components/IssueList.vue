<script setup>
import { reactive } from 'vue'
import { api } from '../api'

const props = defineProps({
  issues: { type: Array, required: true },
  reviewId: { type: Number, required: true },
  activeIndex: { type: Number, default: -1 },
})

defineEmits(['select'])

const SEV_TEXT = { high: '高危', medium: '中危', low: '低危' }
const TYPE_TEXT = {
  bug: '缺陷',
  security: '安全',
  style: '风格',
  performance: '性能',
  maintainability: '可维护性',
}

function lineText(issue) {
  if (!issue.line_start) return '整段代码'
  return issue.line_start === issue.line_end
    ? `第 ${issue.line_start} 行`
    : `第 ${issue.line_start}-${issue.line_end} 行`
}

// 带我修:苏格拉底式提示(不给代码)
const coachState = reactive({})

async function askCoach(i) {
  if (coachState[i]?.loading || coachState[i]?.hints) return
  coachState[i] = { loading: true, hints: null, error: '' }
  try {
    const r = await api.coach(props.reviewId, i)
    coachState[i] = { loading: false, hints: r.hints, note: r.note, error: '' }
  } catch (err) {
    coachState[i] = { loading: false, hints: null, error: err.message }
  }
}
</script>

<template>
  <div>
    <p v-if="!issues.length" class="empty-state" style="padding: 20px 0">
      ✅ 未发现明显问题,代码质量很好
    </p>
    <div
      v-for="(issue, i) in issues"
      :key="i"
      class="issue-item"
      :class="[{ active: i === activeIndex }, 'sev-b-' + issue.severity]"
      @click="$emit('select', i)"
    >
      <div class="issue-head">
        <span class="chip" :class="'sev-' + issue.severity">{{ SEV_TEXT[issue.severity] || issue.severity }}</span>
        <span class="chip" :class="'type-' + issue.type">{{ TYPE_TEXT[issue.type] || issue.type }}</span>
        <span class="issue-line">{{ lineText(issue) }}</span>
        <button class="btn btn-sm btn-ghost coach-btn no-print" @click.stop="askCoach(i)">
          {{ coachState[i]?.loading ? '思考中…' : coachState[i]?.hints ? '再次查看' : '🎓 带我修' }}
        </button>
      </div>
      <p class="issue-msg">{{ issue.message }}</p>
      <div v-if="issue.suggestion" class="issue-fix">
        <b>建议</b> · {{ issue.suggestion }}
      </div>
      <div v-if="coachState[i]?.error" class="alert-error" style="margin-top: 8px">{{ coachState[i].error }}</div>
      <div v-if="coachState[i]?.hints" class="coach-box" @click.stop>
        <label class="label">🎓 带我修 · 渐进式提示(不给代码,自己动手修)</label>
        <ol class="sug-list coach-list">
          <li v-for="(h, hi) in coachState[i].hints" :key="hi">{{ h }}</li>
        </ol>
        <p class="drop-hint" style="margin: 6px 0 0">修好后重新提交,成长档案会自动对比你的进步</p>
      </div>
    </div>
  </div>
</template>
