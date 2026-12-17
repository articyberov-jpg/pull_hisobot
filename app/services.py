"""Database operations shared by the bot and the Mini App API."""
import calendar
import re
import secrets
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError

from .ai import ParsedEntry
from .config import settings
from .db import Account, Budget, Category, Entry, Session, Subcategory, User, utcnow
from .texts import EXPENSE_CATEGORIES, INCOME_CATEGORIES, category_name

TZ = settings.tz
NEW_USER_HOOKS: list = []
ENTRY_HOOKS: list = []  # async fn(uid) run in background after records are added (invite bonus)
_BG: set = set()


def _bg(coro):
    import asyncio
    task = asyncio.create_task(coro)
    _BG.add(task)
    task.add_done_callback(_BG.discard)


def as_utc(dt: datetime) -> datetime:
    """SQLite drops tzinfo; everything is stored in UTC."""
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def local_now() -> datetime:
    return datetime.now(TZ)


def local_today() -> date:
    return local_now().date()


def local_range(start: date, end_exclusive: date) -> tuple[datetime, datetime]:
    a = datetime.combine(start, time.min, TZ).astimezone(timezone.utc)
    b = datetime.combine(end_exclusive, time.min, TZ).astimezone(timezone.utc)
    return a, b


def month_bounds(d: date) -> tuple[date, date]:
    first = d.replace(day=1)
    nxt = (first + timedelta(days=32)).replace(day=1)
    return first, nxt


# ---------- users ----------

# ---------- shared (family) budget ----------
import contextvars

AUTHOR: contextvars.ContextVar = contextvars.ContextVar("author", default=None)  # real user writing right now


class FamilyView:
    """A family member seen through the budget owner's data: `.id` is the owner's id (all data calls use it),
    everything personal (name, language, PIN, limits) stays the member's own. `.real` is the member's User."""

    def __init__(self, real, owner):
        object.__setattr__(self, "real", real)
        object.__setattr__(self, "owner", owner)

    def __getattr__(self, k):
        return getattr(self.real, k)

    def __setattr__(self, k, v):
        setattr(self.real, k, v)

    @property
    def id(self):
        return self.owner.id

    @property
    def real_id(self):
        return self.real.id

    @property
    def pro_until(self):  # the owner's Pro covers the family
        a, b = self.real.pro_until, self.owner.pro_until
        return max((x for x in (a, b) if x), key=lambda x: as_utc(x), default=None)

    @property
    def currency(self):
        return self.owner.currency

    @property
    def subcats_seeded(self):
        return self.owner.subcats_seeded


def real_of(user):
    """The member's own User (for PIN, language, payments): unwraps FamilyView."""
    return getattr(user, "real", user)


def data_uid(user) -> int:
    """Whose data a plain User sees: the family owner's for members."""
    return user.family_owner or user.id


async def resolve(user):
    """Wrap a family member so data calls go to the owner's budget; also remembers who is writing."""
    AUTHOR.set(user.id)
    if not user.family_owner:
        return user
    owner = await get_user(user.family_owner)
    if not owner or not owner.family_token or owner.family_owner:
        await set_user(user.id, family_owner=None)  # the family was stopped: back to own data
        user.family_owner = None
        return user
    return FamilyView(user, owner)


async def family_members(owner_id: int) -> list[User]:
    async with Session() as s:
        return list((await s.scalars(select(User).where(User.family_owner == owner_id).order_by(User.created_at))).all())


def _seed_defaults(s, uid: int) -> None:
    """Built-in categories and the two starting accounts of a fresh profile."""
    for i, (key, icon, color, uz, _ru) in enumerate(EXPENSE_CATEGORIES):
        s.add(Category(user_id=uid, kind="expense", key=key, name=uz, icon=icon, color=color, sort=i))
    for i, (key, icon, color, uz, _ru) in enumerate(INCOME_CATEGORIES):
        s.add(Category(user_id=uid, kind="income", key=key, name=uz, icon=icon, color=color, sort=i))
    s.add(Account(user_id=uid, name="", kind="cash", is_default=True))
    s.add(Account(user_id=uid, name="", kind="card"))


async def get_or_create_user(uid: int, first_name: str = "", username: str | None = None,
                             lang_code: str | None = None) -> tuple[User, bool]:
    async with Session() as s:
        user = await s.get(User, uid)
        if user:
            changed = False
            if first_name and user.first_name != first_name:
                user.first_name, changed = first_name, True
            if username != user.username and username is not None:
                user.username, changed = username, True
            if changed:
                await s.commit()
            return user, False
        lang = "ru" if (lang_code or "").startswith(("ru", "kk", "be", "uk")) else "uz"
        user = User(id=uid, first_name=first_name or "", username=username, lang=lang)
        s.add(user)
        try:
            await s.flush()
        except IntegrityError:  # two first messages at once (e.g. /start pressed twice): the other one created it
            await s.rollback()
            return await s.get(User, uid), False
        _seed_defaults(s, uid)
        await s.commit()
    for hook in NEW_USER_HOOKS:
        _bg(hook(uid))
    return user, True


async def set_user(uid: int, **fields) -> User:
    async with Session() as s:
        user = await s.get(User, uid)
        for k, v in fields.items():
            setattr(user, k, v)
        await s.commit()
        return user


async def categories(uid: int, kind: str | None = None, include_archived=False) -> list[Category]:
    async with Session() as s:
        q = select(Category).where(Category.user_id == uid)
        if kind:
            q = q.where(Category.kind == kind)
        if not include_archived:
            q = q.where(Category.archived.is_(False))
        return list((await s.scalars(q.order_by(Category.kind, Category.sort, Category.id))).all())


# ---------- subcategories ----------

async def subcategories(uid: int) -> list[Subcategory]:
    """The user's subcategories; the default set is added once (for old users too)."""
    from .texts import SUBCATEGORIES
    async with Session() as s:
        user = await s.get(User, uid)
        if user is not None and not user.subcats_seeded:
            cats = (await s.scalars(select(Category).where(Category.user_id == uid, Category.key.is_not(None)))).all()
            have = set((await s.scalars(select(Subcategory.category_id).where(Subcategory.user_id == uid))).all())
            for c in cats:
                if c.id in have:
                    continue
                for i, (key, uz, _ru, _w) in enumerate(SUBCATEGORIES.get(c.key, [])):
                    s.add(Subcategory(user_id=uid, category_id=c.id, key=key, name=uz, sort=i))
            user.subcats_seeded = True
            await s.commit()
        if user is not None:
            await _split_bread_dairy(s, uid)
        return list((await s.scalars(select(Subcategory).where(Subcategory.user_id == uid)
                                     .order_by(Subcategory.category_id, Subcategory.sort, Subcategory.id))).all())


async def _split_bread_dairy(s, uid: int) -> None:
    """Once per user: "Bread and milk" became "Bread" + "Dairy". Adds the Dairy subcategory and moves
    milk / kefir / cheese records there."""
    from .db import KV
    from .texts import SUB_WORDS
    mark = f"subs_dairy:{uid}"
    if await s.get(KV, mark):
        return
    bread = await s.scalar(select(Subcategory).where(Subcategory.user_id == uid, Subcategory.key == "food.bread"))
    if bread and not await s.scalar(select(Subcategory.id).where(Subcategory.user_id == uid, Subcategory.key == "food.dairy")):
        dairy = Subcategory(user_id=uid, category_id=bread.category_id, key="food.dairy", name="Sut mahsulotlari",
                            sort=bread.sort)
        s.add(dairy)
        await s.flush()
        milk = SUB_WORDS.get("food.dairy", [])
        bread_w = SUB_WORDS.get("food.bread", [])
        rows = (await s.scalars(select(Entry).where(Entry.user_id == uid, Entry.subcategory_id == bread.id))).all()
        for e in rows:
            d = (e.description or "").lower()
            if any(w in d for w in milk) and not any(w in d for w in bread_w):
                e.subcategory_id = dairy.id
    s.add(KV(key=mark, value="1"))
    await s.commit()


def _sub_words(sub: Subcategory) -> list[str]:
    from .texts import SUB_BUILTIN, SUB_WORDS
    words = list(SUB_WORDS.get(sub.key, [])) if sub.key else []
    names = [sub.name] + (list(SUB_BUILTIN[sub.key].values()) if sub.key in SUB_BUILTIN else [])
    return words + [n.lower() for n in names if n and len(n) >= 3]


def _hits(words: list[str], low: str) -> bool:
    """A keyword hits when some word of the text starts with it (phrases: plain substring)."""
    tokens = re.findall(r"[\w']+", low)
    for w in words:
        if not w:
            continue
        if " " in w:
            if w in low:
                return True
        elif any(t.startswith(w) and (len(w) > 3 or len(t) <= len(w) + 2) for t in tokens):
            return True
    return False


def match_subcategory(subs: list[Subcategory], category_id: int | None, text: str | None) -> int | None:
    """Subcategory of category_id named or hinted in the text ("Обед с другом" -> Кафе › Обед)."""
    from .texts import with_latin
    low = with_latin((text or "").lower())
    if not low or not category_id:
        return None
    for sub in subs:
        if sub.category_id == category_id and _hits(_sub_words(sub), low):
            return sub.id
    return None


async def add_subcategory(uid: int, category_id: int, name: str) -> Subcategory:
    async with Session() as s:
        sub = Subcategory(user_id=uid, category_id=category_id, name=name.strip()[:40], sort=500)
        s.add(sub)
        await s.commit()
        return sub


async def delete_subcategory(uid: int, sub_id: int) -> bool:
    from sqlalchemy import update
    async with Session() as s:
        sub = await s.get(Subcategory, sub_id)
        if not sub or sub.user_id != uid:
            return False
        await s.execute(update(Entry).where(Entry.user_id == uid, Entry.subcategory_id == sub_id)
                        .values(subcategory_id=None))
        await s.delete(sub)
        await s.commit()
        return True


def _viewer_col():
    """Who looks right now: the person writing (shared budget) or, in background jobs, the budget owner."""
    v = AUTHOR.get()
    return v if v else Account.user_id


def visible_accounts():
    """SQL condition: cards marked "only mine" by another family member are hidden."""
    return or_(Account.private_to.is_(None), Account.private_to == _viewer_col())


def visible_entries():
    """SQL condition: records on someone else's private card are hidden."""
    hidden = select(Account.id).where(Account.private_to.is_not(None), Account.private_to != _viewer_col())
    return or_(Entry.account_id.is_(None), Entry.account_id.not_in(hidden))


async def accounts(uid: int) -> list[Account]:
    async with Session() as s:
        return list((await s.scalars(select(Account).where(Account.user_id == uid, visible_accounts())
                                     .order_by(Account.id))).all())


def account_label(acc: Account | None, lang: str) -> str:
    from .texts import t
    if acc is None:
        return ""
    # Default names saved from the Mini App in another language are shown in the current one.
    if not acc.name or acc.name in (t(acc.kind, "uz"), t(acc.kind, "ru")):
        return t(acc.kind, lang)
    return acc.name


def match_account(accs: list[Account], hint: str | None) -> Account | None:
    """Pick an account from what the user said: a card name ("uzum", "humo"), "card", "cash" or nothing."""
    if not accs:
        return None
    main = next((a for a in accs if a.is_default), accs[0])
    h = (hint or "").strip().lower()
    if not h:
        return main
    named = [a for a in accs if a.name]
    for a in named:
        n = a.name.lower()
        if h == n or h in n or n in h or (len(h) >= 3 and any(w.startswith(h[:4]) for w in n.split())):
            return a
    if h == "cash":
        return next((a for a in accs if a.kind == "cash"), main)
    if h == "card":
        cards = [a for a in accs if a.kind == "card"]
        return next((a for a in cards if a.is_default), cards[0] if cards else main)
    return main


# Card words as people write them, Latin and Cyrillic: "с хумо 50к", "uzcard bilan", "капиталбанк картой"
CARD_ALIASES = {
    "humo": ("humo", "хумо", "ҳумо"), "uzcard": ("uzcard", "uzkard", "узкард", "узcard"), "visa": ("visa", "виза"),
    "mastercard": ("mastercard", "master", "мастеркард", "мастер"), "unionpay": ("unionpay", "юнионпей"),
    "uzum": ("uzum", "узум"), "kapital": ("kapital", "капитал"), "tbc": ("tbc", "тбс", "тбц"), "anor": ("anor", "анор"),
    "hamkor": ("hamkor", "хамкор", "ҳамкор"), "ipak": ("ipak", "ипак"), "agro": ("agro", "агро"), "xalq": ("xalq", "халк", "халқ"),
    "sqb": ("sqb", "сқб", "скб"), "davr": ("davr", "давр"), "infin": ("infin", "инфин"), "aloqa": ("aloqa", "алока", "алоқа"),
    "trast": ("trast", "траст"), "orient": ("orient", "ориент"), "asaka": ("asaka", "асака"), "ipoteka": ("ipoteka", "ипотека"),
    "turon": ("turon", "турон"), "kdb": ("kdb",), "click": ("click", "клик"), "payme": ("payme", "пейми"),
    "paynet": ("paynet", "пайнет"), "apelsin": ("apelsin", "апельсин"),
}


def _card_words(a: Account) -> set[str]:
    words = {w for w in re.split(r"\W+", (a.name or "").lower()) if len(w) >= 3 and w not in ("bank", "card", "karta", "карта")}
    words |= {w for w in ((a.bank or "").lower(), (a.network or "").lower()) if w}
    out = set(words)
    for w in words:
        for key, forms in CARD_ALIASES.items():
            if w.startswith(key) or key.startswith(w[:4]):
                out |= set(forms)
    return out


def _hits_card(word: str, low: str) -> re.Match | None:
    if len(word) >= 6:  # long names: a prefix is enough ("kapitalbank" in "kapitalbankdan")
        return re.search(r"(?<![\w])" + re.escape(word[:6]), low)
    return re.search(r"(?<![\w])" + re.escape(word) + r"\w{0,3}(?![\w])", low)  # "humo", "humodan", but not "визажист"


def account_hint(accs: list[Account], text: str | None) -> str | None:
    """Name of a user's card mentioned in free text ("uzum 50k" -> "Uzum Bank", "с хумо 50к" -> "Kapitalbank Humo")."""
    low = (text or "").lower()
    best = None
    for a in accs:
        if not a.name:
            continue
        if a.name.lower() in low:
            return a.name
        n = sum(1 for w in _card_words(a) if _hits_card(w, low))
        if n and (best is None or n > best[0]):
            best = (n, a.name)
    return best[1] if best else None


def strip_card_words(desc: str, accs: list[Account], name: str) -> str:
    """"С хумо коммуналка" -> "Коммуналка": the card is already in the account field."""
    a = next((x for x in accs if x.name == name), None)
    if not a or not desc:
        return desc
    forms = _card_words(a) | {w for w in re.split(r"\W+", name.lower()) if w}
    words = [w for w in desc.split() if not any(_hits_card(f, w.lower()) for f in forms)]
    while words and words[0].lower() in ("с", "со", "через", "картой", "по", "карты", "kartadan", "karta", "bilan", "orqali", "from"):
        words.pop(0)
    words = [w for w in words if w.lower() not in ("картой", "карты", "карта", "с", "со", "через", "пластика", "пластик",
                                                   "пластиком", "plastik", "plastikdan", "kartadan", "bilan", "orqali")]
    out = " ".join(words).strip(" ,.-")
    return out[:1].upper() + out[1:] if out else ""


async def set_main_account(uid: int, acc_id: int) -> None:
    async with Session() as s:
        for a in (await s.scalars(select(Account).where(Account.user_id == uid))).all():
            a.is_default = a.id == acc_id
        await s.commit()


# ---------- entries ----------

async def save_parsed(uid: int, items: list[ParsedEntry], source: str, text: str | None = None) -> list[Entry]:
    cats = await categories(uid, include_archived=True)
    by_key = {c.key: c for c in cats if c.key}
    by_name = {c.name.lower(): c for c in cats}
    subs = await subcategories(uid)
    accs = await accounts(uid)
    hint = account_hint(accs, text)
    if hint:
        for it in items:
            if not it.account or it.account in ("card", "cash"):
                it.account = hint
            # "uzum 50k" -> the card name is not a description
            words = {w for w in re.split(r"\W+", hint.lower()) if w}
            if it.description and set(re.split(r"\W+", it.description.lower())) - {""} <= words | {"kartadan", "karta", "bilan"}:
                it.description = ""
            elif it.description and it.account == hint:
                it.description = strip_card_words(it.description, accs, hint)
    from .rates import rate as cbu_rate

    fx: dict[str, float] = {}
    for it in items:
        if it.orig_amount is not None and it.currency != "UZS":
            if it.currency not in fx:
                fx[it.currency] = (await cbu_rate(it.currency))[0]  # RateError goes to the caller
            it.amount = max(1, int(round(it.orig_amount * fx[it.currency])))
    batch = secrets.token_hex(6)
    now = local_now()
    out = []
    async with Session() as s:
        for it in items:
            cat = by_key.get(it.category) or by_name.get(it.category.lower())
            if cat is None or cat.kind != it.kind:
                cat = by_key.get("other_in" if it.kind == "income" else "other")
            acc = match_account(accs, it.account)
            sub_id = match_subcategory(subs, cat.id if cat else None, " ".join(
                x for x in (it.description, getattr(it, "subcategory", None), text if len(items) == 1 else None) if x))
            when = now
            if it.when and it.when != now.date():
                when = datetime.combine(it.when, time(12, 0), TZ)
            e = Entry(user_id=uid, author_id=AUTHOR.get(), kind=it.kind, amount=it.amount, category_id=cat.id if cat else None,
                      subcategory_id=sub_id, account_id=acc.id if acc else None, description=it.description,
                      occurred_at=when.astimezone(timezone.utc), source=source, batch=batch)
            if it.orig_amount is not None and it.currency != "UZS":
                e.orig_currency, e.orig_amount, e.fx_rate = it.currency, it.orig_amount, fx[it.currency]
            s.add(e)
            out.append(e)
        await s.commit()
    for hook in ENTRY_HOOKS:
        _bg(hook(uid))
    return out


async def create_entry(uid: int, kind: str, amount: int, category_id: int | None, account_id: int | None,
                       description: str, day: date | None, source: str = "app",
                       subcategory_id: int | None = None) -> Entry:
    if account_id is None:
        accs = await accounts(uid)
        default = next((a for a in accs if a.is_default), accs[0] if accs else None)
        account_id = default.id if default else None
    now = local_now()
    when = now if (day is None or day == now.date()) else datetime.combine(day, time(12, 0), TZ)
    async with Session() as s:
        e = Entry(user_id=uid, author_id=AUTHOR.get(), kind=kind, amount=amount, category_id=category_id, subcategory_id=subcategory_id,
                  account_id=account_id,
                  description=description, occurred_at=when.astimezone(timezone.utc), source=source,
                  batch=secrets.token_hex(6))
        s.add(e)
        await s.commit()
    for hook in ENTRY_HOOKS:
        _bg(hook(uid))
    return e


async def get_entry(uid: int, entry_id: int) -> Entry | None:
    async with Session() as s:
        e = await s.get(Entry, entry_id)
        return e if e and e.user_id == uid else None


async def update_entry(uid: int, entry_id: int, **fields) -> Entry | None:
    async with Session() as s:
        e = await s.get(Entry, entry_id)
        if not e or e.user_id != uid:
            return None
        for k, v in fields.items():
            setattr(e, k, v)
        await s.commit()
        return e


async def delete_entries(uid: int, ids: list[int], restore=False) -> int:
    async with Session() as s:
        rows = (await s.scalars(select(Entry).where(Entry.user_id == uid, Entry.id.in_(ids)))).all()
        for e in rows:
            e.deleted_at = None if restore else utcnow()
        await s.commit()
        return len(rows)


async def last_batch(uid: int) -> list[Entry]:
    async with Session() as s:
        last = await s.scalar(select(Entry).where(Entry.user_id == uid, Entry.deleted_at.is_(None))
                              .order_by(Entry.created_at.desc(), Entry.id.desc()).limit(1))
        if not last:
            return []
        return list((await s.scalars(select(Entry).where(Entry.user_id == uid, Entry.batch == last.batch,
                                                         Entry.deleted_at.is_(None)))).all())


async def list_entries(uid: int, start: datetime | None = None, end: datetime | None = None, q: str | None = None,
                       kind: str | None = None, category_id: int | None = None, deleted=False,
                       limit: int = 500, offset: int = 0, author: int | None = None) -> list[Entry]:
    async with Session() as s:
        stmt = select(Entry).where(Entry.user_id == uid, visible_entries())
        stmt = stmt.where(Entry.deleted_at.is_not(None) if deleted else Entry.deleted_at.is_(None))
        if author:
            stmt = stmt.where(or_(Entry.author_id == author, Entry.author_id.is_(None)) if author == uid
                              else Entry.author_id == author)
        if start:
            stmt = stmt.where(Entry.occurred_at >= start)
        if end:
            stmt = stmt.where(Entry.occurred_at < end)
        if kind:
            stmt = stmt.where(Entry.kind == kind)
        if category_id:
            stmt = stmt.where(Entry.category_id == category_id)
        if q:
            stmt = stmt.where(func.lower(Entry.description).contains(q.lower()))
        stmt = stmt.order_by(Entry.occurred_at.desc(), Entry.id.desc()).limit(limit).offset(offset)
        return list((await s.scalars(stmt)).all())


async def balance(uid: int) -> dict[int, int]:
    """Current balance per account id, in so'm (a dollar card's start balance is converted at the CBU rate)."""
    from .rates import rate as cbu_rate

    accs = await accounts(uid)
    res = {}
    for a in accs:
        cur = a.currency or "UZS"
        if cur != "UZS" and a.start_balance:
            try:
                res[a.id] = int(round(a.start_balance * (await cbu_rate(cur))[0]))
            except Exception:
                res[a.id] = 0
        else:
            res[a.id] = a.start_balance
    async with Session() as s:
        rows = await s.execute(
            select(Entry.account_id, Entry.kind, func.sum(Entry.amount))
            .where(Entry.user_id == uid, Entry.deleted_at.is_(None), visible_entries()).group_by(Entry.account_id, Entry.kind))
        for acc_id, kind, total in rows:
            if acc_id in res:
                res[acc_id] += int(total or 0) * (1 if kind == "income" else -1)
        from .db import Move
        for acc_id, total in await s.execute(select(Move.account_id, func.sum(Move.amount_uzs)).where(
                Move.user_id == uid, Move.account_id.is_not(None)).group_by(Move.account_id)):
            if acc_id in res:
                res[acc_id] += int(total or 0)  # money moved to goals / debts
    return res


async def totals(uid: int, start: datetime, end: datetime) -> dict:
    entries = await list_entries(uid, start, end, limit=100000)
    cats = {c.id: c for c in await categories(uid, include_archived=True)}
    exp = sum(e.amount for e in entries if e.kind == "expense")
    inc = sum(e.amount for e in entries if e.kind == "income")
    by_cat: dict[int | None, dict] = {}
    for e in entries:
        d = by_cat.setdefault((e.kind, e.category_id), {"amount": 0, "count": 0})
        d["amount"] += e.amount
        d["count"] += 1
    return {"entries": entries, "expense": exp, "income": inc, "by_cat": by_cat, "cats": cats}


async def report_text(uid: int, lang: str, period: str) -> str:
    from .texts import MONTHS, money, t
    today = local_today()
    if period == "day":
        start, end = local_range(today, today + timedelta(days=1))
        title = t("report_title_day", lang, date=today.strftime("%d.%m.%Y"))
    elif period == "week":
        start, end = local_range(today - timedelta(days=6), today + timedelta(days=1))
        title = t("report_title_week", lang)
    else:
        a, b = month_bounds(today)
        start, end = local_range(a, b)
        title = t("report_title_month", lang, month=MONTHS[lang][today.month - 1].capitalize())
    data = await totals(uid, start, end)
    if not data["entries"]:
        return f"{title}\n\n{t('report_empty', lang)}"
    lines = [title, "", f"🔻 {t('report_spent', lang)}: <b>{money(data['expense'], lang)}</b>",
             f"🔺 {t('report_income', lang)}: <b>{money(data['income'], lang)}</b>"]
    exp_cats = sorted(((v["amount"], v["count"], cid) for (k, cid), v in data["by_cat"].items() if k == "expense"),
                      reverse=True)
    if exp_cats:
        lines += ["", f"<b>{t('report_top', lang)}:</b>"]
        for amount, count, cid in exp_cats[:8]:
            c = data["cats"].get(cid)
            pct = round(amount * 100 / data["expense"]) if data["expense"] else 0
            lines.append(f"{c.icon if c else '📦'} {category_name(c, lang)} — {money(amount, lang)} ({pct}%)")
    if period == "month" and data["expense"]:
        days = calendar.monthrange(today.year, today.month)[1]
        forecast = int(data["expense"] / today.day * days)
        lines += ["", "📈 " + t("report_forecast", lang, amount=money(forecast, lang))]
    return "\n".join(lines)


async def all_time(uid: int) -> tuple[int, int]:
    async with Session() as s:
        rows = await s.execute(select(Entry.kind, func.sum(Entry.amount))
                               .where(Entry.user_id == uid, Entry.deleted_at.is_(None), visible_entries()).group_by(Entry.kind))
        d = {k: int(v or 0) for k, v in rows}
    return d.get("income", 0), d.get("expense", 0)


async def today_spent(uid: int) -> int:
    today = local_today()
    start, end = local_range(today, today + timedelta(days=1))
    async with Session() as s:
        v = await s.scalar(select(func.sum(Entry.amount)).where(
            Entry.user_id == uid, Entry.kind == "expense", Entry.deleted_at.is_(None), visible_entries(),
            Entry.occurred_at >= start, Entry.occurred_at < end))
        return int(v or 0)


async def month_report(uid: int, year: int, month: int) -> dict:
    first = date(year, month, 1)
    a, b = month_bounds(first)
    start, end = local_range(a, b)
    data = await totals(uid, start, end)
    days = calendar.monthrange(year, month)[1]
    by_day_exp = defaultdict(int)
    by_day_inc = defaultdict(int)
    for e in data["entries"]:
        d = as_utc(e.occurred_at).astimezone(TZ).day
        (by_day_exp if e.kind == "expense" else by_day_inc)[d] += e.amount
    today = local_today()
    elapsed = days if (year, month) < (today.year, today.month) else (today.day if (year, month) == (today.year, today.month) else 0)
    forecast = int(data["expense"] / elapsed * days) if elapsed else 0
    cats = data["cats"]

    def cat_rows(kind):
        rows = []
        total = data["expense"] if kind == "expense" else data["income"]
        for (k, cid), v in data["by_cat"].items():
            if k != kind:
                continue
            c = cats.get(cid)
            rows.append({"category_id": cid, "amount": v["amount"], "count": v["count"],
                         "pct": round(v["amount"] * 100 / total, 1) if total else 0})
        return sorted(rows, key=lambda r: -r["amount"])

    biggest = max((e for e in data["entries"] if e.kind == "expense"), key=lambda e: e.amount, default=None)
    by_author: dict[int, dict] = {}
    for e in data["entries"]:
        d = by_author.setdefault(e.author_id or uid, {"id": e.author_id or uid, "expense": 0, "income": 0, "count": 0})
        d[e.kind] += e.amount
        d["count"] += 1
    by_author = sorted(by_author.values(), key=lambda r: -r["expense"])
    budgets = await get_budgets(uid)
    exp_by_cat = {cid: v["amount"] for (k, cid), v in data["by_cat"].items() if k == "expense"}
    budget_rows = [{"id": bg.id, "category_id": bg.category_id, "limit": bg.monthly_limit,
                    "spent": data["expense"] if bg.category_id is None else exp_by_cat.get(bg.category_id, 0)}
                   for bg in budgets]
    return {
        "year": year, "month": month, "days": days, "elapsed": elapsed,
        "expense": data["expense"], "income": data["income"], "forecast": forecast,
        "by_category": {"expense": cat_rows("expense"), "income": cat_rows("income")},
        "by_day": [{"day": d, "expense": by_day_exp.get(d, 0), "income": by_day_inc.get(d, 0)} for d in range(1, days + 1)],
        "biggest": {"amount": biggest.amount, "description": biggest.description, "category_id": biggest.category_id} if biggest else None,
        "count": len(data["entries"]),
        "budgets": budget_rows,
        "by_author": by_author,
    }


# ---------- budgets ----------

async def get_budgets(uid: int) -> list[Budget]:
    async with Session() as s:
        return list((await s.scalars(select(Budget).where(Budget.user_id == uid))).all())


async def set_budget(uid: int, category_id: int | None, limit: int) -> None:
    async with Session() as s:
        bg = await s.scalar(select(Budget).where(Budget.user_id == uid, Budget.category_id.is_(category_id)
                                                 if category_id is None else Budget.category_id == category_id))
        if limit <= 0:
            if bg:
                await s.delete(bg)
        elif bg:
            bg.monthly_limit = limit
        else:
            s.add(Budget(user_id=uid, category_id=category_id, monthly_limit=limit))
        await s.commit()


async def delete_all_data(uid: int) -> None:
    """Wipe every financial record and setting, but keep the service card (Telegram id, language, Pro until,
    trial used, who invited, today's limits), so a wipe neither gives a new trial nor loses a paid Pro."""
    async with Session() as s:
        from .db import Debt, Goal, Move, Recurring, SupportMsg
        for model in (Recurring, Move, Goal, Debt, Entry, Budget, Subcategory, Category, Account, SupportMsg):
            await s.execute(delete(model).where(model.user_id == uid))
        user = await s.get(User, uid)
        if user is not None:
            user.pin_hash = user.bio_hash = None
            user.currency = user.report_time = user.theme = user.avatar = user.avatar_img = None
            user.daily_report = user.weekly_report = user.reminders = True
            user.subcats_seeded = False  # built-in subcategories come back on the next request
            await s.flush()
            _seed_defaults(s, uid)
        await s.commit()


async def all_users() -> list[User]:
    async with Session() as s:
        return list((await s.scalars(select(User))).all())


async def user_stats(days: int = 7, since: datetime | None = None) -> dict:
    """Growth numbers for the admin report."""
    since = since or (utcnow() - timedelta(days=days))
    async with Session() as s:
        total = await s.scalar(select(func.count()).select_from(User)) or 0
        new = await s.scalar(select(func.count()).select_from(User).where(User.created_at >= since)) or 0
        invited = await s.scalar(select(func.count()).select_from(User).where(
            User.created_at >= since, User.referred_by.is_not(None))) or 0
        active = await s.scalar(select(func.count(func.distinct(Entry.user_id))).where(
            Entry.created_at >= since, Entry.deleted_at.is_(None))) or 0
        entries = await s.scalar(select(func.count()).select_from(Entry).where(
            Entry.created_at >= since, Entry.deleted_at.is_(None))) or 0
    return {"total": total, "new": new, "invited": invited, "active": active, "entries": entries}


async def get_user(uid: int) -> User | None:
    async with Session() as s:
        return await s.get(User, uid)


async def new_users(limit: int = 10) -> list[User]:
    async with Session() as s:
        return list((await s.scalars(select(User).order_by(User.created_at.desc()).limit(limit))).all())


async def top_users(days: int = 7, limit: int = 10) -> list[tuple[User, int]]:
    since = utcnow() - timedelta(days=days)
    async with Session() as s:
        n = func.count(Entry.id).label("n")
        rows = (await s.execute(select(User, n).join(Entry, Entry.user_id == User.id)
                                .where(Entry.created_at >= since, Entry.deleted_at.is_(None))
                                .group_by(User.id).order_by(n.desc()).limit(limit))).all()
    return [(u, c) for u, c in rows]


async def find_user(q: str) -> User | None:
    q = q.strip().lstrip("@")
    async with Session() as s:
        if q.isdigit():
            return await s.get(User, int(q))
        return await s.scalar(select(User).where(func.lower(User.username) == q.lower()))


async def user_info(uid: int) -> dict:
    async with Session() as s:
        base = (Entry.user_id == uid, Entry.deleted_at.is_(None))
        count = await s.scalar(select(func.count()).select_from(Entry).where(*base)) or 0
        last = await s.scalar(select(func.max(Entry.created_at)).where(*base))
        invited = await s.scalar(select(func.count()).select_from(User).where(User.referred_by == uid)) or 0
        cards = await s.scalar(select(func.count()).select_from(Account).where(Account.user_id == uid)) or 0
    return {"count": count, "last": last, "invited": invited, "accounts": cards}


async def all_user_ids() -> list[int]:
    async with Session() as s:
        return list((await s.scalars(select(User.id))).all())


async def suggest_category(uid: int, text: str, kind: str) -> int | None:
    return (await suggest(uid, text, kind))[0]


async def suggest(uid: int, text: str, kind: str) -> tuple[int | None, int | None]:
    """(category, subcategory) for a manual entry: 1) the user's own category named in the text, 2) what was used last
    time for the same description, 3) a subcategory word ("обед" -> Кафе › Обед), 4) keyword guess."""
    from .ai import guess_category_key
    text = (text or "").strip()
    if len(text) < 2:
        return None, None
    low = text.lower()
    cats = await categories(uid, kind)
    ids = {c.id for c in cats}
    subs = [x for x in await subcategories(uid) if x.category_id in ids]
    for c in cats:  # a custom category whose name appears in the text
        if c.key is None and c.name and len(c.name) >= 3 and c.name.lower() in low:
            return c.id, match_subcategory(subs, c.id, low)
    async with Session() as s:
        prev = (await s.execute(select(Entry.category_id, Entry.subcategory_id).where(
            Entry.user_id == uid, Entry.kind == kind, Entry.deleted_at.is_(None), Entry.category_id.is_not(None),
            func.lower(Entry.description) == low).order_by(Entry.occurred_at.desc()).limit(1))).first()
    if prev and prev[0] in ids:
        sub = prev[1] if prev[1] and any(x.id == prev[1] for x in subs) else match_subcategory(subs, prev[0], low)
        return prev[0], sub
    key = guess_category_key(text, kind)
    cat_id = next((c.id for c in cats if c.key == key), None) if key else None
    if cat_id:
        return cat_id, match_subcategory(subs, cat_id, low)
    for x in subs:  # no category word, but a subcategory word
        if _hits(_sub_words(x), low):
            return x.category_id, x.id
    return None, None
