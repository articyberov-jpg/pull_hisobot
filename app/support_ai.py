"""First line of support: Gemini answers simple "how do I…" questions from a fixed knowledge base.
Anything about money, bugs, accounts or that the base does not cover goes to a person in the admin group."""
import json
import logging
import re

from .config import settings

log = logging.getLogger(__name__)

# Always a person: payments, refunds, bugs, data loss, complaints, or an explicit ask for a human.
HUMAN = re.compile(r"(оператор|специалист|человек|админ|живой|позовите|operator|mutaxassis|odam|inson|admin|"
                   r"оплатил|оплата не|не включ|деньг|списал|возврат|верн[иу]те|refund|pul\s*yechil|to'?ladim|qaytar|"
                   r"ошибк|не работает|сломал|баг|пропал|исчез|удалил|xato|ishlamay|yo'qol|o'chib)", re.I)


def _kb(lang: str) -> str:
    from . import pro
    plans = "; ".join(f"{p['months']} мес. — {p['uzs']:,} сум".replace(",", " ") for p in pro.plans())
    return f"""Ты — помощник поддержки Telegram-бота «Pulim Hisobot» (учёт личных финансов в Узбекистане).
Отвечай коротко (2–5 предложений), дружелюбно, на языке пользователя ({'русский' if lang == 'ru' else "o'zbek (lotin)"}).
Отвечай ТОЛЬКО по этой базе знаний. Не выдумывай функций, цен и сроков.

БАЗА ЗНАНИЙ
- Записать трату или доход: написать боту текстом («обед 45к», «такси 30 000 Uzcard», «зарплата 8 млн»), голосовым или фото чека. Можно несколько в одном сообщении. Числа: 45к = 45 000, 1.5 млн = 1 500 000.
- Исправить запись: кнопки под ответом бота (категория, удалить) или в приложении: История → нажать на запись.
- Приложение (мини-приложение) открывается синей кнопкой меню в чате с ботом. Вкладки внизу: Главная, История, «+» (новая запись), Отчёт, Профиль. На Главной — быстрые кнопки: Цели, Долги, Бюджет, Карты.
- Карты и кошельки: Главная → Карты → «+», можно указать начальный баланс. Карта по умолчанию используется, если в сообщении карта не названа.
- Цели (накопления): «отложил на iPhone 500к» или Главная → Цели. Долги: «дал в долг Азизу 200к», «Азиз вернул 100к», Главная → Долги.
- Бюджеты: Главная → Бюджет, лимит на месяц по категории; бот предупредит при перерасходе.
- Регулярные платежи (аренда, интернет): Профиль → Регулярные платежи (Pro).
- Общий (семейный) бюджет: Профиль → Общий бюджет → создать и отправить ссылку (нужен Pro у владельца). Один Pro на всю семью. Карту можно сделать «только моей».
- Отчёты: вкладка Отчёт; ежедневный и недельный отчёт приходят в чат, время меняется в Профиль → Уведомления.
- Язык: Профиль → Язык (узбекский / русский). Валюта по умолчанию: Профиль.
- Безопасность: Профиль → Безопасность: PIN-код и вход по отпечатку/Face ID. Забыли PIN — напишите в поддержку, его сбросит специалист.
- Выгрузка в Excel: История → кнопка Excel (Pro).
- Оформление: Профиль → Оформление (тема, цвет, фон). Фото профиля: карандаш на аватаре в Профиле.
- Бесплатно: всё, кроме лимитов — {settings.free_ai_daily} ИИ-записей и {settings.free_media_daily} голосовых/чеков в день.
- Pro: ИИ, голос и чеки без лимитов, Excel, советник, регулярные платежи, общий бюджет, фоны. Тарифы: {plans}. Разовая оплата, без автопродления.
- Пробный Pro {settings.trial_days} дней: Профиль → Pro → «Попробовать бесплатно», один раз на аккаунт.
- Оплата Pro: Профиль → Pro → выбрать тариф → оплатить через Click (по кнопке или QR) и прислать скриншот чека ответом на сообщение бота; Pro включится после проверки. Также Telegram Stars.
- Удалить все данные: Профиль → внизу «Удалить все данные» (необратимо).
- Видео-инструкция: Профиль → «Видео-инструкция» или команда /help.

ПРАВИЛА
- Если вопрос про оплату, которая уже прошла, возврат денег, ошибку, сбой, пропавшие данные, жалобу, сброс PIN, или ответа нет в базе — верни escalate=true.
- Если просят живого человека — escalate=true.
Верни JSON: {{"escalate": true|false, "answer": "текст ответа или пусто"}}"""


async def answer(text: str, lang: str) -> str | None:
    """A short answer, or None when a person should take it."""
    text = (text or "").strip()
    if not settings.gemini_api_key or len(text) < 3 or HUMAN.search(text):
        return None
    from .ai import generate
    try:
        resp = await generate([_kb(lang), "Вопрос пользователя:\n" + text[:1500]], json_mode=True, purpose="support")
        data = json.loads(resp.text or "{}")
    except Exception as e:
        log.info("support AI skipped: %s", str(e)[:200])
        return None
    ans = str(data.get("answer") or "").strip()
    if data.get("escalate") or not ans:
        return None
    return ans[:1500]
