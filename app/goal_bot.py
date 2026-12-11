"""Bot phrases for debts and savings goals, handled without AI:
"дал в долг Алишеру 200к", "взял в долг у Санжара 1 млн", "вернул долг Алишеру 100к", "Алишер вернул 50к",
"отложил 100к на iPhone", "qarzga berdim Ali 200k", "iPhone uchun 100k yig'dim"."""
import html
import re

from . import apptoken, emoji, goals as G, services as svc
from .ai import _AMOUNT_RE, _currency_of, _to_float, _to_int, spoken_numbers
from .texts import money, t

LENT = re.compile(r"\b(дал\w*|одолжил\w*)\b.*\b(в )?(долг|займ)\b|\b(в )?(долг|займ)\b.*\b(дал\w*|одолжил\w*)\b"
                  r"|\bодолжил\w*\b(?!.*\bу\b)|\bзайм\w* \w+(у|е|ю)\b"
                  r"|\b[qk]arz\w*\b.*\bberdi|\bberdi\w*\b.*\b[qk]arz|\b[qk]arz \w+(ga|ka|qa)\b|\b\w+(ga|ka|qa) [qk]arz\b(?!.*oldim)", re.I)
OWE = re.compile(r"\bвзял\w*\b.*\b(в )?(долг|займ)\b|\b(в )?(долг|займ)\b.*\bвзял\w*|\bзанял\w*\b.*\bу\b|\bодолжил\w*\b.*\bу\b"
                 r"|\b[qk]arz\w*\b.*\boldi|\boldi\w*\b.*\b[qk]arz|\b[qk]arz \w+dan\b|\b\w+dan [qk]arz\b", re.I)
DEBT_RU = re.compile(r"\bв долг\b|^\s*(долг|займ)\s+(?!у\b|от\b|за\b|по\b)\w+[уюе]\b", re.I)  # "в долг Алишеру", "Долг Азизу 28000": we lent
OWE_RU = re.compile(r"^\s*(долг|займ)\s+(у|от)\b|\bдолж(ен|на)\b", re.I)  # "долг у Азиза 50к": we owe

_UZ_CYR = re.compile(r"[ўқғҳ]|\b[қк]арз|\b[qk]arz|бердим|олдим", re.I)


def latin(text: str) -> str:  # "қарз Алишерга" -> "qarz alisherga"
    from .texts import uz_latin
    return uz_latin(text)
GOT_BACK = re.compile(r"\bвернул\w* мне\b|\bмне вернул\w*|\bотдал\w* мне\b|qarzni qaytardi|\bqaytardi\b", re.I)
PAID_BACK = re.compile(r"\b(вернул|вернула|отдал|отдала|погасил\w*)\b.*\bдолг|\bдолг\b.*\b(вернул|отдал)\w*|qarz(ni|imni)? (qaytardim|to'ladim|uzdim)|\bqaytardim\b|\bqaytarib berdim", re.I)
SAVE = re.compile(r"\bотлож\w*|\bотклад\w*|\bв копилк\w*|\bкопилк\w*|\bна цел\w*|\bнакопил\w*|\bкоплю\b|\bсэкономил\w*|\bположил\w* на\b"
                  r"|jamg'?ard\w*|jamg'?arma\w*|yig'?dim|yig'?ib qo'?ydim|chetga qo'?ydim|maqsad\w*ga\b|maqsad\w* uchun", re.I)
STOP = {"дал", "дала", "одолжил", "одолжила", "в", "долг", "взял", "взяла", "занял", "заняла", "у", "мне", "вернул",
        "вернула", "отдал", "отдала", "погасил", "погасила", "qarz", "qarzga", "berdim", "oldim", "qarzni", "qaytardi",
        "qaytardim", "to'ladim", "uzdim", "qarzimni", "karz", "karzga", "займ", "займа", "пластика", "пластик",
        "карты", "картой", "карте", "карту", "по", "наличными", "наличные", "налом", "naqd", "naqdga", "с", "со", "plastik", "plastikdan", "kartadan", "karta", "bilan", "дал", "долг", "сум", "so'm", "som", "сумов", "и", "ga", "dan", "долга", "часть",
        "отложил", "отложила", "вернули", "отдали", "qaytarishdi", "должен", "должна", "я", "копилка", "qaytardim", "весь", "на", "копилку", "цель", "накопил", "jamg'ardim", "yig'dim", "maqsadga", "uchun"}


def _amount(text: str) -> tuple[float, str, re.Match] | None:
    m = _AMOUNT_RE.search(text)
    if not m:
        return None
    cur = _currency_of(text)
    if cur == "UZS":
        n = _to_int(m.group(1), m.group(2))
        if 0 < n < 1000 and not m.group(2):
            n *= 1000
        return float(n), cur, m
    mult = 1000 if (m.group(2) or "").lower() in ("k", "к") else 1
    return _to_float(m.group(1)) * mult, cur, m


def _rest(text: str, m: re.Match) -> str:
    rest = (text[: m.start()] + " " + text[m.end():])
    rest = re.sub(r"[$€₽]|\b(usd|eur|rub|руб\w*|доллар\w*|dollar\w*|евро|euro|бакс\w*|k|к|тыс\w*|млн|mln|ming)\b", " ", rest, flags=re.I)
    words = [w for w in re.findall(r"[\w'ʻ’-]+", rest) if w.lower() not in STOP and latin(w) not in STOP]
    return " ".join(words).strip()


def _fmt(amount: float, cur: str, lang: str) -> str:
    return money(int(round(amount)), lang) if cur == "UZS" else f"{amount:,.2f}".rstrip("0").rstrip(".").replace(",", " ") + f" {cur}"


def _kb(uid: int, lang: str, what: str) -> dict:
    from .tg import inline, web_app
    return inline([[(t("btn_open_goals" if what == "goals" else "btn_open_debts", lang),
                     web_app(apptoken.link(uid) + f"&open={what}"))]])


async def _default_account(uid: int, text: str):
    accs = await svc.accounts(uid)
    hint = svc.account_hint(accs, text)
    acc = svc.match_account(accs, hint) if hint else None
    return acc or next((a for a in accs if a.is_default), accs[0] if accs else None)


async def handle(m, user) -> bool:
    """True when the message was a debt or a savings phrase and is handled here."""
    # "к,арз" -> "карз": a stray comma or dot inside a word is a typo
    text = spoken_numbers(re.sub(r"(?<=[^\W\d_])[,.](?=[^\W\d_])", "", (m.text or "").strip()))
    if len(text) > 200:
        return False
    low = text.lower()
    uz = bool(_UZ_CYR.search(low)) or bool(re.search(r"[a-z]", low))
    if _UZ_CYR.search(low):
        low = low + "\n" + latin(low)  # Uzbek written in Cyrillic
    lend_words = re.search(r"\bв долг\b", low) and not re.search(r"\bвернул|\bпогасил", low)  # "отдал в долг" = lent
    kind = ("got_back" if GOT_BACK.search(low) else "paid_back" if PAID_BACK.search(low) and not lend_words else
            "lent" if LENT.search(low) else "owe" if OWE.search(low) else "save" if SAVE.search(low) else
            "owe" if OWE_RU.search(low) else
            "lent" if DEBT_RU.search(low) and not re.search(r"\bвзял|\bзанял", low) else
            "got_back" if re.search(r"\bвернул\w*\b|\bqaytardi\b", low) else None)  # "Алишер вернул 50к": only if such a debt exists
    if not kind:
        return False
    parsed = _amount(text)
    if not parsed:
        return False
    amount, cur, mm = parsed
    rest = _rest(text, mm)
    lang = user.lang
    acc = await _default_account(user.id, text)
    if kind == "save":
        g = await G.find_goal(user.id, rest or text)
        if not g:
            has = await G.goals(user.id)
            await m.answer(t("goal_which" if has else "goal_none", lang), reply_markup=_kb(user.id, lang, "goals"))
            return True
        if cur != g.currency:  # "100k" for a dollar goal: convert so'm to the goal currency
            from .rates import rate
            amount = amount * (await rate(cur))[0] / (await rate(g.currency))[0]
        await G.goal_move(user.id, g, round(amount, 2), acc.id if acc else None)
        info = next(x for x in await G.goals(user.id) if x["id"] == g.id)
        await m.answer(emoji.lead(t("goal_saved", lang, goal=html.escape(g.name), amount=_fmt(amount, g.currency, lang),
                         saved=_fmt(info["saved"], g.currency, lang), target=_fmt(g.target, g.currency, lang),
                         pct=info["progress"])), reply_markup=_kb(user.id, lang, "goals"))
        return True
    if acc and svc.account_hint([acc], text):  # "Амиру с пластика Uzum" -> "Амиру"
        rest = svc.strip_card_words(rest, [acc], acc.name) or rest
    if uz:  # "Alisherga" / "Алишерга" / "Alisherdan" -> "Alisher"
        rest = " ".join(re.sub(r"(?i)(ga|ka|qa|dan|га|ка|қа|дан)$", "", w) if len(w) > 4 else w for w in rest.split())
    person = rest[:64] or "—"
    if kind in ("lent", "owe"):
        await G.create_debt(user.id, direction=kind, person=person[:1].upper() + person[1:], amount=amount,
                            currency=cur, account_id=acc.id if acc else None)
        await m.answer(emoji.lead(t("debt_saved_" + kind, lang, person=html.escape(person), amount=_fmt(amount, cur, lang))),
                       reply_markup=_kb(user.id, lang, "debts"))
        return True
    d = await G.find_debt(user.id, person, "owe" if kind == "paid_back" else "lent")
    if not d:  # "Алишер вернул долг": the words say "paid", but only Алишер owes us
        d = await G.find_debt(user.id, person, "lent" if kind == "paid_back" else "owe")
    if not d:
        explicit = re.search(r"долг|[qk]arz|\bмне\b", low) or re.match(r"\s*[A-ZА-ЯЁЎҚҒҲ]\w+ (вернул|вернула|отдал|отдала|qaytardi)", text)
        if not explicit or person == "—":
            return False  # "вернул товар 50к": not about a debt, the normal parser records it
        who = html.escape(person if person != "—" else "")
        await m.answer(t("debt_not_found", lang, person=who), reply_markup=_kb(user.id, lang, "debts"))
        return True
    res = await G.pay_debt(user.id, d, amount, acc.id if acc else None)
    msg = t("debt_closed", lang, person=html.escape(d.person)) if res["closed"] else t(
        "debt_paid", lang, person=html.escape(d.person), amount=_fmt(amount, d.currency, lang),
        left=_fmt(res["left"], d.currency, lang))
    await m.answer(emoji.lead(msg), reply_markup=_kb(user.id, lang, "debts"))
    return True
