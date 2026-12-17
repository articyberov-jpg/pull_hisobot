"""REST API for the Mini App. Every request is authenticated with Telegram WebApp initData."""
import asyncio
import logging
import csv
import hashlib
import hmac
import io
import json
import time
import datetime as dt
from datetime import date, timedelta
from urllib.parse import parse_qsl

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field

from . import apptoken
from .rates import RateError
from . import services as svc
from .ai import AIError, monthly_tip, parse_media, parse_text
from .config import settings
from .db import Category, Session
from .texts import BUILTIN, category_name, subcategory_name

router = APIRouter(prefix="/api")
INIT_DATA_TTL = 7 * 24 * 3600


def validate_init_data(init_data: str) -> dict:
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received = pairs.pop("hash", None)
    if not received:
        raise HTTPException(401, "no hash")
    check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", settings.bot_token.encode(), hashlib.sha256).digest()
    calc = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calc, received):
        # Newer clients may add a third-party "signature" field; it is part of the data-check string, so a mismatch
        # here almost always means the Mini App was opened from a different bot than BOT_TOKEN.
        raise HTTPException(401, "bad hash (BOT_TOKEN?)")
    if time.time() - int(pairs.get("auth_date", "0")) > INIT_DATA_TTL:
        raise HTTPException(401, "expired")
    return json.loads(pairs.get("user", "{}"))


PIN_TTL = 12 * 3600
PIN_FREE_PATHS = {"/api/me", "/api/pin/verify", "/api/bio/verify", "/api/bot"}
_pin_fails: dict[int, list[float]] = {}


def pin_hash(uid: int, pin: str) -> str:
    return hashlib.sha256(f"{uid}:{pin}:{settings.bot_token[-12:]}".encode()).hexdigest()


def pin_token(user) -> str:
    exp = int(time.time()) + PIN_TTL
    sig = hmac.new(settings.bot_token.encode(), f"pin:{user.id}:{exp}:{user.pin_hash}".encode(), hashlib.sha256).hexdigest()[:32]
    return f"{exp}.{sig}"


def pin_ok(user, token: str) -> bool:
    if not user.pin_hash:
        return True
    try:
        exp, sig = token.split(".")
        good = hmac.new(settings.bot_token.encode(), f"pin:{user.id}:{exp}:{user.pin_hash}".encode(),
                        hashlib.sha256).hexdigest()[:32]
        return hmac.compare_digest(sig, good) and int(exp) > time.time()
    except (ValueError, AttributeError):
        return False


async def current_user(request: Request, x_pin_token: str = Header(default=""), pin: str = Query(default=""),
                       x_telegram_init_data: str = Header(default=""), init: str = Query(default=""),
                       x_app_token: str = Header(default=""), t: str = Query(default="")):
    user = await _identify(x_telegram_init_data, init, x_app_token, t)
    request.state.pin_ok = pin_ok(user, x_pin_token or pin)
    if not request.state.pin_ok and request.url.path not in PIN_FREE_PATHS:
        raise HTTPException(423, "pin required")
    return await svc.resolve(user)  # family members see the shared budget


async def _identify(x_telegram_init_data: str, init: str, x_app_token: str, t: str):
    # Query params are only for file downloads (Telegram.WebApp.downloadFile cannot send headers).
    x_telegram_init_data = x_telegram_init_data or init
    token = x_app_token or t
    if x_telegram_init_data:
        tg = validate_init_data(x_telegram_init_data)
    elif token:
        uid = apptoken.verify(token)
        if uid is None:
            raise HTTPException(401, "bad link token")
        from .db import Session, User
        async with Session() as s:
            known = await s.get(User, uid)
        if not known:
            raise HTTPException(401, "unknown user")
        return known
    elif settings.dev_user_id:
        tg = {"id": settings.dev_user_id, "first_name": "Dev"}
    else:
        raise HTTPException(401, "no initData")
    user, _ = await svc.get_or_create_user(int(tg["id"]), tg.get("first_name", ""), tg.get("username"),
                                           tg.get("language_code"))
    return user


def cat_json(c: Category, lang: str) -> dict:
    return {"id": c.id, "kind": c.kind, "key": c.key, "name": category_name(c, lang), "icon": c.icon,
            "color": c.color, "custom": c.key is None}


def sub_json(x, lang: str) -> dict:
    return {"id": x.id, "category_id": x.category_id, "name": subcategory_name(x, lang), "custom": x.key is None}


def entry_json(e) -> dict:
    local = svc.as_utc(e.occurred_at).astimezone(svc.TZ)
    return {"id": e.id, "kind": e.kind, "amount": e.amount, "category_id": e.category_id,
            "subcategory_id": e.subcategory_id, "account_id": e.account_id,
            "description": e.description, "date": local.date().isoformat(), "time": local.strftime("%H:%M"),
            "source": e.source, "batch": e.batch, "orig_currency": e.orig_currency, "orig_amount": e.orig_amount,
            "fx_rate": e.fx_rate, "author_id": getattr(e, "author_id", None)}


def _is_pro(user) -> bool:
    from . import pro
    return pro.is_pro(user)


def _is_owner(uid: int, username: str | None = None) -> bool:
    from . import pro
    return pro.is_owner(uid, username)


@router.get("/bot")
async def bot_info():
    """Public: the bot's username, for the "open in Telegram" fallback button."""
    from .bot import BOT_USERNAME_ANY
    return {"username": BOT_USERNAME_ANY}


@router.get("/me")
async def me(request: Request, user=Depends(current_user)):
    created = svc.real_of(user).created_at
    info = {"id": svc.real_of(user).id, "is_new": bool(created and svc.utcnow() - svc.as_utc(created) < timedelta(days=3)),
            "first_name": user.first_name, "username": user.username, "lang": user.lang,
            "daily_report": user.daily_report, "weekly_report": user.weekly_report, "reminders": user.reminders,
            "report_time": user.report_time or settings.daily_report_time, "theme": user.theme or "auto",
            "currency": user.currency or "UZS", "pin": bool(user.pin_hash), "bio": bool(user.pin_hash and user.bio_hash),
            "pro": _is_pro(user), "owner": _is_owner(svc.real_of(user).id, user.username),
            "pro_until": svc.as_utc(user.pro_until).isoformat() if user.pro_until else None,
            "avatar": user.avatar or "", "avatar_img": user.avatar_img if user.avatar == "photo" else None}
    if not request.state.pin_ok:
        return {"locked": True, "user": info}
    cats, accs, subs, fam = await asyncio.gather(svc.categories(user.id), svc.accounts(user.id),
                                                 svc.subcategories(user.id), _family_brief(user))
    from .bot import BOT_USERNAME_ANY
    return {
        "user": info,
        "bot_username": BOT_USERNAME_ANY,
        "categories": [cat_json(c, user.lang) for c in cats],
        "subcategories": [sub_json(x, user.lang) for x in subs],
        "accounts": [{"id": a.id, "kind": a.kind, "name": svc.account_label(a, user.lang),
                      "start_balance": a.start_balance, "is_default": a.is_default,
                      "currency": a.currency or "UZS", "bank": a.bank, "network": a.network, "color": a.color,
                      "private": bool(a.private_to)} for a in accs],
        "ai": bool(settings.gemini_api_key),
        "family": fam,
    }


async def _family_brief(user):
    real = svc.real_of(user)
    if not (real.family_owner or real.family_token):
        return {"role": "none", "people": []}
    from . import family
    return await family.info(user)


@router.get("/rates")
async def rates_board(user=Depends(current_user)):
    from .rates import board
    try:
        return await board()
    except Exception:
        raise HTTPException(503, "rate")


@router.get("/summary")
async def summary(user=Depends(current_user)):
    today = svc.local_today()
    a, b = svc.month_bounds(today)
    ms, me_ = svc.local_range(a, b)
    # Independent reads run side by side: on a remote database each one is a network round trip.
    from . import streaks, support
    month, bal, recent, (all_in, all_out), accs, spent, st, sup = await asyncio.gather(
        svc.totals(user.id, ms, me_), svc.balance(user.id), svc.list_entries(user.id, limit=8),
        svc.all_time(user.id), svc.accounts(user.id), svc.today_spent(user.id),
        streaks.info(svc.real_of(user).id, user.id), support.unread(svc.real_of(user).id))
    native = {}
    for a in accs:
        if (a.currency or "UZS") != "UZS":
            try:
                from .rates import rate as cbu_rate
                native[str(a.id)] = round(bal.get(a.id, 0) / (await cbu_rate(a.currency))[0], 2)
            except Exception:
                pass
    return {"today_spent": spent, "balance": sum(bal.values()), "streak": {"days": st["days"], "today": st["today"]}, "support_unread": sup,
            "balances": {str(k): v for k, v in bal.items()},
            "month_income": month["income"], "month_expense": month["expense"],
            "all_income": all_in, "all_expense": all_out, "balances_native": native,
            "recent": [entry_json(e) for e in recent]}


@router.get("/entries")
async def entries(start: date | None = None, end: date | None = None, q: str | None = None, kind: str | None = None,
                  category_id: int | None = None, deleted: bool = False, limit: int = 300, offset: int = 0,
                  who: int | None = None, user=Depends(current_user)):
    s = svc.local_range(start, start)[0] if start else None
    e = svc.local_range(end + timedelta(days=1), end)[0] if end else None
    rows = await svc.list_entries(user.id, s, e, q, kind, category_id, deleted, min(limit, 1000), offset, author=who)
    return {"entries": [entry_json(x) for x in rows]}


class EntryIn(BaseModel):
    kind: str = Field(pattern="^(expense|income)$")
    amount: int = Field(gt=0, lt=10**13)
    category_id: int | None = None
    subcategory_id: int | None = None
    account_id: int | None = None
    description: str = ""
    date: dt.date | None = None


async def _valid_sub(uid: int, category_id, sub_id):
    """The subcategory only if it belongs to this user and this category."""
    if not sub_id or not category_id:
        return None
    return sub_id if any(x.id == sub_id and x.category_id == category_id for x in await svc.subcategories(uid)) else None


async def _check_refs(uid: int, category_id, account_id):
    if category_id and category_id not in {c.id for c in await svc.categories(uid, include_archived=True)}:
        raise HTTPException(400, "category")
    if account_id and account_id not in {a.id for a in await svc.accounts(uid)}:
        raise HTTPException(400, "account")


@router.get("/suggest-category")
async def suggest_category(text: str = Query("", max_length=200), kind: str = Query("expense", pattern="^(expense|income)$"),
                           user=Depends(current_user)):
    cat, sub = await svc.suggest(user.id, text, kind)
    return {"category_id": cat, "subcategory_id": sub}


@router.post("/entries")
async def add_entry(body: EntryIn, user=Depends(current_user)):
    if not body.category_id:
        if body.description.strip():
            body.category_id, body.subcategory_id = await svc.suggest(user.id, body.description, body.kind)
        if not body.category_id:
            other = "other" if body.kind == "expense" else "other_in"
            body.category_id = next((c.id for c in await svc.categories(user.id, body.kind) if c.key == other), None)
    await _check_refs(user.id, body.category_id, body.account_id)
    sub = await _valid_sub(user.id, body.category_id, body.subcategory_id)
    e = await svc.create_entry(user.id, body.kind, body.amount, body.category_id, body.account_id,
                               body.description.strip()[:200], body.date, subcategory_id=sub)
    from . import streaks, budget_alerts
    st = await streaks.after_save(_bot_soft(), user)
    await budget_alerts.check(_bot_soft(), user, [e])
    return {**entry_json(e), "streak": {"days": st["days"], "milestone": st.get("milestone")} if st else None}


@router.put("/entries/{entry_id}")
async def edit_entry(entry_id: int, body: EntryIn, user=Depends(current_user)):
    await _check_refs(user.id, body.category_id, body.account_id)
    fields = dict(kind=body.kind, amount=body.amount, category_id=body.category_id, account_id=body.account_id,
                  description=body.description.strip()[:200],
                  subcategory_id=await _valid_sub(user.id, body.category_id, body.subcategory_id))
    old = await svc.get_entry(user.id, entry_id)
    if not old:
        raise HTTPException(404)
    if body.date and body.date != svc.as_utc(old.occurred_at).astimezone(svc.TZ).date():
        fields["occurred_at"] = svc.local_range(body.date, body.date)[0] + timedelta(hours=12)
    e = await svc.update_entry(user.id, entry_id, **fields)
    return entry_json(e)


@router.delete("/entries/{entry_id}")
async def remove_entry(entry_id: int, user=Depends(current_user)):
    return {"deleted": await svc.delete_entries(user.id, [entry_id])}


class BulkIn(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=1000)
    restore: bool = False


@router.post("/entries/bulk-delete")
async def bulk_delete(body: BulkIn, user=Depends(current_user)):
    """Delete (or restore) many entries at once: the selection in History."""
    return {"count": await svc.delete_entries(user.id, body.ids, restore=body.restore)}


@router.post("/entries/{entry_id}/restore")
async def restore_entry(entry_id: int, user=Depends(current_user)):
    return {"restored": await svc.delete_entries(user.id, [entry_id], restore=True)}


async def _custom(uid):
    return [(c.kind, c.name) for c in await svc.categories(uid) if not c.key]


class ParseIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


@router.post("/parse")
async def parse(body: ParseIn, user=Depends(current_user)):
    from . import pro
    use_ai = await pro.consume(user.id, "ai")
    items = await parse_text(body.text, svc.local_today(), await _custom(user.id), user.lang, user.currency or "UZS",
                             use_ai=use_ai)
    try:
        saved = await svc.save_parsed(user.id, items, "app", body.text) if items else []
    except RateError:
        raise HTTPException(503, "rate")
    return {"entries": [entry_json(e) for e in saved], "ai_limit": not use_ai}


@router.post("/parse-media")
async def parse_file(file: UploadFile = File(...), mode: str = Form("photo"), user=Depends(current_user)):
    from . import pro
    data = await file.read()
    if len(data) > 20 * 1024 * 1024:
        raise HTTPException(413, "too big")
    if not await pro.consume(user.id, "media"):
        raise HTTPException(402, "limit")
    try:
        items = await parse_media(data, file.content_type or "image/jpeg", svc.local_today(), await _custom(user.id),
                                  "voice" if mode == "voice" else "photo", user.lang,
                                  user.currency or "UZS")
    except AIError:
        await pro.refund(user.id, "media")
        raise HTTPException(503, "ai")
    try:
        saved = await svc.save_parsed(user.id, items, "voice" if mode == "voice" else "photo") if items else []
    except RateError:
        raise HTTPException(503, "rate")
    return {"entries": [entry_json(e) for e in saved]}


@router.get("/report")
async def report(month: str | None = None, user=Depends(current_user)):
    today = svc.local_today()
    y, m = (map(int, month.split("-")) if month else (today.year, today.month))
    return await svc.month_report(user.id, y, m)


_tip_cache: dict[tuple, str] = {}


@router.get("/tip")
async def tip(month: str | None = None, user=Depends(current_user)):
    today = svc.local_today()
    y, m = (map(int, month.split("-")) if month else (today.year, today.month))
    key = (user.id, y, m, today.isoformat(), user.lang)
    if key in _tip_cache:
        return {"tip": _tip_cache[key]}
    r = await svc.month_report(user.id, y, m)
    if not r["count"]:
        return {"tip": None}
    cats = {c.id: c for c in await svc.categories(user.id, include_archived=True)}
    lines = [f"Month {y}-{m:02d}, day {r['elapsed']} of {r['days']}. Spent {r['expense']}, income {r['income']}, "
             f"forecast by month end {r['forecast']}. Entries: {r['count']}."]
    for row in r["by_category"]["expense"][:6]:
        lines.append(f"- {category_name(cats.get(row['category_id']), 'ru')}: {row['amount']} ({row['count']} entries)")
    for bg in r["budgets"]:
        name = "total" if bg["category_id"] is None else category_name(cats.get(bg["category_id"]), "ru")
        lines.append(f"Budget {name}: limit {bg['limit']}, spent {bg['spent']}")
    text = await monthly_tip("\n".join(lines), user.lang)
    if text:
        _tip_cache[key] = text
    return {"tip": text}


class SettingsIn(BaseModel):
    lang: str | None = Field(default=None, pattern="^(uz|ru)$")
    daily_report: bool | None = None
    weekly_report: bool | None = None
    reminders: bool | None = None
    report_time: str | None = Field(default=None, pattern="^([01][0-9]|2[0-3]):[0-5][0-9]$")
    theme: str | None = Field(default=None, pattern="^(auto|light|dark)$")
    currency: str | None = Field(default=None, pattern="^[A-Z]{3}$")
    avatar: str | None = Field(default=None, pattern="^(|tg|photo|[mf][0-9]{1,2})$")


class AvatarIn(BaseModel):
    img: str = Field(min_length=100, max_length=150_000, pattern="^data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$")


@router.post("/avatar")
async def upload_avatar(body: AvatarIn, user=Depends(current_user)):
    await svc.set_user(svc.real_of(user).id, avatar="photo", avatar_img=body.img)
    return {"ok": True}


@router.patch("/settings")
async def update_settings(body: SettingsIn, user=Depends(current_user)):
    fields = {k: v for k, v in body.model_dump().items() if v is not None}
    if "currency" in fields:  # the budget's default currency belongs to the budget owner
        await svc.set_user(user.id, currency=fields.pop("currency"))
    if fields.get("avatar") is not None and fields["avatar"] != "photo":
        fields["avatar_img"] = None  # switching away from an own photo drops it
    if fields:
        await svc.set_user(svc.real_of(user).id, **fields)
    return {"ok": True}


class CategoryIn(BaseModel):
    kind: str = Field(pattern="^(expense|income)$")
    name: str = Field(min_length=1, max_length=40)
    icon: str = Field(default="📦", max_length=8)
    color: str = Field(default="#64748B", pattern="^#[0-9A-Fa-f]{6}$")


@router.post("/categories")
async def add_category(body: CategoryIn, user=Depends(current_user)):
    if body.name.strip().lower() in {v[user.lang].lower() for v in BUILTIN.values()}:
        raise HTTPException(400, "exists")
    async with Session() as s:
        c = Category(user_id=user.id, kind=body.kind, name=body.name.strip(), icon=body.icon, color=body.color, sort=500)
        s.add(c)
        await s.commit()
        return cat_json(c, user.lang)


@router.delete("/categories/{cat_id}")
async def archive_category(cat_id: int, user=Depends(current_user)):
    async with Session() as s:
        c = await s.get(Category, cat_id)
        if not c or c.user_id != user.id or c.key in ("other", "other_in"):
            raise HTTPException(400)
        c.archived = True
        await s.commit()
    return {"ok": True}


class SubcategoryIn(BaseModel):
    category_id: int
    name: str = Field(min_length=1, max_length=40)


@router.post("/subcategories")
async def add_subcategory(body: SubcategoryIn, user=Depends(current_user)):
    if body.category_id not in {c.id for c in await svc.categories(user.id)}:
        raise HTTPException(400, "category")
    name = body.name.strip()
    if not name:
        raise HTTPException(400, "name")
    if any(x.category_id == body.category_id and subcategory_name(x, user.lang).lower() == name.lower()
           for x in await svc.subcategories(user.id)):
        raise HTTPException(400, "exists")
    return sub_json(await svc.add_subcategory(user.id, body.category_id, name), user.lang)


@router.delete("/subcategories/{sub_id}")
async def remove_subcategory(sub_id: int, user=Depends(current_user)):
    if not await svc.delete_subcategory(user.id, sub_id):
        raise HTTPException(404)
    return {"ok": True}


# ---------- goals & debts ----------

class GoalIn(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    icon: str = Field(default="🎯", max_length=16)
    color: str = Field(default="#6C47FF", pattern="^#[0-9A-Fa-f]{6}$")
    target: float = Field(gt=0, lt=1e13)
    currency: str = Field(default="UZS", pattern="^[A-Z]{3}$")
    deadline: dt.date | None = None


class MoveIn(BaseModel):
    amount: float = Field(gt=0, lt=1e13)
    account_id: int | None = None
    withdraw: bool = False  # goals: take money back to the card


@router.get("/goals")
async def list_goals(user=Depends(current_user)):
    from . import goals as G
    return {"goals": await G.goals(user.id), "debts": await G.debts(user.id),
            "closed_debts": await G.debts(user.id, closed=True), "overview": await G.overview(user.id)}


@router.get("/goals/overview")
async def goals_overview(user=Depends(current_user)):
    from . import goals as G
    return await G.overview(user.id)


@router.post("/goals")
async def add_goal(body: GoalIn, user=Depends(current_user)):
    from . import goals as G, pro
    lim = pro.limits()["goals"]
    if lim and not pro.is_pro(user) and len([x for x in await G.goals(user.id) if not x.get("archived")]) >= lim:
        raise HTTPException(402, "pro")
    first = not await G.goals(user.id)
    g = await G.save_goal(user.id, None, **_goal_fields(body))
    if first:  # teach the chat phrase right away, with the goal's own name
        try:
            from .texts import t as tr
            import html as _h
            word = _h.escape(g.name.split()[0]) if g.name.strip() else "iPhone"
            await _bot().send_message(svc.real_of(user).id, tr("goal_first_hint", user.lang, name=_h.escape(g.name), word=word))
        except Exception as e:
            import logging; logging.getLogger(__name__).info("goal hint not sent: %s", e)
    return G.goal_json(g, 0)


def _goal_fields(body: GoalIn) -> dict:
    return dict(name=body.name.strip(), icon=body.icon.strip() or "🎯", color=body.color, target=body.target,
                currency=body.currency, deadline=body.deadline.isoformat() if body.deadline else None)


@router.put("/goals/{gid}")
async def edit_goal(gid: int, body: GoalIn, user=Depends(current_user)):
    from . import goals as G
    if not await G.save_goal(user.id, gid, **_goal_fields(body)):
        raise HTTPException(404)
    return {"ok": True}


@router.delete("/goals/{gid}")
async def remove_goal(gid: int, user=Depends(current_user)):
    from . import goals as G
    if not await G.delete_goal(user.id, gid):
        raise HTTPException(404)
    return {"ok": True}


@router.post("/goals/{gid}/move")
async def goal_move(gid: int, body: MoveIn, user=Depends(current_user)):
    from . import goals as G
    g = await G.get_goal(user.id, gid)
    if not g:
        raise HTTPException(404)
    await _check_refs(user.id, None, body.account_id)
    if body.withdraw:
        saved = next((x["saved"] for x in await G.goals(user.id) if x["id"] == gid), 0)
        if body.amount > saved + 0.005:
            raise HTTPException(400, "more than saved")
    try:
        await G.goal_move(user.id, g, -body.amount if body.withdraw else body.amount, body.account_id)
    except RateError:
        raise HTTPException(503, "rate")
    return {"ok": True}


class DebtIn(BaseModel):
    direction: str = Field(pattern="^(owe|lent)$")
    person: str = Field(min_length=1, max_length=64)
    amount: float = Field(gt=0, lt=1e13)
    interest: float = Field(default=0, ge=0, lt=1e13)
    currency: str = Field(default="UZS", pattern="^[A-Z]{3}$")
    account_id: int | None = None
    due: dt.date | None = None
    note: str = Field(default="", max_length=300)


@router.post("/debts")
async def add_debt(body: DebtIn, user=Depends(current_user)):
    from . import goals as G
    await _check_refs(user.id, None, body.account_id)
    try:
        d = await G.create_debt(user.id, direction=body.direction, person=body.person.strip(), amount=body.amount,
                                interest=body.interest, currency=body.currency, account_id=body.account_id,
                                due=body.due.isoformat() if body.due else None, note=body.note.strip())
    except RateError:
        raise HTTPException(503, "rate")
    return G.debt_json(d, 0)


@router.put("/debts/{did}")
async def update_debt(did: int, body: DebtIn, user=Depends(current_user)):
    from . import goals as G
    await _check_refs(user.id, None, body.account_id)
    try:
        d = await G.edit_debt(user.id, did, direction=body.direction, person=body.person.strip(), amount=body.amount,
                              interest=body.interest, currency=body.currency, account_id=body.account_id,
                              due=body.due.isoformat() if body.due else None, note=body.note.strip())
    except RateError:
        raise HTTPException(503, "rate")
    if not d:
        raise HTTPException(404)
    paid = (await G._sums(user.id, ("debt_pay",))).get(d.id, 0)
    return G.debt_json(d, paid)


@router.post("/debts/{did}/pay")
async def pay_debt(did: int, body: MoveIn, user=Depends(current_user)):
    from . import goals as G
    d = await G.get_debt(user.id, did)
    if not d or d.closed:
        raise HTTPException(404)
    await _check_refs(user.id, None, body.account_id)
    try:
        return await G.pay_debt(user.id, d, body.amount, body.account_id)
    except RateError:
        raise HTTPException(503, "rate")


@router.post("/debts/{did}/close")
async def close_debt(did: int, user=Depends(current_user)):
    from . import goals as G
    if not await G.set_debt(user.id, did, closed=True):
        raise HTTPException(404)
    return {"ok": True}


@router.delete("/debts/{did}")
async def remove_debt(did: int, user=Depends(current_user)):
    from . import goals as G
    if not await G.delete_debt(user.id, did):
        raise HTTPException(404)
    return {"ok": True}


class AskIn(BaseModel):
    q: str = Field(min_length=2, max_length=500)


@router.post("/advisor/ask")
async def advisor_ask(body: AskIn, user=Depends(current_user)):
    from . import advisor
    if not _is_pro(user):
        raise HTTPException(402, "pro")
    try:
        return {"answer": await advisor.ask(user.id, user.lang, body.q)}
    except AIError as e:
        raise HTTPException(503, "limit" if str(e) == "limit" else "ai")


@router.get("/advisor/digest")
async def advisor_digest(user=Depends(current_user)):
    from . import advisor
    if not _is_pro(user):
        raise HTTPException(402, "pro")
    return {"text": await advisor.digest(user.id, user.lang)}


class RecurringIn(BaseModel):
    kind: str = Field(default="expense", pattern="^(expense|income)$")
    amount: int = Field(gt=0, lt=10**13)
    category_id: int | None = None
    subcategory_id: int | None = None
    account_id: int | None = None
    description: str = Field(default="", max_length=120)
    period: str = Field(default="month", pattern="^(month|week)$")
    day: int = Field(ge=0, le=31)
    start: dt.date | None = None
    auto: bool = True
    remind: bool = True
    active: bool = True


@router.get("/recurring")
async def list_recurring(user=Depends(current_user)):
    from . import recurring
    return {"items": [recurring.as_json(r) for r in await recurring.items(user.id)], "pro": _is_pro(user)}


async def _save_recurring(user, rid: int | None, body: RecurringIn):
    from . import recurring
    if not _is_pro(user):
        raise HTTPException(402, "pro")
    await _check_refs(user.id, body.category_id, body.account_id)
    if body.subcategory_id and body.subcategory_id not in {x.id for x in await svc.subcategories(user.id)}:
        raise HTTPException(400, "subcategory")
    sub = body.subcategory_id or (svc.match_subcategory(await svc.subcategories(user.id), body.category_id, body.description)
                                  if body.category_id else None)
    day = body.day if body.period == "week" else max(1, body.day)
    if body.period == "week" and day > 6:
        raise HTTPException(400, "day")
    if not rid and len(await recurring.items(user.id)) >= recurring.MAX_PER_USER:
        raise HTTPException(400, "too many")
    r = await recurring.save(user.id, rid, start=body.start, kind=body.kind, amount=body.amount, category_id=body.category_id,
                             subcategory_id=sub, account_id=body.account_id,
                             description=body.description.strip(), period=body.period, day=day, auto=body.auto,
                             remind=body.remind, active=body.active)
    if not r:
        raise HTTPException(404)
    return recurring.as_json(r)


@router.post("/recurring")
async def add_recurring(body: RecurringIn, user=Depends(current_user)):
    return await _save_recurring(user, None, body)


@router.put("/recurring/{rid}")
async def put_recurring(rid: int, body: RecurringIn, user=Depends(current_user)):
    return await _save_recurring(user, rid, body)


@router.delete("/recurring/{rid}")
async def del_recurring(rid: int, user=Depends(current_user)):
    from . import recurring
    if not await recurring.delete(user.id, rid):
        raise HTTPException(404)
    return {"ok": True}


class BudgetIn(BaseModel):
    category_id: int | None = None
    limit: int = Field(ge=0, lt=10**13)


@router.put("/budgets")
async def put_budget(body: BudgetIn, user=Depends(current_user)):
    await _check_refs(user.id, body.category_id, None)
    from . import pro
    if body.category_id and body.limit > 0 and not pro.limits()["cat_budgets"] and not pro.is_pro(user) and not any(
            b.category_id == body.category_id for b in await svc.get_budgets(user.id)):
        raise HTTPException(402, "pro")  # a category budget is Pro; editing one made earlier still works
    await svc.set_budget(user.id, body.category_id, body.limit)
    return {"ok": True}


class AccountIn(BaseModel):
    name: str | None = Field(default=None, max_length=40)
    start_balance: int | None = Field(default=None, gt=-10**13, lt=10**13)
    currency: str | None = Field(default=None, pattern="^[A-Z]{3}$")
    is_default: bool | None = None
    bank: str | None = Field(default=None, max_length=32, pattern="^[a-z0-9_]*$")
    network: str | None = Field(default=None, max_length=16, pattern="^[a-z]*$")
    color: str | None = Field(default=None, pattern="^(#[0-9A-Fa-f]{6})?$")
    private: bool | None = None  # shared budget: "only mine"


class NewAccountIn(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    kind: str = Field(default="card", pattern="^(cash|card)$")
    start_balance: int = Field(default=0, gt=-10**13, lt=10**13)
    currency: str = Field(default="UZS", pattern="^[A-Z]{3}$")
    is_default: bool = False
    bank: str | None = Field(default=None, max_length=32, pattern="^[a-z0-9_]*$")
    network: str | None = Field(default=None, max_length=16, pattern="^[a-z]*$")
    color: str | None = Field(default=None, pattern="^(#[0-9A-Fa-f]{6})?$")
    private: bool = False


@router.post("/accounts")
async def add_account(body: NewAccountIn, user=Depends(current_user)):
    from .db import Account
    from . import pro
    n = len(await svc.accounts(user.id))
    if n >= 30:
        raise HTTPException(400, "too many")
    if pro.limits()["accounts"] and n >= pro.limits()["accounts"] and not pro.is_pro(user):
        raise HTTPException(402, "pro")
    async with Session() as s:
        a = Account(user_id=user.id, name=body.name.strip(), kind=body.kind, start_balance=body.start_balance,
                    currency=body.currency, is_default=False, bank=body.bank or None, network=body.network or None,
                    color=body.color or None, private_to=svc.real_of(user).id if body.private else None)
        s.add(a)
        await s.commit()
        acc_id = a.id
    if body.is_default:
        await svc.set_main_account(user.id, acc_id)
    return {"id": acc_id}


@router.delete("/accounts/{acc_id}")
async def delete_account(acc_id: int, user=Depends(current_user)):
    """Delete a card. Its records stay and move to the main account."""
    from sqlalchemy import update
    from .db import Account, Entry
    accs = await svc.accounts(user.id)
    acc = next((a for a in accs if a.id == acc_id), None)
    if not acc or len(accs) <= 1:
        raise HTTPException(400, "last account")
    rest = [a for a in accs if a.id != acc_id]
    main = next((a for a in rest if a.is_default), rest[0])
    async with Session() as s:
        await s.execute(update(Entry).where(Entry.user_id == user.id, Entry.account_id == acc_id)
                        .values(account_id=main.id))
        await s.delete(await s.get(Account, acc_id))
        await s.commit()
    await svc.set_main_account(user.id, main.id)
    return {"ok": True}


@router.patch("/accounts/{acc_id}")
async def edit_account(acc_id: int, body: AccountIn, user=Depends(current_user)):
    from .db import Account
    async with Session() as s:
        a = await s.get(Account, acc_id)
        if not a or a.user_id != user.id:
            raise HTTPException(404)
        if body.name is not None:
            a.name = body.name.strip()
        if body.start_balance is not None:
            a.start_balance = body.start_balance
        if body.currency:
            a.currency = body.currency
        if body.bank is not None:  # "" clears it
            a.bank = body.bank or None
        if body.network is not None:
            a.network = body.network or None
        if body.color is not None:
            a.color = body.color or None
        if body.private is not None:
            me = svc.real_of(user).id
            if a.private_to and a.private_to != me:
                raise HTTPException(403)
            a.private_to = me if body.private else None
        await s.commit()
    if body.is_default:
        await svc.set_main_account(user.id, acc_id)
    return {"ok": True}


@router.get("/stats")
async def stats(user=Depends(current_user)):
    from sqlalchemy import func, select
    from .db import Entry, User
    async with Session() as s:
        base = select(Entry).where(Entry.user_id == user.id, Entry.deleted_at.is_(None))
        count = await s.scalar(select(func.count()).select_from(base.subquery()))
        first = await s.scalar(select(func.min(Entry.occurred_at)).where(Entry.user_id == user.id,
                                                                       Entry.deleted_at.is_(None)))
        recent = (await s.scalars(select(Entry.occurred_at).where(
            Entry.user_id == user.id, Entry.deleted_at.is_(None),
            Entry.occurred_at >= svc.local_range(svc.local_today() - timedelta(days=400), svc.local_today())[0]))).all()
        invited = await s.scalar(select(func.count()).select_from(User).where(User.referred_by == svc.real_of(user).id))
    days = {svc.as_utc(x).astimezone(svc.TZ).date() for x in recent}
    from . import streaks  # same streak as the 🔥 on Home and the bot's congratulations
    st = await streaks.info(svc.real_of(user).id, user.id)
    streak = st["days"]
    days = {i for i in range(st["total"])}  # days on which this person wrote something
    since = svc.as_utc(first).astimezone(svc.TZ).date().isoformat() if first else None
    return {"count": count or 0, "since": since, "streak": streak, "active_days": len(days), "invited": invited or 0}


class PinIn(BaseModel):
    pin: str = Field(pattern="^[0-9]{4}$")


async def _unlocked(request: Request, view, token: str) -> dict:
    """Unlock answer with the app data in it, so the app does not wait for more round trips after the PIN."""
    request.state.pin_ok = True
    try:
        data, summ = await asyncio.gather(me(request, view), summary(view))
        return {"token": token, "me": data, "summary": summ}
    except Exception as e:
        logging.getLogger(__name__).warning("unlock preload failed: %s", e)
        return {"token": token}


@router.post("/pin/verify")
async def verify_pin(body: PinIn, request: Request, user=Depends(current_user)):
    view, user = user, svc.real_of(user)
    now = time.time()
    fails = [x for x in _pin_fails.get(user.id, []) if now - x < 300]
    if len(fails) >= 5:
        raise HTTPException(429, "too many attempts")
    if not user.pin_hash or hmac.compare_digest(pin_hash(user.id, body.pin), user.pin_hash):
        _pin_fails.pop(user.id, None)
        return await _unlocked(request, view, pin_token(user))
    fails.append(now)
    _pin_fails[user.id] = fails
    raise HTTPException(403, f"wrong pin {5 - len(fails)}")


class PinSetIn(BaseModel):
    pin: str | None = Field(default=None, pattern="^[0-9]{4}$")  # None removes the PIN


class BioIn(BaseModel):
    secret: str = Field(min_length=16, max_length=128)


def _bio_hash(uid: int, secret: str) -> str:
    return hashlib.sha256(f"bio:{uid}:{secret}:{settings.bot_token[-12:]}".encode()).hexdigest()


# ---------- shared (family) budget ----------

@router.get("/family")
async def family_get(user=Depends(current_user)):
    from . import family
    return await family.info(user)


@router.post("/family/create")
async def family_create(user=Depends(current_user)):
    from . import family
    real = svc.real_of(user)
    if real.family_owner:
        raise HTTPException(409, "already a member")
    if not _is_pro(real):
        raise HTTPException(402, "pro")
    await family.create(real.id)
    return await family.info(await svc.resolve(await svc.get_user(real.id)))


@router.post("/family/link")
async def family_link(user=Depends(current_user)):
    from . import family
    real = svc.real_of(user)
    if not real.family_token:
        raise HTTPException(409, "no family")
    await family.new_link(real.id)
    return await family.info(await svc.resolve(await svc.get_user(real.id)))


@router.post("/family/stop")
async def family_stop(user=Depends(current_user)):
    from . import family
    real = svc.real_of(user)
    if real.family_owner:
        raise HTTPException(409, "member")
    await family.stop(real.id, _bot_soft())
    return {"role": "none", "people": []}


@router.post("/family/leave")
async def family_leave(user=Depends(current_user)):
    from . import family
    await family.leave(svc.real_of(user).id)
    return {"ok": True}


@router.delete("/family/member/{member_id}")
async def family_remove(member_id: int, user=Depends(current_user)):
    from . import family
    real = svc.real_of(user)
    if real.family_owner or not await family.remove(real.id, member_id, _bot_soft()):
        raise HTTPException(404, "not found")
    return await family.info(await svc.resolve(await svc.get_user(real.id)))


@router.post("/bio/enable")
async def bio_enable(user=Depends(current_user)):
    user = svc.real_of(user)
    """A new unlock key for Telegram's biometric storage; only its hash stays on the server."""
    if not user.pin_hash:
        raise HTTPException(400, "pin first")
    import secrets
    secret = secrets.token_hex(24)
    await svc.set_user(user.id, bio_hash=_bio_hash(user.id, secret))
    return {"secret": secret}


@router.delete("/bio")
async def bio_disable(user=Depends(current_user)):
    user = svc.real_of(user)
    await svc.set_user(user.id, bio_hash=None)
    return {"ok": True}


@router.post("/bio/verify")
async def bio_verify(body: BioIn, request: Request, user=Depends(current_user)):
    view, user = user, svc.real_of(user)
    now = time.time()
    fails = [x for x in _pin_fails.get(user.id, []) if now - x < 300]
    if len(fails) >= 5:
        raise HTTPException(429, "too many attempts")
    if user.pin_hash and user.bio_hash and hmac.compare_digest(_bio_hash(user.id, body.secret), user.bio_hash):
        _pin_fails.pop(user.id, None)
        return await _unlocked(request, view, pin_token(user))
    fails.append(now)
    _pin_fails[user.id] = fails
    raise HTTPException(403, "wrong key")


@router.put("/pin")
async def set_pin(body: PinSetIn, user=Depends(current_user)):
    user = svc.real_of(user)
    new_hash = pin_hash(user.id, body.pin) if body.pin else None
    user = await svc.set_user(user.id, pin_hash=new_hash, **({} if new_hash else {"bio_hash": None}))
    return {"token": pin_token(user) if new_hash else None}


class ExportIn(BaseModel):
    start: dt.date | None = None
    end: dt.date | None = None
    q: str | None = None
    kind: str | None = None
    category_id: int | None = None


async def _xlsx_bytes(user, f: "ExportIn | None" = None) -> bytes:
    from . import xlsx
    from .texts import t as tr
    ru = user.lang == "ru"
    f = f or ExportIn()
    s = svc.local_range(f.start, f.start)[0] if f.start else None
    e_ = svc.local_range(f.end + timedelta(days=1), f.end)[0] if f.end else None
    kind = f.kind if f.kind in ("expense", "income") else None
    rows = await svc.list_entries(user.id, s, e_, f.q or None, kind, f.category_id, False, 10**6, 0)
    cats = {c.id: c for c in await svc.categories(user.id, include_archived=True)}
    accs = {a.id: a for a in await svc.accounts(user.id)}
    subs = {x.id: x for x in await svc.subcategories(user.id)}
    head = (["Дата", "Время", "Тип", "Сумма, сум", "Категория", "Подкатегория", "Счёт", "Описание", "Валюта", "Сумма в валюте", "Курс"]
            if ru else ["Sana", "Vaqt", "Turi", "Summa, so'm", "Kategoriya", "Subkategoriya", "Hisob", "Izoh", "Valyuta",
                        "Valyutadagi summa", "Kurs"])
    data = [head]
    for e in rows:
        j = entry_json(e)
        data.append([j["date"], j["time"], tr("expense" if e.kind == "expense" else "income", user.lang),
                     e.amount if e.kind == "income" else -e.amount, category_name(cats.get(e.category_id), user.lang),
                     subcategory_name(subs.get(e.subcategory_id), user.lang),
                     svc.account_label(accs.get(e.account_id), user.lang), e.description,
                     e.orig_currency or "", e.orig_amount if e.orig_amount is not None else "", e.fx_rate or ""])
    return xlsx.build(data, "Pulim Hisobot", [12, 8, 10, 14, 22, 18, 16, 30, 8, 14, 10])


@router.get("/export.xlsx")
async def export_xlsx(user=Depends(current_user)):
    from . import pro
    if not pro.is_pro(user):
        raise HTTPException(402, "pro")
    body = await _xlsx_bytes(user)
    return Response(body, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=pulim_hisobot.xlsx"})


class SupportIn(BaseModel):
    text: str = Field(min_length=1, max_length=3000)
    human: bool = False  # True: skip the assistant / "call a specialist" after its answer


@router.get("/support")
async def support_history(user=Depends(current_user)):
    from . import admin, support
    uid = svc.real_of(user).id  # the person's own support chat, also inside a shared budget
    msgs = await support.history(uid)
    await support.mark_seen(uid)
    return {"messages": msgs, "enabled": bool(admin.sup_chat())}


def _uid_only(x_telegram_init_data: str = Header(default=""), x_app_token: str = Header(default="")) -> int:
    """Who is asking, without touching the database (signature check only)."""
    if x_telegram_init_data:
        return int(validate_init_data(x_telegram_init_data)["id"])
    if x_app_token:
        uid = apptoken.verify(x_app_token)
        if uid is not None:
            return uid
        raise HTTPException(401, "bad link token")
    if settings.dev_user_id:
        return settings.dev_user_id
    raise HTTPException(401, "no initData")


@router.get("/ping")
async def ping(rid: int = Depends(_uid_only)):
    """The app's 8-second check, in a single database query: unread support replies, a version of the
    records (to refresh the screen when they change) and which window is the active one."""
    from sqlalchemy import Integer, and_, cast, func, select
    from .db import KV, Entry, SupportMsg, User
    owner = func.coalesce(select(User.family_owner).where(User.id == rid).scalar_subquery(), rid)
    seen = func.coalesce(cast(select(KV.value).where(KV.key == f"sup_seen:{rid}").scalar_subquery(), Integer), 0)
    live = and_(Entry.user_id == owner, Entry.deleted_at.is_(None))
    q = select(
        select(func.count(SupportMsg.id)).where(SupportMsg.user_id == rid, SupportMsg.from_admin.is_(True),
                                                 SupportMsg.id > seen).scalar_subquery(),
        select(func.max(Entry.id)).where(live).scalar_subquery(),
        select(func.count(Entry.id)).where(live).scalar_subquery(),
        select(func.sum(Entry.amount)).where(live).scalar_subquery(),
        select(KV.value).where(KV.key == f"win:{rid}").scalar_subquery())
    async with Session() as s:
        unread, mx, cnt, tot, win = (await s.execute(q)).one()
    return {"unread": unread or 0, "ver": f"{mx or 0}:{cnt or 0}:{tot or 0}", "win": win or ""}


@router.get("/support/unread")
async def support_unread(user=Depends(current_user)):
    from sqlalchemy import func, select
    from . import support
    from .db import Entry
    async with Session() as s:
        mx, cnt, tot = (await s.execute(select(func.max(Entry.id), func.count(Entry.id), func.sum(Entry.amount))
                                        .where(Entry.user_id == user.id, Entry.deleted_at.is_(None)))).one()
    rid = svc.real_of(user).id
    return {"unread": await support.unread(rid), "ver": f"{mx or 0}:{cnt}:{tot or 0}", "win": await support._kv(f"win:{rid}")}


class WindowIn(BaseModel):
    sid: str = Field(min_length=6, max_length=40)


@router.post("/window")
async def window_open(body: WindowIn, user=Depends(current_user)):
    """One open app window per account: the newest one wins, older ones close themselves."""
    from . import support
    await support._kv(f"win:{svc.real_of(user).id}", body.sid)
    return {"ok": True}


@router.post("/support")
async def support_send(body: SupportIn, user=Depends(current_user)):
    from . import admin, support
    if not admin.sup_chat():
        raise HTTPException(503, "support off")
    text = body.text.strip()
    uid = svc.real_of(user).id
    if not body.human:
        ans = await support.try_ai(uid, text, user.lang)
        if ans:
            return {"ok": True, "ai": ans}
    elif text == "__last__":  # "call a specialist" right after an assistant answer
        text = await support.pending_question(uid) or ""
        if not text:
            raise HTTPException(400, "nothing to send")
        try:
            await admin.send_support(_bot(), support.ticket_head(svc.real_of(user), text, "📱 🤖→👤 после ответа ассистента"))
        except Exception as e:
            raise HTTPException(502, f"send failed: {e}")
        return {"ok": True}
    await support.save(uid, text, False)
    try:
        await admin.send_support(_bot(), support.ticket_head(svc.real_of(user), text, "📱 из приложения"))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(502, f"send failed: {e}")
    return {"ok": True}


@router.post("/export/send")
async def export_send(body: ExportIn | None = None, user=Depends(current_user)):
    """Send the Excel file to the user's chat with the bot: works in every Telegram client."""
    from datetime import date
    from . import pro
    if not pro.is_pro(user):
        raise HTTPException(402, "pro")
    data = await _xlsx_bytes(user, body)
    ru = user.lang == "ru"
    cap = "📊 Pulim Hisobot — " + ("выгрузка" if ru else "yuklama")
    if body and (body.start or body.end):
        cap += f"\n🗓 {body.start:%d.%m.%Y} – {body.end:%d.%m.%Y}" if body.start and body.end else ""
    if body and (body.kind or body.category_id or body.q):
        cap += "\n🔎 " + ("с фильтрами из Истории" if ru else "Tarixdagi filtrlar bilan")
    await _bot().send_document(svc.real_of(user).id, data, f"pulim_hisobot_{date.today():%Y-%m-%d}.xlsx", cap)
    return {"ok": True}


@router.get("/export.csv")
async def export_csv(user=Depends(current_user)):
    rows = await svc.list_entries(user.id, limit=10**6)
    cats = {c.id: c for c in await svc.categories(user.id, include_archived=True)}
    accs = {a.id: a for a in await svc.accounts(user.id)}
    subs = {x.id: x for x in await svc.subcategories(user.id)}
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["date", "time", "type", "amount", "category", "subcategory", "account", "description", "source"])
    for e in rows:
        j = entry_json(e)
        w.writerow([j["date"], j["time"], e.kind, e.amount, category_name(cats.get(e.category_id), user.lang),
                    subcategory_name(subs.get(e.subcategory_id), user.lang), svc.account_label(accs.get(e.account_id), user.lang), e.description, e.source])
    return StreamingResponse(iter(["﻿" + buf.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=pull_hisobot.csv"})


@router.delete("/data")
async def delete_data(user=Depends(current_user)):
    real = svc.real_of(user)
    if real.family_owner:
        # A member must not wipe the shared budget: leave it first.
        raise HTTPException(409, "family_member")
    if real.family_token:
        from . import family
        await family.stop(real.id, _bot_soft())  # members go back to their own records
    await svc.delete_all_data(real.id)
    return {"ok": True}


# ---------- Pro ----------

class PlanIn(BaseModel):
    plan: str = Field(pattern="^(month|m3|m6|year)$")


def _bot_soft():
    from .runtime import STATE
    return STATE.get("bot")


def _bot():
    from .runtime import STATE
    bot = STATE.get("bot")
    if not bot:
        raise HTTPException(503, "bot")
    return bot


@router.get("/pro")
async def pro_status(user=Depends(current_user)):
    from sqlalchemy import func, select
    from . import pro
    from .db import User
    async with Session() as s:
        invited = await s.scalar(select(func.count()).select_from(User).where(User.referred_by == user.id)) or 0
        rewarded = await s.scalar(select(func.count()).select_from(User).where(
            User.referred_by == user.id, User.ref_rewarded.is_(True))) or 0
    from . import multicard
    online = multicard.enabled() and not settings.pay_link  # a Click / payment link set in .env wins over Multicard
    return {**pro.usage(user), "plans": pro.plans(), "limits": pro.limits(), "online": online,
            "card": pro.manual_enabled() and not online, "manual": pro.manual_enabled(), "stars": settings.pay_stars,
            "invited": invited, "rewarded": rewarded, "ref_days": pro.REF_BONUS_DAYS, "ref_entries": pro.REF_ENTRIES}


@router.post("/pro/trial")
async def pro_trial(user=Depends(current_user)):
    from . import pro
    until = await pro.start_trial(svc.real_of(user).id)
    if until:
        await svc.set_user(svc.real_of(user).id, pro_notice="gift")
    if not until:
        raise HTTPException(409, "trial used")
    return {"pro_until": until.isoformat()}


@router.post("/pro/stars")
async def pro_stars(body: PlanIn, user=Depends(current_user)):
    from . import pro
    if not settings.pay_stars:
        raise HTTPException(400, "stars payments are off")
    bot = _bot()
    pay = await pro.new_payment(svc.real_of(user).id, body.plan, "stars")
    ru = user.lang == "ru"
    from .texts import t as tr
    title = "Pulim Hisobot Pro — " + tr("plan_" + body.plan, user.lang)
    desc = ("Голосовые, чеки и AI без ограничений, выгрузка в Excel" if ru
            else "Ovozli xabarlar, cheklar va AI cheklovsiz, Excel'ga yuklab olish")
    link = await bot.call("createInvoiceLink", title=title, description=desc, payload=f"pro:{pay.id}",
                          currency="XTR", prices=[{"label": title, "amount": pay.amount}])
    return {"link": link}


@router.post("/pro/card")
async def pro_card(body: PlanIn, user=Depends(current_user)):
    from . import pro
    from .bot import send_card_request
    if not pro.manual_enabled():
        raise HTTPException(400, "card payments are off")
    pay = await pro.new_payment(svc.real_of(user).id, body.plan, "card")
    await send_card_request(_bot(), user, pay)
    link = pro.pay_link(body.plan, pay.amount)
    return {"ok": True, "amount": pay.amount, "link": link, "click": pro.is_click(link),
            "ussd": pro.click_ussd(link, pay.amount), "card": "" if link else settings.pay_card,
            "holder": "" if link else settings.pay_card_name}


@router.post("/pro/online")
async def pro_online(body: PlanIn, user=Depends(current_user)):
    """Multicard checkout page (Payme, Click, Uzum, cards). Pro turns on from Multicard's callback."""
    from . import multicard, pro
    from .bot import BOT_USERNAME_ANY
    if not multicard.enabled():
        raise HTTPException(400, "online payments are off")
    pay = await pro.new_payment(svc.real_of(user).id, body.plan, "multicard")
    from .texts import t as tr
    title = "Pulim Hisobot Pro — " + tr("plan_" + body.plan, user.lang)
    try:
        inv = await multicard.create_invoice(f"ph{pay.id}", pay.amount, title, user.lang,
                                             f"{settings.webapp_url}/api/pay/multicard",
                                             f"https://t.me/{BOT_USERNAME_ANY}" if BOT_USERNAME_ANY else settings.webapp_url)
    except Exception as e:
        log_err = str(e)[:300]
        import logging
        logging.getLogger(__name__).warning("multicard: %s", log_err)
        raise HTTPException(502, "payment page is unavailable")
    await pro.update_payment(pay.id, charge_id=inv.get("uuid"))
    return {"url": inv["checkout_url"]}


@router.post("/pay/multicard")
async def multicard_callback(request: Request):
    """Called by Multicard after a successful payment. Must answer {"success": true} or the payment is refunded."""
    from . import multicard, pro
    try:
        body = await request.json()
    except Exception:
        return {"success": False, "message": "bad request"}
    if not multicard.check_sign(body):
        return {"success": False, "message": "bad sign"}
    inv = str(body.get("invoice_id", ""))
    pay = await pro.get_payment(int(inv[2:])) if inv.startswith("ph") and inv[2:].isdigit() else None
    if not pay or pay.method != "multicard":
        return {"success": False, "message": "Не найден инвойс"}
    if int(body.get("amount") or 0) != pay.amount * 100:
        return {"success": False, "message": "Неверная сумма"}
    if pay.status != "paid":
        until = await pro.complete(pay.id, str(body.get("uuid") or pay.charge_id or ""))
        await pro.notify_paid(pay.id, until, f"{body.get('ps') or ''} {body.get('card_pan') or ''}".strip())
    return {"success": True, "message": "ok"}
