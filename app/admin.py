"""Notices for the admin's private Telegram group (ADMIN_CHAT_ID): new users and a weekly growth report."""
import asyncio
import html
import logging
from datetime import timedelta

from . import services as svc
from .config import settings
from .tg import Bot

log = logging.getLogger(__name__)
LANGS = {"uz": "🇺🇿 o'zbekcha", "ru": "🇷🇺 русский"}


def _who(first_name: str | None, username: str | None, uid: int) -> str:
    name = html.escape(first_name or "—")
    link = f'<a href="tg://user?id={uid}">{name}</a>'
    return f"{link} (@{html.escape(username)})" if username else link


async def notify_new_user(bot: Bot, user, ref_id: int | None = None) -> None:
    if not settings.admin_chat_id:
        return
    try:
        stats = await svc.user_stats(7)
        lines = ["🆕 <b>Новый пользователь</b>", "",
                 f"👤 {_who(user.first_name, user.username, user.id)}",
                 f"🆔 <code>{user.id}</code>",
                 f"🌐 Язык: {LANGS.get(user.lang, user.lang)}"]
        if ref_id:
            ref = await svc.get_user(ref_id)
            lines.append("🎁 Пришёл по ссылке: " + (_who(ref.first_name, ref.username, ref.id) if ref else f"<code>{ref_id}</code>"))
        when = svc.local_now().strftime("%d.%m.%Y %H:%M")
        lines += ["", f"👥 Всего пользователей: <b>{stats['total']}</b>", f"🕐 {when}"]
        await bot.send_message(settings.admin_chat_id, "\n".join(lines))
    except Exception as e:
        log.warning("admin notice failed: %s", e)


async def weekly_text() -> str:
    s = await svc.user_stats(7)
    end = svc.local_today()
    start = end - timedelta(days=6)
    return "\n".join([
        f"📈 <b>Итоги недели</b> ({start:%d.%m} – {end:%d.%m})", "",
        f"🆕 Новых пользователей: <b>{s['new']}</b>",
        f"🎁 Из них по приглашению: <b>{s['invited']}</b>",
        f"✍️ Активных (делали записи): <b>{s['active']}</b>",
        f"🧾 Записей за неделю: <b>{s['entries']}</b>", "",
        f"👥 Всего пользователей: <b>{s['total']}</b>",
    ])


async def weekly_loop(bot: Bot) -> None:
    """Every Monday at ADMIN_REPORT_TIME (local time) send last week's numbers."""
    if not settings.admin_chat_id:
        return
    try:
        hh, mm = map(int, settings.admin_report_time.split(":"))
    except ValueError:
        hh, mm = 10, 0
    sent_on = None
    while True:
        now = svc.local_now()
        if now.weekday() == 0 and sent_on != now.date() and 0 <= (now.hour * 60 + now.minute) - (hh * 60 + mm) < 30:
            sent_on = now.date()
            try:
                await bot.send_message(settings.admin_chat_id, await weekly_text())
            except Exception as e:
                log.warning("admin weekly report failed: %s", e)
        await asyncio.sleep(60)
