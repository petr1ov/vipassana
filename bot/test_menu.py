#!/usr/bin/env python3
"""Прогон меню Випассаны без сети: фейковое сообщение -> хендлер -> проверка текста."""
import asyncio
import importlib.util
import os
import sys

os.environ.setdefault("TELEGRAM_BOT_TOKEN", "123:TEST")

spec = importlib.util.spec_from_file_location("vbot", "/root/.hermes/projects/active/vipassana-digital-system/bot.py")
vbot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vbot)


class FakeUser:
    id = 189415023


class FakeMsg:
    def __init__(self):
        self.from_user = FakeUser()
        self.sent = []
        self.text = ""

    async def answer(self, text, reply_markup=None, **kw):
        self.sent.append((text, reply_markup))
        return self

    def last(self):
        assert self.sent, "бот ничего не ответил"
        text, kb = self.sent[-1]
        buttons = []
        if kb is not None and getattr(kb, "keyboard", None):
            buttons = [b.text if hasattr(b, "text") else str(b) for row in kb.keyboard for b in row]
        return text, buttons


def run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


cases = [
    ("/start", vbot.cmd_start, None),
    ("Были на курсах", vbot.menu_old, None),
    ("Новичок", vbot.menu_new, None),
    ("Поддержать практику", vbot.support_practice, None),
    ("Расписание курсов", vbot.schedule, None),
    ("Екатеринбург", vbot.schedule_ekb, None),
    ("Другие города", vbot.schedule_other, None),
    ("Служение на курсе", vbot.serving, None),
    ("Зачем служить", vbot.serving_benefits, None),
    ("Регистрация на служение", vbot.serving_register, None),
    ("Организаторы служения", vbot.serving_contacts, None),
    ("Пожертвование", vbot.donation, None),
    ("Курсы для детей", vbot.children, None),
    ("Связаться с организаторами", vbot.organizers, None),
    ("Что-то ещё", vbot.ask_free, None),
    ("Что такое Випассана", vbot.novice_answer, None),
    ("Как зарегистрироваться", vbot.novice_answer, None),
    ("Стоимость участия", vbot.novice_answer, None),
    ("Что взять с собой", vbot.novice_answer, None),
    ("Назад в меню", vbot.back_menu, None),
]

fails = 0
for label, handler, _ in cases:
    m = FakeMsg()
    m.text = label
    try:
        run(handler(m))
        text, buttons = m.last()
        ok = len(text) > 10
        print(("OK   " if ok else "FAIL ") + label + " -> " + text.replace("\n", " ")[:70])
        if buttons:
            print("      кнопки: " + ", ".join(buttons))
        if not ok:
            fails += 1
    except Exception as e:
        print("FAIL " + label + " -> " + type(e).__name__ + ": " + str(e)[:80])
        fails += 1

# вне-меню свободный вопрос
m = FakeMsg()
m.text = "Сколько стоит курс?"
run(vbot.handle_text(m))
text, buttons = m.last()
print(("OK   " if "стоимость" in text.lower() or "бесплат" in text.lower() else "FAIL ") + "свободный вопрос -> " + text.replace("\n", " ")[:80])

# вопрос, которого нет в базе
m = FakeMsg()
m.text = "Кто такой Саяджи У Ба Кин и какие у него были ученики в 19 веке подробно"
run(vbot.handle_text(m))
text, _ = m.last()
print(("OK   " if "нет ответа" in text.lower() or "передам" in text.lower() else "FAIL ") + "нет в базе -> " + text.replace("\n", " ")[:80])

print("\nПРОВАЛОВ:", fails)
sys.exit(1 if fails else 0)