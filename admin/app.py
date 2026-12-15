#!/usr/bin/python3
"""Админка базы знаний «Випассана» — stdlib, без внешних зависимостей.

Запуск: python3 app.py  (порт 18720, слушает 127.0.0.1)
Авторизация: токен из /root/.hermes/secrets/vipassana_admin_token
Данные: /opt/vipassana-admin/data/kb.db (SQLite) + экспорт в questions.jsonl
"""
import html
import json
import os
import secrets
import sqlite3
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = Path(os.getenv("VIVA_ADMIN_BASE", str(Path(__file__).resolve().parent)))
DATA = BASE / "data"
DATA.mkdir(parents=True, exist_ok=True)
DB = DATA / "kb.db"
TOKEN_FILE = Path(os.getenv("VIVA_ADMIN_TOKEN_FILE", str(BASE / "admin_token")))
KB_JSONL = Path(os.getenv("VIVA_KB_JSONL", "kb/questions.jsonl"))
REGIONS_JSON = Path(os.getenv("VIVA_REGIONS_JSON", "kb/regions.json"))

PORT = 18720

STATUSES = ["official", "needs_approval", "unanswered"]


def token() -> str:
    if TOKEN_FILE.exists():
        return TOKEN_FILE.read_text().strip()
    t = "vip_" + secrets.token_urlsafe(24)
    TOKEN_FILE.write_text(t)
    TOKEN_FILE.chmod(0o600)
    return t


def db() -> sqlite3.Connection:
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS questions(
            id TEXT PRIMARY KEY, category TEXT, question TEXT, answer TEXT,
            source TEXT, approval TEXT, needs_organizer INTEGER,
            region TEXT, updated TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS regions(
            slug TEXT PRIMARY KEY, name TEXT, json TEXT, updated TEXT)""")
        n = c.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        if n == 0 and KB_JSONL.exists():
            import datetime
            today = datetime.date.today().isoformat()
            for line in KB_JSONL.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                d = json.loads(line)
                c.execute("INSERT OR REPLACE INTO questions VALUES(?,?,?,?,?,?,?,?,?)",
                          (d["id"], d["category"], d["question"], d["answer"],
                           d.get("source", ""), d.get("approval", "unanswered"),
                           1 if d.get("needs_organizer") else 0,
                           d.get("region", "all"), d.get("updated", today)))
        m = c.execute("SELECT COUNT(*) FROM regions").fetchone()[0]
        if m == 0 and REGIONS_JSON.exists():
            import datetime
            today = datetime.date.today().isoformat()
            for r in json.loads(REGIONS_JSON.read_text(encoding="utf-8"))["regions"]:
                c.execute("INSERT OR REPLACE INTO regions VALUES(?,?,?,?)",
                          (r["slug"], r["name"], json.dumps(r, ensure_ascii=False), today))


def export_jsonl():
    with db() as c:
        rows = c.execute("SELECT * FROM questions ORDER BY id").fetchall()
    lines = []
    for r in rows:
        lines.append(json.dumps({
            "id": r["id"], "region": r["region"], "category": r["category"],
            "question": r["question"], "answer": r["answer"], "source": r["source"],
            "approval": r["approval"], "needs_organizer": bool(r["needs_organizer"]),
            "updated": r["updated"],
        }, ensure_ascii=False))
    KB_JSONL.write_text("\n".join(lines) + "\n", encoding="utf-8")


def export_regions():
    with db() as c:
        rows = c.execute("SELECT slug, json FROM regions ORDER BY slug").fetchall()
    data = {"_comment": "Региональные данные. Обновляется организаторами региона.",
            "regions": [json.loads(r["json"]) for r in rows]}
    REGIONS_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


PAGE = """<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Випассана · база знаний</title>
<style>
:root{--bg:#f4efe6;--ink:#1c1917;--mut:#6b645c;--acc:#c45c26;--line:#d6cdc6}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 -apple-system,Segoe UI,Roboto,sans-serif}
.wrap{max-width:1000px;margin:0 auto;padding:24px}
h1{font-size:26px;margin:0 0 4px}h2{font-size:19px;margin:28px 0 10px}
.top{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
a{color:var(--acc);text-decoration:none}a:hover{text-decoration:underline}
table{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden}
th,td{padding:10px 12px;text-align:left;border-bottom:1px solid var(--line);font-size:14px;vertical-align:top}
th{background:#eee7dd;font-weight:600}
.badge{display:inline-block;padding:2px 8px;border-radius:99px;font-size:12px}
.ok{background:#dff3e6;color:#166534}.warn{background:#fdf0d5;color:#92400e}.no{background:#fde2e2;color:#991b1b}
.btn{display:inline-block;background:var(--acc);color:#fff;padding:9px 16px;border-radius:8px;border:0;font-size:15px;cursor:pointer}
.btn.sec{background:#e8e0d5;color:var(--ink)}
input,select,textarea{width:100%;box-sizing:border-box;padding:9px 11px;border:1px solid var(--line);border-radius:8px;font:15px/1.4 inherit;background:#fff}
textarea{min-height:120px;resize:vertical}
label{display:block;margin:14px 0 5px;font-size:14px;color:var(--mut)}
.card{background:#fff;border-radius:12px;padding:20px;max-width:720px}
.mut{color:var(--mut);font-size:13px}
form.inline{display:inline}
</style></head><body><div class="wrap">@CONTENT@</div></body></html>"""


def page(content: str) -> str:
    return PAGE.replace("@CONTENT@", content)


def badge(st: str) -> str:
    cls = {"official": "ok", "needs_approval": "warn", "unanswered": "no"}.get(st, "warn")
    label = {"official": "подтверждено", "needs_approval": "на согласовании",
             "unanswered": "нет ответа"}.get(st, st)
    return '<span class="badge %s">%s</span>' % (cls, label)


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="text/html; charset=utf-8", cookies=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        if cookies:
            for c in cookies:
                self.send_header("Set-Cookie", c)
        self.end_headers()
        self.wfile.write(body.encode("utf-8"))

    def _authed(self) -> bool:
        ck = self.headers.get("Cookie", "")
        return ("auth=" + token()) in ck

    def _login_page(self):
        return page("""<div class="card"><h1>Випассана · база знаний</h1>
<p class="mut">Введите ключ доступа</p>
<form method="post" action="/login"><label>Ключ</label>
<input name="token" type="password" autofocus><p><button class="btn">Войти</button></p></form></div>""")

    def do_GET(self):
        p = urllib.parse.urlparse(self.path)
        path, qs = p.path, urllib.parse.parse_qs(p.query)
        if not self._authed():
            return self._send(200, self._login_page())
        if path == "/":
            return self._send(200, page(self.list_html(qs.get("st", [""])[0])))
        if path == "/new":
            return self._send(200, page(self.form_html(None)))
        if path.startswith("/q/"):
            qid = path[3:]
            with db() as c:
                r = c.execute("SELECT * FROM questions WHERE id=?", (qid,)).fetchone()
            if not r:
                return self._send(404, page("<p>Не найдено. <a href='/'>Назад</a></p>"))
            return self._send(200, page(self.form_html(r)))
        if path == "/regions":
            return self._send(200, page(self.regions_html()))
        if path == "/export.jsonl":
            export_jsonl()
            return self._send(200, KB_JSONL.read_text(encoding="utf-8"), "text/plain; charset=utf-8")
        return self._send(404, page("<p>404. <a href='/'>Назад</a></p>"))

    def do_POST(self):
        p = urllib.parse.urlparse(self.path).path
        ln = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(ln).decode("utf-8")
        f = {k: v[0] for k, v in urllib.parse.parse_qs(raw).items()}

        if p == "/login":
            if f.get("token", "").strip() == token():
                self.send_response(302)
                self.send_header("Location", "/")
                self.send_header("Set-Cookie", "auth=%s; Path=/; HttpOnly; Max-Age=604800" % token())
                self.end_headers()
                return
            return self._send(200, self._login_page())

        if not self._authed():
            return self._send(403, "forbidden", "text/plain")

        if p == "/save":
            import datetime
            today = datetime.date.today().isoformat()
            qid = f.get("id") or self._next_id()
            with db() as c:
                c.execute("""INSERT INTO questions(id,category,question,answer,source,approval,
                             needs_organizer,region,updated) VALUES(?,?,?,?,?,?,?,?,?)
                             ON CONFLICT(id) DO UPDATE SET category=excluded.category,
                             question=excluded.question, answer=excluded.answer, source=excluded.source,
                             approval=excluded.approval, needs_organizer=excluded.needs_organizer,
                             region=excluded.region, updated=excluded.updated""",
                          (qid, f.get("category", ""), f.get("question", ""), f.get("answer", ""),
                           f.get("source", ""), f.get("approval", "unanswered"),
                           1 if f.get("needs_organizer") else 0, f.get("region", "all"), today))
            export_jsonl()
            return self._redirect("/")

        if p == "/delete":
            with db() as c:
                c.execute("DELETE FROM questions WHERE id=?", (f.get("id", ""),))
            export_jsonl()
            return self._redirect("/")

        if p == "/regions/save":
            with db() as c:
                r = c.execute("SELECT json FROM regions WHERE slug=?", (f.get("slug", ""),)).fetchone()
                if not r:
                    return self._redirect("/regions")
                d = json.loads(r["json"])
                if f.get("field") == "course_note":
                    d.setdefault("courses", {})["note"] = f.get("value", "")
                elif f.get("field") == "course_dates":
                    v = f.get("value", "").strip()
                    d.setdefault("courses", {})["dates"] = v or None
                elif f.get("field") == "contact":
                    d.setdefault("organizer_contact", {})["note"] = f.get("value", "")
                elif f.get("field") == "telegram":
                    d.setdefault("community", {})["telegram"] = f.get("value", "") or None
                elif f.get("field") == "approval":
                    d["approval_status"] = f.get("value", "")
                import datetime
                c.execute("UPDATE regions SET json=?, updated=? WHERE slug=?",
                          (json.dumps(d, ensure_ascii=False), datetime.date.today().isoformat(),
                           f.get("slug", "")))
            export_regions()
            return self._redirect("/regions")

        return self._send(404, "not found", "text/plain")

    def _redirect(self, to):
        self.send_response(302)
        self.send_header("Location", to)
        self.end_headers()

    def _next_id(self) -> str:
        with db() as c:
            n = c.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        return "q%03d" % (n + 1)

    def list_html(self, st_filter):
        with db() as c:
            if st_filter:
                rows = c.execute("SELECT * FROM questions WHERE approval=? ORDER BY id", (st_filter,)).fetchall()
            else:
                rows = c.execute("SELECT * FROM questions ORDER BY id").fetchall()
            total = c.execute("SELECT approval, COUNT(*) n FROM questions GROUP BY approval").fetchall()
        counts = {r["approval"]: r["n"] for r in total}
        chips = " ".join('<a class="badge %s" href="/?st=%s">%s %d</a>' % (
            {"official": "ok", "needs_approval": "warn", "unanswered": "no"}.get(k, "warn"), k, k, v)
            for k, v in counts.items())
        body = ['<div class="top"><h1>Випассана · база знаний</h1>',
                '<div><a class="btn" href="/new">+ Добавить вопрос</a> '
                '<a class="btn sec" href="/regions">Регионы</a></div></div>',
                '<p class="mut">Всего: %d &nbsp; %s &nbsp; <a href="/">сбросить фильтр</a></p>' % (len(rows), chips),
                '<table><tr><th>ID</th><th>Вопрос</th><th>Категория</th><th>Статус</th><th></th></tr>']
        for r in rows:
            body.append('<tr><td class="mut">%s</td><td><b>%s</b><div class="mut">%s…</div></td>'
                        '<td class="mut">%s</td><td>%s</td><td><a href="/q/%s">изменить</a></td></tr>' % (
                            r["id"], html.escape(r["question"]), html.escape(r["answer"][:90]),
                            html.escape(r["category"]), badge(r["approval"]), r["id"]))
        body.append("</table>")
        return "".join(body)

    def form_html(self, r):
        def v(k, d=""):
            return html.escape(str(r[k])) if r and r[k] is not None else d
        sel = "".join('<option value="%s"%s>%s</option>' % (
            s, " selected" if r and r["approval"] == s else "", s) for s in STATUSES)
        qid = r["id"] if r else ""
        del_btn = ('<form class="inline" method="post" action="/delete" '
                   'onsubmit="return confirm(\'Удалить вопрос?\')">'
                   '<input type="hidden" name="id" value="%s">'
                   '<button class="btn sec">Удалить</button></form>' % qid) if r else ""
        return """<div class="top"><h1>%s</h1><a class="btn sec" href="/">← Назад</a></div>
<form method="post" action="/save" class="card" style="margin-top:16px">
<input type="hidden" name="id" value="%s">
<label>Вопрос</label><input name="question" value="%s" required>
<label>Ответ</label><textarea name="answer" required>%s</textarea>
<label>Категория</label><input name="category" value="%s" placeholder="A_новичкам">
<label>Источник (URL или пометка)</label><input name="source" value="%s">
<label>Статус согласования</label><select name="approval">%s</select>
<label>Регион</label><input name="region" value="%s">
<label><input type="checkbox" name="needs_organizer" value="1" %s style="width:auto"> требуется участие организатора</label>
<p style="margin-top:20px"><button class="btn">Сохранить</button> %s</p>
</form>""" % ("Редактировать вопрос" if r else "Новый вопрос", qid,
             v("question"), v("answer"), v("category"), v("source"),
             sel, v("region", "all"),
             "checked" if r and r["needs_organizer"] else "", del_btn)

    def regions_html(self):
        with db() as c:
            rows = c.execute("SELECT slug,name,json FROM regions ORDER BY slug").fetchall()
        body = ['<div class="top"><h1>Регионы</h1><a class="btn sec" href="/">← Назад</a></div>']
        for r in rows:
            d = json.loads(r["json"])
            cur = d.get("courses", {})
            com = d.get("community", {})
            org = d.get("organizer_contact", {})
            def field(f, label, value, ph=""):
                return ('<label>%s</label><form method="post" action="/regions/save" style="display:flex;gap:8px">'
                        '<input type="hidden" name="slug" value="%s"><input type="hidden" name="field" value="%s">'
                        '<input name="value" value="%s" placeholder="%s"><button class="btn sec">OK</button></form>'
                        % (label, r["slug"], f, html.escape(str(value or "")), ph))
            body.append('<div class="card" style="margin:16px 0"><h2 style="margin-top:0">%s</h2>'
                        '<p class="mut">статус: %s · slug: %s</p>%s%s%s%s%s</div>' % (
                            html.escape(r["name"]), html.escape(str(d.get("approval_status", ""))), r["slug"],
                            field("course_dates", "Даты ближайшего курса", cur.get("dates"), "12–23 марта 2027"),
                            field("course_note", "Примечание по курсам", cur.get("note")),
                            field("telegram", "Telegram-сообщество", com.get("telegram"), "https://t.me/..."),
                            field("contact", "Контакт организатора", org.get("note")),
                            field("approval", "Статус согласования региона", d.get("approval_status"), "official")))
        return "".join(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    init_db()
    export_jsonl()
    export_regions()
    token()
    HOST = os.getenv("VIPASSANA_ADMIN_HOST", "0.0.0.0")
    srv = ThreadingHTTPServer((HOST, PORT), H)
    print("admin on %s:%d" % (HOST, PORT), flush=True)
    srv.serve_forever()
