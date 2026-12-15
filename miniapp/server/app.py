#!/usr/bin/env python3
"""Випассана — мини-апп API (только stdlib).

Отдаёт базу знаний и регионы, принимает правки от админа.
Авторизация: Telegram WebApp initData (HMAC-SHA256 по токену бота).
Запуск: python3 app.py  (слушает 127.0.0.1:8080)
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlparse

ROOT = Path(os.getenv("VIVA_ROOT", "/opt/vipassana-api"))
DATA = ROOT / "data"
QUESTIONS = DATA / "questions.json"
REGIONS = DATA / "regions.json"
ASKS = DATA / "asks.jsonl"
LOG = ROOT / "api.log"

BOT_TOKEN = os.getenv("VIVA_BOT_TOKEN", "")
OWNER_ID = int(os.getenv("VIVA_OWNER_ID", "189415023"))
ADMIN_IDS = {OWNER_ID} | {
    int(x) for x in (os.getenv("VIVA_ADMIN_IDS", "") or "").split(",") if x.strip().isdigit()
}
# ВРЕМЕННО: тестовый режим — любой посетитель получает права админа
OPEN_ADMIN = os.getenv("VIVA_OPEN_ADMIN", "0") == "1"

DATA.mkdir(parents=True, exist_ok=True)


def log(msg: str) -> None:
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}\n"
    try:
        with LOG.open("a", encoding="utf-8") as fh:
            fh.write(line)
    except OSError:
        pass
    print(line, end="", flush=True)


def read_json(path: Path, fallback):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return fallback


def write_json(path: Path, obj) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def questions() -> list[dict]:
    return read_json(QUESTIONS, [])


def regions() -> dict:
    return read_json(REGIONS, {"regions": []})


def stats() -> dict:
    rows = questions()
    by_cat: dict[str, int] = {}
    by_appr: dict[str, int] = {"official": 0, "needs_approval": 0, "none": 0}
    by_reg: dict[str, int] = {}
    for r in rows:
        by_cat[r.get("category", "—")] = by_cat.get(r.get("category", "—"), 0) + 1
        a = r.get("approval") or "none"
        by_appr[a] = by_appr.get(a, 0) + 1
        by_reg[r.get("region", "all")] = by_reg.get(r.get("region", "all"), 0) + 1
    recent = sorted(rows, key=lambda r: r.get("updated", ""), reverse=True)[:5]
    return {
        "totalQuestions": len(rows),
        "byCategory": by_cat,
        "byApproval": by_appr,
        "byRegion": by_reg,
        "recentUpdates": [
            {"id": r.get("id"), "question": r.get("question"), "date": r.get("updated"),
             "approval": r.get("approval")} for r in recent
        ],
    }


def check_init_data(init_data: str) -> dict | None:
    """Проверка подписи Telegram WebApp initData. Возвращает user или None."""
    if not init_data or not BOT_TOKEN:
        return None
    try:
        pairs = dict(parse_qsl(init_data, strict_parsing=True))
    except ValueError:
        return None
    received = pairs.pop("hash", "")
    if not received:
        return None
    check = "\n".join(f"{k}={pairs[k]}" for k in sorted(pairs))
    secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    calc = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calc, received):
        return None
    auth_date = int(pairs.get("auth_date", "0") or 0)
    if auth_date and time.time() - auth_date > 86400:
        return None
    try:
        return json.loads(pairs.get("user", "{}"))
    except json.JSONDecodeError:
        return None


class Handler(BaseHTTPRequestHandler):
    server_version = "VivaAPI/1.0"

    def _send(self, code: int, payload) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return {}

    def _auth(self) -> dict:
        user = check_init_data(self.headers.get("X-Telegram-Init", ""))
        if OPEN_ADMIN:
            return {"role": "admin", "user": user, "id": (user or {}).get("id")}
        uid = (user or {}).get("id")
        if uid in ADMIN_IDS or (user and user.get("username") == os.getenv("VIVA_OWNER_USERNAME", "")):
            return {"role": "admin", "user": user, "id": uid}
        if user:
            return {"role": "student", "user": user, "id": uid}
        return {"role": "guest", "user": None, "id": None}

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/api/health":
            return self._send(200, {"ok": True, "ts": int(time.time())})
        if path == "/api/me":
            who = self._auth()
            return self._send(200, {"role": who["role"], "user": who["user"]})
        if path == "/api/questions":
            return self._send(200, questions())
        if path == "/api/regions":
            return self._send(200, regions())
        if path == "/api/stats":
            return self._send(200, stats())
        return self._send(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        who = self._auth()
        if path == "/api/ask":
            body = self._body()
            text = (body.get("text") or "").strip()
            if not text:
                return self._send(400, {"error": "пустой вопрос"})
            row = {"ts": int(time.time()), "text": text,
                   "user": (who.get("user") or {}).get("id"),
                   "name": (who.get("user") or {}).get("first_name")}
            with ASKS.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            log(f"ask от {row['user']}: {text[:80]}")
            return self._send(200, {"ok": True, "message": "Вопрос передан организатору."})
        if path == "/api/questions":
            if who["role"] != "admin":
                return self._send(403, {"error": "только для админа"})
            body = self._body()
            if not (body.get("question") or "").strip():
                return self._send(400, {"error": "нужен вопрос"})
            rows = questions()
            used = {r.get("id") for r in rows}
            new_id = body.get("id") or f"q{len(rows) + 1:03d}"
            while new_id in used:
                new_id = f"{new_id}x"
            body["id"] = new_id
            body["updated"] = time.strftime("%Y-%m-%d")
            body.pop("_isNew", None)
            rows.append(body)
            write_json(QUESTIONS, rows)
            log(f"добавлен {new_id}: {body['question'][:60]}")
            return self._send(201, body)
        return self._send(404, {"error": "not found"})

    def do_PUT(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if not path.startswith("/api/questions/"):
            return self._send(404, {"error": "not found"})
        who = self._auth()
        if who["role"] != "admin":
            return self._send(403, {"error": "только для админа"})
        qid = path.rsplit("/", 1)[-1]
        body = self._body()
        rows = questions()
        for i, r in enumerate(rows):
            if r.get("id") == qid:
                body["id"] = qid
                body["updated"] = time.strftime("%Y-%m-%d")
                body.pop("_isNew", None)
                rows[i] = body
                write_json(QUESTIONS, rows)
                log(f"обновлён {qid}")
                return self._send(200, body)
        return self._send(404, {"error": "вопрос не найден"})

    def do_DELETE(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if not path.startswith("/api/questions/"):
            return self._send(404, {"error": "not found"})
        who = self._auth()
        if who["role"] != "admin":
            return self._send(403, {"error": "только для админа"})
        qid = path.rsplit("/", 1)[-1]
        rows = questions()
        left = [r for r in rows if r.get("id") != qid]
        if len(left) == len(rows):
            return self._send(404, {"error": "вопрос не найден"})
        write_json(QUESTIONS, left)
        log(f"удалён {qid}")
        return self._send(200, {"ok": True, "deleted": qid})

    def log_message(self, fmt: str, *args) -> None:
        return


if __name__ == "__main__":
    addr = os.getenv("VIVA_ADDR", "127.0.0.1")
    port = int(os.getenv("VIVA_PORT", "8080"))
    log(f"старт на {addr}:{port}, вопросов в базе: {len(questions())}")
    ThreadingHTTPServer((addr, port), Handler).serve_forever()
