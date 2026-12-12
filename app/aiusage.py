"""Gemini usage counter for the admin: requests and tokens per day and model, with a cost estimate in dollars.
Counts live in the kv table ("gem:YYYY-MM-DD"), so they survive restarts."""
import asyncio
import json
import logging
from datetime import timedelta

from .db import KV, Session

log = logging.getLogger(__name__)

# Paid tier, standard, USD per 1M tokens: (text/image input, audio input, output incl. thinking).
# Source: ai.google.dev/gemini-api/docs/pricing (Dec 2026). A model not listed is priced like 2.5 Flash.
PRICES = {
    "gemini-2.5-flash-lite": (0.10, 0.30, 0.40),
    "gemini-2.5-flash": (0.30, 1.00, 2.50),
    "gemini-3-flash-preview": (0.50, 1.00, 3.00),
    "gemini-3.5-flash": (1.50, 1.50, 9.00),
    "groq:": (0.0, 0.0, 0.0),  # Groq free plan: the backup costs nothing
}
_DEFAULT = PRICES["gemini-2.5-flash"]
_lock = asyncio.Lock()
_tasks: set = set()


def price(model: str) -> tuple:
    for name in sorted(PRICES, key=len, reverse=True):
        if model.startswith(name):
            return PRICES[name]
    return _DEFAULT


def cost(model: str, row: dict) -> float:
    p_in, p_audio, p_out = price(model)
    text_in = max(0, row.get("in", 0) - row.get("audio", 0))
    return (text_in * p_in + row.get("audio", 0) * p_audio + row.get("out", 0) * p_out) / 1_000_000


def _today() -> str:
    from .services import local_today
    return local_today().isoformat()


async def _add(day: str, model: str, purpose: str, inc: dict) -> None:
    async with _lock:
        async with Session() as s:
            row = await s.get(KV, "gem:" + day)
            data = json.loads(row.value) if row and row.value else {}
            m = data.setdefault(model, {})
            for k, v in inc.items():
                m[k] = m.get(k, 0) + v
            by = data.setdefault("_purpose", {})
            by[purpose] = by.get(purpose, 0) + inc.get("n", 0)
            if row:
                row.value = json.dumps(data)
            else:
                s.add(KV(key="gem:" + day, value=json.dumps(data)))
            await s.commit()


def record(model: str, purpose: str, meta: dict | None, ok: bool = True) -> None:
    """Called after every Gemini call; never raises and never slows the reply."""
    try:
        meta = meta or {}
        audio = sum(d.get("tokenCount", 0) for d in meta.get("promptTokensDetails", []) if d.get("modality") == "AUDIO")
        inc = {"n": 1, "in": meta.get("promptTokenCount", 0), "audio": audio,
               "out": meta.get("candidatesTokenCount", 0) + meta.get("thoughtsTokenCount", 0)} if ok else {"err": 1}
        t = asyncio.get_running_loop().create_task(_add(_today(), model, purpose if ok else "_errors", inc))
        _tasks.add(t)
        t.add_done_callback(_tasks.discard)
    except Exception as e:  # counting must never break the bot
        log.warning("gemini usage not counted: %s", e)


async def _days(days: list[str]) -> dict:
    async with Session() as s:
        out = {}
        for d in days:
            row = await s.get(KV, "gem:" + d)
            if row and row.value:
                out[d] = json.loads(row.value)
        return out


def _sum(data: dict) -> dict:
    tot = {"n": 0, "err": 0, "in": 0, "audio": 0, "out": 0, "usd": 0.0, "models": {}, "purpose": {}}
    for day in data.values():
        for model, row in day.items():
            if model == "_purpose":
                for k, v in row.items():
                    tot["purpose"][k] = tot["purpose"].get(k, 0) + v
                continue
            for k in ("n", "err", "in", "audio", "out"):
                tot[k] += row.get(k, 0)
            tot["usd"] += cost(model, row)
            tot["models"][model] = tot["models"].get(model, 0) + row.get("n", 0)
    return tot


PURPOSE_RU = {"text": "текст", "voice": "голос", "photo": "чеки", "advisor": "советник", "weekly": "разбор недели",
              "tip": "совет месяца", "check": "проверка", "other": "прочее"}


def _line(title: str, t: dict) -> str:
    usd = t["usd"]
    s = f"{title}: <b>{t['n']}</b> запр. · ≈ <b>${usd:.2f}</b> (~{round(usd * 12800):,} сум)".replace(",", " ")
    if t["err"]:
        s += f" · ошибок {t['err']}"
    return s


async def report() -> str:
    from .services import local_today
    today = local_today()
    month_days = [(today.replace(day=1) + timedelta(days=i)).isoformat() for i in range(today.day)]
    d30 = [(today - timedelta(days=i)).isoformat() for i in range(30)]
    data = await _days(sorted(set(month_days + d30)))
    t_today = _sum({k: v for k, v in data.items() if k == today.isoformat()})
    t_yest = _sum({k: v for k, v in data.items() if k == (today - timedelta(days=1)).isoformat()})
    t_month = _sum({k: v for k, v in data.items() if k in month_days})
    t_30 = _sum({k: v for k, v in data.items() if k in d30})
    used = [k for k in d30 if k in data]
    span = max(1, min(30, (today - min(__import__("datetime").date.fromisoformat(k) for k in used)).days + 1)) if used else 30
    avg = t_30["usd"] / span
    lines = ["🤖 <b>Gemini: запросы и расходы</b>", "",
             _line("Сегодня", t_today), _line("Вчера", t_yest), _line(f"С 1 числа ({today:%m.%Y})", t_month),
             _line("За 30 дней", t_30), "",
             f"📈 Прогноз на месяц при таком темпе: ≈ <b>${avg * 30:.2f}</b>"]
    if t_30["purpose"]:
        parts = [f"{PURPOSE_RU.get(k, k)} {v}" for k, v in sorted(t_30["purpose"].items(), key=lambda x: -x[1]) if k != "_errors"]
        lines += ["", "За 30 дней по видам: " + ", ".join(parts)]
    if t_30["models"]:
        lines.append("Модели: " + ", ".join(f"{m} ({n})" for m, n in t_30["models"].items()))
    sp = lambda n: f"{n:,}".replace(",", " ")
    lines += ["", f"Токенов за 30 дней: вход {sp(t_30['in'])} (из них аудио {sp(t_30['audio'])}), выход {sp(t_30['out'])}",
              "<i>Оценка по ценам платного тарифа Google. На бесплатном ключе платить ничего не нужно, но действуют дневные лимиты. "
              "Точная сумма — в Google AI Studio → Billing.</i>"]
    return "\n".join(lines)


async def week_usd() -> tuple[int, float]:
    from .services import local_today
    today = local_today()
    t = _sum(await _days([(today - timedelta(days=i)).isoformat() for i in range(7)]))
    return t["n"], t["usd"]
