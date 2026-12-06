<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'

const router = useRouter()

const code = ref('')
const title = ref('')
const filename = ref('')
const student = ref('')
const note = ref('')
const blind = ref(false)
const submitting = ref(false)
const error = ref('')
const dropOver = ref(false)
const fileInput = ref(null)

// 作业关联 + 真机测试用例编辑器
const assignments = ref([])
const assignmentId = ref(null)
const tests = ref([])

const currentAssignment = computed(() =>
  assignments.value.find((a) => a.id === assignmentId.value) || null
)
const hasPresetTests = computed(() => (currentAssignment.value?.tests?.length || 0) > 0)

onMounted(async () => {
  try {
    assignments.value = await api.listAssignments()
  } catch {
    assignments.value = []
  }
})

function onAssignmentChange() {
  const a = currentAssignment.value
  if (a) {
    title.value = a.title
    note.value = a.note || ''
  }
}

function addTest() {
  tests.value.push({ stdin: '', expected: '' })
}
function removeTest(i) {
  tests.value.splice(i, 1)
}

const STATUS_STEPS = [
  '正在解析代码结构…',
  '静态分析:复杂度 / 注释 / 规范检查…',
  '真机沙箱运行测试用例…',
  'AI 助教正在逐行审阅…',
  '正在生成评审报告…',
]
const statusIdx = ref(0)
let statusTimer = null

const SAMPLES = {
  bug: {
    label: '① 边界 bug 版(配合作业用例:第 2 例失败)',
    code: `n = int(input())
scores = [int(x) for x in input().split()]
print(sum(scores) / n)
print("最高分:", max(scores[1:]))
`,
    student: '张三', useAssignment: true, filename: 'avg_bug.py',
  },
  same: {
    label: '② 雷同代码版(选同一作业提交,查重秒出命中)',
    code: `n = int(input())
scores = [int(x) for x in input().split()]
print(sum(scores) / n)
print("最高分:", max(scores))
`,
    student: '李四', useAssignment: true, filename: 'avg.py',
  },
  security: {
    label: '③ 安全反例(eval / 裸 except / 硬编码密码)',
    code: `import os
import sys

PASSWORD = "whu2026"

def load_records(path, cache=[]):
    try:
        with open(path) as f:
            data = eval(f.read())   # 解析JSON
            cache.extend(data)
            return cache
    except:
        print("读取失败")
        return None

def main():
    # TODO: 支持命令行参数
    records = load_records(sys.argv[1])
    print(records)
    if records == None:
        return -1
    return 0

while True:
    cmd = input("> ")
    if cmd == "exit":
        break
    exec(cmd)
`,
    student: '张三', useAssignment: false, filename: 'unsafe.py',
  },
}

function loadSample(key) {
  const smp = SAMPLES[key]
  if (!smp) return
  code.value = smp.code
  filename.value = smp.filename
  student.value = smp.student
  if (smp.useAssignment && assignments.value.length) {
    assignmentId.value = assignments.value[0].id
    title.value = assignments.value[0].title
  } else {
    assignmentId.value = null
    if (!title.value) title.value = '成绩统计小程序'
  }
  if (!smp.useAssignment && !tests.value.length) {
    tests.value = [
      { stdin: '3\n70 80 90\n0\n', expected: '80.0\n最高分: 90' },
      { stdin: '2\n50 60\n0\n', expected: '55.0\n最高分: 60' },
    ]
  }
  if (smp.useAssignment) tests.value = []
}

// 学术诚信行为锚点:粘贴/输入统计
const pasteChars = ref(0)
let firstEditAt = null
function onCodePaste(e) {
  const t = e.clipboardData?.getData('text') || ''
  pasteChars.value += t.length
}
function onCodeInput() {
  if (!firstEditAt && code.value) firstEditAt = Date.now()
}

function clearAll() {
  code.value = ''
  title.value = ''
  filename.value = ''
  student.value = ''
  note.value = ''
  assignmentId.value = null
  tests.value = []
  pasteChars.value = 0
  firstEditAt = null
  error.value = ''
}

async function onFileChange(e) {
  const file = e.target.files?.[0]
  if (!file) return
  await readFile(file)
  e.target.value = ''
}

async function readFile(file) {
  if (file.size > 200_000) {
    error.value = '文件过大(>200KB),请粘贴核心代码'
    return
  }
  const text = await file.text()
  if (!title.value) title.value = file.name.replace(/\.[^.]+$/, '')
  filename.value = file.name
  code.value = text
  error.value = ''
}

function onDrop(e) {
  dropOver.value = false
  const file = e.dataTransfer?.files?.[0]
  if (file) readFile(file)
}

async function submit() {
  if (code.value.trim().length < 10 || submitting.value) return
  error.value = ''
  submitting.value = true
  statusIdx.value = 0
  statusTimer = setInterval(() => {
    statusIdx.value = (statusIdx.value + 1) % STATUS_STEPS.length
  }, 2000)
  try {
    const record = await api.review({
      code: code.value,
      filename: filename.value || null,
      title: title.value || null,
      student: student.value || null,
      note: note.value || null,
      assignment_id: assignmentId.value,
      blind: blind.value,
      input_meta: {
        paste_chars: pasteChars.value,
        type_chars: Math.max(0, code.value.length - pasteChars.value),
        edit_seconds: firstEditAt ? Math.round((Date.now() - firstEditAt) / 1000) : 0,
      },
      // 关联作业且教师已预置用例时,用例以教师预置为准(后端强制),前端不再自带
      tests: hasPresetTests.value
        ? []
        : tests.value.filter((t) => t.stdin.trim() || t.expected.trim()),
    })
    router.push(`/report/${record.id}`)
  } catch (err) {
    error.value = err.message
  } finally {
    submitting.value = false
    clearInterval(statusTimer)
  }
}

onUnmounted(() => clearInterval(statusTimer))
</script>

<template>
  <main class="container">
    <div class="hero">
      <h1>把代码交给 <span class="grad">AI 助教</span>,拿到有证据的评审报告</h1>
      <p>「证据锚定式评审」Evidence-Anchored Review:静态规则 + 真机执行 + Prompt 约束 + 平台重算,<br>
        让模型从"猜"落到"证据链"上 · 真实模型口径约 25 秒 · 离线演示模式秒出</p>
    </div>

    <div class="card">
      <div class="form-row" style="margin-bottom: 14px">
        <select v-model="assignmentId" class="select" style="width: 230px" @change="onAssignmentChange">
          <option :value="null">自由提交(不关联作业)</option>
          <option v-for="a in assignments" :key="a.id" :value="a.id">
            作业 #{{ a.id }} · {{ a.title }}({{ a.test_count }} 个预置用例)
          </option>
        </select>
        <div class="grow">
          <input v-model="title" class="input" placeholder="作业名称(可选),如:数据结构第3次作业" />
        </div>
        <div style="width: 160px">
          <input v-model="student" class="input" placeholder="提交人(用于查重/看板)" />
        </div>
        <button class="btn btn-ghost" @click="fileInput.click()">📄 上传文件</button>
        <select class="select" style="width: 230px" @change="loadSample($event.target.value); $event.target.value = ''">
          <option value="">🧪 载入示例(选一)</option>
          <option v-for="(smp, key) in SAMPLES" :key="key" :value="key">{{ smp.label }}</option>
        </select>
        <button class="btn btn-ghost" @click="clearAll">清空</button>
        <input ref="fileInput" type="file" hidden @change="onFileChange" />
      </div>

      <div class="code-area-wrap" :class="{ 'drop-over': dropOver }" @dragover.prevent="dropOver = true"
        @dragleave.prevent="dropOver = false" @drop.prevent="onDrop">
        <textarea
          v-model="code"
          class="textarea code-textarea"
          placeholder="在此粘贴学生代码,或拖拽源码文件到这里…"
          spellcheck="false"
          @paste="onCodePaste"
          @input="onCodeInput"
        />
        <span class="char-count">{{ code.length }} 字符</span>
      </div>
      <div class="drop-hint" style="margin-top: 6px">
        {{ filename ? `已选择文件:${filename}` : '提示:可直接拖拽 .py / .java / .cpp / .js 等源码文件进输入框;Python 支持真机测试,其他语言做风格扫描' }}
      </div>

      <!-- 关联作业的教师预置用例(只读展示) -->
      <div v-if="currentAssignment && hasPresetTests" style="margin-top: 16px">
        <div class="preset-banner">
          📋 已关联作业「{{ currentAssignment.title }}」— 提交时将自动运行教师预置的
          {{ currentAssignment.tests.length }} 个测试用例(不可修改,保证评分公信力)
        </div>
        <div v-for="(t, i) in currentAssignment.tests" :key="'p' + i" class="test-row preset-row">
          <div class="test-cell">
            <label class="label">预置用例 #{{ i + 1 }} · 输入</label>
            <pre class="io-pre">{{ t.stdin || '(无输入)' }}</pre>
          </div>
          <div class="test-cell">
            <label class="label">期望输出</label>
            <pre class="io-pre">{{ t.expected || '(空)' }}</pre>
          </div>
        </div>
      </div>

      <!-- 自带用例编辑器(无预置用例时) -->
      <div v-else style="margin-top: 16px">
        <div class="form-row" style="justify-content: space-between">
          <label class="label" style="margin: 0">🧪 真机测试用例(可选,仅 Python;每个用例限时 5 秒)</label>
          <button class="btn btn-sm btn-ghost" @click="addTest">+ 添加用例</button>
        </div>
        <p class="drop-hint" style="margin: 4px 0 10px">
          提示:正式使用请在「作业管理」中预置用例,保证测试公信力;此处自带用例适合自主练习
        </p>
        <div v-for="(t, i) in tests" :key="i" class="test-row">
          <div class="test-cell">
            <label class="label">输入(stdin)</label>
            <textarea v-model="t.stdin" class="textarea mini-textarea" spellcheck="false" placeholder="程序启动后一次性喂入" />
          </div>
          <div class="test-cell">
            <label class="label">期望输出</label>
            <textarea v-model="t.expected" class="textarea mini-textarea" spellcheck="false" placeholder="自动 trim 对比" />
          </div>
          <button class="btn btn-sm btn-danger-ghost test-del" @click="removeTest(i)">删除</button>
        </div>
      </div>

      <div style="margin-top: 14px">
        <label class="label">作业要求 / 补充说明(可选,帮助 AI 更准确地评审)</label>
        <textarea v-model="note" class="textarea" style="min-height: 70px"
          placeholder="例如:实现一个成绩统计程序,要求支持从文件读入、计算平均分;重点考察异常处理与边界条件" />
      </div>

      <div class="form-row" style="margin-top: 18px; align-items: center">
        <button class="btn btn-primary" style="flex: 1; padding: 14px" :disabled="code.trim().length < 10"
          @click="submit">
          🔍 开始 AI 评审
        </button>
      </div>
      <label class="drop-hint" style="display: flex; gap: 6px; align-items: center; margin-top: 10px; cursor: pointer">
        <input type="checkbox" v-model="blind" />
        无执行证据对照模式(评审刻意不注入真机执行结果,用于"证据锚定 vs 无执行证据"一致性对照实验)
      </label>

      <div v-if="error" class="alert-error">⚠️ {{ error }}</div>
    </div>

    <Teleport to="body">
      <div v-if="submitting" class="overlay">
        <div class="overlay-box">
          <div class="spinner" />
          <div class="overlay-title">评审进行中,请稍候</div>
          <div class="overlay-status">{{ STATUS_STEPS[statusIdx] }}</div>
        </div>
      </div>
    </Teleport>
  </main>
</template>
