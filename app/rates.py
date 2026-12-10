"""Central Bank of Uzbekistan exchange rates (cbu.uz), cached per day."""
import logging
import os
import time

from .config import settings

log = logging.getLogger(__name__)
CBU_URL = os.getenv("CBU_URL", "https://cbu.uz/uz/arkhiv-kursov-valyut/json/")
_cache: dict = {"at": 0.0, "rates": {}, "diff": {}, "date": ""}
CACHE_SECONDS = 3 * 3600  # CBU publishes once a day; refresh a few times to catch the new rate

SYMBOLS = {"$": "USD", "€": "EUR", "₽": "RUB", "£": "GBP", "₸": "KZT", "¥": "CNY", "₺": "TRY"}


class RateError(Exception):
    pass


async def _load() -> None:
    import aiohttp

    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as s:
        async with s.get(CBU_URL) as r:
            r.raise_for_status()
            data = await r.json(content_type=None)
    rates, diff = {}, {}
    for row in data:
        try:
            nominal = float(row.get("Nominal") or 1)
            rates[row["Ccy"].upper()] = float(row["Rate"]) / nominal
            diff[row["Ccy"].upper()] = float(row.get("Diff") or 0) / nominal
        except (KeyError, ValueError, TypeError):
            continue
    if not rates:
        raise RateError("empty CBU response")
    _cache.update(at=time.time(), rates=rates, diff=diff, date=data[0].get("Date", ""))
    log.info("CBU rates loaded for %s: USD=%s", _cache["date"], rates.get("USD"))


async def rate(ccy: str) -> tuple[float, str]:
    """so'm per 1 unit of `ccy` and the CBU date of that rate."""
    ccy = SYMBOLS.get(ccy, ccy).upper()
    if ccy in ("UZS", "SUM", "SOM"):
        return 1.0, ""
    if time.time() - _cache["at"] > CACHE_SECONDS or ccy not in _cache["rates"]:
        try:
            await _load()
        except Exception as e:
            if not _cache["rates"]:
                raise RateError(str(e)) from e
            log.warning("CBU refresh failed, using cached rates: %s", e)
    if ccy not in _cache["rates"]:
        raise RateError(f"unknown currency {ccy}")
    return _cache["rates"][ccy], _cache["date"]


async def board(codes=("USD", "EUR", "RUB")) -> dict:
    """Today's CBU rates with the change since the previous rate, for the home screen."""
    await rate(codes[0])
    return {"date": _cache["date"],
            "rates": [{"ccy": c, "rate": round(_cache["rates"][c], 2), "diff": round(_cache["diff"].get(c, 0), 2)}
                      for c in codes if c in _cache["rates"]]}


def fmt_rate(r: float) -> str:
    s = f"{r:,.2f}".rstrip("0").rstrip(".") if r < 100 else f"{round(r):,}"
    return s.replace(",", " ")


def fmt_orig(amount: float, ccy: str) -> str:
    sym = {"USD": "$", "EUR": "€", "RUB": "₽", "GBP": "£"}.get(ccy)
    num = f"{amount:,.2f}".rstrip("0").rstrip(".").replace(",", " ")
    return f"{sym}{num}" if sym in ("$", "€", "£") else f"{num} {sym or ccy}"
