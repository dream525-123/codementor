<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api'

const assignments = ref([])
const loading = ref(true)
const error = ref('')

const title = ref('')
const note = ref('')
const tests = ref([])
const creating = ref(false)

function addTest() {
  tests.value.push({ stdin: '', expected: '' })
}
function removeTest(i) {
  tests.value.splice(i, 1)
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    assignments.value = await api.listAssignments()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

async function create() {
  if (!title.value.trim() || creating.value) return
  creating.value = true
  error.value = ''
  try {
    await api.createAssignment({
      title: title.value.trim(),
      note: note.value || null,
      tests: tests.value.filter((t) => t.stdin.trim() || t.expected.trim()),
    })
    title.value = ''
    note.value = ''
    tests.value = []
    await load()
  } catch (err) {
    error.value = err.message
  } finally {
    creating.value = false
  }
}

async function remove(a) {
  if (!confirm(`确定删除作业「${a.title}」吗?\n已关联的 ${a.submissions} 份提交会解除关联(记录保留)。`)) return
  try {
    await api.deleteAssignment(a.id)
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
      <h2 style="margin: 0 0 6px">📋 作业管理 <span class="chip" style="margin-left: 6px">教师端</span></h2>
      <p class="drop-hint">
        教师创建作业并预置测试用例 → 学生针对作业提交 → 用例不可由学生修改。
        这是真机测试公信力、查重可比性与班级看板统计口径的共同基础。
      </p>

      <div v-if="error" class="alert-error">{{ error }}</div>

      <!-- 新建作业 -->
      <div style="border: 1px dashed var(--border); border-radius: 11px; padding: 14px 16px; margin: 14px 0">
        <label class="label">新建作业</label>
        <div class="form-row" style="margin-bottom: 10px">
          <div class="grow">
            <input v-model="title" class="input" placeholder="作业名称,如:第 3 次作业 · 成绩统计" />
          </div>
        </div>
        <textarea v-model="note" class="textarea" style="min-height: 60px; margin-bottom: 10px"
          placeholder="作业要求(可选):将作为评审上下文自动注入,如「实现成绩统计,从 stdin 读入,输出平均分」" />
        <div class="form-row" style="justify-content: space-between; margin-bottom: 8px">
          <label class="label" style="margin: 0">预置测试用例(仅 Python,建议 2-4 个,含边界情况)</label>
          <button class="btn btn-sm btn-ghost" @click="addTest">+ 添加用例</button>
        </div>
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
        <button class="btn btn-primary" style="margin-top: 12px" :disabled="!title.trim() || creating" @click="create">
          {{ creating ? '创建中…' : '✚ 创建作业' }}
        </button>
      </div>

      <!-- 作业列表 -->
      <div v-if="loading" class="empty-state"><div class="big">⏳</div>加载中…</div>
      <table v-else-if="assignments.length" class="table">
        <thead>
          <tr><th>#</th><th>作业名称</th><th>预置用例</th><th>已收提交</th><th>创建时间</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="a in assignments" :key="a.id">
            <td>{{ a.id }}</td>
            <td>
              <b>{{ a.title }}</b>
              <div v-if="a.note" class="drop-hint" style="max-width: 420px">{{ a.note }}</div>
            </td>
            <td>{{ a.test_count }} 个</td>
            <td>{{ a.submissions }} 份</td>
            <td style="color: var(--muted); font-size: 13px">{{ a.created_at.replace('T', ' ') }}</td>
            <td><button class="btn btn-sm btn-danger-ghost" @click="remove(a)">删除</button></td>
          </tr>
        </tbody>
      </table>
      <div v-else class="empty-state">
        <div class="big">📋</div>
        <p>还没有作业 —— 创建第一个作业,让学生针对它提交</p>
      </div>
    </div>
  </main>
</template>
