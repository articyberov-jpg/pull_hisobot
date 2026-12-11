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


def ticket_head(user, text: str, source: str = "") -> str:
    who = admin._who(user.first_name, user.username, user.id)
    plan = "👑 Pro" if pro.is_pro(user) else "Free"
    src = f" · {source}" if source else ""
    return (f"🆘 <b>Обращение в поддержку</b>\n\n👤 {who}\n🆔 <code>{user.id}</code> · {plan} · {user.lang}{src}\n\n"
            f"{html.escape(text) if text else '<i>(без текста)</i>'}\n\n↩️ Ответьте на это сообщение — ответ уйдёт пользователю.")
