"""After a record is saved: tell the person when a monthly budget passes 80% or is exceeded.
Each level is announced once per budget and month."""
import html
import logging

from sqlalchemy import func, select

from . import services as svc
from .db import KV, Entry, Session
from .texts import category_name, money

log = logging.getLogger(__name__)

TXT = {
    "warn": {"ru": "⚠️ <b>{name}</b>: потрачено <b>{pct}%</b> бюджета — {spent} из {limit}.\nОсталось {left} до конца месяца.",
             "uz": "⚠️ <b>{name}</b>: byudjetning <b>{pct}%</b> sarflandi — {spent} / {limit}.\nOy oxirigacha {left} qoldi."},
    "over": {"ru": "🔴 <b>{name}</b>: бюджет превышен — {spent} из {limit} (<b>+{over}</b>).",
             "uz": "🔴 <b>{name}</b>: byudjet oshib ketdi — {spent} / {limit} (<b>+{over}</b>)."},
    "total": {"ru": "Общий бюджет на месяц", "uz": "Oylik umumiy byudjet"},
}


async def check(bot, user, entries) -> None:
    """user: the one who wrote (FamilyView or User); entries: what was just saved."""
    try:
        if bot is None:
            return
        today = svc.local_today()
        exp = [e for e in entries if e.kind == "expense"]
        if not exp:
            return
        budgets = await svc.get_budgets(user.id)
        if not budgets:
            return
        touched = {e.category_id for e in exp}
        relevant = [b for b in budgets if b.category_id is None or b.category_id in touched]
        if not relevant:
            return
        start, end = svc.local_range(*svc.month_bounds(today))
        base = (Entry.user_id == user.id, Entry.kind == "expense", Entry.deleted_at.is_(None),
                Entry.occurred_at >= start, Entry.occurred_at < end)
        month = today.strftime("%Y-%m")
        lang = svc.real_of(user).lang or "ru"
        cats = {c.id: c for c in await svc.categories(user.id, "expense", include_archived=True)}
        async with Session() as s:
            for b in relevant:
                q = select(func.coalesce(func.sum(Entry.amount), 0)).where(*base)
                if b.category_id is not None:
                    q = q.where(Entry.category_id == b.category_id)
                spent = int(await s.scalar(q) or 0)
                if b.monthly_limit <= 0:
                    continue
                pct = spent * 100 // b.monthly_limit
                level = 100 if pct >= 100 else 80 if pct >= 80 else 0
                key = f"bud:{user.id}:{b.id}:{month}"
                row = await s.get(KV, key)
                done = int(row.value) if row and row.value.isdigit() else 0
                if level <= done:
                    continue
                if row:
                    row.value = str(level)
                else:
                    s.add(KV(key=key, value=str(level)))
                await s.commit()
                name = TXT["total"][lang] if b.category_id is None else category_name(cats.get(b.category_id), lang)
                icon = "" if b.category_id is None else (getattr(cats.get(b.category_id), "icon", "") or "")
                args = dict(name=html.escape(f"{icon} {name}".strip()), pct=pct, spent=money(spent, lang),
                            limit=money(b.monthly_limit, lang), left=money(max(b.monthly_limit - spent, 0), lang),
                            over=money(max(spent - b.monthly_limit, 0), lang))
                await bot.send_message(svc.real_of(user).id, TXT["over" if level == 100 else "warn"][lang].format(**args))
    except Exception as e:  # an alert must never break saving
        log.warning("budget alert failed: %s", e)
