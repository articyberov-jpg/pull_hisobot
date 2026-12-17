"""Notices for the admin's private Telegram group (ADMIN_CHAT_ID): new users and a weekly growth report."""
import asyncio
import json
import html
import os
import logging
from datetime import timedelta

from . import errlog
from . import services as svc
from .config import settings
from .tg import Bot, TGError

log = logging.getLogger(__name__)
errlog.install()
CHAT: int | None = settings.admin_chat_id  # may change if the group is upgraded to a supergroup
LANGS = {"uz": "🇺🇿 o'zbekcha", "ru": "🇷🇺 русский"}


def _who(first_name: str | None, username: str | None, uid: int) -> str:
    name = html.escape(first_name or "—")
    link = f'<a href="tg://user?id={uid}">{name}</a>'
    return f"{link} (@{html.escape(username)})" if username else link


async def send(bot: Bot, text: str) -> None:
    global CHAT
    try:
        await bot.send_message(CHAT, text)
    except TGError as e:
        new = e.params.get("migrate_to_chat_id")
        if not new:
            raise
        log.warning("admin group moved to %s: set ADMIN_CHAT_ID=%s in .env", new, new)
        await moved(new)
        await bot.send_message(CHAT, text)


from .config import SUPPORT_CHAT_ID
SUP: int | None = SUPPORT_CHAT_ID  # separate support group, if set


def sup_chat() -> int | None:
    """Where support tickets go: the support group, or the admin group when there is none."""
    return SUP or CHAT


async def send_support(bot: Bot, text: str) -> None:
    global SUP
    if not SUP:
        await send(bot, text)
        return
    try:
        await bot.send_message(SUP, text)
    except TGError as e:
        new = e.params.get("migrate_to_chat_id")
        if not new:
            raise
        log.warning("support group moved to %s: set SUPPORT_CHAT_ID=%s in .env", new, new)
        await sup_moved(int(new))
        await bot.send_message(SUP, text)


async def sup_moved(new_id: int) -> None:
    global SUP
    SUP = new_id
    try:
        from .db import KV, Session
        async with Session() as s:
            row = await s.get(KV, "support_chat_moved")
            val = json.dumps({"from": SUPPORT_CHAT_ID, "to": new_id})
            if row:
                row.value = val
            else:
                s.add(KV(key="support_chat_moved", value=val))
            await s.commit()
    except Exception as e:
        log.warning("could not store the new support group id: %s", e)


async def moved(new_id: int) -> None:
    """The admin group became a supergroup: use the new id now and after restarts, even before .env is updated."""
    global CHAT
    CHAT = new_id
    try:
        from .db import KV, Session
        async with Session() as s:
            row = await s.get(KV, "admin_chat_moved")
            val = json.dumps({"from": settings.admin_chat_id, "to": new_id})
            if row:
                row.value = val
            else:
                s.add(KV(key="admin_chat_moved", value=val))
            await s.commit()
    except Exception as e:
        log.warning("could not store the new admin group id: %s", e)


async def load_moved() -> None:
    global CHAT
    try:
        from .db import KV, Session
        async with Session() as s:
            row = await s.get(KV, "admin_chat_moved")
        if row:
            d = json.loads(row.value)
            if d.get("from") == settings.admin_chat_id and d.get("to"):
                CHAT = int(d["to"])
        global SUP
        async with Session() as s:
            row = await s.get(KV, "support_chat_moved")
        if row and SUPPORT_CHAT_ID:
            d = json.loads(row.value)
            if d.get("from") == SUPPORT_CHAT_ID and d.get("to"):
                SUP = int(d["to"])
    except Exception as e:
        log.info("admin group id check skipped: %s", e)


def setup(bot: Bot) -> None:
    async def hook(uid: int):
        await asyncio.sleep(2)  # let /start store who invited the user
        user = await svc.get_user(uid)
        if user:
            await notify_new_user(bot, user, user.referred_by)
    if CHAT:
        svc.NEW_USER_HOOKS.append(hook)


async def startup_ping(bot: Bot) -> None:
    await load_moved()
    if not CHAT:
        log.info("ADMIN_CHAT_ID is not set: admin notices are off")
        return
    try:
        await send(bot, "✅ Бот запущен. Уведомления о новых пользователях включены.")
    except Exception as e:
        log.warning("admin group %s is not reachable: %s", CHAT, e)


async def notify_new_user(bot: Bot, user, ref_id: int | None = None) -> None:
    if not CHAT:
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
        await send(bot, "\n".join(lines))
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
        f"👑 С Pro сейчас: <b>{await pro_count()}</b>",
        await _gemini_line(),
    ])


async def _gemini_line() -> str:
    try:
        from .aiusage import week_usd
        n, usd = await week_usd()
        return f"🤖 Gemini за неделю: <b>{n}</b> запросов · ≈ <b>${usd:.2f}</b> (подробно: /gemini)"
    except Exception:
        return ""


async def pro_count() -> int:
    from .pro import pro_count as n
    return await n()


async def weekly_loop(bot: Bot) -> None:
    """Every Monday at ADMIN_REPORT_TIME (local time) send last week's numbers."""
    if not CHAT:
        return
    try:
        hh, mm = map(int, settings.admin_report_time.split(":"))
    except ValueError:
        hh, mm = 10, 0
    sent_on = checked_on = None
    while True:
        now = svc.local_now()
        if checked_on != now.date() and (now.hour * 60 + now.minute) >= hh * 60 + mm:
            checked_on = now.date()
            from .support import once
            first = await once("loop:admin_daily", now.date().isoformat())  # not again after a restart
            try:
                await check_milestones(bot)
            except Exception as e:
                log.warning("milestone check failed: %s", e)
            if first and os.getenv("ADMIN_DAILY", "1") != "0":
                try:
                    from .admin_extra import daily_text
                    await send(bot, await daily_text())
                except Exception as e:
                    log.warning("admin daily summary failed: %s", e)
        if now.weekday() == 0 and sent_on != now.date() and 0 <= (now.hour * 60 + now.minute) - (hh * 60 + mm) < 30:
            sent_on = now.date()
            from .support import once
            try:
                if await once("loop:admin_weekly", now.date().isoformat()):
                    await send(bot, await weekly_text())
            except Exception as e:
                log.warning("admin weekly report failed: %s", e)
        await asyncio.sleep(60)


MILESTONES = (50, 70)


async def check_milestones(bot: Bot) -> None:
    """Once a day: tell the admin when weekly active users reach 50 and 70 (time to turn on Gemini billing)."""
    import json
    from .db import KV, Session
    active = (await svc.user_stats(7))["active"]
    async with Session() as s:
        row = await s.get(KV, "milestones_active")
        done = json.loads(row.value) if row and row.value else []
        hit = [m for m in MILESTONES if active >= m and m not in done]
        if not hit:
            return
        done += hit
        if row:
            row.value = json.dumps(done)
        else:
            s.add(KV(key="milestones_active", value=json.dumps(done)))
        await s.commit()
    from .aiusage import week_usd
    n, usd = await week_usd()
    await send(bot, "\n".join([
        f"🔔 <b>Напоминание: активных пользователей уже {active}</b> (делали записи за 7 дней)", "",
        "Пора подключить оплату Gemini, чтобы бесплатных лимитов хватало всем:",
        "1. Откройте aistudio.google.com → Billing и привяжите карту.",
        "2. Поставьте лимит расходов, например $5–10 в месяц.",
        "3. Ключ в .env менять не нужно.", "",
        f"🤖 Gemini за неделю: {n} запросов · ≈ ${usd:.2f}. Подробно: /gemini",
    ]))


# ---------- commands in the admin group ----------

HELP = ("🛠 <b>Команды админ-группы</b>\n\n"
        "<b>Итоги</b>\n"
        "/daily — сводка за вчера (приходит сама каждое утро)\n"
        "/stats — итоги за 7 дней\n"
        "/today — за сегодня\n"
        "/month — за 30 дней\n"
        "/revenue — доход от Pro: сегодня, 7 и 30 дней, всё время\n"
        "/funnel — воронка новых пользователей (можно /funnel 7)\n"
        "/gemini — запросы к ИИ и расходы в $\n"
        "/errors — ошибки бота за сутки (можно /errors 6)\n\n"
        "<b>Пользователи</b>\n"
        "/users — последние 10 новых\n"
        "/top — самые активные за 7 дней\n"
        "/find имя — поиск по имени или нику\n"
        "/user 123456 или /user @username — карточка пользователя\n"
        "/inactive — кто не записывал 7+ дней, с кнопкой напоминания\n\n"
        "<b>Pro</b>\n"
        "/givepro @username 30 — выдать Pro на N дней (без числа — кнопки)\n"
        "/takepro @username — забрать Pro\n"
        "/prolist — все с Pro и сколько дней осталось\n"
        "/expiring — у кого Pro заканчивается за 7 дней\n\n"
        "<b>Прочее</b>\n"
        "/broadcast текст — рассылка всем (с подтверждением)\n"
        "/chatid — ID этой группы\n"
        "↩️ Ответ в поддержку — Reply на сообщение «🆘 Обращение»\n"
        "/admin — этот список\n\n"
        "/panel — 🖥 веб-панель управления для компьютера (ссылка придёт в личку)\n"
        "<b>В личке с ботом (владелец):</b> /emoji — анимированные эмодзи, /aicheck — проверка Gemini\n"
        "<b>Приходит само:</b> новые пользователи, покупки Pro, обращения, сводка каждое утро, итоги недели по понедельникам, "
        "напоминание при 50 и 70 активных")
ADMIN_COMMANDS = [("daily", "Сводка за вчера"), ("stats", "Итоги за 7 дней"), ("today", "За сегодня"), ("month", "За 30 дней"),
                  ("revenue", "Доход от Pro"), ("funnel", "Воронка"), ("gemini", "Расходы на ИИ"), ("errors", "Ошибки бота"),
                  ("users", "Новые пользователи"), ("top", "Самые активные"), ("find", "Поиск пользователя"),
                  ("user", "Карточка пользователя"), ("inactive", "Неактивные + напоминание"),
                  ("panel", "Веб-панель"), ("givepro", "Выдать Pro"), ("takepro", "Забрать Pro"), ("prolist", "Pro-пользователи и дни"),
                  ("expiring", "Pro заканчивается"), ("broadcast", "Рассылка всем"), ("chatid", "ID группы"), ("admin", "Список команд")]
_pending: dict[str, str] = {}  # broadcast key -> text waiting for confirmation


def _fmt_dt(dt) -> str:
    if not dt:
        return "—"
    return svc.as_utc(dt).astimezone(settings.tz).strftime("%d.%m.%Y %H:%M")


async def period_text(title: str, **kw) -> str:
    s = await svc.user_stats(**kw)
    return "\n".join([
        f"📊 <b>{title}</b>", "",
        f"🆕 Новых пользователей: <b>{s['new']}</b>",
        f"🎁 Из них по приглашению: <b>{s['invited']}</b>",
        f"✍️ Активных: <b>{s['active']}</b>",
        f"🧾 Записей: <b>{s['entries']}</b>", "",
        f"👥 Всего пользователей: <b>{s['total']}</b>",
        f"👑 С Pro сейчас: <b>{await pro_count()}</b>",
    ])


async def setup_commands(bot: Bot) -> None:
    """Show the admin commands in the "/" menu of the admin group only."""
    if not CHAT:
        return
    await load_moved()  # runs alongside startup_ping: use the group's new id if it moved before
    try:  # the group may have become a supergroup: Telegram tells the new id, switch to it right away
        await bot.call("getChat", chat_id=CHAT)
    except TGError as e:
        new = (getattr(e, "params", None) or {}).get("migrate_to_chat_id")
        if new:
            log.warning("admin group moved to %s: set ADMIN_CHAT_ID=%s in .env", new, new)
            await moved(int(new))
    except Exception:
        pass
    for _ in range(2):
        try:
            await bot.call("setMyCommands", commands=[{"command": c, "description": d} for c, d in ADMIN_COMMANDS],
                           scope={"type": "chat", "chat_id": CHAT})
            return
        except TGError as e:
            new = (e.params or {}).get("migrate_to_chat_id")
            if not new:
                log.info("admin commands menu not set: %s", e)
                return
            await moved(int(new))
        except Exception as e:
            log.info("admin commands menu not set: %s", e)
            return


async def handle_command(bot: Bot, cmd: str, arg: str) -> bool:
    """Commands typed in the admin group. Returns False when the command is unknown."""
    say = lambda text: send(bot, text)
    if cmd in ("admin", "help", "start"):
        await say(HELP)
    elif cmd == "stats":
        await say(await weekly_text())
    elif cmd == "revenue":
        from .admin_extra import revenue_text
        await say(await revenue_text())
    elif cmd == "funnel":
        from .admin_extra import funnel_text
        await say(await funnel_text(int(arg) if arg.strip().isdigit() else 30))
    elif cmd == "errors":
        from .admin_extra import errors_text
        await say(errors_text(int(arg) if arg.strip().isdigit() else 24))
    elif cmd == "inactive":
        from .admin_extra import inactive_command
        await inactive_command(bot, CHAT)
    elif cmd == "find":
        from .admin_extra import find_text
        await say(await find_text(arg))
    elif cmd == "daily":
        from .admin_extra import daily_text
        await say(await daily_text())
    elif cmd in ("gemini", "ai"):
        from .aiusage import report
        await say(await report())
    elif cmd == "today":
        midnight = svc.local_now().replace(hour=0, minute=0, second=0, microsecond=0)
        await say(await period_text(f"Сегодня, {midnight:%d.%m}", since=midnight))
    elif cmd == "month":
        await say(await period_text("За 30 дней", days=30))
    elif cmd == "users":
        users = await svc.new_users(10)
        lines = ["🆕 <b>Последние новые пользователи</b>", ""] + [
            f"{i}. {_who(u.first_name, u.username, u.id)} · {_fmt_dt(u.created_at)}" + (" · 🎁" if u.referred_by else "")
            for i, u in enumerate(users, 1)]
        await say("\n".join(lines) if users else "Пока нет пользователей.")
    elif cmd == "top":
        rows = await svc.top_users(7, 10)
        lines = ["🏆 <b>Самые активные за 7 дней</b>", ""] + [
            f"{i}. {_who(u.first_name, u.username, u.id)} — {n} зап." for i, (u, n) in enumerate(rows, 1)]
        await say("\n".join(lines) if rows else "За неделю записей не было.")
    elif cmd == "user":
        if not arg:
            await say("Напишите так: <code>/user 123456789</code> или <code>/user @username</code>")
            return True
        u = await svc.find_user(arg)
        if not u:
            await say("Пользователь не найден.")
            return True
        info = await svc.user_info(u.id)
        lines = [f"👤 {_who(u.first_name, u.username, u.id)}", f"🆔 <code>{u.id}</code>",
                 f"🌐 Язык: {LANGS.get(u.lang, u.lang)}",
                 f"📅 С нами с: {_fmt_dt(u.created_at)}",
                 f"🧾 Записей: {info['count']}", f"🕐 Последняя запись: {_fmt_dt(info['last'])}",
                 f"💳 Счетов и карт: {info['accounts']}", f"🎁 Пригласил: {info['invited']}",
                 pro_line(u)]
        if u.referred_by:
            ref = await svc.get_user(u.referred_by)
            lines.append("➡️ Пришёл по ссылке: " + (_who(ref.first_name, ref.username, ref.id) if ref else str(u.referred_by)))
        await say("\n".join(lines))
    elif cmd in ("givepro", "takepro"):
        from . import pro
        parts = arg.split()
        u = await svc.find_user(parts[0]) if parts else None
        if not u:
            await say("Напишите так: <code>/givepro @username 30</code> или <code>/takepro 123456789</code>")
            return True
        if cmd == "takepro":
            await pro.grant(u.id, 0)
            await say(f"👑 Pro снят: {_who(u.first_name, u.username, u.id)}")
            return True
        if len(parts) < 2 or not parts[1].isdigit():
            await bot.send_message(CHAT, f"👑 Сколько дней Pro выдать {_who(u.first_name, u.username, u.id)}?\n{pro_line(u)}",
                                   reply_markup={"inline_keyboard": [[{"text": f"{d} дн.", "callback_data": f"gp:{u.id}:{d}"}
                                                                      for d in (7, 30, 90, 365)],
                                                                     [{"text": "✖️ Отмена", "callback_data": f"gp:{u.id}:0"}]]})
            return True
        await say(await give_pro(bot, u, int(parts[1])))
    elif cmd in ("prolist", "expiring"):
        rows = await pro_users(7 if cmd == "expiring" else None)
        title = "⏳ <b>Pro заканчивается в ближайшие 7 дней</b>" if cmd == "expiring" else "👑 <b>Пользователи с Pro</b>"
        lines = [title, ""] + [f"{i}. {_who(u.first_name, u.username, u.id)} — {_days_left(u)}" for i, u in enumerate(rows[:50], 1)]
        if len(rows) > 50:
            lines.append(f"… и ещё {len(rows) - 50}")
        await say("\n".join(lines) if rows else ("Ни у кого Pro не заканчивается в ближайшую неделю." if cmd == "expiring"
                                                  else "Пока ни у кого нет Pro."))
    elif cmd == "broadcast":
        if not arg:
            await say("Напишите так: <code>/broadcast Текст сообщения</code>\nБот покажет его и спросит подтверждение.")
            return True
        import secrets
        key = secrets.token_hex(4)
        _pending.clear()
        _pending[key] = arg
        n = len(await svc.all_user_ids())
        await bot.send_message(CHAT, f"📣 <b>Рассылка для {n} пользователей:</b>\n\n{html.escape(arg)}",
                               reply_markup={"inline_keyboard": [[{"text": "✅ Отправить", "callback_data": f"bc:y:{key}"},
                                                                  {"text": "✖️ Отмена", "callback_data": f"bc:n:{key}"}]]})
    else:
        return False
    return True


async def cb_broadcast(c) -> None:
    if c.message.chat_id != CHAT:
        await c.answer()
        return
    _, action, key = (c.data.split(":") + ["", ""])[:3]
    text = _pending.pop(key, None)
    if action != "y" or text is None:
        await c.message.edit_text("✖️ Рассылка отменена." if action == "n" else "Эта рассылка уже неактуальна.")
        await c.answer()
        return
    await c.message.edit_text(f"⏳ Рассылка запущена…\n\n{html.escape(text)}")
    await c.answer()
    ok = fail = 0
    for uid in await svc.all_user_ids():
        try:
            await bot_send_plain(c._bot, uid, text)
            ok += 1
        except Exception:
            fail += 1
        await asyncio.sleep(0.05)  # stay under Telegram's ~30 messages/second
    await send(c._bot, f"📣 Рассылка завершена.\n✅ Доставлено: {ok}\n🚫 Не доставлено: {fail} (заблокировали бота)")


async def bot_send_plain(bot: Bot, chat_id: int, text: str) -> None:
    await bot.call("sendMessage", chat_id=chat_id, text=text, link_preview_options={"is_disabled": True})


def _days_left(u) -> str:
    from . import pro
    if pro.is_owner(u.id):
        return "навсегда (основатель)"
    if not u.pro_until:
        return "нет Pro"
    left = svc.as_utc(u.pro_until) - svc.utcnow()
    if left.total_seconds() <= 0:
        return f"закончился {pro.until_text(u.pro_until)}"
    days = left.days + (1 if left.seconds else 0)
    return f"осталось {days} дн. (до {pro.until_text(u.pro_until)})"


def pro_line(u) -> str:
    from . import pro
    return f"👑 Pro: {_days_left(u)}" if pro.is_pro(u) else "👑 Pro: нет (бесплатный тариф)"


async def pro_users(within_days: int | None = None) -> list:
    from datetime import timedelta
    from sqlalchemy import select
    from .db import Session, User
    now = svc.utcnow()
    q = select(User).where(User.pro_until > now)
    if within_days:
        q = q.where(User.pro_until <= now + timedelta(days=within_days))
    async with Session() as s:
        return list((await s.scalars(q.order_by(User.pro_until))).all())


async def give_pro(bot: Bot, u, days: int) -> str:
    from . import pro
    until = await pro.grant(u.id, days)
    try:
        ru = u.lang == "ru"
        await bot.send_message(u.id, (f"🎁 Вам подарили Pro на {days} дн. — до {pro.until_text(until)}!" if ru
                                      else f"🎁 Sizga {days} kunlik Pro sovg'a qilindi — {pro.until_text(until)} gacha!"))
    except Exception:
        pass
    return f"👑 {_who(u.first_name, u.username, u.id)}: +{days} дн. Pro, до {pro.until_text(until)}"


async def cb_give_pro(c) -> None:
    if c.message.chat_id != CHAT:
        await c.answer()
        return
    _, uid, days = (c.data.split(":") + ["", ""])[:3]
    if not (uid.isdigit() and days.isdigit()):
        await c.answer()
        return
    if days == "0":
        await c.message.edit_text("✖️ Отменено.")
        await c.answer()
        return
    u = await svc.get_user(int(uid))
    if not u:
        await c.answer("Пользователь не найден")
        return
    await c.message.edit_text(await give_pro(c._bot, u, int(days)))
    await c.answer("Готово")
