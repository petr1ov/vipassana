import React, { useState } from 'react'

export function KnowledgeView({ questions, regions }) {
  const [region, setRegion] = useState('all')
  const [category, setCategory] = useState('all')
  const [search, setSearch] = useState('')
  const [selectedQuestion, setSelectedQuestion] = useState(null)

  const categories = [...new Set(questions.map(q => q.category))]
  const regionOptions = ['all', ...regions.regions.map(r => r.slug)]

  const filteredQuestions = questions.filter(q => {
    const matchRegion = region === 'all' || q.region === region || q.region === 'all'
    const matchCategory = category === 'all' || q.category === category
    const matchSearch = !search || q.question.toLowerCase().includes(search.toLowerCase()) || 
                        q.answer.toLowerCase().includes(search.toLowerCase())
    return matchRegion && matchCategory && matchSearch
  })

  if (selectedQuestion) {
    return (
      <div className="knowledge-view">
        <button className="back-btn" onClick={() => setSelectedQuestion(null)}>← Назад</button>
        <div className="question-detail">
          <div className="question-header">
            <span className={`badge ${selectedQuestion.approval}`}>
              {selectedQuestion.approval === 'official' ? '✅ Официальный' : 
               selectedQuestion.approval === 'needs_approval' ? '⚠️ На согласовании' : '❓ Без ответа'}
            </span>
            <span className="category">{selectedQuestion.category.replace('_', ' ')}</span>
            {selectedQuestion.region !== 'all' && (
              <span className="region-badge">{selectedQuestion.region}</span>
            )}
          </div>
          <h2>{selectedQuestion.question}</h2>
          <div className="answer-full">{selectedQuestion.answer}</div>
          {selectedQuestion.source && (
            <p className="source">📎 Источник: <a href={selectedQuestion.source} target="_blank" rel="noopener">{selectedQuestion.source}</a></p>
          )}
          <p className="updated">Обновлено: {selectedQuestion.updated}</p>
        </div>
      </div>
    )
  }

  return (
    <div className="knowledge-view">
      <div className="filters">
        <input
          type="text"
          placeholder="Поиск..."
          value={search}
          onChange={e => setSearch(e.target.value)}
          className="search-input"
        />
        <select value={region} onChange={e => setRegion(e.target.value)} className="filter-select">
          <option value="all">Все регионы</option>
          {regionOptions.filter(r => r !== 'all').map(r => (
            <option key={r} value={r}>{regions.regions.find(reg => reg.slug === r)?.name || r}</option>
          ))}
        </select>
        <select value={category} onChange={e => setCategory(e.target.value)} className="filter-select">
          <option value="all">Все категории</option>
          {categories.map(c => (
            <option key={c} value={c}>{c.replace('_', ' ')}</option>
          ))}
        </select>
      </div>

      <div className="questions-list">
        {filteredQuestions.map(q => (
          <div key={q.id} className="question-card" onClick={() => setSelectedQuestion(q)}>
            <div className="question-header">
              <span className={`badge ${q.approval}`}>
                {q.approval === 'official' ? '✅' : q.approval === 'needs_approval' ? '⚠️' : '❓'}
              </span>
              <span className="category">{q.category.replace('_', ' ')}</span>
            </div>
            <p className="question-text">{q.question}</p>
            <p className="answer-preview">{q.answer.substring(0, 120)}...</p>
          </div>
        ))}
        {filteredQuestions.length === 0 && (
          <div className="empty-state">Ничего не найдено</div>
        )}
      </div>
    </div>
  )
}
