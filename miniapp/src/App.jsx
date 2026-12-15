import React, { useState, useEffect } from 'react'
import { loadAll, whoami, demo } from './api'
import { StudentView } from './StudentView'
import { AdminView } from './AdminView'
import { KnowledgeView } from './KnowledgeView'

export default function App() {
  const [view, setView] = useState('student')
  const [user, setUser] = useState(null)
  const [role, setRole] = useState('guest')
  const [tg, setTg] = useState(null)
  const [data, setData] = useState(null)
  const [live, setLive] = useState(false)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let alive = true
    // Страховка: что бы ни случилось с сетью или SDK, экран «Загрузка...» не должен висеть вечно.
    const guard = setTimeout(() => {
      if (alive) {
        setData(d => d || demo())
        setLive(false)
        setLoading(false)
      }
    }, 12000)

    const webApp = window.Telegram?.WebApp
    if (!webApp) {
      // открыто в браузере — админка доступна только внутри Telegram
      setTg({ themeParams: {}, expand() {}, ready() {} })
      setLoading(false)
      loadAll().then(d => { if (alive) { setData(d); setLive(d.live); } })
      clearTimeout(guard)
      return
    }
    webApp.ready()
    webApp.expand()
    setTg(webApp)
    setUser(webApp.initDataUnsafe?.user || null)
    whoami().then(w => { if (alive) setRole(w.role || 'guest') })
    loadAll().then(d => {
      if (!alive) return
      clearTimeout(guard)
      setData(d)
      setLive(d.live)
      setLoading(false)
    })
    return () => { alive = false; clearTimeout(guard) }
  }, [])

  if (loading || !data) {
    return (
      <div className="loading-screen">
        <div className="spinner"></div>
        <p>Загрузка...</p>
      </div>
    )
  }

  // ВРЕМЕННО: админка открыта всем для тестов
  const isAdmin = true

  return (
    <div className="app">
      <header className="header">
        <h1>Випассана</h1>
        <div className="user-info">
          {user ? <span className="user-name">{user.first_name}</span>
                : <span className="user-name">гость</span>}
          {!live && <span className="demo-tag">демо</span>}
        </div>
      </header>

      <nav className="tabs">
        <button className={view === 'student' ? 'active' : ''} onClick={() => setView('student')}>
          🙏 Кабинет
        </button>
        <button className={view === 'knowledge' ? 'active' : ''} onClick={() => setView('knowledge')}>
          📚 База знаний
        </button>
        {isAdmin && (
          <button className={view === 'admin' ? 'active' : ''} onClick={() => setView('admin')}>
            ⚙️ Админка
          </button>
        )}
      </nav>

      <main className="content">
        {view === 'student' && (
          <StudentView user={user} questions={data.questions} regions={data.regions} />
        )}
        {view === 'knowledge' && (
          <KnowledgeView questions={data.questions} regions={data.regions} />
        )}
        {view === 'admin' && isAdmin && (
          <AdminView
            questions={data.questions}
            regions={data.regions}
            stats={data.stats}
            onReload={() => loadAll().then(d => setData(d))}
          />
        )}
      </main>
    </div>
  )
}
