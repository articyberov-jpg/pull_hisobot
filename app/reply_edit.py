"""Fix a record by replying to the bot's "✅ saved" message: "45к", "кафе", "наличными", "вчера", "удали"."""
import re
from datetime import timedelta

from . import services as svc
from .ai import _AMOUNT_RE, _to_int, guess_category_key, spoken_numbers

_DELETE = re.compile(r"^\s*(удали\w*|удалить|убери|отмен\w*|o'?chir\w*|ochir\w*|bekor\w*|delete|del)\b", re.I)
_CASH = re.compile(r"\b(наличн\w*|нал|кеш|cash|naqd\w*)\b", re.I)
_CARD = re.compile(r"\b(карт\w*|karta\w*|kartadan|card)\b", re.I)
_YESTERDAY = re.compile(r"\b(вчера|kecha|кеча)\b", re.I)
_TODAY = re.compile(r"\b(сегодня|bugun|бугун)\b", re.I)
_INCOME = re.compile(r"\b(доход|приход|daromad|kirim)\b", re.I)
_EXPENSE = re.compile(r"\b(расход|трата|xarajat|chiqim)\b", re.I)

TXT = {
    "fixed": {"ru": "✏️ Исправлено", "uz": "✏️ Tuzatildi"},
    "deleted": {"ru": "🗑 Удалено", "uz": "🗑 O'chirildi"},
    "many": {"ru": "В этом сообщении несколько записей. Ответом можно только удалить их все («удали»), "
                   "а отдельную запись поправьте в приложении.",
             "uz": "Bu xabarda bir nechta yozuv bor. Javob bilan faqat hammasini o'chirish mumkin («o'chir»), "
                   "alohida yozuvni ilovada tuzating."},
    "same": {"ru": "👌 Так и записано, менять нечего.", "uz": "👌 Shunday yozilgan, o'zgartirish shart emas."},
    "hint": {"ru": "Не понял, что поправить. Ответьте на запись так: «45к», «кафе», «наличными», «вчера» или «удали».",
             "uz": "Nimani tuzatishni tushunmadim. Yozuvga shunday javob bering: «45k», «kafe», «naqd», «kecha» yoki «o'chir»."},
}


def target(m) -> tuple[str, str] | None:
    """('one', entry id) or ('batch', batch id) when the message replies to the bot's record message."""
    r = m._d.get("reply_to_message") or {}
    if not (r.get("from") or {}).get("is_bot"):
        return None
    for row in (r.get("reply_markup") or {}).get("inline_keyboard", []):
        for b in row:
            d = b.get("callback_data") or ""
            if d.startswith("del:"):
                return "one", d[4:]
            if d.startswith("delb:"):
                return "batch", d[5:]
    return None


def changes(text: str, entry, cats: list, accs: list) -> tuple[dict, bool]:
    """Fields to change on one entry from a short correction, and whether anything in it was understood."""
    out: dict = {}
    seen = False
    low = spoken_numbers(text or "")
    am = _AMOUNT_RE.search(low)
    rest = low
    if am:
        amount = _to_int(am.group(1), am.group(2))
        if 0 < amount < 1000 and not am.group(2):
            amount *= 1000
        if amount > 0 and amount != entry.amount:
            out["amount"] = amount
        rest = (low[: am.start()] + low[am.end():])
        seen = True
    kind = entry.kind
    if _INCOME.search(rest) and kind != "income":
        kind = out["kind"] = "income"
    elif _EXPENSE.search(rest) and kind != "expense":
        kind = out["kind"] = "expense"
    hint = svc.account_hint(accs, rest)
    acc = None
    if hint:
        acc = next((a for a in accs if a.name == hint), None)
    elif _CASH.search(rest):
        acc = next((a for a in accs if a.kind == "cash"), None)
    elif _CARD.search(rest):
        cards = [a for a in accs if a.kind == "card"]
        acc = next((a for a in cards if a.is_default), cards[0] if cards else None)
    seen = seen or bool(acc)
    if acc and acc.id != entry.account_id:
        out["account_id"] = acc.id
    local = svc.local_today()
    if _YESTERDAY.search(rest) or _TODAY.search(rest):
        seen = True
        want = local - timedelta(days=1) if _YESTERDAY.search(rest) else local
        have = (entry.occurred_at.astimezone(svc.TZ) if entry.occurred_at.tzinfo else entry.occurred_at).date()
        if have != want:
            out["occurred_at"] = entry.occurred_at + timedelta(days=(want - have).days)
    words = re.sub(r"\b(наличн\w*|нал|кеш|cash|naqd\w*|карт\w*|karta\w*|card|вчера|kecha|сегодня|bugun|"
                   r"доход|приход|расход|трата|daromad|kirim|xarajat|chiqim|на|в|не|а|это|bu|emas)\b", " ", rest, flags=re.I)
    words = re.sub(r"[^\w' ]+", " ", words).strip()
    if words:
        low_w = words.lower()
        cat = next((c for c in cats if c.kind == kind and not c.archived and c.name and c.name.lower() in low_w), None)
        if not cat:
            key = guess_category_key(words, kind)
            cat = next((c for c in cats if c.key == key and c.kind == kind), None) if key else None
        seen = seen or bool(cat)
        if cat and cat.id != entry.category_id:
            out["category_id"] = cat.id
            out["subcategory_id"] = None
            if len(words) <= 40:
                out["description"] = words[:1].upper() + words[1:]
    if "kind" in out and "category_id" not in out:
        fallback = next((c for c in cats if c.kind == kind and c.key in ("other", "other_in")), None)
        if fallback:
            out["category_id"], out["subcategory_id"] = fallback.id, None
    return out, seen or bool(out)


async def handle(m, user) -> bool:
    """True when the message was a correction to a record and has been answered."""
    tg = target(m)
    if not tg:
        return False
    from .bot import entry_keyboard, entry_line, _batch_entries
    lang = user.lang
    text = m.text or ""
    kind, ref = tg
    if kind == "batch":
        entries = await _batch_entries(user.id, ref)
    else:
        e = await svc.get_entry(user.id, int(ref))
        entries = [e] if e and not e.deleted_at else []
    if not entries:
        return False
    if _DELETE.search(text):
        await svc.delete_entries(user.id, [e.id for e in entries])
        await m.answer(TXT["deleted"][lang if lang in ("ru", "uz") else "ru"])
        return True
    lg = lang if lang in ("ru", "uz") else "ru"
    if len(entries) > 1:
        await m.answer(TXT["many"][lg])
        return True
    e = entries[0]
    cats = await svc.categories(user.id, include_archived=True)
    fields, seen = changes(text, e, cats, await svc.accounts(user.id))
    if not fields:
        await m.answer(TXT["same" if seen else "hint"][lg])
        return True
    if "category_id" in fields:
        subs = await svc.subcategories(user.id)
        fields["subcategory_id"] = svc.match_subcategory(subs, fields["category_id"],
                                                         fields.get("description") or e.description)
    await svc.update_entry(user.id, e.id, **fields)
    e = await svc.get_entry(user.id, e.id)
    cats_d = {c.id: c for c in cats}
    accs_d = {a.id: a for a in await svc.accounts(user.id)}
    subs_d = {x.id: x for x in await svc.subcategories(user.id)}
    await m.answer(TXT["fixed"][lg] + ": " + entry_line(e, cats_d, accs_d, lang, subs_d),
                   reply_markup=entry_keyboard([e], lang))
    return True
