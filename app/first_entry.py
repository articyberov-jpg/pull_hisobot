"""A new person chose the language but wrote nothing: next morning the bot invites them to the first record,
with category buttons. A tap asks for the amount, the reply is saved in that category."""
import logging
from datetime import timedelta

from sqlalchemy import func, select

from . import services as svc
from .ai import ParsedEntry, _AMOUNT_RE, _to_int, spoken_numbers
from .db import Entry, Session, utcnow
from .tg import inline

log = logging.getLogger(__name__)

CATS = [("food", "🛒"), ("cafe", "🍽"), ("transport", "🚕"), ("utilities", "💡"), ("home", "🏠"), ("other", "📦")]
NAMES = {"food": ("Oziq-ovqat", "Продукты"), "cafe": ("Ovqatlanish", "Питание"), "transport": ("Transport", "Транспорт"),
         "utilities": ("Kommunal", "Коммуналка"), "home": ("Uy-ro'zg'or", "Дом и быт"), "other": ("Boshqa", "Другое")}
TXT = {
    "invite": {"ru": "☀️ Доброе утро! Давайте начнём вести учёт вместе.\n\nВыберите, куда ушли деньги, и укажите сумму. "
                     "А можно сразу написать своими словами, например «такси 20к» или «продукты 150 тысяч».",
               "uz": "☀️ Xayrli tong! Keling, hisobni birga boshlaymiz.\n\nPul nimaga ketganini tanlang va summani kiriting. "
                     "Yoki o'z so'zlaringiz bilan yozing, masalan «taksi 20k» yoki «oziq-ovqat 150 ming»."},
    "ask": {"ru": "✍️ Сколько потратили на «{name}»? Напишите сумму, например 35 000 или 35к.",
            "uz": "✍️ «{name}» uchun qancha sarfladingiz? Summani yozing, masalan 35 000 yoki 35k."},
    "bad": {"ru": "Не нашёл сумму. Напишите только число, например 35 000.",
            "uz": "Summa topilmadi. Faqat raqam yozing, masalan 35 000."},
}


def _lg(lang):
    return "ru" if lang == "ru" else "uz"


def keyboard(lang: str) -> dict:
    i = 1 if lang == "ru" else 0
    btns = [(f"{icon} {NAMES[k][i]}", f"first:{k}") for k, icon in CATS]
    return inline([btns[j:j + 2] for j in range(0, len(btns), 2)])


async def run(bot) -> None:
    """Once a day in the morning: people who joined 12 hours to 7 days ago and have no records yet."""
    from .support import _kv
    now = utcnow()
    async with Session() as s:
        has = set((await s.scalars(select(Entry.user_id).group_by(Entry.user_id))).all())
    for u in await svc.all_users():
        created = svc.as_utc(u.created_at) if u.created_at else None
        if not created or not (timedelta(hours=12) <= now - created <= timedelta(days=7)):
            continue
        if u.family_owner or u.id in has or await _kv(f"first:{u.id}"):
            continue
        await _kv(f"first:{u.id}", "sent")
        try:
            await bot.send_message(u.id, TXT["invite"][_lg(u.lang)], keyboard(u.lang))
        except Exception as e:
            log.info("first-entry invite to %s failed: %s", u.id, e)


async def cb(c) -> None:
    """first:<category key>: ask for the amount."""
    from .support import _kv
    from .bot import _user
    user = await _user(c)
    key = c.data.split(":", 1)[1]
    if key not in NAMES:
        await c.answer()
        return
    await _kv(f"firstcat:{svc.real_of(user).id}", key)
    name = NAMES[key][1 if user.lang == "ru" else 0]
    await c.message.answer(TXT["ask"][_lg(user.lang)].format(name=name),
                           reply_markup={"force_reply": True, "input_field_placeholder": "35 000"})
    await c.answer()


async def handle(m, user) -> bool:
    """The amount after a category tap. True when the message was used."""
    from .support import _kv
    rid = svc.real_of(user).id
    key = await _kv(f"firstcat:{rid}")
    if not key:
        return False
    text = spoken_numbers(m.text or "")
    am = _AMOUNT_RE.search(text)
    rest = (text[: am.start()] + text[am.end():]).strip(" .,-") if am else text
    if not am or any(ch.isalpha() for ch in rest) and len(rest.split()) > 3:
        await _kv(f"firstcat:{rid}", "")
        return False  # a normal message: let the usual parser read it
    amount = _to_int(am.group(1), am.group(2))
    if 0 < amount < 1000 and not am.group(2):
        amount *= 1000
    await _kv(f"firstcat:{rid}", "")
    if amount <= 0:
        await m.answer(TXT["bad"][_lg(user.lang)])
        return True
    name = NAMES[key][1 if user.lang == "ru" else 0]
    desc = rest[:1].upper() + rest[1:] if rest else name
    from .bot import _save_and_reply
    status = await m.answer("⏳")
    await _save_and_reply(m, status, user, [ParsedEntry("expense", amount, key, desc[:200])], "text", m.text)
    return True
