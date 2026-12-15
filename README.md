# Випассана — цифровая система поддержки студентов

Чат-бот, мини-приложение и админка базы знаний для сообщества Випассаны
(первый регион — Екатеринбург).

## Что внутри

- `bot/` — Telegram-бот (aiogram): меню + ответы по базе знаний + передача вопроса организатору.
  - `kb/questions.jsonl` — реестр вопрос-ответ (источник, статус согласования)
  - `kb/regions.json`, `kb/menu_config.json` — регионы, контакты, расписание
  - `docs/` — описание проекта, сценарии бота, открытые вопросы организаторам
  - `research/` — источники и что удалось/не удалось собрать
- `miniapp/` — мини-приложение (React + Vite) и его API (Python stdlib, `server/app.py`).
  - `server/data/` — база вопросов и регионов в JSON
- `admin/` — веб-админка базы знаний (Python stdlib + SQLite `data/kb.db`).

## Запуск

### Бот

```bash
pip install aiogram
export TELEGRAM_BOT_TOKEN="<токен бота от @BotFather>"
export TELEGRAM_ALLOWED_USERS="<telegram id администратора>"
export VIVA_API="https://<домен>/api"
python3 bot/bot.py
```

### Мини-приложение

```bash
cd miniapp
npm install
npm run build          # соберёт dist/

# API (читает server/data, слушает 127.0.0.1:8080)
export VIVA_BOT_TOKEN="<тот же токен бота>"
export VIVA_OWNER_ID="<telegram id владельца>"
python3 server/app.py
```

Nginx проксирует `/api/` на `127.0.0.1:8080`, статику — из `dist/`.

### Админка

```bash
export VIVA_ADMIN_TOKEN_FILE="admin/admin_token"   # токен создастся сам при первом запуске
python3 admin/app.py                                # порт 18720, слушает 127.0.0.1
```

## Переменные окружения

| Переменная | Где | Назначение |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | bot | токен Telegram-бота |
| `TELEGRAM_ALLOWED_USERS` | bot | telegram id администратора |
| `VIVA_API` | bot | базовый URL API мини-приложения |
| `VIVA_BOT_TOKEN` | miniapp API | токен бота для проверки Telegram initData |
| `VIVA_OWNER_ID` | miniapp API | telegram id владельца |
| `VIVA_ADMIN_TOKEN_FILE` | admin | путь к файлу с токеном админки |
| `VIVA_ROOT` | miniapp API | папка с данными (по умолчанию `server/data`) |

## Секреты

В репозитории нет токенов, паролей и ключей. Все секреты — только через
переменные окружения или файлы вне репозитория.

## Принципы

- Випассана — не коммерческий продукт. Никакой рекламы.
- Содержательные ответы — только из согласованной базы. Не придумывать правила практики.
- Не подменять официальную регистрацию на dhamma.org.
- Сложные вопросы — живому организатору.
