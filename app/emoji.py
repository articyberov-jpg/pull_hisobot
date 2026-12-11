"""Animated (custom) emoji and coloured buttons for bot messages.

Telegram lets a bot show animated custom emoji in its messages and on inline buttons only when the bot owner has
Telegram Premium. The owner sends `/emoji` followed by premium emoji (e.g. "/emoji 💵💳🗂🗑📊✅🛒🚕"); the bot remembers
which animated emoji stands for which ordinary one and uses it from then on. Without that, everything falls back to
ordinary emoji, so nothing breaks.
"""
import html
import json
import logging

from .db import KV, Session

log = logging.getLogger(__name__)
_KEY = "custom_emoji"
MAP: dict[str, str] = {}   # "💵" -> custom_emoji_id
ENABLED = True              # switched off automatically if Telegram refuses custom emoji


async def load() -> None:
    global MAP
    try:
        async with Session() as s:
            row = await s.get(KV, _KEY)
        MAP = json.loads(row.value) if row and row.value else {}
    except Exception as e:  # table missing on a very old DB, bad JSON, ...
        log.info("custom emoji not loaded: %s", e)
        MAP = {}


async def save(new: dict[str, str]) -> None:
    global MAP, ENABLED
    MAP = dict(new)
    ENABLED = True
    async with Session() as s:
        row = await s.get(KV, _KEY)
        if row:
            row.value = json.dumps(MAP, ensure_ascii=False)
        else:
            s.add(KV(key=_KEY, value=json.dumps(MAP, ensure_ascii=False)))
        await s.commit()


def _base(e: str) -> str:
    return e.replace("\ufe0f", "")


def emoji_id(e: str) -> str | None:
    if not (ENABLED and MAP and e):
        return None
    return MAP.get(e) or MAP.get(_base(e))


def tg(e: str) -> str:
    """HTML for an emoji in a message: animated when known, ordinary otherwise. `e` must be plain emoji text."""
    cid = emoji_id(e)
    return f'<tg-emoji emoji-id="{cid}">{html.escape(e)}</tg-emoji>' if cid else html.escape(e)


# Where animation is used: the "reward" moments and the main buttons. Category icons stay ordinary on purpose:
# in long lists moving icons make amounts harder to read.
ANIMATED = ("✅", "🗑", "📊", "🎯", "🤝", "💵", "💳", "🗂")


def lead(text: str) -> str:
    """Animate the emoji a message starts with ('🤝 Дали в долг…')."""
    head, sep, rest = text.partition(" ")
    return tg(head) + sep + rest if sep and emoji_id(head) else text


def split_icon(text: str) -> tuple[str | None, str]:
    """'💵 Наличные' -> ('💵', 'Наличные') when the first word is an emoji we have an animated version of."""
    head, _, rest = text.partition(" ")
    if rest and emoji_id(head):
        return head, rest
    return None, text


# Button colours (Bot API "style"): only a few buttons get a colour so the important ones stand out.
STYLE_BY_PREFIX = (
    ("del:", "danger"), ("delb:", "danger"), ("delall", "danger"),
    ("cat:", "primary"), ("pay:", "primary"), ("trial:", "primary"), ("rec:", "primary"),
    ("buy:", "success"), ("pro:buy", "success"), ("stars:", "success"),
)


def style_for(action) -> str | None:
    if isinstance(action, dict):
        return "success" if "web_app" in action else None
    for p, st in STYLE_BY_PREFIX:
        if str(action).startswith(p):
            return st
    return None
