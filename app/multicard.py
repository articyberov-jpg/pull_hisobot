"""Multicard payment gateway (the Rahmat / app.rhmt.uz checkout page: Payme, Click, Uzum, Humo, Uzcard, ...).

Docs: https://docs.multicard.uz  — POST /auth -> token, POST /payment/invoice -> checkout_url,
then Multicard POSTs a callback with sign = md5(store_id + invoice_id + amount + secret).
Amounts are in tiyin (1 so'm = 100 tiyin).
"""
import hashlib
import hmac
import logging
import time

import aiohttp

from .config import settings

log = logging.getLogger(__name__)
_token: tuple[str, float] = ("", 0.0)


class MulticardError(Exception):
    pass


def enabled() -> bool:
    return bool(settings.multicard_app_id and settings.multicard_secret and settings.multicard_store_id)


async def _auth(session: aiohttp.ClientSession) -> str:
    global _token
    if _token[0] and _token[1] > time.time() + 60:
        return _token[0]
    async with session.post(f"{settings.multicard_url}/auth",
                            json={"application_id": settings.multicard_app_id, "secret": settings.multicard_secret}) as r:
        data = await r.json(content_type=None)
    token = (data or {}).get("token") or ((data or {}).get("data") or {}).get("token")
    if not token:
        raise MulticardError(f"auth failed: {str(data)[:200]}")
    _token = (token, time.time() + 6 * 3600)  # refreshed well before Multicard's expiry
    return token


async def create_invoice(invoice_id: str, amount_uzs: int, title: str, lang: str, callback_url: str,
                         return_url: str) -> dict:
    """Returns {"checkout_url": ..., "uuid": ...}."""
    body = {"store_id": int(settings.multicard_store_id) if settings.multicard_store_id.isdigit() else settings.multicard_store_id,
            "amount": amount_uzs * 100, "invoice_id": invoice_id, "lang": "ru" if lang == "ru" else "uz",
            "return_url": return_url, "callback_url": callback_url}
    if settings.multicard_mxik:
        body["ofd"] = [{"qty": 1, "price": amount_uzs * 100, "total": amount_uzs * 100, "mxik": settings.multicard_mxik,
                        "package_code": settings.multicard_package_code, "name": title, "vat": 0}]
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as session:
        token = await _auth(session)
        async with session.post(f"{settings.multicard_url}/payment/invoice", json=body,
                                headers={"Authorization": f"Bearer {token}"}) as r:
            data = await r.json(content_type=None)
    d = (data or {}).get("data") or {}
    if not (data or {}).get("success") or not d.get("checkout_url"):
        raise MulticardError(f"invoice failed: {str(data)[:300]}")
    return {"checkout_url": d["checkout_url"], "uuid": d.get("uuid")}


def check_sign(body: dict) -> bool:
    raw = f"{body.get('store_id')}{body.get('invoice_id')}{body.get('amount')}{settings.multicard_secret}"
    return hmac.compare_digest(hashlib.md5(raw.encode()).hexdigest(), str(body.get("sign", "")).lower())
