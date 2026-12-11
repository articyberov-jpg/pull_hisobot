"""Streaks: days in a row on which a person wrote at least one record. Congratulations on milestones."""
import logging
from datetime import timedelta

from sqlalchemy import and_, or_, select

from . import services as svc
from .db import Entry, Session

log = logging.getLogger(__name__)
MILESTONES = (3, 7, 14, 30, 50, 100, 150, 200, 365)

TEXTS = {
    "ru": {
        "milestone": "🔥 <b>{n} {days} подряд!</b> Вы записываете траты каждый день. {cheer}",
        "cheer": {3: "Отличное начало!", 7: "Целая неделя, так держать!", 14: "Две недели, это уже привычка 💪",
                  30: "Месяц без пропусков, вы молодец 🏆", 50: "50 дней, впечатляет!", 100: "Сто дней! Вы настоящий мастер учёта 👑"},
        "keep": "\n\n🔥 Ваша серия: <b>{n} {days}</b>. Запишите хоть одну трату сегодня, чтобы её не прервать.",
    },
    "uz": {
        "milestone": "🔥 <b>Ketma-ket {n} kun!</b> Siz har kuni xarajatlarni yozyapsiz. {cheer}",
        "cheer": {3: "Ajoyib boshlanish!", 7: "Bir hafta, shunday davom eting!", 14: "Ikki hafta, bu endi odat 💪",
                  30: "Bir oy uzluksiz, barakalla 🏆", 50: "50 kun, zo'r!", 100: "Yuz kun! Siz haqiqiy ustasiz 👑"},
        "keep": "\n\n🔥 Seriyangiz: <b>{n} kun</b>. Uni uzmaslik uchun bugun bitta bo'lsa ham xarajat yozing.",
    },
}


def _days_ru(n: int) -> str:
    if n % 10 == 1 and n % 100 != 11:
        return "день"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return "дня"
    return "дней"


async def info(real_id: int, data_uid: int) -> dict:
    """{"days": current streak, "today": wrote today, "last": date of the last record or None}."""
    since = svc.utcnow() - timedelta(days=400)
    mine = or_(Entry.author_id == real_id, and_(Entry.author_id.is_(None), Entry.user_id == real_id))
    async with Session() as s:
        rows = (await s.scalars(select(Entry.created_at).where(Entry.user_id == data_uid, mine,
                                                                 Entry.created_at >= since))).all()
    days = {svc.as_utc(x).astimezone(svc.TZ).date() for x in rows}
    today = svc.local_today()
    d = today if today in days else today - timedelta(days=1)
    n = 0
    while d in days:
        n += 1
        d -= timedelta(days=1)
    return {"days": n, "today": today in days, "last": max(days) if days else None, "total": len(days)}


def keep_line(n: int, lang: str) -> str:
    if n < 2:
        return ""
    L = TEXTS["ru" if lang == "ru" else "uz"]
    return L["keep"].format(n=n, days=_days_ru(n))


async def after_save(bot, user) -> dict | None:
    """Call right after a person saved records: congratulates on the first record of a milestone day."""
    try:
        real = svc.real_of(user)
        st = await info(real.id, user.id)
        if bot is None or st["days"] not in MILESTONES:
            return st
        # Only once: the milestone is reached by the first record of the day.
        today = svc.local_today()
        start, end = svc.local_range(today, today + timedelta(days=1))
        mine = or_(Entry.author_id == real.id, and_(Entry.author_id.is_(None), Entry.user_id == real.id))
        from sqlalchemy import func
        async with Session() as s:
            n_today = await s.scalar(select(func.count()).select_from(Entry).where(
                Entry.user_id == user.id, mine, Entry.created_at >= start, Entry.created_at < end)) or 0
        batch_first = await _first_batch_today(user.id, real.id, start, end)
        if n_today and batch_first:
            L = TEXTS["ru" if user.lang == "ru" else "uz"]
            n = st["days"]
            cheer = L["cheer"].get(n, L["cheer"][100] if n > 100 else "")
            await bot.send_message(real.id, L["milestone"].format(n=n, days=_days_ru(n), cheer=cheer))
            st["milestone"] = n
        return st
    except Exception as e:
        log.info("streak check failed: %s", e)
        return None


async def _first_batch_today(data_uid: int, real_id: int, start, end) -> bool:
    """True when all of today's records by this person belong to the latest save (one message can add several)."""
    mine = or_(Entry.author_id == real_id, and_(Entry.author_id.is_(None), Entry.user_id == real_id))
    async with Session() as s:
        rows = (await s.execute(select(Entry.batch, Entry.created_at).where(
            Entry.user_id == data_uid, mine, Entry.created_at >= start, Entry.created_at < end)
            .order_by(Entry.created_at))).all()
    if not rows:
        return False
    first = rows[0]
    if first.batch:
        return all(r.batch == first.batch for r in rows)
    return len(rows) == 1
