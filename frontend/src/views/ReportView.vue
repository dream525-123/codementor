<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'
import CodePanel from '../components/CodePanel.vue'
import DimBars from '../components/DimBars.vue'
import IssueList from '../components/IssueList.vue'
import ScoreRing from '../components/ScoreRing.vue'

const route = useRoute()
const router = useRouter()

const record = ref(null)
const loading = ref(true)
const error = ref('')
const activeIndex = ref(-1)
const activeStart = ref(0)
const activeEnd = ref(0)

const similar = ref(null)
const growth = ref(null)
const rubric = ref([])

const second = ref(null)
const secondLoading = ref(false)
const secondError = ref('')

const verified = computed(() =>
  Boolean(record.value?.test_result?.ran)
)
const unverified = computed(() => Boolean(record.value) && !verified.value)

async function load() {
  loading.value = true
  error.value = ''
  try {
    record.value = await api.getReview(route.params.id)
    // 查重与成长档案并行加载(失败不影响主报告)
    api.getSimilar(record.value.id)
      .then((r) => (similar.value = r))
      .catch(() => (similar.value = { matches: [] }))
    api.getGrowth(record.value.id)
      .then((r) => (growth.value = r))
      .catch(() => (growth.value = { siblings: [] }))
    api.health()
      .then((h) => (rubric.value = h.rubric || []))
      .catch(() => {})
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

function selectIssue(i) {
  activeIndex.value = i
  const issue = record.value.result.issues[i]
  activeStart.value = issue.line_start || 0
  activeEnd.value = issue.line_end || issue.line_start || 0
}

async function runSecondOpinion() {
  secondLoading.value = true
  secondError.value = ''
  try {
    second.value = await api.secondOpinion(record.value.id)
  } catch (err) {
    secondError.value = err.message
  } finally {
    secondLoading.value = false
  }
}

function printReport() {
  window.print()
}

onMounted(load)
</script>

<template>
  <main class="container">
    <div v-if="loading" class="empty-state"><div class="big">⏳</div>正在加载评审报告…</div>
    <div v-else-if="error" class="alert-error">{{ error }} <button class="btn btn-sm" @click="load">重试</button></div>

    <template v-else-if="record">
      <!-- 概览 -->
      <div class="card">
        <div class="report-head">
          <div class="ring-wrap" style="flex-shrink: 0">
            <ScoreRing :score="record.overall" style="width: 170px" />
            <div><span class="verdict-badge">{{ record.verdict }}</span></div>
          </div>
          <div style="flex: 1; min-width: 260px">
            <h2 style="margin: 0 0 4px">{{ record.title || '未命名作业' }}</h2>
            <div class="meta">
              <span class="chip">📦 {{ record.language_display }}</span>
              <span v-if="record.student" class="chip">👤 {{ record.student }}</span>
              <span v-if="record.assignment_id" class="chip" style="background: rgba(43,92,255,.1); color: var(--primary)">
                📋 作业 #{{ record.assignment_id }}
              </span>
              <span v-if="unverified" class="chip sev-medium" title="未提供真机测试用例,评分为 AI 预估">
                ⚠️ 预估分 · 未经真机验证
              </span>
              <span v-else class="chip sev-low" title="代码已在沙箱真实运行,评分含执行事实依据">
                ✅ 含真机验证
              </span>
              <span v-if="record.blind" class="chip sev-medium" title="无执行证据对照:评审刻意不使用执行结果,用于一致性对照实验">
                🧪 无执行证据对照
              </span>
              <span class="chip">🤖 {{ record.mode === 'mock' ? 'Mock 演示' : record.model }}</span>
              <span class="chip">⏱ {{ record.elapsed_ms }}ms</span>
              <span class="chip">{{ record.created_at.replace('T', ' ') }}</span>
            </div>
            <p class="report-summary">{{ record.result.summary }}</p>
            <div style="margin-top: 14px" class="no-print">
              <button class="btn btn-sm" @click="router.push('/')">← 再评一份</button>
              <button class="btn btn-sm btn-ghost" style="margin-left: 8px" @click="printReport">🖨 导出报告</button>
            </div>
          </div>
        </div>
      </div>

      <!-- 维度评分 -->
      <div class="card">
        <h3 class="card-title">📊 分维度评分</h3>
        <DimBars :dimensions="record.result.dimensions" />
        <div v-for="d in record.result.dimensions" :key="'c' + d.key" style="color: var(--muted); font-size: 13px; margin-top: 4px">
          <b style="color: var(--text)">{{ d.name }}</b> · {{ d.comment }}
        </div>
        <div v-if="rubric.length" class="rubric-line">
          评分量规:{{ rubric.map((r) => `${r.name} ${Math.round(r.weight * 100)}%`).join(' · ') }};
          总分按此权重由平台重算,不采信模型自报分数
        </div>
      </div>

      <!-- 真机测试 -->
      <div v-if="record.test_result" class="card">
        <h3 class="card-title">
          🧪 真机测试
          <span class="chip" :class="record.test_result.ran && record.test_result.passed === record.test_result.total ? 'sev-low' : 'sev-high'"
            style="margin-left: 10px">
            {{ record.test_result.ran ? `通过 ${record.test_result.passed}/${record.test_result.total}` : '未执行' }}
          </span>
          <span v-if="record.test_result.ran" class="chip" style="margin-left: 6px">{{ record.test_result.elapsed_ms }}ms</span>
          <span v-if="record.assignment_id" class="chip" style="margin-left: 6px">教师预置用例</span>
        </h3>
        <p v-if="!record.test_result.ran" class="drop-hint">原因:{{ record.test_result.reason }}</p>
        <table v-else class="table">
          <thead>
            <tr><th>#</th><th>输入</th><th>期望输出</th><th>实际输出</th><th>结果</th></tr>
          </thead>
          <tbody>
            <tr v-for="c in record.test_result.cases" :key="c.index">
              <td>{{ c.index + 1 }}</td>
              <td><pre class="io-pre">{{ c.stdin || '(无)' }}</pre></td>
              <td><pre class="io-pre">{{ c.expected || '(无)' }}</pre></td>
              <td><pre class="io-pre">{{ c.actual || c.stderr || '(无输出)' }}</pre></td>
              <td>
                <span class="chip" :class="c.passed ? 'sev-low' : 'sev-high'">{{ c.passed ? '通过' : '失败' }}</span>
                <div v-if="c.prompt_ignored" class="drop-hint" style="margin-top:4px">已宽容判定:忽略行尾 input 提示语</div>
                <div v-if="!c.passed && c.error" class="drop-hint" style="margin-top:4px">{{ c.error }}</div>
              </td>
            </tr>
          </tbody>
        </table>
        <p class="drop-hint" style="margin-top: 8px">代码在隔离沙箱中真实运行 —— 执行结果由机器产生,不受模型幻觉影响</p>
      </div>

      <!-- 代码 + 问题 -->
      <div class="review-layout">
        <div class="card" style="padding: 12px">
          <CodePanel :code="record.code" :active-start="activeStart" :active-end="activeEnd" />
        </div>
        <div class="card">
          <h3 class="card-title">⚠️ 问题列表({{ record.result.issues.length }})</h3>
          <IssueList :issues="record.result.issues" :review-id="record.id"
            :active-index="activeIndex" @select="selectIssue" />
        </div>
      </div>

      <!-- 成长档案 + 查重 -->
      <div class="review-layout">
        <div class="card">
          <h3 class="card-title">📈 成长档案</h3>
          <template v-if="growth && growth.siblings && growth.siblings.length">
            <div class="growth-delta">
              <span class="delta-badge" :class="growth.delta >= 0 ? 'delta-up' : 'delta-down'">
                {{ growth.delta >= 0 ? '↑' : '↓' }} {{ Math.abs(growth.delta) }} 分
              </span>
              <span style="color: var(--muted); font-size: 13px">相比上一次提交(id #{{ growth.siblings[0].id }})</span>
            </div>
            <p class="drop-hint" style="margin: 6px 0 0">对比锚点:静态规则命中 + 失败用例(确定性信号,不受模型措辞波动影响)</p>
            <div v-if="growth.fixed.length" style="margin-top: 10px">
              <label class="label">✅ 已修复的问题</label>
              <ul class="sug-list fixed-list">
                <li v-for="(m, i) in growth.fixed" :key="'f' + i">{{ m }}</li>
              </ul>
            </div>
            <div v-if="growth.new.length" style="margin-top: 10px">
              <label class="label">⚠️ 新出现的问题</label>
              <ul class="praise-list new-list">
                <li v-for="(m, i) in growth.new" :key="'n' + i">{{ m }}</li>
              </ul>
            </div>
            <div style="margin-top: 12px; color: var(--muted); font-size: 13px">
              历史提交:
              <RouterLink v-for="s in growth.siblings" :key="s.id" :to="`/report/${s.id}`"
                style="color: var(--primary); margin-right: 10px">
                #{{ s.id }}({{ s.overall }}分)
              </RouterLink>
            </div>
          </template>
          <p v-else-if="record.student && (record.assignment_id || record.title)" class="drop-hint">
            还没有历史提交 —— 用相同的提交人和作业再交一次,这里会展示进步曲线
          </p>
          <p v-else class="drop-hint">填写「提交人 + 作业」后多次提交,即可自动生成成长对比</p>
        </div>

        <div class="card">
          <h3 class="card-title">🔍 跨提交查重</h3>
          <template v-if="similar">
            <p v-if="!similar.matches.length" class="drop-hint">
              ✓ {{ similar.match_key ? '同作业范围内比对完成,未发现雷同提交' : '全库比对完成,未发现雷同提交' }}
              (同一学生的历史提交不参与查重)
            </p>
            <div v-for="m in similar.matches" :key="m.id" class="sim-item">
              <div class="form-row" style="justify-content: space-between">
                <div>
                  <b>{{ m.title || '未命名' }}</b>
                  <span class="chip" style="margin-left: 8px">{{ m.student || '未署名' }}</span>
                  <RouterLink :to="`/report/${m.id}`" style="color: var(--primary); font-size: 13px; margin-left: 8px">查看</RouterLink>
                </div>
                <div class="sim-pct" :class="{ 'sim-danger': m.similarity >= 80 }">{{ m.similarity }}%</div>
              </div>
              <div v-for="(b, bi) in m.blocks" :key="bi" class="sim-block">
                <div class="drop-hint">与本提交第 {{ b.left[0] }}-{{ b.left[1] }} 行 雷同(对方第 {{ b.right[0] }}-{{ b.right[1] }} 行)</div>
                <pre class="io-pre sim-pre">{{ b.text }}</pre>
              </div>
            </div>
          </template>
          <p v-else class="drop-hint">比对中…</p>
        </div>
      </div>

      <!-- 双评分歧检测 -->
      <div class="card">
        <h3 class="card-title">⚖️ 双评分歧检测(评分公平性)</h3>
        <p class="drop-hint" style="margin: 0 0 12px">
          用第二评审口径(不同模型/口径)对同一份代码独立重评;总分差 >15 分时建议人工复核 —— 不自动仲裁
        </p>
        <button class="btn btn-primary btn-sm no-print" :disabled="secondLoading" @click="runSecondOpinion">
          {{ secondLoading ? '第二口径评审中…' : '▶ 启动双评校验' }}
        </button>
        <div v-if="secondError" class="alert-error" style="margin-top: 12px">{{ secondError }}</div>
        <div v-if="second" style="margin-top: 14px">
          <div class="form-row" style="align-items: center">
            <span class="chip" :class="second.level === '一致' ? 'sev-low' : second.level === '轻微分歧' ? 'sev-medium' : 'sev-high'">
              {{ second.level }}
            </span>
            <b style="font-family: var(--mono)">总分 {{ second.overall_a }} vs {{ second.overall_b }}(差 {{ second.overall_delta > 0 ? '+' : '' }}{{ second.overall_delta }})</b>
            <span class="chip">口径B:{{ second.model_b }}</span>
          </div>
          <p class="drop-hint" style="margin: 8px 0 6px">独立性声明:{{ second.independence }}</p>
          <p style="margin: 10px 0 6px; font-size: 14px">{{ second.message }}</p>
          <table class="table">
            <thead><tr><th>维度</th><th>口径A</th><th>口径B</th><th>差值</th></tr></thead>
            <tbody>
              <tr v-for="d in second.dims" :key="d.key">
                <td>{{ d.name }}</td>
                <td class="score-cell">{{ d.a }}</td>
                <td class="score-cell">{{ d.b }}</td>
                <td class="score-cell" :style="{ color: d.delta === 0 ? 'var(--muted)' : d.delta > 0 ? '#22a06b' : '#e5484d' }">
                  {{ d.delta > 0 ? '+' : '' }}{{ d.delta }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- 证据分歧标记 + 学术诚信参考 -->
      <div v-if="record.result.conflicts && record.result.conflicts.length" class="card">
        <h3 class="card-title">⚖️ 证据分歧标记(建议人工复核)</h3>
        <p class="drop-hint" style="margin: 0 0 12px">
          EAR 裁决规则:证据源冲突时以执行证据为准,分歧本身作为标记输出而非静默丢弃
        </p>
        <div v-for="(c, i) in record.result.conflicts" :key="'cf' + i" class="sim-item">
          <b style="color: var(--medium)">{{ c.kind }}</b>
          <p class="issue-msg">{{ c.detail }}</p>
          <div v-for="(it, ii) in c.items" :key="ii" class="issue-fix">{{ it }}</div>
        </div>
      </div>
      <div v-if="record.result.integrity && record.result.integrity.length" class="card">
        <h3 class="card-title">🧭 学术诚信参考(教师参考,不作为处分依据)</h3>
        <div v-for="(f, i) in record.result.integrity" :key="'ig' + i" class="sim-item">
          <b>{{ f.kind }}</b>
          <p class="issue-msg">{{ f.detail }}</p>
          <div class="drop-hint">{{ f.note }}</div>
        </div>
      </div>

      <!-- 亮点与建议 -->
      <div class="review-layout">
        <div class="card">
          <h3 class="card-title">✨ 作业亮点</h3>
          <ul class="praise-list">
            <li v-for="(h, i) in record.result.highlights" :key="i">{{ h }}</li>
          </ul>
          <p v-if="!record.result.highlights.length" style="color: var(--muted)">暂无,继续加油</p>
        </div>
        <div class="card">
          <h3 class="card-title">🎯 学习建议</h3>
          <ul class="sug-list">
            <li v-for="(s, i) in record.result.suggestions" :key="i">{{ s }}</li>
          </ul>
        </div>
      </div>
    </template>
  </main>
</template>
