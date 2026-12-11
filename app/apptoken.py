"""Signed per-user tokens for Mini App links.

Telegram Desktop sometimes opens Mini Apps from message buttons without initData. Every link the bot sends
carries ?t=<user_id>.<expires>.<signature>, signed with a key derived from BOT_TOKEN, so the app still knows the user.
"""
import hashlib
import hmac
import time

from .config import settings

TTL_DAYS = 180


def _key() -> bytes:
    return hmac.new(b"PullHisobotAppLink", settings.bot_token.encode(), hashlib.sha256).digest()


def _sign(payload: str) -> str:
    return hmac.new(_key(), payload.encode(), hashlib.sha256).hexdigest()[:32]


def make(user_id: int, days: int = TTL_DAYS) -> str:
    payload = f"{user_id}.{int(time.time()) + days * 86400}"
    return f"{payload}.{_sign(payload)}"


def verify(token: str) -> int | None:
    try:
        uid, exp, sig = token.split(".")
        payload = f"{uid}.{exp}"
        if hmac.compare_digest(sig, _sign(payload)) and int(exp) > time.time():
            return int(uid)
    except (ValueError, AttributeError):
        pass
    return None


def link(user_id: int) -> str:
    from .services import AUTHOR  # in a shared budget the button must open the app as the person who tapped it
    return f"{settings.webapp_url}/?t={make(AUTHOR.get() or user_id)}"
