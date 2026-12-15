// API-слой: живой бэкенд с откатом на демо-данные, если API недоступен.
import { mockQuestions, mockRegions, mockStats } from './data'

const API = '/api'
const TIMEOUT_MS = 12000

function tgInitData() {
  return window.Telegram?.WebApp?.initData || ''
}

// fetch без таймаута в WebView может висеть минутами: экран «Загрузка...» так и не сменится.
async function fetchWithTimeout(url, opts) {
  const ctrl = new AbortController()
  const t = setTimeout(() => ctrl.abort(), TIMEOUT_MS)
  try {
    return await fetch(url, { ...opts, signal: ctrl.signal })
  } finally {
    clearTimeout(t)
  }
}

async function req(path, opts = {}) {
  const res = await fetchWithTimeout(API + path, {
    ...opts,
    headers: {
      'Content-Type': 'application/json',
      'X-Telegram-Init': tgInitData(),
      ...(opts.headers || {}),
    },
  })
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

export const demo = () => ({
  questions: mockQuestions,
  regions: mockRegions,
  stats: mockStats,
  live: false,
})

export async function loadAll() {
  try {
    const [questions, regions, stats] = await Promise.all([
      req('/questions'),
      req('/regions'),
      req('/stats'),
    ])
    return { questions, regions, stats, live: true }
  } catch (e) {
    console.warn('API недоступен, демо-данные:', e.message)
    return demo()
  }
}

export async function saveQuestion(q) {
  const exists = q._isNew ? null : q.id
  const path = exists ? `/questions/${encodeURIComponent(q.id)}` : '/questions'
  const method = exists ? 'PUT' : 'POST'
  return req(path, { method, body: JSON.stringify(q) })
}

export async function deleteQuestion(id) {
  return req(`/questions/${encodeURIComponent(id)}`, { method: 'DELETE' })
}

export async function whoami() {
  try {
    return await req('/me')
  } catch {
    return { role: 'guest' }
  }
}

export async function askOrganizer(text) {
  return req('/ask', { method: 'POST', body: JSON.stringify({ text }) })
}
