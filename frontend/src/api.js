async function request(path, options = {}) {
  let resp
  try {
    resp = await fetch(path, options)
  } catch (err) {
    throw new Error('无法连接服务器,请确认后端已启动')
  }
  if (!resp.ok) {
    let msg = `请求失败 (HTTP ${resp.status})`
    try {
      const body = await resp.json()
      if (body.detail) {
        msg = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
      }
    } catch {
      /* 非 JSON 响应,保留默认消息 */
    }
    throw new Error(msg)
  }
  return resp.json()
}

export const api = {
  health: () => request('/api/health'),
  review: (payload) =>
    request('/api/review', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  listReviews: () => request('/api/reviews'),
  getReview: (id) => request(`/api/reviews/${id}`),
  deleteReview: (id) => request(`/api/reviews/${id}`, { method: 'DELETE' }),
  getSimilar: (id) => request(`/api/reviews/${id}/similar`),
  getGrowth: (id) => request(`/api/reviews/${id}/growth`),
  secondOpinion: (id) => request(`/api/reviews/${id}/second-opinion`, { method: 'POST' }),
  coach: (id, issueIndex) =>
    request(`/api/reviews/${id}/coach`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ issue_index: issueIndex }),
    }),
  classStats: (assignmentId = null) =>
    request(`/api/stats/class${assignmentId ? `?assignment_id=${assignmentId}` : ''}`),
  evalImport: (rows) =>
    request('/api/eval/import', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ rows }),
    }),
  evalAbRun: (limit = 20) =>
    request('/api/eval/ab-run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ limit }),
    }),
  evalSummary: () => request('/api/eval/summary'),
  listAssignments: () => request('/api/assignments'),
  submitFeedback: (payload) =>
    request('/api/feedback', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  exportFeedbackUrl: '/api/feedback/export.csv',
  aiUsage: () => request('/api/ai-usage'),
  aiCallDetail: (id) => request(`/api/ai-calls/${id}`),
  createAssignment: (payload) =>
    request('/api/assignments', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  deleteAssignment: (id) => request(`/api/assignments/${id}`, { method: 'DELETE' }),
  exportCsvUrl: '/api/export/human-compare.csv',
}
