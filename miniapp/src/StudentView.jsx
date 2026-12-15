import React, { useState } from 'react'
import { askOrganizer } from './api'

export function StudentView({ user, questions, regions }) {
  const [region, setRegion] = useState('all')
  const [search, setSearch] = useState('')
  const [myCourses, setMyCourses] = useState([])
  const [askText, setAskText] = useState('')
  const [askMsg, setAskMsg] = useState('')
  const [asking, setAsking] = useState(false)

  const sendAsk = async () => {
    if (!askText.trim()) return
    setAsking(true)
    try {
      const r = await askOrganizer(askText)
      setAskMsg(r.message || 'Вопрос передан.')
      setAskText('')
    } catch (e) {
      setAskMsg('Не удалось отправить: ' + e.message)
    } finally {
      setAsking(false)
      setTimeout(() => setAskMsg(''), 4000)
    }
  }

  const filteredQuestions = questions.filter(q => {
    const matchRegion = region === 'all' || q.region === region || q.region === 'all'
    const matchSearch = !search || q.question.toLowerCase().includes(search.toLowerCase()) || 
                        q.answer.toLowerCase().includes(search.toLowerCase())
    return matchRegion && matchSearch
  })

  const regionOptions = ['all', ...regions.regions.map(r => r.slug)]

  return (
    <div className="student-view">
      <section className="section">
        <h2>Привет, {user?.first_name || 'Студент'} 🙏</h2>
        <p className="subtitle">Твой личный кабинет по Випассане</p>
      </section>

      <section className="section">
        <h3>📅 Мои курсы</h3>
        {myCourses.length === 0 ? (
          <div className="empty-state">
            <p>Пока нет запланированных курсов</p>
            <button className="btn-primary" onClick={() => setSearch('регистрация')}>
              Зарегистрироваться
            </button>
          </div>
        ) : (
          <div className="course-list">
            {myCourses.map(c => (
              <div key={c.id} className="course-card">
                <span className="course-date">{c.dates}</span>
                <span className="course-city">{c.city}</span>
                <span className="course-status">{c.status}</span>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="section">
        <div className="search-bar">
          <input
            type="text"
            placeholder="Поиск по базе знаний..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="search-input"
          />
          <select value={region} onChange={e => setRegion(e.target.value)} className="region-select">
            <option value="all">Все регионы</option>
            {regions.regions.map(r => (
              <option key={r.slug} value={r.slug}>{r.name}</option>
            ))}
          </select>
        </div>

        <div className="questions-list">
          {filteredQuestions.slice(0, 5).map(q => (
            <div key={q.id} className="question-card">
              <div className="question-header">
                <span className={`badge ${q.approval}`}>
                  {q.approval === 'official' ? '✅ Официальный' : 
                   q.approval === 'needs_approval' ? '⚠️ На согласовании' : '❓ Без ответа'}
                </span>
                <span className="category">{q.category.replace('_', ' ')}</span>
              </div>
              <p className="question-text">{q.question}</p>
              <p className="answer-text">{q.answer.substring(0, 150)}...</p>
            </div>
          ))}
          {filteredQuestions.length > 5 && (
            <button className="btn-secondary" onClick={() => {}}>
              Показать ещё ({filteredQuestions.length - 5})
            </button>
          )}
        </div>
      </section>

      <section className="section">
        <h3>✉️ Спросить организатора</h3>
        <p className="subtitle">Нет ответа в базе? Напишите — передадим организатору.</p>
        <textarea
          className="ask-input"
          rows={3}
          placeholder="Ваш вопрос..."
          value={askText}
          onChange={e => setAskText(e.target.value)}
        />
        <button className="btn-primary" onClick={sendAsk} disabled={asking || !askText.trim()}>
          {asking ? 'Отправляю...' : 'Отправить вопрос'}
        </button>
        {askMsg && <p className="ask-msg">{askMsg}</p>}
      </section>

      <section className="section">
        <h3>📍 Региональная информация</h3>
        <div className="region-cards">
          {regions.regions.map(r => (
            <div key={r.slug} className="region-card">
              <h4>{r.name}</h4>
              {r.courses?.dates && <p className="course-hl">{r.courses.dates}</p>}
              {r.courses?.note && <p className="note">{r.courses.note}</p>}

              {r.courses?.schedule?.length > 0 && (
                <div className="schedule">
                  <p className="schedule-title">📅 Расписание</p>
                  {r.courses.schedule.map((s, i) => (
                    <div key={i} className="schedule-row">
                      <span className="sched-date">{s.date}</span>
                      <span className={`sched-type ${s.type.includes('10') ? 'main' : ''}`}>{s.type}</span>
                      <span className="sched-for">{s.for}</span>
                    </div>
                  ))}
                </div>
              )}

              {r.venue && (
                <div className="venue">
                  <p>🏡 {r.venue.name}</p>
                  <p className="note">{r.venue.location} — {r.venue.distance}</p>
                  {r.venue.note && <p className="note">{r.venue.note}</p>}
                </div>
              )}

              {r.courses?.registration_url && (
                <a href={r.courses.registration_url} target="_blank" rel="noopener" className="btn-link">
                  📝 Регистрация на курс
                </a>
              )}
              {r.courses?.registration_note && <p className="note">{r.courses.registration_note}</p>}

              {r.community?.vk && (
                <a href={r.community.vk} target="_blank" rel="noopener" className="btn-link">
                  💬 Группа ВКонтакте {r.community.followers ? `(${r.community.followers.toLocaleString('ru')})` : ''}
                </a>
              )}

              {r.contacts && (
                <div className="contacts">
                  <p className="schedule-title">👤 Организаторы</p>
                  {r.contacts.organizer_1 && <p className="note">{r.contacts.organizer_1}</p>}
                  {r.contacts.organizer_2 && <p className="note">{r.contacts.organizer_2}</p>}
                  {r.contacts.course_phone && <p className="note">Телефон курса: {r.contacts.course_phone}</p>}
                  {r.contacts.course_phone_note && <p className="note tiny">{r.contacts.course_phone_note}</p>}
                  {r.contacts.email && <p className="note">✉️ {r.contacts.email}</p>}
                  {r.contacts.note && <p className="note tiny">⚠️ {r.contacts.note}</p>}
                </div>
              )}

              {r.old_students?.group_meditation && (
                <div className="old-students">
                  <p className="schedule-title">🧘 Групповая медитация</p>
                  <p className="note">
                    {r.old_students.group_meditation.weekday}, {r.old_students.group_meditation.time}
                  </p>
                  <p className="note">{r.old_students.group_meditation.address}</p>
                  <p className="note tiny">{r.old_students.group_meditation.note}</p>
                </div>
              )}
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
