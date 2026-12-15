#!/usr/bin/env python3
"""
Telegram-бот Випассаны: база знаний (questions.jsonl) + последовательное меню.
Запуск: python3 bot.py
Меню и контакты: kb/menu_config.json — правится без кода, подхват по /reload
"""
import json
import re
import os
import asyncio
import logging
from pathlib import Path
from typing import Optional

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove

BASE = Path(os.getenv("VIVA_BASE", str(Path(__file__).resolve().parent)))
KB_JSONL = BASE / "kb/questions.jsonl"
REGIONS_JSON = BASE / "kb/regions.json"
MENU_JSON = BASE / "kb/menu_config.json"
_tf = os.getenv("VIVA_TOKEN_FILE", "").strip()
TOKEN_FILE = Path(_tf) if _tf else None
API_BASE = os.getenv("VIVA_API", "")

ALLOWED_USER = int(os.getenv("TELEGRAM_ALLOWED_USERS", "0"))


def _token() -> str:
    tok = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if tok and "***" not in tok:
        return tok
    if TOKEN_FILE and TOKEN_FILE.exists():
        return TOKEN_FILE.read_text().strip()
    return tok


BOT_TOKEN = _token()

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

STOP = set("""и в во на не что как это по для с со а или же ли бы ты вы я мы мне мой моя где когда почему сколько есть был была было чтобы сможешь сможете сможем может можно надо нужно должна должен должна должны""".split())

SYN = {
    "стоит": "стоимость", "цена": "стоимость", "платить": "стоимость", "деньги": "стоимость", "оплата": "стоимость",
    "регистрация": "зарегистрироваться", "записаться": "зарегистрироваться", "анкета": "зарегистрироваться",
    "длится": "длительность", "дней": "длительность", "долго": "длительность",
    "молчать": "тишина", "тихо": "тишина", "разговаривать": "тишина", "говорить": "тишина", "общаться": "тишина", "болтать": "тишина", "общение": "тишина",
    "расписание": "расписание", "курсы": "курс", "курса": "курс", "следующий": "следующий", "когда": "когда",
    "екатеринбург": "екатеринбург", "екб": "екатеринбург", "урал": "екатеринбург",
    "тюмень": "тюмень", "челябинск": "челябинск",
    "дети": "дети", "детский": "дети", "ребенок": "дети", "ребёнок": "дети", "анапана": "анапана",
    "йога": "йога", "бегать": "бег", "спорт": "бег", "бег": "бег", "физкультура": "бег",
    "лекарства": "лекарства", "бады": "лекарства", "питание": "питание", "особое": "питание",
    "здоровье": "здоровье", "болезнь": "здоровье", "противопоказания": "здоровье",
    "одежда": "одежда", "вещи": "вещи", "взять": "вещи",
    "ожидание": "ожидание", "список": "ожидание", "очередь": "ожидание",
    "служащие": "служащие", "волонтеры": "служащие", "волонтёр": "служащие",
    "групповые": "групповые", "медитации": "медитации", "медитация": "медитации",
    "однодневные": "однодневные", "однодневный": "однодневные",
    "служение": "служение", "служить": "служение",
    "пожертвование": "пожертвование", "донат": "пожертвование", "перевод": "пожертвование",
}

BTN_OLD = "Были на курсах"
BTN_NEW = "Новичок"
BTN_BACK = "Назад в меню"

MENU_OLD = [
    "Поддержать практику",
    "Расписание курсов",
    "Служение на курсе",
    "Пожертвование",
    "Курсы для детей",
    "Что-то ещё",
    "Связаться с организаторами",
]

MENU_NEW = [
    "Что такое Випассана",
    "Расписание курсов",
    "Как зарегистрироваться",
    "Стоимость участия",
    "Что взять с собой",
    "Курсы для детей",
    "Что-то ещё",
    "Связаться с организаторами",
]

MENU_SERVE = ["Зачем служить", "Регистрация на служение", "Организаторы служения", BTN_BACK]
MENU_SCHEDULE = ["Екатеринбург", "Другие города", BTN_BACK]
MENU_ONE_BACK = [BTN_BACK]
MENU_ASK_AGAIN = ["Что-то ещё", BTN_BACK]


def norm(t: str) -> list[str]:
    t = t.lower().replace("ё", "е")
    out = []
    for w in re.findall(r"[а-яa-z0-9_]+", t):
        if w in STOP or len(w) < 3:
            continue
        out.append(SYN.get(w, w.rstrip("аеиоуыьй") if len(w) > 4 else w))
    return out


class KB:
    def __init__(self, path: Path):
        self.path = path
        self.rows = []
        self.load()

    def _index(self, rows: list[dict]) -> list[dict]:
        for d in rows:
            d["_idx"] = norm(d.get("question", "") + " " + d.get("answer", "")[:300] + " "
                             + d.get("category", "") + " " + d.get("region", ""))
        return rows

    def _fetch_api(self) -> list[dict]:
        """Живая база знаний из админки мини-аппа — то, что организаторы правят сами."""
        try:
            import urllib.request
            with urllib.request.urlopen(API_BASE + "/questions", timeout=15) as r:
                data = json.loads(r.read().decode("utf-8"))
            if isinstance(data, list) and data:
                return data
        except Exception as e:
            log.warning("API KB недоступна (%s), беру локальный файл", e)
        return []

    def load(self):
        rows = self._fetch_api()
        if rows:
            self.rows = self._index(rows)
            self.source = "api"
            log.info("KB loaded from API: %s questions", len(self.rows))
            return
        if not self.path.exists():
            self.rows = []
            return
        rows = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rows.append(json.loads(line))
        self.rows = self._index(rows)
        self.source = "file"
        log.info("KB loaded from file: %s questions", len(self.rows))

    def reload(self):
        self.load()

    @staticmethod
    def _pack(row: dict, score: int) -> dict:
        return {
            "found": True,
            "question": row.get("question"),
            "answer": row.get("answer"),
            "approval": row.get("approval"),
            "needs_organizer": row.get("needs_organizer", False),
            "source": row.get("source"),
            "region": row.get("region", "all"),
            "id": row.get("id"),
            "score": score,
        }

    def by_question(self, question: str) -> Optional[dict]:
        for r in self.rows:
            if r.get("question") == question:
                return self._pack(r, 99)
        return None

    def search(self, query: str, region: str = "all") -> Optional[dict]:
        qw = norm(query)
        if not qw:
            return None
        best, best_score = None, 0
        for row in self.rows:
            r = row.get("region", "all")
            if region != "all" and r != "all" and r != region:
                continue
            sc = sum(1 for w in qw if w in row["_idx"])
            if sc > best_score:
                best_score, best = sc, row
        if best and best_score >= 1:
            return self._pack(best, best_score)
        return {"found": False, "query": query}


kb = KB(KB_JSONL)


def load_json(path: Path) -> dict:
    if path == REGIONS_JSON:
        try:
            import urllib.request
            with urllib.request.urlopen(API_BASE + "/regions", timeout=15) as r:
                data = json.loads(r.read().decode("utf-8"))
            if isinstance(data, dict) and data.get("regions"):
                return data
        except Exception as e:
            log.warning("API регионов недоступна (%s), беру файл", e)
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        log.warning("load_json %s: %s", path, e)
        return {}


regions_data = load_json(REGIONS_JSON)
menu = load_json(MENU_JSON)


def rkb(items: list[str]) -> ReplyKeyboardMarkup:
    rows = [items[i:i + 2] for i in range(0, len(items), 2)]
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t) for t in row] for row in rows],
        resize_keyboard=True,
        is_persistent=True,
    )


GREETING = (
    "Здравствуйте!\n\n"
    "Рады приветствовать Вас в пространстве новых возможностей развития.\n\n"
    "Представляем Вам традиционную технологию духовного совершенствования — "
    "медитацию Випассана, так, как ей обучает С. Н. Гоенка в традиции Саяджи У Ба Кина.\n\n"
    "Вы с ней знакомы (были на курсах до их завершения) или новичок?"
)



def kb_theme(query: str, required: tuple[str, ...] = ()) -> Optional[dict]:
    """Ответ из базы знаний по теме; required — слова, без которых ответ не берём."""
    res = kb.search(query)
    if not res or not res.get("found"):
        return None
    q = norm(query)
    hay = norm((res.get("question") or "") + " " + (res.get("answer") or ""))
    if required and not all(any(r in w for r in (req,)) for req in required for w in hay):
        return None
    if required and not all(any(req in w for w in hay) for req in required):
        return None
    return res


def text_organizers() -> str:
    e = menu.get("ekaterinburg", {}) or {}
    chat = menu.get("organizers_chat", {}) or {}
    theme = kb_theme("телефон организаторы екатеринбург контакты связаться", required=("телефон",))
    if theme and (chat.get("telegram") or chat.get("max") or any(p.get("phone") for p in (e.get("organizers") or []))):
        pass
    lines = ["<b>Организаторы в Екатеринбурге</b>"]
    if theme:
        lines.append("")
        lines.append(theme["answer"])
    if e.get("vk"):
        lines.append("Группа ВК: " + e["vk"])
    if chat.get("telegram"):
        lines.append("Telegram: " + chat["telegram"])
    if chat.get("max"):
        lines.append("MAX: " + chat["max"])
    people = [p for p in (e.get("organizers") or []) if p.get("name")]
    if people:
        lines.append("")
        for p in people:
            lines.append("• " + p["name"] + (" — " + p["phone"] if p.get("phone") else " — телефон уточняется"))
    lines += ["", "Почта регистрации: reg.ru.dhamma.org@gmail.com"]
    return "\n".join(lines)


def text_city_ekb() -> str:
    e = menu.get("ekaterinburg", {}) or {}
    r = next((x for x in regions_data.get("regions", []) if x.get("slug") == "ekaterinburg"), {})
    lines = ["<b>Екатеринбург</b>"]
    note = (r.get("courses", {}) or {}).get("note")
    if note:
        lines.append(note)
    if e.get("group_meditation"):
        lines += ["", "Групповая медитация для старых студентов:", e["group_meditation"]]
    url = e.get("schedule_url") or "https://www.dhamma.org/ru/schedules"
    lines += ["", "Расписание и регистрация: " + url]
    if e.get("vk"):
        lines.append("Группа ВК: " + e["vk"])
    return "\n".join(lines)


def text_city_other() -> str:
    url = ((menu.get("other_cities", {}) or {}).get("schedule_url")
           or "https://www.dhamma.org/ru/schedules")
    return ("<b>Другие города</b>\n\n"
            "Курсы проходят в разных городах России, а также в постоянном центре "
            "Дхамма Дуллабха и на выездных курсах в Ленинградской области.\n\n"
            "Общее расписание по России: " + url)


def text_donations() -> str:
    d = menu.get("donations", {}) or {}
    e = menu.get("ekaterinburg", {}) or {}
    lines = ["<b>Пожертвование на поддержание курсов</b>",
             "Курсы существуют только на добровольные пожертвования тех, кто уже прошёл курс.", ""]
    theme = kb.by_question("Как сделать пожертвование?") or kb_theme("пожертвование реквизиты карта счёт")
    if theme:
        lines += [theme["answer"], ""]
    lines.append("1. Перечисление на счёт:\n" + (d["account"] if d.get("account")
                 else "реквизиты уточняются у организаторов"))
    lines.append("\n2. На актуальную карту:\n" + (d["card"] if d.get("card")
                 else "реквизиты уточняются у организаторов"))
    people = [p["name"] + (" (" + p["phone"] + ")" if p.get("phone") else "")
              for p in (e.get("organizers") or []) if p.get("name")]
    lines.append("\n3. Наличными лично — связаться с организаторами"
                 + (": " + ", ".join(people) if people else "."))
    if d.get("note"):
        lines.append("\n" + d["note"])
    return "\n".join(lines)


def text_children() -> str:
    e = menu.get("ekaterinburg", {}) or {}
    url = e.get("schedule_url") or "https://www.dhamma.org/ru/schedules"
    return ("<b>Курсы для детей</b>\n\n"
            "Для детей проводятся курсы Анапаны — первые шаги в медитации, "
            "в мягкой и игровой форме, по возрасту.\n\n"
            "Расписание детских курсов: " + url + "\n"
            "Запись и вопросы — через организаторов региона.")


def text_serving_benefits() -> str:
    s = menu.get("serving", {}) or {}
    return ("<b>Служение на курсе</b>\n\n" + (s.get("benefits") or "")).strip()


def text_serving_register() -> str:
    e = menu.get("ekaterinburg", {}) or {}
    url = e.get("schedule_url") or "https://www.dhamma.org/ru/schedules"
    other = (menu.get("other_cities", {}) or {}).get("schedule_url") or url
    return ("<b>Регистрация на служение</b>\n\n"
            "Служить могут те, кто полностью прошёл 10-дневный курс.\n\n"
            "• Екатеринбург: заявка через расписание курса — " + url + "\n"
            "• Другие города: " + other + "\n\n"
            "В заявке отметьте, что хотите служить на курсе.")


def text_serving_contacts() -> str:
    theme = kb.by_question("Можно ли приехать на курс в качестве служащего?") or kb_theme("служение")
    e = menu.get("ekaterinburg", {}) or {}
    people = ["• " + p["name"] + (" — " + p["phone"] if p.get("phone") else " — телефон уточняется")
              for p in (e.get("organizers") or []) if p.get("name")]
    head = "<b>Служение в обычной жизни</b>\n\n"
    body = ("Помочь можно не только на курсе: практическая деятельность, организация, "
            "поддержка групп. Связаться с организаторами в Екатеринбурге:\n\n")
    if theme:
        body = theme["answer"] + "\n\n" + body
    return head + body + ("\n".join(people) if people else "• контакты уточняются")


def kb_answer_text(res: dict) -> str:
    approval = res.get("approval")
    if approval == "official":
        prefix = "<b>Официальный ответ:</b>\n\n"
    elif approval == "needs_approval":
        prefix = "<b>На согласовании:</b> (ответ не подтверждён организатором)\n\n"
    else:
        prefix = "<b>Нет утверждённого ответа:</b>\n\n"
    out = prefix + (res.get("answer") or "")
    if res.get("source"):
        out += "\n\n<i>Источник: " + res["source"] + "</i>"
    if res.get("needs_organizer") or approval != "official":
        out += "\n\n<i>Для уточнений — организатор.</i>"
    return out


bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()


def ok(uid: int) -> bool:
    return uid == ALLOWED_USER


@dp.message(Command("start"))
async def cmd_start(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    await msg.answer(GREETING, reply_markup=rkb([BTN_OLD, BTN_NEW]))


@dp.message(Command("menu"))
async def cmd_menu(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    await msg.answer("Выберите раздел:", reply_markup=rkb(MENU_OLD))


@dp.message(Command("reload"))
async def cmd_reload(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    global regions_data, menu
    kb.reload()
    regions_data = load_json(REGIONS_JSON)
    menu = load_json(MENU_JSON)
    await msg.answer("База знаний и меню перезагружены")


@dp.message(Command("regions"))
async def cmd_regions(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    if not regions_data.get("regions"):
        await msg.answer("Регионы не загружены")
        return
    lines = ["Регионы в базе:"]
    for r in regions_data["regions"]:
        lines.append("• " + r["name"] + " (" + r["slug"] + ")")
    await msg.answer("\n".join(lines))


@dp.message(F.text == BTN_OLD)
async def menu_old(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    await msg.answer("Рады, что практика остаётся с Вами. Что сейчас важнее?",
                     reply_markup=rkb(MENU_OLD))


@dp.message(F.text == BTN_NEW)
async def menu_new(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    await msg.answer("Хорошо. С чего начнём?", reply_markup=rkb(MENU_NEW))


@dp.message(F.text == BTN_BACK)
async def back_menu(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    await msg.answer("Выберите раздел:", reply_markup=rkb(MENU_OLD))


@dp.message(F.text == "Поддержать практику")
async def support_practice(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    e = menu.get("ekaterinburg", {}) or {}
    text = "<b>Совместные регулярные занятия</b>\n\n"
    if e.get("group_meditation"):
        text += e["group_meditation"] + "\n\n"
    text += "Только для полностью прошедших 10-дневный курс. Записываться не нужно — приходите."
    await msg.answer(text, reply_markup=rkb(MENU_ONE_BACK))


@dp.message(F.text == "Расписание курсов")
async def schedule(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    await msg.answer("Где смотрите расписание?", reply_markup=rkb(MENU_SCHEDULE))


@dp.message(F.text == "Екатеринбург")
async def schedule_ekb(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    await msg.answer(text_city_ekb(), reply_markup=rkb(MENU_SCHEDULE))


@dp.message(F.text == "Другие города")
async def schedule_other(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    await msg.answer(text_city_other(), reply_markup=rkb(MENU_SCHEDULE))


@dp.message(F.text == "Служение на курсе")
async def serving(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    await msg.answer("Служение — это продолжение практики в действии.\nЧто интересует?",
                     reply_markup=rkb(MENU_SERVE))


@dp.message(F.text == "Зачем служить")
async def serving_benefits(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    await msg.answer(text_serving_benefits(), reply_markup=rkb(MENU_SERVE))


@dp.message(F.text == "Регистрация на служение")
async def serving_register(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    await msg.answer(text_serving_register(), reply_markup=rkb(MENU_SERVE))


@dp.message(F.text == "Организаторы служения")
async def serving_contacts(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    await msg.answer(text_serving_contacts(), reply_markup=rkb(MENU_SERVE))


@dp.message(F.text == "Пожертвование")
async def donation(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    await msg.answer(text_donations(), reply_markup=rkb(MENU_ONE_BACK))


@dp.message(F.text == "Курсы для детей")
async def children(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    await msg.answer(text_children(), reply_markup=rkb(MENU_ONE_BACK))


@dp.message(F.text == "Связаться с организаторами")
async def organizers(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    await msg.answer(text_organizers(), reply_markup=rkb(MENU_ONE_BACK))


@dp.message(F.text == "Что-то ещё")
async def ask_free(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    await msg.answer(
        "Напишите вопрос одним сообщением — отвечу по базе знаний.\n"
        "Если ответа нет, передам организаторам.",
        reply_markup=ReplyKeyboardRemove(),
    )


NOVICE_MAP = {
    "Что такое Випассана": "Что такое Випассана?",
    "Как зарегистрироваться": "Как зарегистрироваться на курс?",
    "Стоимость участия": "Сколько стоит участие?",
    "Что взять с собой": "Что взять с собой на курс?",
}


@dp.message(F.text.in_(set(NOVICE_MAP)))
async def novice_answer(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    res = kb.by_question(NOVICE_MAP[msg.text]) or kb.search(NOVICE_MAP[msg.text])
    if res and res.get("found"):
        await msg.answer(kb_answer_text(res), reply_markup=rkb(MENU_ASK_AGAIN))
    else:
        await msg.answer("В базе нет ответа — передам организаторам.",
                         reply_markup=rkb(MENU_ONE_BACK))


@dp.message(F.text)
async def handle_text(msg: types.Message):
    if not ok(msg.from_user.id):
        return
    text = (msg.text or "").strip()
    if not text:
        return
    region, city = "all", None
    for c in ["екатеринбург", "екб", "тюмень", "челябинск"]:
        if c in text.lower():
            region, city = c, c
            break
    res = kb.search(text, region)
    if not res.get("found"):
        await msg.answer(
            "В базе пока нет ответа на этот вопрос.\n"
            "Передам организатору — вернутся с ответом.\n\n"
            "Ваш вопрос: <i>" + text + "</i>",
            reply_markup=rkb(MENU_ONE_BACK),
        )
        return
    answer = kb_answer_text(res)
    if city:
        answer += "\n\n---\n" + (text_city_ekb() if city in ("екатеринбург", "екб") else text_city_other())
    await msg.answer(answer, reply_markup=rkb(MENU_ASK_AGAIN))


async def main():
    log.info("Starting Vipassana bot...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())