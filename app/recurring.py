"""Regular payments (Pro): rent, internet, loans, subscriptions, salary. On the due day the entry is recorded by itself
(or the user gets a button to record it), and the day before there is a reminder."""
import calendar
import html
import logging
from datetime import date, timedelta

from sqlalchemy import select

from . import pro, services as svc
from .db import Recurring, Session
from .texts import money, t

log = logging.getLogger(__name__)
MAX_PER_USER = 50


def _clip(y: int, m: int, d: int) -> date:
    return date(y, m, min(d, calendar.monthrange(y, m)[1]))


def first_date(period: str, day: int, start: date) -> date:
    """First due date on or after start."""
    if period == "week":
        return start + timedelta(days=(day - start.weekday()) % 7)
    d = _clip(start.year, start.month, day)
    if d < start:
        y, m = (start.year + 1, 1) if start.month == 12 else (start.year, start.month + 1)
        d = _clip(y, m, day)
    return d


def after(period: str, day: int, cur: date) -> date:
    if period == "week":
        return cur + timedelta(days=7)
    y, m = (cur.year + 1, 1) if cur.month == 12 else (cur.year, cur.month + 1)
    return _clip(y, m, day)


def as_json(r: Recurring) -> dict:
    return {"id": r.id, "kind": r.kind, "amount": r.amount, "category_id": r.category_id, "subcategory_id": r.subcategory_id,
            "account_id": r.account_id, "description": r.description, "period": r.period, "day": r.day,
            "next_date": r.next_date, "auto": r.auto, "remind": r.remind, "active": r.active}


async def items(uid: int) -> list[Recurring]:
    async with Session() as s:
        return list((await s.scalars(select(Recurring).where(Recurring.user_id == uid).order_by(Recurring.next_date, Recurring.id))).all())


async def get(uid: int, rid: int) -> Recurring | None:
    async with Session() as s:
        r = await s.get(Recurring, rid)
        return r if r and r.user_id == uid else None


async def save(uid: int, rid: int | None, start: date | None = None, **f) -> Recurring | None:
    async with Session() as s:
        r = await s.get(Recurring, rid) if rid else Recurring(user_id=uid)
        if rid and (not r or r.user_id != uid):
            return None
        timing_changed = not rid or f.get("period") != r.period or f.get("day") != r.day or start is not None
        for k, v in f.items():
            setattr(r, k, v)
        if timing_changed:
            r.next_date = first_date(r.period, r.day, start or svc.local_today()).isoformat()
            r.reminded_for = None
        if not rid:
            s.add(r)
        await s.commit()
        return r


async def delete(uid: int, rid: int) -> bool:
    async with Session() as s:
        r = await s.get(Recurring, rid)
        if not r or r.user_id != uid:
            return False
        await s.delete(r)
        await s.commit()
        return True


def _label(r: Recurring, cats: dict, lang: str) -> str:
    from .texts import category_name
    name = r.description or category_name(cats.get(r.category_id), lang)
    sign = "+" if r.kind == "income" else "−"
    return f"<b>{html.escape(name)}</b> {sign}{money(r.amount, lang)}"


async def record(r: Recurring, day: date):
    return await svc.create_entry(r.user_id, r.kind, r.amount, r.category_id, r.account_id, r.description, day,
                                  source="recurring", subcategory_id=r.subcategory_id)


async def run(bot) -> None:
    """Once a day: record what is due (Pro users), remind about tomorrow's payments."""
    from .bot import entry_keyboard
    from .tg import inline
    today = svc.local_today()
    async with Session() as s:
        rows = (await s.scalars(select(Recurring).where(Recurring.active.is_(True),
                                                        Recurring.next_date <= (today + timedelta(days=1)).isoformat()))).all()
    users: dict = {}
    for r in rows:
        if r.user_id not in users:
            users[r.user_id] = await svc.get_user(r.user_id)
        user = users[r.user_id]
        if not user:
            continue
        active_pro = pro.is_pro(user)
        cats = {c.id: c for c in await svc.categories(r.user_id, include_archived=True)}
        due = date.fromisoformat(r.next_date)
        try:
            if due <= today:
                n = 0
                while due <= today and n < 3:  # a few missed days (server was off) are caught up, not more
                    if active_pro:
                        if r.auto:
                            e = await record(r, due)
                            await bot.send_message(r.user_id, t("rec_recorded", user.lang, what=_label(r, cats, user.lang)),
                                                   reply_markup=entry_keyboard([e], user.lang))
                        else:
                            await bot.send_message(r.user_id, t("rec_due_today", user.lang, what=_label(r, cats, user.lang)),
                                                   reply_markup=inline([[(t("rec_btn_record", user.lang), f"rec:{r.id}:{due.isoformat()}")]]))
                    due, n = after(r.period, r.day, due), n + 1
                if due <= today:
                    due = first_date(r.period, r.day, today + timedelta(days=1))
                async with Session() as s:
                    x = await s.get(Recurring, r.id)
                    x.next_date = due.isoformat()
                    await s.commit()
            if active_pro and r.remind and due == today + timedelta(days=1) and r.reminded_for != due.isoformat():
                await bot.send_message(r.user_id, t("rec_tomorrow", user.lang, what=_label(r, cats, user.lang)))
                async with Session() as s:
                    x = await s.get(Recurring, r.id)
                    x.reminded_for = due.isoformat()
                    await s.commit()
        except Exception as e:
            log.info("recurring %s failed: %s", r.id, e)
