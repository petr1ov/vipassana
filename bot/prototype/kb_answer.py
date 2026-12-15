#!/usr/bin/python3
"""Прототип поиска ответа по базе знаний Випассаны. Без LLM — чистый поиск по смыслу-словам."""
import json, re, sys
from pathlib import Path

KB = Path("/root/.hermes/projects/active/vipassana-digital-system/kb/questions.jsonl")

STOP = set("и в во на не что как это по для с со а или же ли бы ты вы я мы мне мой моя где когда почему сколько есть был была было чтобы ".split())

SYN = {
    "стоит": "стоимость", "цена": "стоимость", "платить": "стоимость", "деньги": "стоимость", "оплата": "стоимость",
    "регистрация": "зарегистрироваться", "записаться": "зарегистрироваться", "анкета": "зарегистрироваться",
    "длится": "длительность", "дней": "длительность", "долго": "длительность",
    "молчать": "тишина", "тихо": "тишина", "разговаривать": "тишина", "говорить": "тишина",
    "общаться": "тишина", "болтать": "тишина", "общение": "тишина",
    "расписание": "расписание", "курсы": "курс", "курса": "курс",
    "екатеринбург": "екатеринбург", "екб": "екатеринбург",
    "дети": "дети", "детский": "дети", "ребенок": "дети", "ребёнок": "дети",
    "йога": "йога", "бегать": "бег", "спорт": "бег",
}

def norm(t: str) -> list[str]:
    t = t.lower().replace("ё", "е")
    words = re.findall(r"[а-яa-z0-9]+", t)
    out = []
    for w in words:
        if w in STOP or len(w) < 3:
            continue
        out.append(SYN.get(w, w.rstrip("аеиоуыьй") if len(w) > 4 else w))
    return out

def load():
    rows = []
    for line in KB.open(encoding="utf-8"):
        d = json.loads(line)
        d["_idx"] = norm(d["question"] + " " + d["answer"][:200] + " " + d["category"])
        rows.append(d)
    return rows

ROWS = load()

def search(query: str, top: int = 3):
    q = norm(query)
    if not q:
        return []
    scored = []
    for r in ROWS:
        idx = r["_idx"]
        hits = sum(1 for w in q if w in idx)
        # вес: доля совпавших слов запроса
        score = hits / len(q)
        if hits:
            scored.append((score, hits, r))
    scored.sort(key=lambda x: (-x[0], -x[1]))
    return scored[:top]

def answer(query: str):
    """Возвращает (запись, кандидаты, можно_ли_показывать_как_ответ)."""
    res = search(query)
    if not res:
        return None, [], False
    best_score, _, best = res[0]
    if best_score < 0.5:
        return None, res, False
    # Показывать как готовый ответ можно только подтверждённые записи.
    showable = best["approval"] == "official"
    return best, res, showable

if __name__ == "__main__":
    tests = [
        "сколько стоит курс",
        "когда следующий курс в Екатеринбурге",
        "как записаться на курс",
        "нужен ли опыт медитации",
        "почему нельзя разговаривать",
        "можно ли заниматься йогой на курсе",
        "что взять с собой",
        "есть ли курсы для детей",
        "где помедитировать в Екатеринбурге после курса",
        "можно ли пройти за три дня",
        "это религия",
        "какая погода в Екатеринбурге завтра",
    ]
    for t in tests:
        best, cands, showable = answer(t)
        if best and showable:
            print("Q: %s\n  → %s\n    ОТВЕТ (official, %s)" % (t, best["question"], best["id"]))
        elif best:
            print("Q: %s\n  → %s\n    НЕ ПОКАЗЫВАЕМ (%s) — передать организатору" % (
                t, best["question"], best["approval"]))
        else:
            print("Q: %s\n  → НЕТ ОТВЕТА — передать организатору" % t)
