"""Pulim Hisobot Pro: plans, daily limits for free users, payments (card transfer reviewed in the admin group)."""
import html
import logging
from datetime import datetime, timedelta

from sqlalchemy import func, select

from . import services as svc
from .config import settings
from .db import Entry, Payment, Session, User, utcnow

log = logging.getLogger(__name__)
BOT = None  # set by setup(); used for notices that happen outside a chat update
PLAN_DAYS = {"month": 30, "m3": 90, "m6": 180, "year": 365}
REF_BONUS_DAYS = 7  # inviter gets this much Pro when the friend makes REF_ENTRIES records
REF_ENTRIES = 3


def plans() -> list[dict]:
    base = settings.pro_month_uzs
    out = []
    for pid, months, uzs, stars in (("month", 1, settings.pro_month_uzs, settings.pro_month_stars),
                                    ("m3", 3, settings.pro_3m_uzs, settings.pro_3m_stars),
                                    ("m6", 6, settings.pro_6m_uzs, settings.pro_6m_stars),
                                    ("year", 12, settings.pro_year_uzs, settings.pro_year_stars)):
        per = round(uzs / months / 100) * 100
        out.append({"id": pid, "months": months, "days": PLAN_DAYS[pid], "uzs": uzs, "stars": stars, "per_month": per,
                    "save": max(0, round(100 - uzs / (base * months) * 100)) if base else 0})
    return out


def limits() -> dict:
    """What a free user may create; None = unlimited."""
    return {"accounts": settings.free_accounts or None, "goals": settings.free_goals or None,
            "cat_budgets": settings.free_cat_budgets}


def plan(pid: str) -> dict | None:
    return next((p for p in plans() if p["id"] == pid), None)


# Founders are always Pro: OWNER_IDS from .env plus every admin of the admin group (refreshed hourly).
OWNERS: set[int] = {int(x) for x in settings.owner_ids.replace(" ", "").split(",") if x.lstrip("-").isdigit()}
_group_admins: set[int] = set()


# OWNER_IDS may also list usernames ("@name" or "name"): handy when the numeric id is not known.
OWNER_NAMES: set[str] = {x.lstrip("@").lower() for x in settings.owner_ids.replace(" ", "").split(",")
                         if x and not x.lstrip("-").isdigit()}


def is_owner(uid: int, username: str | None = None) -> bool:
    return uid in OWNERS or uid in _group_admins or bool(username and username.lower() in OWNER_NAMES)


def is_pro(user: User) -> bool:
    return is_owner(user.id, getattr(user, "username", None)) or bool(user.pro_until and svc.as_utc(user.pro_until) > utcnow())


async def owners_loop(bot) -> None:
    import asyncio
    from . import admin
    while True:
        if admin.CHAT:
            try:
                await admin.load_moved()
                try:
                    res = await bot.call("getChatAdministrators", chat_id=admin.CHAT)
                except admin.TGError as e:
                    new = (e.params or {}).get("migrate_to_chat_id")
                    if not new:
                        raise
                    await admin.moved(int(new))
                    res = await bot.call("getChatAdministrators", chat_id=admin.CHAT)
                _group_admins.clear()
                _group_admins.update(m["user"]["id"] for m in res or [] if not m["user"].get("is_bot"))
            except Exception as e:
                log.info("admin list not loaded: %s", e)
        await asyncio.sleep(3600)


def usage(user: User) -> dict:
    today = svc.local_today().isoformat()
    fresh = user.usage_day != today
    return {"pro": is_pro(user), "owner": is_owner(getattr(user, "real_id", user.id), user.username), "trial": trial_available(user), "trial_days": settings.trial_days,
            "pro_until": svc.as_utc(user.pro_until).isoformat() if is_pro(user) and user.pro_until else None,
            "ai_used": 0 if fresh else (user.usage_ai or 0), "ai_limit": settings.free_ai_daily,
            "media_used": 0 if fresh else (user.usage_media or 0), "media_limit": settings.free_media_daily}


async def consume(uid: int, kind: str) -> bool:
    """Count one AI use ("ai" text or "media" voice/photo). False when a free user is over today's limit."""
    today = svc.local_today().isoformat()
    async with Session() as s:
        user = await s.get(User, uid)
        if not user:
            return True
        if user.usage_day != today:
            user.usage_day, user.usage_ai, user.usage_media = today, 0, 0
        field, limit = ("usage_ai", settings.free_ai_daily) if kind == "ai" else ("usage_media", settings.free_media_daily)
        used = getattr(user, field) or 0
        if not is_pro(user) and used >= limit:
            await s.commit()
            return False
        setattr(user, field, used + 1)
        await s.commit()
    return True


async def refund(uid: int, kind: str) -> None:
    """Give a use back when the AI failed."""
    async with Session() as s:
        user = await s.get(User, uid)
        field = "usage_ai" if kind == "ai" else "usage_media"
        if user and (getattr(user, field) or 0) > 0:
            setattr(user, field, getattr(user, field) - 1)
            await s.commit()


async def grant(uid: int, days: int) -> datetime | None:
    """Add days of Pro (on top of the current period). days <= 0 takes Pro away."""
    async with Session() as s:
        user = await s.get(User, uid)
        if not user:
            return None
        if days <= 0:
            user.pro_until = None
        else:
            start = max(svc.as_utc(user.pro_until), utcnow()) if user.pro_until else utcnow()
            user.pro_until = start + timedelta(days=days)
        await s.commit()
        return user.pro_until


async def pro_count() -> int:
    async with Session() as s:
        return await s.scalar(select(func.count()).select_from(User).where(User.pro_until > utcnow())) or 0


def until_text(dt: datetime | None) -> str:
    return svc.as_utc(dt).astimezone(settings.tz).strftime("%d.%m.%Y") if dt else "—"


# ---------- payments ----------

async def new_payment(uid: int, pid: str, method: str) -> Payment:
    p = plan(pid)
    async with Session() as s:
        # one open card request per user: an older unpaid one is replaced
        if method == "card":
            for old in (await s.scalars(select(Payment).where(Payment.user_id == uid, Payment.method == "card",
                                                              Payment.status == "pending"))).all():
                old.status = "rejected"
        pay = Payment(user_id=uid, plan=pid, method=method, amount=p["stars"] if method == "stars" else p["uzs"])
        s.add(pay)
        await s.commit()
        return pay


async def get_payment(pid: int) -> Payment | None:
    async with Session() as s:
        return await s.get(Payment, pid)


async def update_payment(pid: int, **fields) -> None:
    async with Session() as s:
        pay = await s.get(Payment, pid)
        if pay:
            for k, v in fields.items():
                setattr(pay, k, v)
            await s.commit()


async def payment_for_reply(uid: int, msg_id: int) -> Payment | None:
    async with Session() as s:
        return await s.scalar(select(Payment).where(Payment.user_id == uid, Payment.prompt_msg_id == msg_id,
                                                    Payment.status == "pending"))


async def complete(pay_id: int, charge_id: str | None = None) -> datetime | None:
    """Mark paid and extend Pro. Safe to call twice."""
    async with Session() as s:
        pay = await s.get(Payment, pay_id)
        if not pay or pay.status == "paid":
            return None
        pay.status, pay.paid_at, pay.charge_id = "paid", utcnow(), charge_id or pay.charge_id
        uid, days = pay.user_id, PLAN_DAYS.get(pay.plan, 30)
        await s.commit()
    return await grant(uid, days)


# ---------- invite bonus ----------

async def check_referral(uid: int) -> None:
    """When an invited user makes REF_ENTRIES records, the inviter gets REF_BONUS_DAYS of Pro (once per friend)."""
    async with Session() as s:
        user = await s.get(User, uid)
        if not user or not user.referred_by or user.ref_rewarded:
            return
        n = await s.scalar(select(func.count()).select_from(Entry).where(Entry.user_id == uid, Entry.deleted_at.is_(None)))
        if (n or 0) < REF_ENTRIES:
            return
        user.ref_rewarded = True
        inviter = user.referred_by
        friend = user.first_name or "…"
        await s.commit()
    until = await grant(inviter, REF_BONUS_DAYS)
    if until and BOT:
        inv = await svc.get_user(inviter)
        ru = (inv.lang if inv else "uz") == "ru"
        text = (f"🎁 Ваш друг {html.escape(friend)} начал вести учёт! Вам +{REF_BONUS_DAYS} дней Pro — до {until_text(until)}."
                if ru else f"🎁 Do'stingiz {html.escape(friend)} hisob yuritishni boshladi! Sizga +{REF_BONUS_DAYS} kun Pro — {until_text(until)} gacha.")
        try:
            await BOT.send_message(inviter, text)
        except Exception as e:
            log.info("bonus notice failed: %s", e)


# ---------- free trial and end-of-Pro notices ----------

async def start_trial(uid: int) -> datetime | None:
    """settings.trial_days of Pro, once per user. None if already used, already Pro, or trials are off."""
    if settings.trial_days <= 0:
        return None
    async with Session() as s:
        user = await s.get(User, uid)
        if not user or user.trial_used or is_pro(user):
            return None
        user.trial_used = True
        user.pro_until = utcnow() + timedelta(days=settings.trial_days)
        await s.commit()
        until, name, uname = user.pro_until, user.first_name, user.username
    if BOT:
        from . import admin
        try:
            await admin.send(BOT, f"🎁 <b>Пробный Pro включён</b>\n\n👤 {admin._who(name, uname, uid)}\n🆔 <code>{uid}</code>\n"
                                  f"⏳ {settings.trial_days} дн., до {until_text(until)}")
        except Exception as e:  # the admin notice must never break the trial itself
            log.warning("trial notice: %s", e)
    return until


def trial_available(user: User) -> bool:
    return settings.trial_days > 0 and not user.trial_used and not is_pro(user)


async def pro_notices(bot) -> None:
    """"Pro ends tomorrow — extend?" one day before the end, and "Pro has ended" once after it (trial or paid)."""
    from .bot import pro_keyboard
    from .texts import t
    now = utcnow()
    async with Session() as s:
        users = (await s.scalars(select(User).where(User.pro_until.is_not(None),
                                                    User.pro_until > now - timedelta(days=2),
                                                    User.pro_until < now + timedelta(days=1)))).all()
    for u in users:
        if is_owner(u.id):
            continue
        until = svc.as_utc(u.pro_until)
        stamp = until.strftime("%Y%m%d%H%M")
        if until > now:
            key, text = f"1d:{stamp}", t("pro_ends_soon", u.lang, until=until_text(until), days=settings.trial_days)
        else:
            key, text = f"end:{stamp}", t("pro_ended", u.lang, ai=settings.free_ai_daily, media=settings.free_media_daily)
        if u.pro_notice == key:
            continue
        try:
            await bot.send_message(u.id, text, reply_markup=pro_keyboard(u.lang, u.id))
        except Exception as e:
            log.info("pro notice to %s failed: %s", u.id, e)
        async with Session() as s:
            x = await s.get(User, u.id)
            x.pro_notice = key
            await s.commit()


def setup(bot) -> None:
    global BOT
    BOT = bot
    svc.ENTRY_HOOKS.append(check_referral)


async def notify_paid(pay_id: int, until, detail: str = "") -> None:
    """Tell the payer and the admin group about an online payment."""
    if not BOT or not until:
        return
    from . import admin
    from .texts import money, t
    pay = await get_payment(pay_id)
    user = await svc.get_user(pay.user_id)
    lang = user.lang if user else "ru"
    try:
        await BOT.send_message(pay.user_id, t("pay_ok", lang, until=until_text(until)))
    except Exception as e:
        log.info("pay notice failed: %s", e)
    if admin.CHAT and user:
        try:
            await admin.send(BOT, f"💳 <b>Онлайн-оплата Pro</b>\n\n👤 {admin._who(user.first_name, user.username, user.id)}\n"
                                  f"📦 {t('plan_' + pay.plan, 'ru')} — {money(pay.amount, 'ru')}\n"
                                  + (f"🏦 {html.escape(detail)}\n" if detail else "") + f"Pro до {until_text(until)}")
        except Exception as e:
            log.info("admin pay notice failed: %s", e)


def pay_link(pid: str, amount: int | None = None) -> str:
    link = {"month": settings.pay_link_month, "year": settings.pay_link_year}.get(pid) or settings.pay_link
    # a Click merchant link (my.click.uz/services/pay?service_id=..) can carry the sum; a QR/business link can't
    if link and amount and "click.uz" in link and "service_id=" in link and "amount=" not in link:
        link += ("&" if "?" in link else "?") + f"amount={amount}"
    return link


def is_click(link: str) -> bool:
    return "click.uz" in (link or "").lower()


def click_ussd(link: str, amount: int) -> str:
    """Click Business QR link (indoor.click.uz/pay?id=0117435) -> USSD code *880*0117435*24900# with the exact sum."""
    import re
    m = re.search(r"indoor\.click\.uz/pay\?(?:.*&)?id=(\d+)", link or "")
    return f"*880*{m.group(1)}*{amount}#" if m and amount else ""


def manual_enabled() -> bool:
    """Manual payments (card transfer or payment link) checked by the admin in the group."""
    return bool(settings.pay_card or settings.pay_link or settings.pay_link_month or settings.pay_link_year)
