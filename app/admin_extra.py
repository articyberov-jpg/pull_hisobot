"""More admin-group tools: revenue, funnel, errors, inactive users, search, the morning summary."""
import asyncio
import html
import json
import re
import secrets
from collections import Counter
from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, func, or_, select

from . import services as svc
from .db import KV, Entry, Payment, Session, User

PLAN_RU = {"month": "месяц", "year": "год"}


def _utc_day_start(days_ago: int = 0) -> datetime:
    """Local midnight `days_ago` days back, as an aware UTC datetime."""
    midnight = svc.local_now().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days_ago)
    return midnight.astimezone(timezone.utc)


def _sp(n) -> str:
    return f"{int(n):,}".replace(",", " ")


# ---------- /revenue ----------

async def _paid(since: datetime, until: datetime | None = None) -> dict:
    async with Session() as s:
        q = select(Payment.method, func.count(), func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.status == "paid", Payment.paid_at >= since, Payment.method != "admin")
        if until:
            q = q.where(Payment.paid_at < until)
        rows = (await s.execute(q.group_by(Payment.method))).all()
    return {m: (n, int(a)) for m, n, a in rows}


def _money_line(title: str, d: dict) -> str:
    stars, card = d.get("stars", (0, 0)), d.get("card", (0, 0))
    n = stars[0] + card[0]
    if not n:
        return f"{title}: покупок нет"
    parts = []
    if card[0]:
        parts.append(f"💳 {_sp(card[1])} сум ({card[0]})")
    if stars[0]:
        parts.append(f"⭐ {_sp(stars[1])} Stars ({stars[0]})")
    return f"{title}: <b>{n}</b> покуп. · " + " · ".join(parts)


async def revenue_text() -> str:
    from .pro import pro_count
    today, week, month = await _paid(_utc_day_start(0)), await _paid(_utc_day_start(6)), await _paid(_utc_day_start(29))
    async with Session() as s:
        total = (await s.execute(select(Payment.method, func.count(), func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.status == "paid", Payment.method != "admin").group_by(Payment.method))).all()
        plans = Counter(dict((await s.execute(select(Payment.plan, func.count()).where(
            Payment.status == "paid", Payment.method != "admin", Payment.paid_at >= _utc_day_start(29)).group_by(Payment.plan))).all()))
        waiting = await s.scalar(select(func.count()).select_from(Payment).where(Payment.status == "proof")) or 0
    all_time = {m: (n, int(a)) for m, n, a in total}
    card = month.get("card", (0, 0))
    lines = ["💰 <b>Доход от Pro</b>", "",
             _money_line("Сегодня", today), _money_line("За 7 дней", week), _money_line("За 30 дней", month),
             _money_line("За всё время", all_time), ""]
    if card[0]:
        lines.append(f"🧾 Средний чек картой за 30 дней: <b>{_sp(card[1] / card[0])} сум</b>")
    if plans:
        lines.append("📦 Тарифы за 30 дней: " + ", ".join(f"{PLAN_RU.get(p, p)} — {n}" for p, n in plans.items()))
    lines.append(f"👑 С Pro сейчас: <b>{await pro_count()}</b>")
    if waiting:
        lines.append(f"⏳ Ждут проверки чека: <b>{waiting}</b>")
    lines.append("<i>Выданные вручную (/givepro) и пробные не считаются.</i>")
    return "\n".join(lines)


# ---------- /funnel ----------

async def funnel_text(days: int = 30) -> str:
    since = _utc_day_start(days - 1)
    week = _utc_day_start(6)
    async with Session() as s:
        new_ids = select(User.id).where(User.created_at >= since)
        n_new = await s.scalar(select(func.count()).select_from(User).where(User.created_at >= since)) or 0
        alive = (Entry.deleted_at.is_(None),)
        n_first = await s.scalar(select(func.count(func.distinct(Entry.user_id))).where(Entry.user_id.in_(new_ids), *alive)) or 0
        n_3 = await s.scalar(select(func.count()).select_from(
            select(Entry.user_id).where(Entry.user_id.in_(new_ids), *alive).group_by(Entry.user_id)
            .having(func.count() >= 3).subquery())) or 0
        n_active = await s.scalar(select(func.count(func.distinct(Entry.user_id))).where(
            Entry.user_id.in_(new_ids), Entry.created_at >= week, *alive)) or 0
        n_trial = await s.scalar(select(func.count()).select_from(User).where(User.created_at >= since, User.trial_used.is_(True))) or 0
        n_paid = await s.scalar(select(func.count(func.distinct(Payment.user_id))).where(
            Payment.user_id.in_(new_ids), Payment.status == "paid", Payment.method != "admin")) or 0
        n_ref = await s.scalar(select(func.count()).select_from(User).where(User.created_at >= since, User.referred_by.is_not(None))) or 0

    def pct(x):
        return f"{round(x * 100 / n_new)}%" if n_new else "—"
    return "\n".join([
        f"🔻 <b>Воронка за {days} дней</b> (новые пользователи)", "",
        f"👋 Пришли: <b>{n_new}</b>" + (f" (из них по приглашению {n_ref})" if n_ref else ""),
        f"✍️ Сделали первую запись: <b>{n_first}</b> · {pct(n_first)}",
        f"📒 Сделали 3+ записи: <b>{n_3}</b> · {pct(n_3)}",
        f"🔁 Активны за последние 7 дней: <b>{n_active}</b> · {pct(n_active)}",
        f"🎁 Получили пробный Pro: <b>{n_trial}</b> · {pct(n_trial)}",
        f"👑 Купили Pro: <b>{n_paid}</b> · {pct(n_paid)}", "",
        "<i>Где процент резко падает, там люди и теряются.</i>"])


# ---------- /errors ----------

def errors_text(hours: int = 24) -> str:
    from .errlog import last
    rows = last(hours)
    if not rows:
        return f"✅ За последние {hours} ч ошибок и предупреждений нет."
    norm = lambda m: re.sub(r"\d{3,}", "N", m)[:140]
    groups = Counter((lvl, name, norm(msg)) for _t, lvl, name, msg in rows)
    errs = sum(1 for r in rows if r[1] in ("ERROR", "CRITICAL"))
    lines = [f"🧯 <b>Ошибки бота за {hours} ч</b>: всего {len(rows)} (из них серьёзных {errs})", ""]
    for (lvl, name, msg), n in groups.most_common(15):
        icon = "🔴" if lvl in ("ERROR", "CRITICAL") else "🟡"
        lines.append(f"{icon} ×{n} <code>{html.escape(name)}</code>: {html.escape(msg)}")
    lines += ["", "<i>🟡 — предупреждения (например, Gemini переключил модель), 🔴 — ошибки. Список хранится до перезапуска.</i>"]
    return "\n".join(lines)


# ---------- /inactive ----------

_pending: dict[str, list[int]] = {}
REMIND = {"ru": "👋 Давно не виделись! Запишите траты за последние дни — достаточно написать, например, «обед 45к». "
                "Так отчёт и бюджет останутся точными 📊",
          "uz": "👋 Ancha vaqt bo'ldi! So'nggi kunlardagi xarajatlarni yozib qo'ying — masalan, «tushlik 45k» deb yozish kifoya. "
                "Shunda hisobot va budjet aniq bo'ladi 📊"}


async def inactive_users(min_days: int = 7, max_days: int = 60) -> list[tuple]:
    now = datetime.now(timezone.utc)
    async with Session() as s:
        last = func.max(Entry.created_at)
        rows = (await s.execute(select(User, last).join(Entry, Entry.user_id == User.id)
                                .where(Entry.deleted_at.is_(None)).group_by(User.id)
                                .having(and_(last < now - timedelta(days=min_days), last >= now - timedelta(days=max_days)))
                                .order_by(last.desc()))).all()
    out = []
    for u, dt in rows:
        dt = dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        out.append((u, (now - dt).days))
    return out


async def _reminded() -> dict:
    async with Session() as s:
        row = await s.get(KV, "inactive_reminded")
        return json.loads(row.value) if row and row.value else {}


async def inactive_command(bot, chat_id: int) -> None:
    from .admin import _who, send
    rows = await inactive_users()
    if not rows:
        await send(bot, "😊 Неактивных нет: все, кто делал записи, писали за последние 7 дней.")
        return
    done = await _reminded()
    week_ago = (svc.local_today() - timedelta(days=7)).isoformat()
    targets = [u.id for u, _d in rows if done.get(str(u.id), "") < week_ago]
    lines = [f"💤 <b>Не записывали 7+ дней</b>: {len(rows)}", ""] + [
        f"{i}. {_who(u.first_name, u.username, u.id)} — {d} дн." + (" · 📨" if str(u.id) in done and done[str(u.id)] >= week_ago else "")
        for i, (u, d) in enumerate(rows[:30], 1)]
    if len(rows) > 30:
        lines.append(f"… и ещё {len(rows) - 30}")
    lines += ["", "📨 — уже напоминали на этой неделе."]
    markup = None
    if targets:
        key = secrets.token_hex(4)
        _pending.clear()
        _pending[key] = targets
        markup = {"inline_keyboard": [[{"text": f"📨 Напомнить ({len(targets)})", "callback_data": f"inact:y:{key}"},
                                       {"text": "✖️ Не надо", "callback_data": f"inact:n:{key}"}]]}
    await bot.send_message(chat_id, "\n".join(lines), reply_markup=markup)


async def cb_inactive(c) -> None:
    from . import admin
    if c.message.chat_id != admin.CHAT:
        await c.answer()
        return
    _, action, key = (c.data.split(":") + ["", ""])[:3]
    ids = _pending.pop(key, None)
    if action != "y" or not ids:
        await c.message.edit_text(html.escape(c.message.text or "") + ("\n\n✖️ Отменено." if action == "n" else "\n\nСписок устарел, отправьте /inactive ещё раз."))
        await c.answer()
        return
    await c.answer("Отправляю…")
    ok = fail = 0
    today = svc.local_today().isoformat()
    sent = {}
    for uid in ids:
        u = await svc.get_user(uid)
        try:
            await admin.bot_send_plain(c._bot, uid, REMIND.get(u.lang if u else "ru", REMIND["ru"]))
            ok += 1
            sent[str(uid)] = today
        except Exception:
            fail += 1
        await asyncio.sleep(0.05)
    async with Session() as s:
        row = await s.get(KV, "inactive_reminded")
        data = json.loads(row.value) if row and row.value else {}
        data.update(sent)
        if row:
            row.value = json.dumps(data)
        else:
            s.add(KV(key="inactive_reminded", value=json.dumps(data)))
        await s.commit()
    await c.message.edit_text(html.escape(c.message.text or "") + f"\n\n📨 Напоминание отправлено: {ok}" + (f", не доставлено: {fail}" if fail else ""))


# ---------- /find ----------

async def find_text(q: str) -> str:
    from .admin import _who
    q = q.strip().lstrip("@")
    if not q:
        return "Напишите так: <code>/find Алишер</code> или <code>/find ali</code>"
    variants = {q, q.lower(), q.capitalize(), q.upper()}  # SQLite lower() does not know Cyrillic
    conds = [c for v in variants for c in (User.first_name.like(f"%{v}%"), User.username.like(f"%{v}%"))]
    conds.append(func.lower(User.username).like(f"%{q.lower()}%"))
    async with Session() as s:
        users = list((await s.scalars(select(User).where(or_(*conds)).limit(20))).all())
    if not users:
        return f"Никого не нашёл по «{html.escape(q)}»."
    return "\n".join([f"🔎 <b>Найдено: {len(users)}</b>" + (" (первые 20)" if len(users) == 20 else ""), ""] + [
        f"{i}. {_who(u.first_name, u.username, u.id)} · <code>{u.id}</code>" for i, u in enumerate(users, 1)]
        + ["", "Карточка: <code>/user ID</code>"])


# ---------- morning summary ----------

async def daily_text() -> str:
    y0, y1 = _utc_day_start(1), _utc_day_start(0)
    day = (svc.local_today() - timedelta(days=1))
    async with Session() as s:
        new = await s.scalar(select(func.count()).select_from(User).where(User.created_at >= y0, User.created_at < y1)) or 0
        inv = await s.scalar(select(func.count()).select_from(User).where(User.created_at >= y0, User.created_at < y1,
                                                                          User.referred_by.is_not(None))) or 0
        base = (Entry.created_at >= y0, Entry.created_at < y1, Entry.deleted_at.is_(None))
        entries = await s.scalar(select(func.count()).select_from(Entry).where(*base)) or 0
        active = await s.scalar(select(func.count(func.distinct(Entry.user_id))).where(*base)) or 0
        total = await s.scalar(select(func.count()).select_from(User)) or 0
    paid = await _paid(y0, y1)
    from .aiusage import _days, _sum
    g = _sum(await _days([day.isoformat()]))
    from .errlog import last
    errs = sum(1 for r in last(24) if r[1] in ("ERROR", "CRITICAL"))
    return "\n".join([
        f"☀️ <b>Сводка за вчера</b> ({day:%d.%m})", "",
        f"🆕 Новых: <b>{new}</b>" + (f" (по приглашению {inv})" if inv else "") + f" · всего {total}",
        f"✍️ Активных: <b>{active}</b> · записей: <b>{entries}</b>",
        "💰 " + _money_line("Pro", paid),
        f"🤖 Gemini: <b>{g['n']}</b> запр. · ≈ ${g['usd']:.2f}" + (f" · ошибок {g['err']}" if g["err"] else ""),
        f"🧯 Ошибок бота за сутки: <b>{errs}</b>" + (" (/errors)" if errs else " ✅"),
    ])
