"""Support chat: messages from the user (bot chat or Mini App) go to the admin group; replies come back."""
import html
import logging
from datetime import timezone

from sqlalchemy import select

from . import admin, pro
from .db import SupportMsg, Session

log = logging.getLogger(__name__)


async def save(uid: int, text: str, from_admin: bool) -> None:
    try:
        async with Session() as s:
            s.add(SupportMsg(user_id=uid, from_admin=from_admin, text=(text or "")[:4000]))
            await s.commit()
    except Exception as e:
        log.info("support history not saved: %s", e)


async def history(uid: int, limit: int = 100) -> list[dict]:
    async with Session() as s:
        rows = (await s.execute(select(SupportMsg).where(SupportMsg.user_id == uid)
                                .order_by(SupportMsg.id.desc()).limit(limit))).scalars().all()
    def iso(d):
        if not d:
            return None
        return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).isoformat()
    return [{"id": r.id, "admin": r.from_admin, "text": r.text, "at": iso(r.created_at)}
            for r in reversed(rows)]


async def unread(uid: int) -> int:
    """Admin replies the person has not opened yet in the app."""
    from sqlalchemy import func
    from .db import KV
    try:
        async with Session() as s:
            seen = await s.get(KV, f"sup_seen:{uid}")
            last = int(seen.value) if seen else 0
            return await s.scalar(select(func.count()).select_from(SupportMsg).where(
                SupportMsg.user_id == uid, SupportMsg.from_admin.is_(True), SupportMsg.id > last)) or 0
    except Exception as e:
        log.info("support unread failed: %s", e)
        return 0


async def mark_seen(uid: int) -> None:
    from sqlalchemy import func
    from .db import KV
    async with Session() as s:
        top = await s.scalar(select(func.max(SupportMsg.id)).where(SupportMsg.user_id == uid)) or 0
        row = await s.get(KV, f"sup_seen:{uid}")
        if row:
            row.value = str(top)
        else:
            s.add(KV(key=f"sup_seen:{uid}", value=str(top)))
        await s.commit()


def ticket_head(user, text: str, source: str = "") -> str:
    who = admin._who(user.first_name, user.username, user.id)
    plan = "👑 Pro" if pro.is_pro(user) else "Free"
    src = f" · {source}" if source else ""
    return (f"🆘 <b>Обращение в поддержку</b>\n\n👤 {who}\n🆔 <code>{user.id}</code> · {plan} · {user.lang}{src}\n\n"
            f"{html.escape(text) if text else '<i>(без текста)</i>'}\n\n↩️ Ответьте на это сообщение — ответ уйдёт пользователю.")


AI_MARK = "🤖 "


async def _kv(key: str, value: str | None = None) -> str:
    from .db import KV
    async with Session() as s:
        row = await s.get(KV, key)
        if value is None:
            return row.value if row else ""
        if row:
            row.value = value
        else:
            s.add(KV(key=key, value=value))
        await s.commit()
        return value


async def once(key: str, value: str) -> bool:
    """True the first time `value` is seen for `key`, also across restarts (kept in the database).
    Scheduled jobs use it so that a server restart does not send the same report again."""
    try:
        if await _kv(key) == value:
            return False
        await _kv(key, value)
    except Exception:
        logging.getLogger(__name__).exception("once %s", key)
    return True


async def try_ai(uid: int, text: str, lang: str) -> str | None:
    """Ask the assistant first. On an answer: both sides go to the history, the question waits for
    "call a specialist". None: a person should handle it."""
    from . import support_ai
    ans = await support_ai.answer(text, lang)
    if not ans:
        return None
    await save(uid, text, False)
    await save(uid, AI_MARK + ans, True)
    await mark_seen(uid)
    await _kv(f"sup_q:{uid}", text[:3000])
    return ans


async def pending_question(uid: int) -> str:
    return await _kv(f"sup_q:{uid}")
