<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import DimBars from '../components/DimBars.vue'

const router = useRouter()
const stats = ref(null)
const loading = ref(true)
const error = ref('')
const assignments = ref([])
const assignmentFilter = ref(null)

const maxDist = ref(1)

// 评测证据链
const evalSummary = ref(null)
const evalMsg = ref('')
const evalBusy = ref(false)
const csvInput = ref(null)

async function load() {
  loading.value = true
  error.value = ''
  try {
    stats.value = await api.classStats(assignmentFilter.value)
    maxDist.value = Math.max(...stats.value.distribution.map((d) => d.count), 1)
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

async function loadEvalSummary() {
  try {
    evalSummary.value = await api.evalSummary()
  } catch {
    evalSummary.value = null
  }
}

function fmtC(c) {
  if (!c || !c.n) return '暂无数据'
  const r = c.pearson_r === null ? 'N/A' : c.pearson_r
  return `n=${c.n} · Pearson r=${r} · MAE=${c.mae}`
}

async function importCsv(e) {
  const file = e.target.files?.[0]
  e.target.value = ''
  if (!file) return
  evalBusy.value = true
  evalMsg.value = ''
  try {
    const text = await file.text()
    const lines = text.replace(/^\ufeff/, '').split(/\r?\n/).filter(Boolean)
    const header = lines[0].split(',').map((h) => h.trim())
    const idCol = header.findIndex((h) => h.includes('记录ID'))
    const scoreCol = header.findIndex((h) => h.includes('人工评分'))
    const graderCol = header.findIndex((h) => h.includes('评分人'))
    if (idCol === -1 || scoreCol === -1) throw new Error('CSV 格式不对:需要「记录ID」和「人工评分」列(请使用平台导出的对照表)')
    const rows = []
    for (const line of lines.slice(1)) {
      const cells = line.split(',')
      const id = parseInt(cells[idCol], 10)
      const score = parseFloat(cells[scoreCol])
      if (Number.isNaN(id) || Number.isNaN(score)) continue
      const row = { id, human_score: Math.round(score) }
      if (graderCol !== -1 && cells[graderCol]) row.grader = cells[graderCol].trim()
      rows.push(row)
    }
    if (!rows.length) throw new Error('没有解析到有效数据行')
    const r = await api.evalImport(rows)
    evalMsg.value = `已导入 ${r.imported} 条人工分${r.skipped ? `(跳过 ${r.skipped} 条无效/不存在的记录)` : ''}`
    await loadEvalSummary()
  } catch (err) {
    evalMsg.value = `导入失败:${err.message}`
  } finally {
    evalBusy.value = false
  }
}

async function runAb() {
  evalBusy.value = true
  evalMsg.value = ''
  try {
    const r = await api.evalAbRun(20)
    evalMsg.value = `无执行证据对照完成:本次补跑 ${r.created} 条,累计配对 ${r.total_pairs} 组。指标已更新。`
    await loadEvalSummary()
  } catch (err) {
    evalMsg.value = `对照实验失败:${err.message}`
  } finally {
    evalBusy.value = false
  }
}

function scoreColor(score) {
  if (score >= 85) return '#22a06b'
  if (score >= 70) return '#2b5cff'
  if (score >= 50) return '#d97706'
  return '#e5484d'
}

onMounted(async () => {
  try {
    assignments.value = await api.listAssignments()
  } catch {
    assignments.value = []
  }
  await load()
  await loadEvalSummary()
})
</script>

<template>
  <main class="container">
    <div class="card">
      <div class="form-row" style="justify-content: space-between; margin-bottom: 6px">
        <h2 style="margin: 0">📊 班级看板 <span class="chip" style="margin-left: 6px">教师端</span></h2>
        <div class="form-row">
          <select v-model="assignmentFilter" class="select" style="width: 240px" @change="load">
            <option :value="null">全部提交</option>
            <option v-for="a in assignments" :key="a.id" :value="a.id">
              仅看作业 #{{ a.id }} · {{ a.title }}
            </option>
          </select>
          <button class="btn btn-sm btn-ghost" @click="load">↻ 刷新</button>
        </div>
      </div>
      <p class="drop-hint">全班提交的聚合分析 —— 这是把代码单聊丢给大模型得不到的「数据层」价值;按作业筛选保证统计口径一致</p>

      <div v-if="loading" class="empty-state"><div class="big">⏳</div>加载中…</div>
      <div v-else-if="error" class="alert-error">{{ error }}</div>

      <template v-else-if="stats && stats.total">
        <div v-if="stats.truncated" class="alert-error" style="margin-bottom: 12px">
          统计范围仅覆盖最近 {{ stats.counted }} 条(库中共 {{ stats.total_in_db }} 条),超限部分未计入
        </div>
        <!-- 概览 -->
        <div class="stat-row">
          <div class="stat-box"><div class="stat-num">{{ stats.total }}</div><div class="stat-label">提交总数</div></div>
          <div class="stat-box"><div class="stat-num">{{ stats.students_count }}</div><div class="stat-label">学生人数</div></div>
          <div class="stat-box"><div class="stat-num" :style="{ color: scoreColor(stats.avg_overall) }">{{ stats.avg_overall }}</div><div class="stat-label">平均分</div></div>
        </div>

        <div class="review-layout">
          <!-- 分数分布 -->
          <div class="card">
            <h3 class="card-title">分数分布</h3>
            <div v-for="d in stats.distribution" :key="d.label" class="dist-row">
              <span class="dim-name">{{ d.label }}</span>
              <div class="dim-bar">
                <div class="dim-fill" :style="{ width: (d.count / maxDist) * 100 + '%' }" />
              </div>
              <span class="dim-score" style="color: var(--muted)">{{ d.count }} 份</span>
            </div>
          </div>
          <!-- 维度均分 -->
          <div class="card">
            <h3 class="card-title">五维均分</h3>
            <DimBars :dimensions="stats.dim_averages" />
          </div>
        </div>

        <div class="card" style="margin-top: 18px">
          <h3 class="card-title">高频共性问题(教学重点)</h3>
          <p v-if="!stats.top_flags.length && !stats.issue_types.length" class="drop-hint">
            暂未发现明显共性问题 ✓
          </p>
          <div v-for="f in stats.top_flags" :key="f.label" class="dist-row">
            <span class="dim-name" style="min-width: 150px">{{ f.label }}</span>
            <div class="dim-bar">
              <div class="dim-fill" :style="{ width: f.pct + '%', background: '#e5484d' }" />
            </div>
            <span class="dim-score" style="color: var(--high); min-width: 70px">{{ f.pct }}%</span>
          </div>
          <div v-if="stats.issue_types.length" style="margin-top: 12px">
            <label class="label">评审问题类型分布</label>
            <span v-for="t in stats.issue_types" :key="t.type" class="chip" :class="'type-' + t.type"
              style="margin: 0 8px 8px 0">{{ t.label }} · {{ t.count }}</span>
          </div>
        </div>

        <!-- 评测证据链 -->
        <div class="card" style="margin-top: 18px">
          <h3 class="card-title">🧪 评测证据链(平台分 vs 人工分)</h3>
          <p class="drop-hint" style="margin: 0 0 14px">
            三步:① 导出对照表 → 老师/助教填人工分(建议第三方盲打,不看不看平台分)→ ② 回填本页 → ③ 一键补跑"无执行证据对照"(同一代码不注入执行结果)。
            若证据锚定组更接近人工分,即用数据证明核心主张。
          </p>
          <div class="form-row" style="margin-bottom: 14px">
            <a class="btn btn-primary btn-sm" :href="api.exportCsvUrl" download>① 导出对照表(CSV)</a>
            <button class="btn btn-ghost btn-sm" :disabled="evalBusy" @click="csvInput.click()">② 导入人工分</button>
            <input ref="csvInput" type="file" accept=".csv" hidden @change="importCsv" />
            <button class="btn btn-primary btn-sm" :disabled="evalBusy" @click="runAb">
              {{ evalBusy ? '对照运行中…' : '③ 运行无执行证据对照' }}
            </button>
          </div>
          <div v-if="evalMsg" class="drop-hint" style="margin-bottom: 12px">{{ evalMsg }}</div>
          <div v-if="evalSummary" class="eval-grid">
            <div class="eval-box" :class="evalSummary.anchored.n ? '' : 'eval-dim'">
              <div class="eval-tag">证据锚定组(注入真机执行证据)vs 人工分</div>
              <div class="eval-metric">{{ fmtC(evalSummary.anchored) }}</div>
            </div>
            <div class="eval-box" :class="evalSummary.blind.n ? '' : 'eval-dim'">
              <div class="eval-tag">无执行证据组(同代码 + 静态规则,不注入执行结果)vs 人工分</div>
              <div class="eval-metric">{{ fmtC(evalSummary.blind) }}</div>
            </div>
          </div>
          <div v-if="evalSummary.paired && evalSummary.paired.n" class="rubric-line" style="margin-top: 12px">
            配对比较(n={{ evalSummary.paired.n }}):锚定 MAE {{ evalSummary.paired.anchored_mae }} vs
            无执行证据 MAE {{ evalSummary.paired.blind_mae }},差值 {{ evalSummary.paired.delta_mae }}
            (负值 = 证据锚定组更接近人工分);逐份对比:锚定更近 {{ evalSummary.paired.anchored_closer }} /
            无证据更近 {{ evalSummary.paired.blind_closer }} / 持平 {{ evalSummary.paired.ties }}
          </div>
          <div v-if="evalSummary" class="rubric-line" style="margin-top: 8px">
            {{ evalSummary.verdict }}<template v-if="evalSummary.graders && evalSummary.graders.length">
              · 评分人:{{ evalSummary.graders.join('、') }}</template>
            · {{ evalSummary.method }}
          </div>
        </div>

        <!-- 学生汇总 -->
        <div class="card" style="margin-top: 18px">
          <h3 class="card-title">学生汇总</h3>
          <table class="table">
            <thead>
              <tr><th>学生</th><th>提交次数</th><th>平均分</th><th>最高分</th><th>最新提交</th></tr>
            </thead>
            <tbody>
              <tr v-for="s in stats.students" :key="s.student" @click="router.push(`/report/${s.last.id}`)">
                <td style="font-weight: 700">{{ s.student }}</td>
                <td>{{ s.submissions }}</td>
                <td class="score-cell" :style="{ color: scoreColor(s.avg) }">{{ s.avg }}</td>
                <td class="score-cell" style="color: #22a06b">{{ s.best }}</td>
                <td>
                  <RouterLink :to="`/report/${s.last.id}`" style="color: var(--primary); font-weight: 700">
                    #{{ s.last.id }} · {{ s.last.overall }} 分
                  </RouterLink>
                  <span style="color: var(--muted); font-size: 12px; margin-left: 8px">{{ s.last.title || '未命名' }}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </template>

      <div v-else class="empty-state">
        <div class="big">📊</div>
        <p>还没有提交数据 —— 先去<a href="/" style="color: var(--primary); font-weight: 700">收几份作业</a>,看板会自动聚合</p>
      </div>
    </div>
  </main>
</template>
