"""Buttons for frequent expenses under the input field: "Кофе 20 000" in one tap.

The list is built from the person's own records of the last 60 days (same description and amount at least twice).
A tap sends the button text, which the rule parser reads without the AI."""
import hashlib
import time
from datetime import timedelta

from sqlalchemy import func, select

from . import services as svc
from .db import Entry, Session, utcnow
from .texts import t

MAX = 6
DAYS = 60
REFRESH = 3 * 86400  # at most one keyboard update message in 3 days

TXT = {
    "updated": {"ru": "⚡ Обновил кнопки частых трат внизу: нажмите, и трата запишется.",
                "uz": "⚡ Pastdagi tez-tez xarajatlar tugmalarini yangiladim: bosing, xarajat yoziladi."},
    "none": {"ru": "⚡ Кнопки частых трат появятся сами, когда одна и та же трата повторится хотя бы дважды "
                   "(например, «Кофе 20 000»).",
             "uz": "⚡ Bir xil xarajat kamida ikki marta takrorlansa, tez-tez xarajatlar tugmalari o'zi paydo bo'ladi "
                   "(masalan, «Kofe 20 000»)."},
    "shown": {"ru": "⚡ Частые траты внизу. Нажмите кнопку, и трата сразу запишется.",
              "uz": "⚡ Tez-tez xarajatlar pastda. Tugmani bosing, xarajat darhol yoziladi."},
}


def _lg(lang: str) -> str:
    return lang if lang in ("ru", "uz") else "ru"


def label(desc: str, amount: int) -> str:
    return f"{desc} " + f"{amount:,}".replace(",", " ")


async def frequent(owner_id: int, author_id: int) -> list[str]:
    since = utcnow() - timedelta(days=DAYS)
    desc = func.lower(func.trim(Entry.description))
    async with Session() as s:
        rows = (await s.execute(
            select(func.min(Entry.description), Entry.amount, func.count())
            .where(Entry.user_id == owner_id, Entry.kind == "expense", Entry.deleted_at.is_(None),
                   Entry.occurred_at >= since, Entry.description != "", Entry.orig_currency.is_(None),
                   (Entry.author_id == author_id) | Entry.author_id.is_(None))
            .group_by(desc, Entry.amount).having(func.count() >= 2)
            .order_by(func.count().desc(), func.max(Entry.occurred_at).desc()).limit(MAX))).all()
    out = []
    for d, amount, _n in rows:
        d = (d or "").strip()
        if 0 < len(d) <= 24 and "," not in d and ";" not in d and not any(ch.isdigit() for ch in d):
            out.append(label(d[:1].upper() + d[1:], amount))
    return out


def keyboard(lang: str, items: list[str]) -> dict:
    rows = [[{"text": x} for x in items[i:i + 2]] for i in range(0, len(items), 2)]
    rows.append([{"text": t("btn_help", lang)}])
    return {"keyboard": rows, "resize_keyboard": True, "is_persistent": bool(items),
            "input_field_placeholder": "tushlik 45k"}


async def for_user(user) -> tuple[dict, list[str]]:
    items = await frequent(user.id, svc.real_of(user).id)
    return keyboard(user.lang, items), items


async def maybe_refresh(m, user):
    """After a new record: if the list of frequent expenses changed, send the new keyboard (not too often)."""
    from .support import _kv
    try:
        kb, items = await for_user(user)
        if not items:
            return
        rid = svc.real_of(user).id
        h = hashlib.md5("|".join(items).encode()).hexdigest()[:12]
        old = await _kv(f"quick:{rid}")
        old_h, _, old_ts = old.partition(":")
        if old_h == h or (old_ts and time.time() - float(old_ts) < REFRESH):
            return
        await _kv(f"quick:{rid}", f"{h}:{int(time.time())}")
        await m.answer(TXT["updated"][_lg(user.lang)], reply_markup=kb)
    except Exception:
        import logging
        logging.getLogger(__name__).exception("quick keyboard refresh failed")


async def cmd_quick(m, user):
    kb, items = await for_user(user)
    await m.answer(TXT["shown" if items else "none"][_lg(user.lang)], reply_markup=kb)
