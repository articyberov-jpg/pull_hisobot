"""AI advisor (Pro): a weekly review of spending and answers to questions about the user's own money
("сколько я потратил на такси в ноябре?"). Gemini gets a compact summary of the user's data, never other users'."""
import html
import logging
import re
from collections import defaultdict
from datetime import datetime, time, timedelta

from sqlalchemy import select

from . import services as svc
from .ai import AIError, generate
from .db import Entry, Session
from .texts import category_name, subcategory_name

log = logging.getLogger(__name__)
DAILY_QUESTIONS = 30  # fair use per user per day
_asked: dict[tuple[int, str], int] = {}


async def _entries(uid: int, since) -> list[Entry]:
    start = datetime.combine(since, time(0, 0), svc.TZ)
    async with Session() as s:
        return list((await s.scalars(select(Entry).where(Entry.user_id == uid, Entry.deleted_at.is_(None), svc.visible_entries(),
                                                         Entry.occurred_at >= start).order_by(Entry.occurred_at))).all())


async def data_text(uid: int, months: int = 6, detail_days: int = 62) -> str:
    """Totals per month by category › subcategory for the last months, plus every entry of the last two months."""
    today = svc.local_today()
    first = today.replace(day=1)
    for _ in range(months - 1):
        first = (first - timedelta(days=1)).replace(day=1)
    rows = await _entries(uid, first)
    cats = {c.id: c for c in await svc.categories(uid, include_archived=True)}
    subs = {x.id: x for x in await svc.subcategories(uid)}
    accs = {a.id: a for a in await svc.accounts(uid)}

    def name(e: Entry) -> str:
        c = category_name(cats.get(e.category_id), "ru")
        sub = subs.get(e.subcategory_id)
        return c + (f" › {subcategory_name(sub, 'ru')}" if sub else "")

    per = defaultdict(lambda: defaultdict(int))
    tot = defaultdict(lambda: [0, 0])
    for e in rows:
        m = e.occurred_at.astimezone(svc.TZ).strftime("%Y-%m")
        per[m][(e.kind, name(e))] += e.amount
        tot[m][0 if e.kind == "expense" else 1] += e.amount
    out = [f"Today: {today.isoformat()} ({today.strftime('%A')}). Currency: so'm (UZS)."]
    for m in sorted(per):
        out.append(f"\n## {m}: expenses {tot[m][0]}, income {tot[m][1]}")
        for (kind, n), a in sorted(per[m].items(), key=lambda x: -x[1]):
            out.append(f"- {'expense' if kind == 'expense' else 'income'} | {n}: {a}")
    since = today - timedelta(days=detail_days)
    detail = [e for e in rows if e.occurred_at.astimezone(svc.TZ).date() >= since]
    out.append(f"\n## Entries since {since.isoformat()} (date | type | amount | category | description | account)")
    for e in detail[-400:]:
        acc = accs.get(e.account_id)
        out.append(f"{e.occurred_at.astimezone(svc.TZ).date().isoformat()} | {e.kind} | {e.amount} | {name(e)} | "
                   f"{(e.description or '')[:60]} | {(acc.name or acc.kind) if acc else ''}")
    for bg in await svc.get_budgets(uid):
        out.append(f"Monthly budget {'total' if bg.category_id is None else category_name(cats.get(bg.category_id), 'ru')}: {bg.monthly_limit}")
    return "\n".join(out)


def _lang(lang: str) -> str:
    return "Uzbek (Latin script)" if lang == "uz" else "Russian"


def _clean(text: str) -> str:
    """Telegram HTML: keep <b>, drop markdown the model may add."""
    text = html.escape((text or "").strip())
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"^#+\s*", "", text, flags=re.M)
    return text.replace("&lt;b&gt;", "<b>").replace("&lt;/b&gt;", "</b>")


async def ask(uid: int, lang: str, question: str) -> str:
    key = (uid, svc.local_today().isoformat())
    if _asked.get(key, 0) >= DAILY_QUESTIONS:
        raise AIError("limit")
    data = await data_text(uid)
    prompt = (f"You are the personal finance assistant inside the Pulim Hisobot app (Uzbekistan). Answer the user's question "
              f"using ONLY their data below. Answer in {_lang(lang)}, short and concrete (max ~8 lines), real numbers with spaces "
              f"as thousand separators and «so'm»/«сум». Use <b>…</b> for key numbers, no other markup. If the data does not "
              f"contain the answer, say so briefly and suggest what to record. Give a practical tip only if it is asked or obviously "
              f"useful. If the question is not about money, the user's finances or this app (small talk, weather, jokes, "
              f"news, homework and so on), do not answer it: politely say you are a finance assistant and can help only with "
              f"personal finances, and give one example of what to ask.\n\nUSER DATA:\n{data}\n\nQUESTION: {question.strip()[:500]}")
    resp = await generate([prompt], purpose="advisor")
    _asked[key] = _asked.get(key, 0) + 1
    return _clean(resp.text or "")


async def week_numbers(uid: int) -> dict:
    today = svc.local_today()
    rows = await _entries(uid, today - timedelta(days=13))
    cats = {c.id: c for c in await svc.categories(uid, include_archived=True)}
    week, prev = defaultdict(int), defaultdict(int)
    for e in rows:
        if e.kind != "expense":
            continue
        d = e.occurred_at.astimezone(svc.TZ).date()
        (week if d > today - timedelta(days=7) else prev)[e.category_id] += e.amount
    return {"week": week, "prev": prev, "cats": cats, "count": sum(1 for e in rows if e.occurred_at.astimezone(svc.TZ).date() > today - timedelta(days=7))}


async def digest(uid: int, lang: str) -> str | None:
    """Weekly review: AI text when possible, numbers-only otherwise. None when the week is empty."""
    from .texts import money, t
    n = await week_numbers(uid)
    if not n["count"]:
        return None
    total, before = sum(n["week"].values()), sum(n["prev"].values())
    try:
        data = await data_text(uid, months=3, detail_days=14)
        prompt = (f"You are a friendly personal finance coach in the Pulim Hisobot app. Write the user's weekly review in "
                  f"{_lang(lang)} from their data below: 1) one line: how much was spent in the last 7 days vs the 7 days before; "
                  f"2) 2-3 short bullet observations with real numbers (which categories grew, unusual purchases, budget pace); "
                  f"3) 1-2 concrete, realistic tips to save money next week. Max ~10 lines, bullets start with «•», key numbers "
                  f"in <b>…</b>, no other markup, no greetings.\n\nLast 7 days spent: {total}. Previous 7 days: {before}.\n\n"
                  f"USER DATA:\n{data}")
        body = _clean((await generate([prompt], purpose="weekly")).text or "")
        if body:
            return t("adv_digest_title", lang) + "\n\n" + body
    except AIError as e:
        log.info("digest AI failed: %s", e)
    top = sorted(n["week"].items(), key=lambda x: -x[1])[:3]
    lines = [t("adv_digest_title", lang), "",
             t("adv_week_total", lang, total=money(total, lang), prev=money(before, lang))]
    for cid, a in top:
        p = n["prev"].get(cid, 0)
        ch = f" ({'+' if a >= p else '−'}{money(abs(a - p), lang)})" if p else ""
        lines.append(f"• {category_name(n['cats'].get(cid), lang)}: <b>{money(a, lang)}</b>{ch}")
    return "\n".join(lines)


async def weekly(bot) -> None:
    """Monday morning: the weekly review for Pro users who recorded something last week."""
    from . import pro
    from .bot import advisor_keyboard
    for user in await svc.all_users():
        if not pro.is_pro(user):
            continue
        try:
            text = await digest(svc.data_uid(user), user.lang)
            if text:
                await bot.send_message(user.id, text, reply_markup=advisor_keyboard(user.lang, user.id))
        except Exception as e:
            log.info("digest to %s failed: %s", user.id, e)
