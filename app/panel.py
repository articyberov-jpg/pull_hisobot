"""Owner web panel for a PC browser (/panel): users, subscriptions, AI usage and bot settings.

Login: /panel in the admin group sends the owner a private link with a signed 12-hour token. Every API call
checks the token and that the person is listed in OWNER_IDS (admins of the admin group are not enough)."""
import hashlib
import hmac
import time
from datetime import timedelta

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy import delete, func, or_, select

from . import pro
from . import services as svc
from .config import settings
from .db import Entry, Payment, Session, User, utcnow

router = APIRouter(prefix="/api/panel")
TTL = 12 * 3600


def _sign(payload: str) -> str:
    key = hmac.new(b"PullHisobotPanel", settings.bot_token.encode(), hashlib.sha256).digest()
    return hmac.new(key, payload.encode(), hashlib.sha256).hexdigest()[:40]


def make_token(uid: int) -> str:
    payload = f"{uid}.{int(time.time()) + TTL}"
    return f"{payload}.{_sign(payload)}"


def is_panel_owner(uid: int, username: str | None) -> bool:
    """Only the people in OWNER_IDS (by id or @username), not every admin of the admin group."""
    return uid in pro.OWNERS or bool(username and username.lower() in pro.OWNER_NAMES)


def link(uid: int) -> str:
    return f"{settings.webapp_url}/panel#t={make_token(uid)}"


async def _owner(authorization: str = Header(default="")) -> int:
    tok = authorization.removeprefix("Bearer ").strip()
    try:
        uid, exp, sig = tok.split(".")
        ok = hmac.compare_digest(sig, _sign(f"{uid}.{exp}")) and int(exp) > time.time()
    except ValueError:
        ok = False
    if not ok:
        raise HTTPException(401, "login expired")
    u = await svc.get_user(int(uid))
    if not is_panel_owner(int(uid), u.username if u else None):
        raise HTTPException(403, "not an owner")
    return int(uid)


def _day(dt) -> str:
    return svc.as_utc(dt).astimezone(svc.TZ).date().isoformat() if dt else ""


@router.get("/stats")
async def stats(authorization: str = Header(default="")):
    await _owner(authorization)
    from .aiusage import _days, _sum
    now = utcnow()
    w, m = await svc.user_stats(7), await svc.user_stats(30)
    d1 = await svc.user_stats(1)
    since = now - timedelta(days=29)
    async with Session() as s:
        pro_n = await s.scalar(select(func.count()).select_from(User).where(User.pro_until > now)) or 0
        trials = await s.scalar(select(func.count()).select_from(User).where(User.trial_used.is_(True))) or 0
        paid = (await s.execute(select(Payment.method, func.count(), func.coalesce(func.sum(Payment.amount), 0))
                                .where(Payment.status == "paid", Payment.method != "admin", Payment.paid_at >= since)
                                .group_by(Payment.method))).all()
        pending = await s.scalar(select(func.count()).select_from(Payment).where(Payment.status == "proof")) or 0
        new_rows = (await s.execute(select(User.created_at).where(User.created_at >= since))).scalars().all()
        act_rows = (await s.execute(select(Entry.created_at, Entry.user_id).where(
            Entry.created_at >= since, Entry.deleted_at.is_(None)))).all()
    days = [(svc.local_today() - timedelta(days=i)).isoformat() for i in range(29, -1, -1)]
    new_by = {d: 0 for d in days}
    for c in new_rows:
        new_by[_day(c)] = new_by.get(_day(c), 0) + 1
    act_by: dict[str, set] = {d: set() for d in days}
    ent_by = {d: 0 for d in days}
    for c, uid in act_rows:
        k = _day(c)
        act_by.setdefault(k, set()).add(uid)
        ent_by[k] = ent_by.get(k, 0) + 1
    gem = _sum(await _days([(svc.local_today() - timedelta(days=i)).isoformat() for i in range(7)]))
    return {
        "users": {"total": w["total"], "new1": d1["new"], "new7": w["new"], "new30": m["new"],
                  "active1": d1["active"], "active7": w["active"], "active30": m["active"], "invited30": m["invited"]},
        "pro": {"active": pro_n, "trials_used": trials, "pending_proofs": pending,
                "paid30": {meth: {"n": n, "sum": int(a)} for meth, n, a in paid}},
        "ai7": {"requests": gem["n"], "errors": gem["err"], "usd": round(gem["usd"], 3), "models": gem["models"],
                "purpose": gem["purpose"]},
        "days": [{"day": d, "new": new_by.get(d, 0), "active": len(act_by.get(d, ())), "entries": ent_by.get(d, 0)}
                 for d in days],
    }


@router.get("/users")
async def users(q: str = "", filter: str = "all", page: int = 1, authorization: str = Header(default="")):
    await _owner(authorization)
    now = utcnow()
    size = 50
    async with Session() as s:
        last = select(Entry.user_id, func.max(Entry.created_at).label("last"), func.count(Entry.id).label("n")) \
            .where(Entry.deleted_at.is_(None)).group_by(Entry.user_id).subquery()
        qy = select(User, last.c.last, last.c.n).outerjoin(last, last.c.user_id == User.id)
        q = q.strip().lstrip("@")
        if q:
            conds = [User.first_name.ilike(f"%{q}%"), User.username.ilike(f"%{q}%")]
            if q.isdigit():
                conds.append(User.id == int(q))
            qy = qy.where(or_(*conds))
        if filter == "pro":
            qy = qy.where(User.pro_until > now)
        elif filter == "trial":
            qy = qy.where(User.trial_used.is_(True), User.pro_until > now)
        elif filter == "inactive":
            qy = qy.where(or_(last.c.last.is_(None), last.c.last < now - timedelta(days=14)))
        elif filter == "family":
            qy = qy.where(User.family_owner.is_not(None))
        total = await s.scalar(select(func.count()).select_from(qy.subquery())) or 0
        rows = (await s.execute(qy.order_by(User.created_at.desc()).offset((page - 1) * size).limit(size))).all()
    out = []
    for u, last_at, n in rows:
        out.append({"id": u.id, "name": u.first_name, "username": u.username, "lang": u.lang,
                    "created": svc.as_utc(u.created_at).isoformat() if u.created_at else None,
                    "last": svc.as_utc(last_at).isoformat() if last_at else None, "entries": n or 0,
                    "pro_until": svc.as_utc(u.pro_until).isoformat() if u.pro_until and svc.as_utc(u.pro_until) > now else None,
                    "owner": pro.is_owner(u.id, u.username), "trial_used": bool(u.trial_used),
                    "family_owner": u.family_owner, "referred_by": u.referred_by})
    return {"total": total, "page": page, "pages": max(1, -(-total // size)), "users": out}


class ProIn(BaseModel):
    days: int


@router.post("/users/{uid}/pro")
async def set_pro(uid: int, body: ProIn, authorization: str = Header(default="")):
    await _owner(authorization)
    until = await pro.grant(uid, body.days)
    if body.days > 0:
        async with Session() as s:
            s.add(Payment(user_id=uid, plan=f"{body.days}d", method="admin", amount=0, status="paid", paid_at=utcnow()))
            await s.commit()
    return {"pro_until": svc.as_utc(until).isoformat() if until else None}


@router.post("/users/{uid}/wipe")
async def wipe(uid: int, authorization: str = Header(default="")):
    """Delete the person's records and settings; the account (Pro, trial, language) stays."""
    await _owner(authorization)
    await svc.delete_all_data(uid)
    return {"ok": True}


@router.delete("/users/{uid}")
async def remove(uid: int, authorization: str = Header(default="")):
    """Delete the account and everything in it. If the person writes to the bot again, it starts as new."""
    me = await _owner(authorization)
    if uid == me:
        raise HTTPException(400, "cannot delete yourself")
    await svc.delete_all_data(uid)
    async with Session() as s:
        from .db import Account, Category, KV
        await s.execute(delete(Category).where(Category.user_id == uid))
        await s.execute(delete(Account).where(Account.user_id == uid))
        members = (await s.scalars(select(User).where(User.family_owner == uid))).all()
        for m in members:
            m.family_owner = None
        await s.execute(delete(User).where(User.id == uid))
        await s.commit()
    return {"ok": True}


@router.get("/payments")
async def payments(authorization: str = Header(default="")):
    await _owner(authorization)
    async with Session() as s:
        rows = (await s.execute(select(Payment, User.first_name, User.username).outerjoin(User, User.id == Payment.user_id)
                                .order_by(Payment.created_at.desc()).limit(100))).all()
    return [{"id": p.id, "user_id": p.user_id, "name": n, "username": un, "plan": p.plan, "method": p.method,
             "amount": p.amount, "status": p.status,
             "created": svc.as_utc(p.created_at).isoformat() if p.created_at else None,
             "paid": svc.as_utc(p.paid_at).isoformat() if p.paid_at else None} for p, n, un in rows]


@router.get("/settings")
async def bot_settings(authorization: str = Header(default="")):
    """What the bot runs with now. Secrets are never sent, only whether they are set."""
    await _owner(authorization)
    from . import ai, admin
    st = settings
    return {
        "plans": pro.plans(),
        "limits": {"free_ai_daily": st.free_ai_daily, "free_media_daily": st.free_media_daily, "trial_days": st.trial_days,
                   **{k: v for k, v in pro.limits().items()}},
        "ai": {"gemini_key": bool(st.gemini_api_key), "gemini_model": getattr(ai, "_working_model", None) or st.gemini_model,
               "fallback_models": list(getattr(ai, "FALLBACK_MODELS", [])), "groq_key": bool(st.groq_api_key),
               "groq_model": st.groq_model},
        "bot": {"mode": st.bot_mode, "webapp_url": st.webapp_url, "tz": st.tz_name, "daily_report_time": st.daily_report_time,
                "admin_report_time": st.admin_report_time, "admin_chat": admin.CHAT, "support_chat": admin.sup_chat(),
                "owners": sorted(pro.OWNERS) + sorted("@" + n for n in pro.OWNER_NAMES),
                "db": st.database_url.split("://", 1)[0]},
        "payments": {"click": bool(st.pay_link), "card": bool(st.pay_card),
                     "multicard": bool(st.multicard_app_id), "stars": True},
    }
