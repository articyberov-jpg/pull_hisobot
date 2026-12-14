"""Turning free text, voice and receipt photos into entries with Google Gemini.

Without GEMINI_API_KEY the bot still works for plain text via a simple rule-based parser.
"""
import asyncio
import json
import os
import logging
import re
from dataclasses import dataclass
from datetime import date, timedelta

from .config import settings
from .texts import BUILTIN, EXPENSE_CATEGORIES, INCOME_CATEGORIES

log = logging.getLogger(__name__)

GEMINI_API = os.getenv("GEMINI_API_URL", "https://generativelanguage.googleapis.com/v1beta/models")
_session = None


def _gemini():
    """aiohttp session for the Gemini REST API (the google-genai SDK costs ~50 MB of RAM)."""
    global _session
    if not settings.gemini_api_key:
        return None
    if _session is None or _session.closed:
        import aiohttp

        _session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=90))
    return _session


class GeminiError(Exception):
    def __init__(self, code, status, message):
        super().__init__(f"{code} {status}: {message}")
        self.code, self.status = code, status


GROQ_API = "https://api.groq.com/openai/v1/chat/completions"


async def _call_groq(contents: list, json_mode: bool, purpose: str) -> "_Resp":
    """Backup for text-only requests when every Gemini model failed (overloaded, out of quota).
    Groq's free plan: about 1 000 requests a day, no card. Voice and photos still need Gemini."""
    import aiohttp
    from . import aiusage
    prompt = "\n\n".join(contents)
    body = {"model": settings.groq_model, "temperature": 0.1,
            "messages": [{"role": "user", "content": prompt}],
            **({"response_format": {"type": "json_object"}} if json_mode else {})}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as http:
        async with http.post(GROQ_API, json=body, headers={"Authorization": f"Bearer {settings.groq_api_key}"}) as r:
            data = await r.json(content_type=None)
    model = "groq:" + settings.groq_model
    if r.status != 200 or not isinstance(data, dict) or "error" in data:
        aiusage.record(model, purpose, None, ok=False)
        err = (data or {}).get("error", {}) if isinstance(data, dict) else {}
        raise GeminiError(r.status, "GROQ", str(err.get("message", ""))[:300])
    u = data.get("usage") or {}
    aiusage.record(model, purpose, {"promptTokenCount": u.get("prompt_tokens", 0), "candidatesTokenCount": u.get("completion_tokens", 0)})
    text = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    return _Resp(text)


class _Resp:
    def __init__(self, text: str):
        self.text = text


def _part(p) -> dict:
    if isinstance(p, str):
        return {"text": p}
    data, mime = p  # (bytes, mime type)
    import base64

    return {"inline_data": {"mime_type": mime, "data": base64.b64encode(data).decode()}}


_NO_LEVEL: set[str] = set()  # models that rejected thinkingLevel


def _gen_config(model: str, json_mode: bool, purpose: str) -> dict:
    cfg: dict = {**({"responseMimeType": "application/json"} if json_mode else {})}
    if model.startswith("gemini-3") and model not in _NO_LEVEL:
        # Gemini 3.x thinks at "medium" by default: seconds of delay for a simple "обед 45к".
        # Reading records needs almost no reasoning; answers to people get a little.
        level = "low" if purpose in ("support", "advisor", "tip", "weekly") else "minimal"
        cfg["thinkingConfig"] = {"thinkingLevel": level}
    else:
        cfg["temperature"] = 0.1
    return cfg


async def _call(model: str, contents: list, json_mode: bool, purpose: str = "other") -> _Resp:
    import aiohttp
    body = {"contents": [{"role": "user", "parts": [_part(p) for p in contents]}],
            "generationConfig": _gen_config(model, json_mode, purpose)}
    media = any(not isinstance(p, str) for p in contents)
    timeout = aiohttp.ClientTimeout(total=60 if media else 30)  # a stuck model should not hold the reply for 90 s
    async with _gemini().post(f"{GEMINI_API}/{model}:generateContent", json=body, timeout=timeout,
                              headers={"x-goog-api-key": settings.gemini_api_key}) as r:
        data = await r.json(content_type=None)
    if r.status == 400 and "thinkingConfig" in body["generationConfig"] and "think" in str(data).lower():
        _NO_LEVEL.add(model)  # this model does not take thinkingLevel: ask again without it
        return await _call(model, contents, json_mode, purpose)
    from . import aiusage
    if r.status != 200 or "error" in data:
        aiusage.record(model, purpose, None, ok=False)
        err = data.get("error", {}) if isinstance(data, dict) else {}
        raise GeminiError(err.get("code", r.status), err.get("status", ""), err.get("message", "")[:300])
    aiusage.record(model, purpose, data.get("usageMetadata"))
    cands = data.get("candidates") or []
    parts = (cands[0].get("content") or {}).get("parts", []) if cands else []
    return _Resp("".join(p.get("text", "") for p in parts))


@dataclass
class ParsedEntry:
    kind: str  # expense | income
    amount: int
    category: str  # built-in key or custom category name
    description: str
    when: date | None = None
    account: str | None = None  # cash | card | None
    currency: str = "UZS"  # ISO code of the amount the user named
    orig_amount: float | None = None  # amount in `currency` when it is not UZS; `amount` is filled on conversion


class ParseResult(list):
    """List of ParsedEntry plus what the AI heard in a voice message."""
    transcript: str = ""
    total: int | None = None  # printed receipt total, for photos


class AIError(Exception):
    pass


def _category_list(custom: list[tuple[str, str]]) -> str:
    lines = ["Expense categories (key: meaning):"]
    lines += [f"- {k}: {uz} / {ru}" for k, _i, _c, uz, ru in EXPENSE_CATEGORIES]
    lines.append("Income categories:")
    lines += [f"- {k}: {uz} / {ru}" for k, _i, _c, uz, ru in INCOME_CATEGORIES]
    if custom:
        lines.append("User's own categories (use the exact name as key):")
        lines += [f"- {name} ({kind})" for kind, name in custom]
    return "\n".join(lines)


def _prompt(today: date, custom: list[tuple[str, str]], mode: str, lang: str = "ru", default_cur: str = "UZS") -> str:
    from datetime import datetime

    now = datetime.now(settings.tz)
    language = "Russian" if lang == "ru" else "Uzbek (Latin script)"
    entry = ('{"type": "expense", "amount": 30000, "currency": "UZS", "category": "cafe", "description": "Обед", '
             '"date": null, "account": null}')
    example = {"voice": f'{{"transcript": "...", "entries": [{entry}]}}',
               "photo": '{"total": 45500, "entries": [{"type": "expense", "amount": 14000, "currency": "UZS", '
                        '"category": "food", "description": "Молоко 1 л", "date": "2026-12-09", "account": null}, ...]}',
               "text": f'{{"entries": [{entry}]}}'}[mode]
    what = {
        "text": "The user wrote a message describing money they spent or received.",
        "voice": "The audio is a voice message (Uzbek, Russian or a mix) describing money spent or received. "
                 "Listen carefully and extract every transaction. Also return \"transcript\": exactly what was said, "
                 "in the spoken language.",
        "photo": "The image is a purchase receipt (chek) or a screenshot of a payment. "
                 "Return each purchased product exactly once, with its final line price as printed "
                 "(after discounts). Lines like \"1,00 x 1,00 = 65,90\" or \"2 x 5 000 = 10 000\" are the "
                 "quantity/price details of the product printed next to them, NOT separate products: never turn them "
                 "into an extra entry. Keep product names as printed. Also return \"total\": the printed grand total "
                 "(ИТОГ, JAMI, ВСЕГО, TOTAL) as a number, or null. The sum of all entry amounts must equal that total; "
                 "re-read the receipt if it does not. Do not return the total as an entry. For receipts use amounts "
                 "exactly as printed: the rule about multiplying small amounts by 1000 does not apply. "
                 "If it is a payment/transfer screenshot rather than an itemized receipt, return one entry with the "
                 "paid amount. Use the receipt date if it is printed.",
    }[mode]
    return f"""You are the parser of "Pulim Hisobot", a personal finance bot for Uzbekistan. Currency is Uzbek so'm (UZS).
{what}
Now is {today.isoformat()} ({today.strftime('%A')}), local time {now.strftime('%H:%M')}.

Rules:
- Amounts are integers in so'm. "k", "к", "ming", "тыс", "тысяч" = x1000; "mln", "млн", "million", "миллион" = x1 000 000.
  "1.5 mln" = 1500000. "45k" = 45000. A dot, comma or space before exactly three digits is a thousands
  separator: "10.000" = 10000, "1.500.000" = 1500000, "10,000" = 10000.
  Spoken numbers ("qirq besh ming", "сорок пять тысяч") must be converted.
- Prices in Uzbekistan are large: 1 so'm is almost nothing. A bare so'm amount below 1000 for an everyday purchase
  (food, taxi, lunch...) means thousands: "обед 30" = 30000, "taksi 15" = 15000. Speech recognition often mishears
  "тысяч"/"ming" as similar words ("часов", "тысячи", "минг", "мин"): "обед 30 часов" = 30000.
- currency: ISO code of the money named. If no currency is named, use the user's default: "{default_cur}".
  so'm, сум, sum = "UZS". "$", "dollar", "доллар", "бакс" = "USD";
  "€", "euro", "евро" = "EUR"; "₽", "рубль", "руб", "rubl" = "RUB"; "тенге" = "KZT"; also any other ISO code.
  For a receipt, use the currency printed on it (a Russian receipt with ₽ or "руб" is RUB, prices like 65,90 are
  decimals). For non-UZS amounts keep the exact number in that currency (decimals allowed: 65.90) and never apply
  the x1000 rule below.
- type is "income" for salary, received money, "+" prefix, "oldim"/"tushdi"/"получил"; otherwise "expense".
- category: choose the best key from the lists below. Meals (breakfast, lunch, dinner, cafe, restaurant, fast food,
  coffee) go to "cafe"; groceries and market purchases go to "food".
- description: a short specific label in {language}, capitalized, without the amount. For meals use exactly
  Завтрак/Обед/Ужин (Uzbek: Nonushta/Tushlik/Kechki ovqat); if the meal is not named, pick it by local time
  (before 11:00 breakfast, 11:00-16:00 lunch, after 16:00 dinner). Otherwise name the thing: Такси, Бензин, Хлеб,
  Интернет, Зарплата. For receipt items keep the printed name.
- date: ISO date if the user said "kecha"/"вчера" (yesterday), "o'tgan kuni"/"позавчера", a weekday or explicit date; otherwise null.
- account: if a specific card or bank is named (Humo, Uzcard, Uzum, SQB, Kapitalbank, TBC, Anor, Visa...), return that
  name as said, e.g. "Uzum"; "card" if paid by card without a name (karta, kartadan, карта, картой, Click, Payme);
  "cash" if naqd/наличные; else null.
- If there is no money amount at all, return an empty list.

{_category_list(custom)}

Respond with JSON only:
{example}"""


def _parse_json(raw: str, default_cur: str = "UZS") -> ParseResult:
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.M).strip()
    data = json.loads(raw)
    items = data.get("entries", data) if isinstance(data, dict) else data
    out = ParseResult()
    if isinstance(data, dict):
        out.transcript = str(data.get("transcript") or "").strip()[:500]
        try:
            out.total = float(data["total"]) if data.get("total") else None
        except (TypeError, ValueError):
            out.total = None
    for it in items or []:
        try:
            raw_amount = float(it.get("amount") or 0)
        except (TypeError, ValueError):
            continue
        if raw_amount <= 0:
            continue
        cur = str(it.get("currency") or default_cur).upper().strip()
        cur = {"SUM": "UZS", "SOM": "UZS", "SO'M": "UZS", "СУМ": "UZS", "$": "USD", "€": "EUR", "₽": "RUB", "RUR": "RUB"}.get(cur, cur)
        if not re.fullmatch(r"[A-Z]{3}", cur):
            cur = "UZS"
        amount = int(round(raw_amount))
        kind = "income" if it.get("type") == "income" else "expense"
        d = None
        if it.get("date"):
            try:
                d = date.fromisoformat(str(it["date"])[:10])
            except ValueError:
                d = None
        acc = str(it["account"]).strip()[:40] if it.get("account") else None
        out.append(ParsedEntry(kind, amount, str(it.get("category") or ("other_in" if kind == "income" else "other")),
                               str(it.get("description") or "").strip()[:200], d, acc, cur,
                               raw_amount if cur != "UZS" else None))
    return out


FALLBACK_MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3-flash-preview", "gemini-2.5-flash"]
_working_model: str | None = None


_missing: dict[str, float] = {}  # model -> when Google answered 404 for it; skipped for a day
_busy: dict[str, float] = {}  # model -> when it answered 503 / 429; skipped for two minutes


def _models() -> list[str]:
    import time
    order = [_working_model, settings.gemini_model, *FALLBACK_MODELS]
    now = time.time()
    good = [m for m in dict.fromkeys(m for m in order if m)
            if now - _missing.get(m, 0) > 86400 and now - _busy.get(m, 0) > 120]
    return good or list(dict.fromkeys(m for m in order if m))


def _reason(e: Exception) -> str:
    code, status = getattr(e, "code", None), getattr(e, "status", None)
    text = str(e)
    if "API key" in text or code in (401, 403):
        return f"{code} неверный ключ GEMINI_API_KEY / kalit noto'g'ri"
    if code == 429:
        return "429 лимит бесплатных запросов исчерпан / bepul limit tugadi"
    if code == 404:
        return "404 модель не найдена / model topilmadi"
    if code or status:
        return f"{code or ''} {status or ''}".strip()
    return type(e).__name__


async def generate(contents: list, json_mode: bool = False, purpose: str = "other"):
    """Call Gemini, falling back to other free models when one is missing, overloaded or out of quota."""
    global _working_model
    if _gemini() is None:
        raise AIError("no GEMINI_API_KEY")
    last: Exception | None = None
    for model in _models():
        try:
            resp = await _call(model, contents, json_mode, purpose)  # overloaded -> straight to the next model
            if _working_model != model:
                log.info("Gemini model in use: %s", model)
            _working_model = model
            return resp
        except Exception as e:
            last = e
            code = getattr(e, "code", None)
            log.warning("Gemini %s failed: %s", model, str(e)[:300])
            import time
            if code == 404:  # this model is not available for the key: do not ask it again today
                _missing[model] = time.time()
            if code in (429, 503) or isinstance(e, asyncio.TimeoutError):  # overloaded: let the next requests go straight to another model
                _busy[model] = time.time()
            if code in (400, 401, 403) and "model" not in str(e).lower():
                break  # bad key or bad request: other models will fail the same way
    if settings.groq_api_key and all(isinstance(p, str) for p in contents):
        try:
            resp = await _call_groq(contents, json_mode, purpose)
            log.info("Gemini unavailable, answered by Groq %s", settings.groq_model)
            return resp
        except Exception as e:
            log.warning("Groq backup failed: %s", str(e)[:300])
    raise AIError(_reason(last) if last else "unknown") from last


async def _ask(parts: list, today: date, custom, mode: str, lang: str = "ru", default_cur: str = "UZS") -> ParseResult:
    resp = await generate(parts + [_prompt(today, custom, mode, lang, default_cur)], json_mode=True, purpose=mode)
    try:
        return _parse_json(resp.text or "{}", default_cur)
    except (ValueError, AttributeError) as e:
        log.warning("Gemini returned non-JSON: %r", (resp.text or "")[:300])
        raise AIError("bad JSON") from e


async def check() -> str:
    """Short status line for /aicheck."""
    if _gemini() is None:
        return "GEMINI_API_KEY не задан / not set"
    try:
        await generate(["Reply with the single word: ok"], purpose="check")
        return f"OK · {_working_model}"
    except AIError as e:
        return f"Ошибка / Xato: {e}"


async def parse_text(text: str, today: date, custom=(), lang: str = "ru", default_cur: str = "UZS",
                     use_ai: bool = True) -> list[ParsedEntry]:
    if _gemini() is None or not use_ai:
        return rule_parse(text, today, default_cur)
    simple = simple_parse(text, today, custom, default_cur)
    if simple:  # "обед 45к", "такси 30 000": no need to wait for the AI or spend its quota
        return simple
    try:
        return await _ask([f"User message: {text}"], today, list(custom), "text", lang, default_cur)
    except AIError:
        return rule_parse(text, today, default_cur)


async def parse_media(data: bytes, mime: str, today: date, custom=(), mode: str = "photo", lang: str = "ru",
                      default_cur: str = "UZS") -> ParseResult:
    if _gemini() is None:
        raise AIError("GEMINI_API_KEY is not set")
    res = await _ask([(data, mime)], today, list(custom), mode, lang, default_cur)
    if mode == "photo":
        res = _check_receipt(res, today, lang)
    else:
        res.total = None
    return res


def _check_receipt(res: ParseResult, today: date, lang: str) -> ParseResult:
    """Make receipt items add up to the printed total and drop implausible dates."""
    for it in res:
        # A stock photo or an old receipt: book it today rather than months ago.
        if it.when and not (today - timedelta(days=30) <= it.when <= today):
            it.when = None
    total = res.total
    if not total or not res:
        return res
    def val(i):
        return i.orig_amount if i.orig_amount is not None else i.amount

    tolerance = max(0.02 if res[0].orig_amount is not None else 2, total / 100)
    if abs(sum(val(i) for i in res) - total) <= tolerance:
        return res
    # Typical mistake: a "qty x price = sum" line read as one more product with the same price.
    deduped = ParseResult()
    seen = set()
    for it in res:
        if val(it) in seen:
            continue
        seen.add(val(it))
        deduped.append(it)
    deduped.total = total
    if abs(sum(val(i) for i in deduped) - total) <= tolerance:
        return deduped
    # Still off: book one entry for the whole receipt instead of wrong line items.
    main = max(res, key=lambda i: i.amount)
    foreign = main.orig_amount is not None
    one = ParseResult([ParsedEntry("expense", 0 if foreign else int(round(total)), main.category,
                                   "Чек" if lang == "ru" else "Chek", main.when, main.account, main.currency,
                                   total if foreign else None)])
    one.total = total
    return one


async def monthly_tip(summary: str, lang: str) -> str | None:
    if _gemini() is None:
        return None
    language = "Uzbek (Latin script)" if lang == "uz" else "Russian"
    prompt = (
        f"You are a friendly personal finance coach in the Pulim Hisobot app. Write one short, concrete tip "
        f"(2-3 sentences, no greetings, no markdown) in {language} based on this month's data. "
        f"Mention real numbers in so'm with spaces as thousand separators.\n\n{summary}"
    )
    try:
        resp = await generate([prompt], purpose="tip")
        return (resp.text or "").strip() or None
    except AIError:
        return None


# ---------- Spoken numbers ("сто пятьдесят тысяч", "yuz ming", "бир ярим миллион") ----------

_NUMW = {}
for _w, _v in {
    "ноль": 0, "один": 1, "одна": 1, "одну": 1, "два": 2, "две": 2, "три": 3, "четыре": 4, "пять": 5, "шесть": 6,
    "семь": 7, "восемь": 8, "девять": 9, "десять": 10, "одиннадцать": 11, "двенадцать": 12, "тринадцать": 13,
    "четырнадцать": 14, "пятнадцать": 15, "шестнадцать": 16, "семнадцать": 17, "восемнадцать": 18,
    "девятнадцать": 19, "двадцать": 20, "тридцать": 30, "сорок": 40, "пятьдесят": 50, "шестьдесят": 60,
    "семьдесят": 70, "восемьдесят": 80, "девяносто": 90, "сто": 100, "двести": 200, "триста": 300,
    "четыреста": 400, "пятьсот": 500, "шестьсот": 600, "семьсот": 700, "восемьсот": 800, "девятьсот": 900,
    "bir": 1, "ikki": 2, "uch": 3, "to'rt": 4, "tort": 4, "besh": 5, "olti": 6, "yetti": 7, "sakkiz": 8,
    "to'qqiz": 9, "toqqiz": 9, "o'n": 10, "on": 10, "yigirma": 20, "o'ttiz": 30, "ottiz": 30, "qirq": 40,
    "ellik": 50, "oltmish": 60, "yetmish": 70, "sakson": 80, "to'qson": 90, "toqson": 90, "yuz": 100,
}.items():
    _NUMW[_w] = _v
_SCALEW = {"тысяча": 1000, "тысячи": 1000, "тысяч": 1000, "тыщ": 1000, "тыщи": 1000, "ming": 1000,
           "миллион": 10**6, "миллиона": 10**6, "миллионов": 10**6, "лимон": 10**6, "лимона": 10**6,
           "лимонов": 10**6, "million": 10**6, "millon": 10**6, "mln": 10**6, "млн": 10**6}
_HALFW = {"полтора": 1.5, "полторы": 1.5}
_TOKEN_RE = re.compile(r"\d+(?:[.,]\d+)?|[\w'ʻ’`]+|\S", re.U)


def _num_key(tok: str) -> str:
    from .texts import uz_latin
    k = re.sub(r"[ʻ’`]", "'", tok.lower())
    if re.search(r"[а-яёўқғҳ]", k):
        lat = uz_latin(k)
        if k not in _NUMW and k not in _SCALEW and k not in _HALFW and k != "пол":
            return lat
    return k


def spoken_numbers(text: str) -> str:
    """Turn number words into digits so the rules can read voice-like text: "сто пятьдесят тысяч" -> "150000"."""
    if not text or not re.search(r"[a-zа-яё]", text, re.I):
        return text
    toks = [(m.start(), m.end(), _num_key(m.group())) for m in _TOKEN_RE.finditer(text)]
    out, i, last = [], 0, 0
    while i < len(toks):
        j, total, cur, used, half = i, 0, 0, False, False
        while j < len(toks):
            k = toks[j][2]
            nxt = toks[j + 1][2] if j + 1 < len(toks) else ""
            if k == "yuz" and used and 0 < cur % 100 < 10:  # "ikki yuz" = 200
                cur = cur - cur % 100 + (cur % 100) * 100
            elif k in _NUMW and not (k == "on" and not used and nxt not in _NUMW and nxt not in _SCALEW):
                cur += _NUMW[k]; used = True
            elif re.fullmatch(r"\d+(?:[.,]\d+)?", k) and not used and nxt in _SCALEW:
                cur += float(k.replace(",", ".")); used = True
            elif k in _HALFW and not used:
                cur, used, half = 1.5, True, True
            elif k in ("пол", "yarim") and not used and nxt in _SCALEW:
                cur, used = 0.5, True
            elif k == "yarim" and used and cur:
                cur += 0.5
            elif k in _SCALEW and (used or nxt == "" or True):
                total += (cur or 1) * _SCALEW[k]; cur = 0; used = True
                if j + 1 < len(toks) and toks[j + 1][2] in ("yarim", "ярим"):
                    total += _SCALEW[k] / 2; j += 1
            else:
                break
            j += 1
        if used and j > i and (total + cur) > 0 and not (j - i == 1 and toks[i][2] in ("mln", "млн")):
            val = int(round(total + cur))
            out.append(text[last:toks[i][0]]); out.append(str(val)); last = toks[j - 1][1]
            i = j
        else:
            i += 1
    out.append(text[last:])
    return "".join(out)


# ---------- Rule-based fallback (no AI key or AI down) ----------

_NUM = r"(\d+(?:[ \u00a0.,]\d{3})*(?:[.,]\d+)?)"
_MULT = r"(k|к|ming|минг|тыс\w*|mln|млн|million\w*|миллион\w*)?"
_AMOUNT_RE = re.compile(_NUM + r"\s*" + _MULT + r"(?![\w])", re.I)

_KEYWORDS = {
    "food": ["non", "sut", "go'sht", "gosht", "bozor", "market", "makro", "korzinka", "хлеб", "молоко", "продукт", "мясо", "базар", "magazin", "магазин"],
    "cafe": ["tushlik", "nonushta", "kechki", "kafe", "cafe", "restoran", "osh", "lavash", "kofe", "обед", "ужин", "завтрак", "кафе", "ресторан", "кофе", "плов", "шаурм"],
    "transport": ["taksi", "taxi", "такси", "yandex", "metro", "метро", "avtobus", "автобус", "benzin", "бензин", "propan", "метан", "metan", "zapravka", "заправ"],
    "utilities": ["kommunal", "коммунал", "svet", "свет", "gaz", "газ", "suv", "вода", "elektr"],
    "mobile": ["internet", "интернет", "telefon", "телефон", "paynet", "beeline", "ucell", "uzmobile", "mobiuz"],
    "health": ["dori", "apteka", "аптека", "лекар", "shifokor", "врач", "doktor"],
    "clothing": ["kiyim", "одежд", "poyabzal", "обув", "ko'ylak", "shim"],
    "education": ["kurs", "курс", "kitob", "книг", "kontrakt", "репетитор", "maktab"],
    "entertainment": ["kino", "кино", "o'yin", "игр", "konsert", "концерт"],
    "gifts": ["sovg'a", "sovga", "подар", "gul", "цвет"],
    "salary": ["oylik", "maosh", "зарплат", "зп", "avans", "аванс", "преми", "бонус", "bonus", "mukofot"],
}
# Extra words used only to guess a category from a free-text description (manual entries).
_GUESS_EXTRA = {
    "cafe": ["обед", "ужин", "завтрак", "перекус", "столов", "fastfood", "фастфуд", "бургер", "burger", "пицц", "pizza", "суши", "sushi",
             "самса", "somsa", "чайхан", "choyxona", "кафе", "coffee", "evos", "kfc", "max way", "maxway", "oqtepa", "bellissimo", "chopar"],
    "food": ["супермаркет", "пропитан", "еда", "еду", "продовол", "oziq-ovqat", "oziq", "ozuqa", "ovqatga", "овощ", "фрукт", "sabzavot", "meva", "havas", "baraka", "carrefour", "яйц", "сахар", "масло", "мука"],
    "transport": ["yandex go", "uklon", "mytaxi", "парковк", "parkovka", "проезд", "поезд", "poyezd", "авиа", "билет на самол", "топлив", "газ на"],
    "home": ["аренд", "ijara", "квартир", "kvartira", "ремонт", "remont", "мебел", "mebel", "посуд", "uy-ro'zg'or", "хозтовар", "бытов"],
    "health": ["стомат", "stomatolog", "анализ", "больниц", "shifoxona", "клиник", "klinika", "массаж", "витамин"],
    "clothing": ["кроссов", "krossovka", "куртк", "платье", "джинс", "футболк", "обувь"],
    "education": ["школ", "университет", "universitet", "учёб", "учеб", "o'qish", "детсад", "bog'cha", "садик"],
    "entertainment": ["театр", "teatr", "боулинг", "развлеч", "netflix", "spotify", "youtube", "подписк", "kinoteatr", "парк"],
    "mobile": ["связь", "aloqa", "мобильн", "tarif", "тариф", "wifi"],
    "gifts": ["день рожд", "tug'ilgan kun", "свадьб", "to'y", "той ", "букет"],
    "business": ["бизнес", "biznes", "продаж", "savdo", "выручк", "клиент", "mijoz"],
    "freelance": ["фриланс", "freelance", "подработ", "заказ", "buyurtma", "проект", "loyiha"],
    "gift_in": ["подарили", "sovg'a qildi", "подарок от"],
    "debt_back": ["вернул долг", "qarz qaytar", "возврат долга", "долг вернул", "отдал долг", "вернули", "мне вернул", "qaytarishdi", "qaytarib berishdi"],
}
_INCOME_KEYS = {"salary", "business", "freelance", "gift_in", "debt_back"}


def _guess(text: str, kind: str | None = None) -> tuple[str | None, int]:
    """(category key, strength): the longest keyword found wins, so "nonushta" is breakfast, not "non" (bread).
    Uzbek Cyrillic is matched through its Latin spelling."""
    from .texts import SUBCATEGORIES, uz_latin
    low = f" {(text or '').lower()} "
    lat = uz_latin(low) if re.search(r"[а-яёўқғҳ]", low) else ""
    toks = re.findall(r"[\w']+", low + " " + lat)
    best: tuple[str | None, int] = (None, 0)

    def hit(w: str) -> bool:
        w = w.strip()
        if " " in w:
            return w in low or bool(lat and w in lat)
        # short words need a near-exact token: "газ", "газа" but not "газета"; "osh" but not "ошибка"
        return any(t.startswith(w) and (len(w) > 3 or len(t) <= len(w) + 2) for t in toks)

    pools = [(cat, [w for _k, _u, _r, ws in subs for w in ws]) for cat, subs in SUBCATEGORIES.items()]
    pools += list(_GUESS_EXTRA.items()) + list(_KEYWORDS.items())
    for key, words in pools:
        if kind and (key in _INCOME_KEYS) != (kind == "income"):
            continue
        for w in words:
            n = len(w.strip())
            if n > best[1] and hit(w):
                best = (key, n)
    return best


def guess_category_key(text: str, kind: str = "expense") -> str | None:
    """Built-in category key for a free-text description, or None."""
    return _guess(text, kind)[0]


def _to_float(num: str, millions: bool = False) -> float:
    """'10.000' / '10,000' / '10 000' / '1.500.000' -> thousands separators; '1.5' / '2,5' -> decimals."""
    num = num.replace(" ", "").replace("\u00a0", "")
    groups = re.split(r"[.,]", num)
    if len(groups) > 1 and all(len(g) == 3 for g in groups[1:]) and not (millions and len(groups) == 2):
        return float("".join(groups))
    return float(num.replace(",", "."))


def _to_int(num: str, mult: str | None) -> int:
    m = (mult or "").lower()
    n = _to_float(num, m in ("mln", "млн") or m.startswith(("million", "миллион")))
    m = (mult or "").lower()
    if m in ("k", "к", "ming", "минг") or m.startswith("тыс"):
        n *= 1000
    elif m in ("mln", "млн") or m.startswith(("million", "миллион")):
        n *= 1_000_000
    return int(round(n))


def _currency_of(text: str) -> str:
    low = text.lower()
    if "$" in low or re.search(r"\b(usd|доллар\w*|dollar\w*|бакс\w*)", low):
        return "USD"
    if "€" in low or re.search(r"\b(eur|евро|euro)\b", low):
        return "EUR"
    if "₽" in low or re.search(r"\b(rub|руб\w*|rubl\w*)", low):
        return "RUB"
    return "UZS"


_NOT_SIMPLE = re.compile(r"(долг|qarz|верн|qaytar|отлож|копил|jamg'ar|цел[ьи]|maqsad|перев[её]л|o'tkaz|с карты на|"
                         r"kartadan kartaga|снял|yechib|курс|kurs|\$|€|₽|доллар|dollar|евро|euro|руб|позавчера|"
                         r"\d{1,2}[./]\d{1,2}|январ|феврал|март|апрел|ма[йя]|июн|июл|август|сентябр|октябр|ноябр|декабр|"
                         r"yanvar|fevral|aprel|iyun|iyul|avgust|sentabr|oktabr|noyabr|dekabr|\bи\b|\bva\b|,|;|\n)", re.I)


def simple_parse(text: str, today: date, custom=(), default_cur: str = "UZS") -> list[ParsedEntry] | None:
    """One clear record ("обед 45к", "taksi 30 000", "зарплата 8 млн") read by the rules alone, or None for the AI.
    Anything with several items, dates, currencies, transfers, debts or a custom category name goes to the AI."""
    t = (text or "").strip()
    if not t or len(t) > 60 or len(t.split()) > 5 or default_cur != "UZS" or _NOT_SIMPLE.search(t):
        return None
    low = t.lower()
    if any(name and name.lower() in low for _kind, name in custom):
        return None
    if len(_AMOUNT_RE.findall(t)) != 1:
        return None
    items = rule_parse(t, today, default_cur)
    if len(items) != 1:
        return None
    e = items[0]
    key, strength = _guess(t, e.kind)
    if e.currency != "UZS" or e.category in ("other", "other_in") or strength < 3 or not e.description:
        return None
    return items


def rule_parse(text: str, today: date, default_cur: str = "UZS") -> list[ParsedEntry]:
    text = spoken_numbers(text)
    low = text.lower()
    when = None
    if any(w in low for w in ("kecha", "вчера")):
        when = today - timedelta(days=1)
    account = "card" if any(w in low for w in ("karta", "карт", "humo", "uzcard", "click", "payme")) else None
    out = []
    for chunk in re.split(r"(?<!\d),|,(?!\d)|[;\n]+", text):
        m = _AMOUNT_RE.search(chunk)
        if not m:
            continue
        cur = _currency_of(chunk)
        if cur == "UZS" and default_cur != "UZS" and not re.search(r"\b(so.?m|сум|sum|uzs)\b", chunk.lower()):
            cur = default_cur
        if cur != "UZS":
            orig = _to_float(m.group(1)) * (1000 if (m.group(2) or "").lower() in ("k", "к") else 1)
            desc = (chunk[: m.start()] + chunk[m.end():])
            desc = re.sub(r"[$€₽]|\b(usd|eur|rub|руб\w*|доллар\w*|dollar\w*|евро|euro|бакс\w*)\b", "", desc, flags=re.I)
            desc = re.sub(r"\s+", " ", desc).strip(" -+:.")
            fcat = _guess(chunk, "expense")[0] or "other"
            out.append(ParsedEntry("expense", 0, fcat, desc[:1].upper() + desc[1:200], when, account, cur, orig))
            continue
        amount = _to_int(m.group(1), m.group(2))
        if 0 < amount < 1000 and not m.group(2):
            amount *= 1000  # "обед 30" means 30 000 so'm
        if amount <= 0:
            continue
        desc = (chunk[: m.start()] + chunk[m.end():]).strip(" -+:.")
        desc = re.sub(r"\b(so'm|сум|sum|kecha|вчера|kartadan|karta bilan|naqd|картой|с карты|наличными)\b", "", desc, flags=re.I).strip()
        desc = re.sub(r"\s+", " ", desc)
        desc = desc[:1].upper() + desc[1:]
        inc_key, inc_n = _guess(chunk, "income")
        exp_key, exp_n = _guess(chunk, "expense")
        income = chunk.strip().startswith("+") or (inc_key in ("salary", "gift_in", "debt_back") and inc_n >= exp_n) or bool(
            re.search(r"фриланс|freelance|подработ|\bполучил\w*|\bпришл\w*|\bпоступил\w*|\btushdi\b|\bтушди\b", chunk, re.I))
        cat = (inc_key or "other_in") if income else (exp_key or "other")
        if income and cat not in ("salary",) and BUILTIN.get(cat) and cat not in [c[0] for c in INCOME_CATEGORIES]:
            cat = "other_in"
        out.append(ParsedEntry("income" if income else "expense", amount, cat, desc[:200], when, account))
    return out
