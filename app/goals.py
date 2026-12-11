"""Savings goals and debts. Money moves between cards and goals/debts through Move rows: card balances change,
reports of income and expenses do not."""
import re
import logging
from datetime import timedelta

from sqlalchemy import delete, func, select

from .db import Debt, Goal, Move, Session

log = logging.getLogger(__name__)


async def to_uzs(amount: float, cur: str) -> int:
    if (cur or "UZS") == "UZS":
        return int(round(amount))
    from .rates import rate
    return int(round(amount * (await rate(cur))[0]))


async def _sums(uid: int, kinds: tuple[str, ...]) -> dict[int, float]:
    async with Session() as s:
        rows = await s.execute(select(Move.ref_id, func.sum(Move.amount)).where(
            Move.user_id == uid, Move.kind.in_(kinds)).group_by(Move.ref_id))
        return {r: float(t or 0) for r, t in rows}


# ---------- goals ----------

def goal_json(g: Goal, saved: float) -> dict:
    return {"id": g.id, "name": g.name, "icon": g.icon, "color": g.color, "target": g.target, "currency": g.currency,
            "deadline": g.deadline, "saved": round(saved, 2),
            "progress": min(100, round(saved / g.target * 100)) if g.target else 0}


async def goals(uid: int) -> list[dict]:
    saved = await _sums(uid, ("goal",))
    async with Session() as s:
        rows = (await s.scalars(select(Goal).where(Goal.user_id == uid, Goal.archived.is_(False)).order_by(Goal.id))).all()
    return [goal_json(g, saved.get(g.id, 0)) for g in rows]


async def get_goal(uid: int, gid: int) -> Goal | None:
    async with Session() as s:
        g = await s.get(Goal, gid)
        return g if g and g.user_id == uid and not g.archived else None


async def save_goal(uid: int, gid: int | None, **fields) -> Goal | None:
    async with Session() as s:
        g = await s.get(Goal, gid) if gid else Goal(user_id=uid)
        if gid and (not g or g.user_id != uid):
            return None
        for k, v in fields.items():
            setattr(g, k, v)
        s.add(g)
        await s.commit()
        return g


async def delete_goal(uid: int, gid: int) -> bool:
    """Removing a goal gives the money put aside back to the cards it came from."""
    async with Session() as s:
        g = await s.get(Goal, gid)
        if not g or g.user_id != uid:
            return False
        await s.execute(delete(Move).where(Move.user_id == uid, Move.kind == "goal", Move.ref_id == gid))
        await s.delete(g)
        await s.commit()
        return True


async def goal_move(uid: int, g: Goal, amount: float, account_id: int | None) -> None:
    """amount > 0 puts money aside from the card, amount < 0 takes it back to the card."""
    uzs = await to_uzs(abs(amount), g.currency)
    async with Session() as s:
        s.add(Move(user_id=uid, kind="goal", ref_id=g.id, account_id=account_id, amount=amount,
                   amount_uzs=-uzs if amount > 0 else uzs))
        await s.commit()


_RU2LAT = str.maketrans({"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "j", "з": "z", "и": "i",
                         "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t",
                         "у": "u", "ф": "f", "х": "x", "ц": "s", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "", "ы": "i", "ь": "",
                         "э": "e", "ю": "yu", "я": "ya", "ў": "o", "қ": "q", "ғ": "g", "ҳ": "h"})
_ALIASES = {"айфон": "iphone", "iphon": "iphone", "айфн": "iphone", "ayfon": "iphone", "aifon": "iphone", "самсунг": "samsung", "макбук": "macbook",
            "ноутбук": "noutbuk", "машин": "mashina", "квартир": "kvartira", "uy": "uy", "дом": "uy", "отпуск": "otpusk",
            "sayohat": "sayohat", "путешеств": "sayohat", "свадьб": "toy", "to'y": "toy", "той": "toy"}


_UZ_SUFFIX = ("ga", "ka", "qa", "ni", "ning", "da", "dan", "im", "imga", "imiz", "u", "a", "e", "y", "om", "ом")


def _norm(text: str) -> str:
    low = (text or "").lower().replace("'", "").replace("`", "").replace("ʻ", "")
    for k, v in _ALIASES.items():
        low = low.replace(k, v)
    return low.translate(_RU2LAT)


async def find_goal(uid: int, text: str, allow_single: bool = True) -> Goal | None:
    """Match a goal by name in Russian, Uzbek Latin or Cyrillic ("айфон" finds "iPhone 17").
    With a single active goal and no other name in the phrase, that goal is used."""
    low = _norm(text)
    items = await goals(uid)
    best = None
    for g in items:
        n = _norm(g["name"]).strip()
        words = [w for w in n.split() if len(w) >= 3 and not w.isdigit()]
        short = [w for w in re.findall(r"\w+", n) if 2 <= len(w) <= 3 and not w.isdigit()]  # "uy" in "Купить дом"
        toks = re.findall(r"\w+", low)
        if n and (n in low or any(w[:5] in low for w in words if len(w) >= 4) or any(w == x for w in words for x in low.split())
                  or any(x == w or (x.startswith(w) and x[len(w):] in _UZ_SUFFIX) for w in short for x in toks)):
            best = g
            break
    if not best and allow_single and len(items) == 1:
        best = items[0]
    return await get_goal(uid, best["id"]) if best else None


# ---------- debts ----------

def debt_json(d: Debt, paid: float) -> dict:
    total = d.amount + (d.interest or 0)
    return {"id": d.id, "direction": d.direction, "person": d.person, "amount": d.amount, "interest": d.interest or 0,
            "total": total, "paid": round(paid, 2), "left": round(max(0.0, total - paid), 2), "currency": d.currency,
            "account_id": d.account_id, "due": d.due, "note": d.note, "closed": d.closed,
            "progress": min(100, round(paid / total * 100)) if total else 0}


async def debts(uid: int, closed: bool = False) -> list[dict]:
    paid = await _sums(uid, ("debt_pay",))
    async with Session() as s:
        rows = (await s.scalars(select(Debt).where(Debt.user_id == uid, Debt.closed.is_(closed))
                                .order_by(Debt.due.is_(None), Debt.due, Debt.id))).all()
    return [debt_json(d, paid.get(d.id, 0)) for d in rows]


async def get_debt(uid: int, did: int) -> Debt | None:
    async with Session() as s:
        d = await s.get(Debt, did)
        return d if d and d.user_id == uid else None


async def create_debt(uid: int, **fields) -> Debt:
    d = Debt(user_id=uid, **fields)
    async with Session() as s:
        s.add(d)
        await s.flush()
        if d.account_id:  # borrowed money lands on the card, lent money leaves it
            uzs = await to_uzs(d.amount, d.currency)
            s.add(Move(user_id=uid, kind="debt_open", ref_id=d.id, account_id=d.account_id, amount=d.amount,
                       amount_uzs=uzs if d.direction == "owe" else -uzs))
        await s.commit()
        return d


async def edit_debt(uid: int, did: int, **fields) -> Debt | None:
    """Change a debt. Its effect on the card (the "debt_open" move) is rebuilt from the new amount, card and direction."""
    from sqlalchemy import delete
    async with Session() as s:
        d = await s.get(Debt, did)
        if not d or d.user_id != uid:
            return None
        for k, v in fields.items():
            setattr(d, k, v)
        await s.execute(delete(Move).where(Move.user_id == uid, Move.kind == "debt_open", Move.ref_id == did))
        if d.account_id:
            uzs = await to_uzs(d.amount, d.currency)
            s.add(Move(user_id=uid, kind="debt_open", ref_id=d.id, account_id=d.account_id, amount=d.amount,
                       amount_uzs=uzs if d.direction == "owe" else -uzs))
        await s.commit()
    paid = (await _sums(uid, ("debt_pay",))).get(did, 0)
    d = await get_debt(uid, did)
    if d and d.closed != (paid >= d.amount + (d.interest or 0) - 0.005):
        d = await set_debt(uid, did, closed=not d.closed)
    return d


async def pay_debt(uid: int, d: Debt, amount: float, account_id: int | None) -> dict:
    """A payment on the debt: I pay back (card −) or I get paid back (card +). Closes the debt when fully paid."""
    uzs = await to_uzs(amount, d.currency)
    async with Session() as s:
        s.add(Move(user_id=uid, kind="debt_pay", ref_id=d.id, account_id=account_id, amount=amount,
                   amount_uzs=(-uzs if d.direction == "owe" else uzs) if account_id else 0))
        await s.commit()
    paid = (await _sums(uid, ("debt_pay",))).get(d.id, 0)
    if paid >= d.amount + (d.interest or 0) - 0.005:
        await set_debt(uid, d.id, closed=True)
    return debt_json(await get_debt(uid, d.id), paid)


async def set_debt(uid: int, did: int, **fields) -> Debt | None:
    async with Session() as s:
        d = await s.get(Debt, did)
        if not d or d.user_id != uid:
            return None
        for k, v in fields.items():
            setattr(d, k, v)
        await s.commit()
        return d


async def delete_debt(uid: int, did: int) -> bool:
    """Deleting a debt undoes its effect on the cards (a mistaken entry)."""
    async with Session() as s:
        d = await s.get(Debt, did)
        if not d or d.user_id != uid:
            return False
        await s.execute(delete(Move).where(Move.user_id == uid, Move.kind.in_(("debt_open", "debt_pay")),
                                           Move.ref_id == did))
        await s.delete(d)
        await s.commit()
        return True


async def find_debt(uid: int, person: str, direction: str) -> Debt | None:
    low = (person or "").lower()[:5]
    key = _norm(person)[:4]  # "Sanjar" finds "Санжар" and back
    for x in await debts(uid):
        if x["direction"] == direction and low and (x["person"].lower().startswith(low[:4])
                                                    or (len(key) >= 3 and _norm(x["person"]).startswith(key))):
            return await get_debt(uid, x["id"])
    return None


# ---------- totals ----------

_to_uzs = None  # set below


async def overview(uid: int) -> dict:
    """For the home screen: goals saved/target and debts left, in so'm."""
    gs, ds = await goals(uid), await debts(uid)
    saved = target = owe = lent = 0

    async def to_uzs(amount, cur):  # a missing rate must not break the home screen
        try:
            return await _to_uzs(amount, cur)
        except Exception:
            return 0
    for g in gs:
        saved += await to_uzs(g["saved"], g["currency"])
        target += await to_uzs(g["target"], g["currency"])
    for d in ds:
        left = await to_uzs(d["left"], d["currency"])
        if d["direction"] == "owe":
            owe += left
        else:
            lent += left
    return {"goals": len(gs), "saved": saved, "target": target, "debts": len(ds), "owe": owe, "lent": lent}


async def remind_debts(bot) -> None:
    """Once a day: debts due tomorrow or today, and overdue ones once."""
    from . import services as svc
    from .texts import money, t
    today = svc.local_today()
    tomorrow = (today + timedelta(days=1)).isoformat()
    async with Session() as s:
        rows = (await s.scalars(select(Debt).where(Debt.closed.is_(False), Debt.due.is_not(None),
                                                   Debt.due <= tomorrow))).all()
    paid_cache: dict[int, dict] = {}
    for d in rows:
        if d.reminded == today.isoformat() or (d.due < today.isoformat() and d.reminded and d.reminded >= d.due):
            continue
        user = await svc.get_user(d.user_id)
        if not user:
            continue
        if d.user_id not in paid_cache:
            paid_cache[d.user_id] = await _sums(d.user_id, ("debt_pay",))
        left = max(0.0, d.amount + (d.interest or 0) - paid_cache[d.user_id].get(d.id, 0))
        amt = money(int(round(left)), user.lang) if d.currency == "UZS" else f"{left:,.2f} {d.currency}".replace(",", " ")
        when = "today" if d.due == today.isoformat() else "tomorrow" if d.due == tomorrow else "overdue"
        key = ("debt_due_owe_" if d.direction == "owe" else "debt_due_lent_") + when
        try:
            await bot.send_message(d.user_id, t(key, user.lang, person=d.person or "—", amount=amt))
        except Exception as e:
            log.info("debt reminder to %s failed: %s", d.user_id, e)
        await set_debt(d.user_id, d.id, reminded=today.isoformat())


_to_uzs = to_uzs
