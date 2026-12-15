import React, { useState } from 'react'
import { saveQuestion, deleteQuestion } from './api'

export function AdminView({ questions, regions, stats, onReload }) {
  const [tab, setTab] = useState('questions')
  const [editingId, setEditingId] = useState(null)
  const [formData, setFormData] = useState(null)
  const [search, setSearch] = useState('')
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState('')

  const categories = [...new Set(questions.map(q => q.category))]
  const regionOptions = ['all', ...regions.regions.map(r => r.slug)]

  const flash = (t) => { setMsg(t); setTimeout(() => setMsg(''), 2500) }

  const handleEdit = (q) => {
    setEditingId(q.id)
    setFormData({ ...q, _isNew: false })
  }

  const handleNew = () => {
    setEditingId(null)
    setFormData({
      _isNew: true,
      id: '',
      region: 'all',
      category: categories[0] || 'A_новичкам',
      question: '',
      answer: '',
      source: '',
      approval: 'none',
      needs_organizer: false,
      updated: new Date().toISOString().slice(0, 10),
    })
  }

  const handleSave = async () => {
    if (!formData.question.trim()) { flash('Введите вопрос'); return }
    setBusy(true)
    try {
      await saveQuestion(formData)
      flash(editingId ? 'Сохранено' : 'Добавлено')
      setFormData(null)
      setEditingId(null)
      onReload()
    } catch (e) {
      flash('Ошибка: ' + e.message)
    } finally {
      setBusy(false)
    }
  }

  const handleDelete = async (id) => {
    if (!window.confirm(`Удалить вопрос ${id}?`)) return
    setBusy(true)
    try {
      await deleteQuestion(id)
      flash('Удалено')
      onReload()
    } catch (e) {
      flash('Ошибка: ' + e.message)
    } finally {
      setBusy(false)
    }
  }

  const filtered = questions.filter(q =>
    !search || q.question.toLowerCase().includes(search.toLowerCase())
  )

  const badge = (a) => a === 'official' ? '✅' : a === 'needs_approval' ? '⚠️' : '❓'

  return (
    <div className="admin-view">
      <div className="admin-tabs">
        <button className={tab === 'questions' ? 'active' : ''} onClick={() => setTab('questions')}>Вопросы</button>
        <button className={tab === 'regions' ? 'active' : ''} onClick={() => setTab('regions')}>Регионы</button>
        <button className={tab === 'stats' ? 'active' : ''} onClick={() => setTab('stats')}>Статистика</button>
      </div>

      {msg && <div className="flash">{msg}</div>}

      {tab === 'questions' && !formData && (
        <>
          <div className="admin-header">
            <input className="search-input" placeholder="Поиск..." value={search} onChange={e => setSearch(e.target.value)} />
            <button className="btn-primary" onClick={handleNew}>+ Новый</button>
          </div>
          <div className="table-container">
            <table>
              <thead><tr><th>ID</th><th>Вопрос</th><th>Категория</th><th>Статус</th><th></th></tr></thead>
              <tbody>
                {filtered.map(q => (
                  <tr key={q.id}>
                    <td>{q.id}</td>
                    <td className="question-cell">{q.question}</td>
                    <td>{q.category.replace(/_/g, ' ')}</td>
                    <td>{badge(q.approval)}</td>
                    <td>
                      <button className="btn-icon" onClick={() => handleEdit(q)} disabled={busy}>✏️</button>
                      <button className="btn-icon danger" onClick={() => handleDelete(q.id)} disabled={busy}>🗑️</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {formData && (
        <div className="modal">
          <h3>{editingId ? `Редактировать ${editingId}` : 'Новый вопрос'}</h3>
          <div className="form-group">
            <label>Вопрос</label>
            <input value={formData.question} onChange={e => setFormData({ ...formData, question: e.target.value })} />
          </div>
          <div className="form-group">
            <label>Ответ</label>
            <textarea rows={5} value={formData.answer} onChange={e => setFormData({ ...formData, answer: e.target.value })} />
          </div>
          <div className="form-row">
            <div className="form-group">
              <label>Категория</label>
              <select value={formData.category} onChange={e => setFormData({ ...formData, category: e.target.value })}>
                {categories.map(c => <option key={c} value={c}>{c.replace(/_/g, ' ')}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label>Регион</label>
              <select value={formData.region} onChange={e => setFormData({ ...formData, region: e.target.value })}>
                <option value="all">Все</option>
                {regionOptions.filter(r => r !== 'all').map(r => (
                  <option key={r} value={r}>{regions.regions.find(x => x.slug === r)?.name || r}</option>
                ))}
              </select>
            </div>
          </div>
          <div className="form-group">
            <label>Источник (URL)</label>
            <input value={formData.source || ''} onChange={e => setFormData({ ...formData, source: e.target.value })} />
          </div>
          <div className="form-row">
            <div className="form-group">
              <label>Статус</label>
              <select value={formData.approval} onChange={e => setFormData({ ...formData, approval: e.target.value })}>
                <option value="official">Официальный</option>
                <option value="needs_approval">На согласовании</option>
                <option value="none">Черновик</option>
              </select>
            </div>
            <div className="form-group checkbox">
              <label>
                <input type="checkbox" checked={!!formData.needs_organizer}
                       onChange={e => setFormData({ ...formData, needs_organizer: e.target.checked })} />
                Передавать организатору
              </label>
            </div>
          </div>
          <div className="modal-actions">
            <button className="btn-secondary" onClick={() => { setFormData(null); setEditingId(null) }}>Отмена</button>
            <button className="btn-primary" onClick={handleSave} disabled={busy}>{busy ? '...' : 'Сохранить'}</button>
          </div>
        </div>
      )}

      {tab === 'regions' && (
        <div className="region-cards-admin">
          {regions.regions.map(r => (
            <div key={r.slug} className="region-card-admin">
              <h4>{r.name}</h4>
              <p>Курс: {r.courses?.dates || '—'}</p>
              <p>{r.courses?.note || ''}</p>
              {r.community?.telegram && <p>Чат: {r.community.telegram}</p>}
              {r.organizer_contact?.note && <p>Организатор: {r.organizer_contact.note}</p>}
            </div>
          ))}
        </div>
      )}

      {tab === 'stats' && (
        <>
          <div className="stats-grid">
            <div className="stat-card"><h3>Всего</h3><p>{stats.totalQuestions}</p></div>
            <div className="stat-card"><h3>Официальных</h3><p>{stats.byApproval.official}</p></div>
            <div className="stat-card"><h3>На согласовании</h3><p>{stats.byApproval.needs_approval}</p></div>
            <div className="stat-card"><h3>Черновики</h3><p>{stats.byApproval.none}</p></div>
          </div>
          <h3>По категориям</h3>
          <div className="stats-list">
            {Object.entries(stats.byCategory).map(([c, n]) => (
              <div key={c} className="stat-row"><span>{c.replace(/_/g, ' ')}</span><span>{n}</span></div>
            ))}
          </div>
          <h3>Последние обновления</h3>
          <div className="stats-list">
            {(stats.recentUpdates || []).map(u => (
              <div key={u.id} className="stat-row"><span>{badge(u.approval)} {u.question}</span><span>{u.date}</span></div>
            ))}
          </div>
        </>
      )}
    </div>
  )
}
