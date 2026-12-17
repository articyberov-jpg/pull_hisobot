import asyncio
import html
import re
import os
import io
import logging
from datetime import datetime, timedelta

from . import admin, apptoken, emoji, pro
from .rates import RateError, fmt_orig, fmt_rate
from .tg import Bot, CallbackQuery, Message, inline, web_app

from . import services as svc
from .ai import AIError, check as ai_check, parse_media, parse_text
from .config import settings
from .db import Entry
from .texts import category_name, money, subcategory_name, t

log = logging.getLogger(__name__)

MAX_FILE = 20 * 1024 * 1024  # Telegram Bot API download limit


async def _user(m: Message | CallbackQuery):
    u = m.from_user
    user, _ = await svc.get_or_create_user(u.id, u.first_name or "", u.username, u.language_code)
    return await svc.resolve(user)  # family members write into the shared budget


BOT_USERNAME_ANY: str | None = None  # the bot's @username, filled at startup


def open_app_action(user_id: int) -> dict:
    """Inline "Open" button: web_app link with a signed per-user token (see apptoken.py)."""
    return web_app(apptoken.link(user_id))


def main_keyboard(lang: str, user_id: int | None = None) -> dict:
    rows = [[{"text": t("btn_help", lang)}]]
    # The Mini App opens from the blue menu button and the inline buttons under records.
    return {"keyboard": rows, "resize_keyboard": True, "input_field_placeholder": "tushlik 45k"}


def pro_keyboard(lang: str, user_id: int, trial: bool = False) -> dict:
    rows = [[(t("pro_btn", lang), web_app(apptoken.link(user_id) + "&open=pro"))]]
    if trial:
        rows.insert(0, [(t("trial_btn", lang, days=settings.trial_days), "trial:go")])
    return inline(rows)


def advisor_keyboard(lang: str, user_id: int) -> dict:
    return inline([[(t("btn_advisor", lang), web_app(apptoken.link(user_id) + "&open=advisor"))]])


REMINDERS = {
    "ru": ["🌙 Добрый вечер! Если сегодня были траты, напишите их одним сообщением, например «обед 45к, такси 20к». Это займёт пару секунд 🙂",
           "📝 Небольшое напоминание: сегодня записей пока нет. Если что-то покупали, просто напишите или скажите голосом.",
           "✨ Как прошёл день? Если были расходы, запишите их сейчас, пока всё свежо в памяти.",
           "💡 Чтобы отчёт за месяц был точным, не забудьте записать сегодняшние траты. Можно одним сообщением.",
           "🙌 Вечерняя минутка для финансов: если сегодня что-то тратили, запишите это здесь."],
    "uz": ["🌙 Xayrli kech! Bugun xarajatlar bo'lgan bo'lsa, bitta xabar bilan yozing, masalan «tushlik 45k, taksi 20k». Bir necha soniya oladi 🙂",
           "📝 Kichik eslatma: bugun hali yozuv yo'q. Biror narsa xarid qilgan bo'lsangiz, yozing yoki ovozli xabar yuboring.",
           "✨ Kuningiz qanday o'tdi? Xarajatlar bo'lgan bo'lsa, hammasi yodingizda turganda hozir yozib qo'ying.",
           "💡 Oylik hisobot aniq bo'lishi uchun bugungi xarajatlarni yozishni unutmang. Bitta xabar bilan ham bo'ladi.",
           "🙌 Moliya uchun kechki daqiqa: bugun nimadir sarflagan bo'lsangiz, shu yerga yozing."],
}


def reminder_text(lang: str, day) -> str:
    """The evening nudge: polite, and a different wording each day."""
    opts = REMINDERS["ru" if lang == "ru" else "uz"]
    return opts[day.toordinal() % len(opts)]


def reminder_keyboard(lang: str, user_id: int) -> dict | None:
    if not settings.webapp_url:
        return None
    return inline([[(t("reminder_btn", lang), web_app(apptoken.link(user_id) + "&open=add"), "success")]])


def lang_keyboard() -> dict:
    return inline([[("🇺🇿 O'zbekcha", "lang:uz"), ("🇷🇺 Русский", "lang:ru")]])


def entry_keyboard(entries: list[Entry], lang: str) -> dict:
    batch = entries[0].batch
    pay = [(f"💵 {t('cash', lang)}", f"pay:{batch}:cash"), (f"💳 {t('card', lang)}", f"pay:{batch}:card")]
    if len(entries) == 1:
        eid = entries[0].id
        rows = [pay, [(t("btn_category", lang), f"cat:{eid}"), (t("btn_delete", lang), f"del:{eid}")]]
    else:
        rows = [pay, [(t("btn_delete", lang), f"delb:{batch}")]]
    if settings.webapp_url:
        rows.append([(t("open_app", lang), open_app_action(entries[0].user_id))])
    return inline(rows)


def entry_line(e: Entry, cats: dict, accs: dict, lang: str, subs: dict | None = None) -> str:
    """✅ −30 000 so'm · Кафе › Обед (с другом) · Наличные · 09.12"""
    c = cats.get(e.category_id)
    sign = "+" if e.kind == "income" else "−"
    name = category_name(c, lang)
    sub = subcategory_name((subs or {}).get(e.subcategory_id), lang)
    desc = (e.description or "").strip()
    label = f"{name} › {sub}" if sub else name
    if c is not None and getattr(c, "icon", None):
        label = f"{c.icon} {label}"
    if desc and desc.lower() != name.lower() and not (sub and desc.lower() in sub.lower()):  # "Хлеб" in "Хлеб и выпечка"
        label += f" ({html.escape(desc)})"
    amount = f"<b>{sign}{money(e.amount, lang)}</b>"
    if e.orig_currency and e.orig_amount:
        amount += f" ({fmt_orig(e.orig_amount, e.orig_currency)} × {fmt_rate(e.fx_rate or 0)})"
    parts = [amount, label]
    acc = accs.get(e.account_id)
    if acc:
        parts.append(svc.account_label(acc, lang))
    parts.append(svc.as_utc(e.occurred_at).astimezone(svc.TZ).strftime("%d.%m"))
    return " · ".join(parts)


async def entries_text(uid: int, entries: list[Entry], lang: str, transcript: str = "") -> str:
    cats = {c.id: c for c in await svc.categories(uid, include_archived=True)}
    accs = {a.id: a for a in await svc.accounts(uid)}
    subs = {x.id: x for x in await svc.subcategories(uid)}
    lines = [f"🎤 <i>{html.escape(transcript)}</i>", ""] if transcript else []
    if len(entries) == 1:
        lines.append(emoji.tg("✅") + " " + entry_line(entries[0], cats, accs, lang, subs))
        return "\n".join(lines)
    lines.append(t("saved_many", lang, n=len(entries)))
    for e in entries[:40]:
        c = cats.get(e.category_id)
        lines.append("• " + entry_line(e, cats, accs, lang, subs))
    if len(entries) > 40:
        lines.append(f"… +{len(entries) - 40}")
    exp = sum(e.amount for e in entries if e.kind == "expense")
    inc = sum(e.amount for e in entries if e.kind == "income")
    lines.append("")
    if exp:
        lines.append(f"{t('total', lang)}: <b>−{money(exp, lang)}</b>")
    if inc:
        lines.append(f"{t('total', lang)}: <b>+{money(inc, lang)}</b>")
    return "\n".join(lines)


async def custom_categories(uid: int):
    return [(c.kind, c.name) for c in await svc.categories(uid) if not c.key]


async def _save_and_reply(m: Message, status: Message, user, items, source: str, text: str | None = None,
                          note: str = ""):
    transcript = getattr(items, "transcript", "") if source == "voice" else ""
    if transcript:  # "отложил 100к на айфон" / "дал в долг Азизу 50к" said by voice: same as typed
        from . import goal_bot

        class _Said:
            def __init__(self, text):
                self.text = text

            async def answer(self, text, reply_markup=None):
                await status.edit_text(f"🎤 <i>{html.escape(transcript)}</i>\n\n" + text, reply_markup=reply_markup)
        try:
            if await goal_bot.handle(_Said(transcript), user):
                return
        except Exception:
            log.exception("goal/debt phrase from voice failed")
    if not items:
        heard = f"🎤 <i>{html.escape(transcript)}</i>\n\n" if transcript else ""
        await status.edit_text(heard + t("not_understood", user.lang) + note,
                               reply_markup=pro_keyboard(user.lang, user.id) if note else None)
        return
    try:
        entries = await svc.save_parsed(user.id, items, source, text or transcript or None)
    except RateError:
        await status.edit_text(t("rate_error", user.lang))
        return
    await status.edit_text(await entries_text(user.id, entries, user.lang, transcript) + note,
                           reply_markup=entry_keyboard(entries, user.lang))
    from . import streaks, budget_alerts
    await streaks.after_save(m._bot, user)
    await budget_alerts.check(m._bot, user, entries)
    if source == "text":
        from . import quick
        await quick.maybe_refresh(m, user)


# ---------- commands ----------

async def cmd_start(m: Message):
    u = m.from_user
    user, created = await svc.get_or_create_user(u.id, u.first_name or "", u.username, u.language_code)
    arg = (m.text or "").split(maxsplit=1)[1] if len((m.text or "").split()) > 1 else ""
    ref_id = None
    if created and arg.startswith("ref_") and arg[4:].isdigit() and int(arg[4:]) != u.id:
        ref_id = int(arg[4:])
        await svc.set_user(u.id, referred_by=ref_id)
    if arg.startswith("fam_"):  # invite to a shared budget
        from . import family
        status, owner = await family.check_join(user, arg[4:])
        if status == "ok":
            await m.answer(family.tx("fam_join_q", user.lang, name=html.escape(family.name_of(owner))),
                           reply_markup=inline([[(family.tx("fam_join_btn", user.lang), f"fam:y:{arg[4:]}", "success"),
                                                 (family.tx("fam_no_btn", user.lang), "fam:n:")]]))
        else:
            await m.answer(family.tx(status, user.lang, n=family.MAX_MEMBERS))
        return
    if created:  # first the language, then the welcome in that language (cb_lang)
        await m.answer("🇺🇿 Tilni tanlang\n🇷🇺 Выберите язык", reply_markup=lang_keyboard())
        return
    from . import quick
    kb, _ = await quick.for_user(await _user(m))
    await m.answer(t("welcome", user.lang, name=u.first_name or ""), reply_markup=kb)


async def cb_family(c: CallbackQuery):
    from . import family
    u = c.from_user
    user, _ = await svc.get_or_create_user(u.id, u.first_name or "", u.username, u.language_code)
    _, action, token = (c.data.split(":", 2) + ["", ""])[:3]
    if action != "y":
        await c.message.edit_text(family.tx("fam_no", user.lang))
        await c.answer()
        return
    status, owner = await family.join(user, token, c._bot)
    if status == "ok":
        await c.message.edit_text(family.tx("fam_joined", user.lang, name=html.escape(family.name_of(owner))),
                                  reply_markup=inline([[(t("open_app", user.lang), open_app_action(user.id))]]))
    else:
        await c.message.edit_text(family.tx(status, user.lang, n=family.MAX_MEMBERS))
    await c.answer()


async def cmd_resetpin(m: Message):
    user = await _user(m)
    await svc.set_user(svc.real_of(user).id, pin_hash=None, bio_hash=None)
    await m.answer(t("pin_reset", user.lang))


async def cmd_lang(m: Message):
    user = await _user(m)
    await m.answer(t("choose_lang", user.lang), reply_markup=lang_keyboard())


async def cb_lang(c: CallbackQuery):
    lang = c.data.split(":")[1]
    await _user(c)
    await svc.set_user(c.from_user.id, lang=lang)
    await c.message.edit_text(t("lang_set", lang))
    await c.message.answer(t("welcome", lang, name=c.from_user.first_name or ""), reply_markup=main_keyboard(lang, c.from_user.id))
    await c.answer()


async def cmd_quick(m: Message):
    from . import quick
    await quick.cmd_quick(m, await _user(m))


async def cmd_help(m: Message):
    user = await _user(m)
    from . import quick
    kb, _ = await quick.for_user(user)
    await m.answer(t("help", user.lang), reply_markup=kb)
    rows = [[(t("btn_tutorial", user.lang), "vid:" + user.lang)], [(t("support_btn", user.lang), "sup:start")]]
    if settings.webapp_url:
        rows.insert(1, [(t("open_app", user.lang), open_app_action(user.id))])
    await m.answer(t("help_app", user.lang), reply_markup=inline(rows))


TUTORIAL_IDS: dict[str, str] = {}  # lang -> Telegram file_id after the first upload


async def cb_tutorial(c: CallbackQuery):
    """Short screen recording of the app (webapp/tutorial_<lang>.mp4), sent by URL once, then by file_id."""
    user = await _user(c)
    lang = user.lang if user.lang in ("uz", "ru") else "uz"
    await c.answer()
    from pathlib import Path
    f = Path(__file__).resolve().parent.parent / "webapp" / f"tutorial_{lang}.mp4"
    # Telegram caches files fetched by URL: a version tag makes it fetch a new video after an update
    ver = f"{f.stat().st_size}-{int(f.stat().st_mtime)}" if f.exists() else "0"
    key = f"{lang}:{ver}"
    video = TUTORIAL_IDS.get(key) or (f"{settings.webapp_url}/static/tutorial_{lang}.mp4?v={ver}" if settings.webapp_url else None)
    if not video:
        return
    try:
        res = await c._bot.call("sendVideo", chat_id=svc.real_of(user).id, video=video, supports_streaming=True,
                                caption=t("btn_tutorial", lang), width=720, height=1404)
        if isinstance(res, dict) and res.get("video"):
            TUTORIAL_IDS[key] = res["video"]["file_id"]
    except Exception as e:
        log.info("tutorial video failed: %s", e)


# ---------- support ----------

SUPPORT_WAIT: dict[int, float] = {}  # user id -> time they pressed "Support"; their next message goes to the admins
SUPPORT_TTL = 15 * 60


async def start_support(bot: Bot, user) -> None:
    uid = svc.real_of(user).id  # the person, not the shared budget they write into
    if not admin.sup_chat():
        await bot.send_message(uid, t("support_off", user.lang))
        return
    import time
    SUPPORT_WAIT[uid] = time.time()
    await bot.send_message(uid, t("support_ask", user.lang),
                           reply_markup={"force_reply": True, "input_field_placeholder": "✍️"})


async def cmd_support(m: Message):
    await start_support(m._bot, await _user(m))


async def cb_support(c: CallbackQuery):
    await c.answer()
    user = await _user(c)
    if c.data == "sup:human":  # the assistant's answer did not help: hand the question to a person
        from . import support
        uid = svc.real_of(user).id
        q = await support.pending_question(uid)
        if not q or not admin.sup_chat():
            await start_support(c._bot, user)
            return
        try:
            await admin.send_support(c._bot, support.ticket_head(svc.real_of(user), q, "🤖→👤 после ответа ассистента"))
        except Exception as e:
            log.warning("support to admin failed: %s", e)
        try:
            await c.message.edit_reply_markup(None)
        except Exception:
            pass
        await c.message.answer(t("support_sent", user.lang))
        return
    await start_support(c._bot, user)


def _waiting_support(uid: int) -> bool:
    import time
    started = SUPPORT_WAIT.get(uid)
    return bool(started and time.time() - started < SUPPORT_TTL)


async def on_support_message(m: Message, user) -> None:
    SUPPORT_WAIT.pop(svc.real_of(user).id, None)
    from . import support
    text = m.text or m.caption or ""
    if m.text and not (m.photo or m.document or m.voice):  # plain question: the assistant tries first
        ans = await support.try_ai(svc.real_of(user).id, m.text, user.lang)
        if ans:
            await m.answer(t("support_ai", user.lang, text=html.escape(ans)),
                           reply_markup=inline([[(t("support_human_btn", user.lang), "sup:human")]]))
            return
    head = support.ticket_head(svc.real_of(user), text)
    await support.save(svc.real_of(user).id, text or "📎", False)
    try:
        if not (m.text and not (m.photo or m.document or m.voice)):
            await m._bot.call("copyMessage", chat_id=admin.sup_chat(), from_chat_id=m.chat_id, message_id=m.message_id)
        await admin.send_support(m._bot, head)
    except Exception as e:
        log.warning("support to admin failed: %s", e)
    await m.answer(t("support_sent", user.lang))


async def on_admin_reply(bot: Bot, raw: dict) -> bool:
    """A reply in the admin group to a support ticket goes back to the user."""
    import re
    rep = raw.get("reply_to_message") or {}
    if not (rep.get("from") or {}).get("is_bot"):
        return False
    m = re.search(r"🆔 (\d+)", rep.get("text") or "")
    if not m or "Обращение в поддержку" not in (rep.get("text") or ""):
        return False
    uid = int(m.group(1))
    user = await svc.get_user(uid)
    lang = user.lang if user else "ru"
    text = raw.get("text") or raw.get("caption") or ""
    from . import support
    await support.save(uid, text or "📎", True)
    try:
        if raw.get("text"):
            await bot.send_message(uid, t("support_reply", lang, text=html.escape(text)))
        else:  # photo / file / voice answer
            await bot.send_message(uid, t("support_reply", lang, text=html.escape(text) if text else "📎"))
            await bot.call("copyMessage", chat_id=uid, from_chat_id=raw["chat"]["id"], message_id=raw["message_id"])
        await bot.send_message(raw["chat"]["id"], "✅ Ответ отправлен пользователю.")
    except Exception as e:
        await bot.send_message(raw["chat"]["id"], f"⚠️ Не удалось отправить: {html.escape(str(e))}")
    return True


async def cmd_today(m: Message):
    user = await _user(m)
    await m.answer(await svc.report_text(user.id, user.lang, "day"))


async def cmd_week(m: Message):
    user = await _user(m)
    await m.answer(await svc.report_text(user.id, user.lang, "week"))


async def cmd_month(m: Message):
    user = await _user(m)
    await m.answer(await svc.report_text(user.id, user.lang, "month"))


async def cmd_balance(m: Message):
    user = await _user(m)
    bal = await svc.balance(user.id)
    accs = await svc.accounts(user.id)
    lines = [t("balance", user.lang, amount=money(sum(bal.values()), user.lang)), ""]
    for a in accs:
        lines.append(f"{'💵' if a.kind == 'cash' else '💳'} {svc.account_label(a, user.lang)}: {money(bal.get(a.id, 0), user.lang)}")
    await m.answer("\n".join(lines))


async def cmd_aicheck(m: Message):
    await _user(m)
    status = await m.answer("⏳")
    await status.edit_text("🤖 Gemini: " + html.escape(await ai_check()))


async def cmd_undo(m: Message):
    user = await _user(m)
    batch = await svc.last_batch(user.id)
    if not batch:
        await m.answer(t("nothing_to_undo", user.lang))
        return
    await svc.delete_entries(user.id, [e.id for e in batch])
    total = sum(e.amount for e in batch)
    await m.answer(f"{t('deleted', user.lang)}: {len(batch)} · {money(total, user.lang)}")


# ---------- entry callbacks ----------

async def cb_delete(c: CallbackQuery):
    user = await _user(c)
    eid = int(c.data.split(":")[1])
    await svc.delete_entries(user.id, [eid])
    await c.message.edit_text(html.escape(c.message.text or "") + f"\n\n<b>{t('deleted', user.lang)}</b>")
    await c.answer(t("deleted", user.lang))


async def cb_delete_batch(c: CallbackQuery):
    user = await _user(c)
    batch = c.data.split(":")[1]
    from sqlalchemy import select
    from .db import Session
    async with Session() as s:
        ids = list((await s.scalars(select(Entry.id).where(Entry.user_id == user.id, Entry.batch == batch))).all())
    await svc.delete_entries(user.id, ids)
    await c.message.edit_text(html.escape(c.message.text or "") + f"\n\n<b>{t('deleted', user.lang)}</b>")
    await c.answer(t("deleted", user.lang))


async def cb_category_menu(c: CallbackQuery):
    user = await _user(c)
    eid = int(c.data.split(":")[1])
    e = await svc.get_entry(user.id, eid)
    if not e:
        await c.answer()
        return
    cats = await svc.categories(user.id, e.kind)
    buttons = [(f"{x.icon} {category_name(x, user.lang)}", f"setcat:{eid}:{x.id}") for x in cats]
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)] + [[back_button(user.lang, e.batch)]]
    await c.message.edit_reply_markup(reply_markup=inline(rows))
    await c.answer(t("choose_category", user.lang))


async def cb_set_category(c: CallbackQuery):
    user = await _user(c)
    _, eid, cid = c.data.split(":")
    e = await svc.update_entry(user.id, int(eid), category_id=int(cid), subcategory_id=None)
    if e:
        await c.message.edit_text(await entries_text(user.id, [e], user.lang), reply_markup=entry_keyboard([e], user.lang))
    await c.answer(t("category_changed", user.lang))


async def cb_account_menu(c: CallbackQuery):
    user = await _user(c)
    eid = int(c.data.split(":")[1])
    accs = await svc.accounts(user.id)
    rows = [[(("💵 " if a.kind == "cash" else "💳 ") + svc.account_label(a, user.lang), f"setacc:{eid}:{a.id}")]
            for a in accs]
    e = await svc.get_entry(user.id, eid)
    if e:
        rows.append([back_button(user.lang, e.batch)])
    await c.message.edit_reply_markup(reply_markup=inline(rows))
    await c.answer(t("choose_account", user.lang))


async def cb_set_account(c: CallbackQuery):
    user = await _user(c)
    _, eid, aid = c.data.split(":")
    e = await svc.update_entry(user.id, int(eid), account_id=int(aid))
    if e:
        await c.message.edit_text(await entries_text(user.id, [e], user.lang), reply_markup=entry_keyboard([e], user.lang))
    await c.answer("✅")


def back_button(lang: str, batch: str | None) -> tuple:
    return ("‹ " + ("Назад" if lang == "ru" else "Orqaga"), f"back:{batch}")


async def cb_back(c: CallbackQuery):
    """‹ Назад from the category / card list: the record's own buttons again."""
    user = await _user(c)
    entries = await _batch_entries(user.id, c.data.split(":", 1)[1])
    if entries:
        await c.message.edit_reply_markup(reply_markup=entry_keyboard(entries, user.lang))
    await c.answer()


async def _batch_entries(uid: int, batch: str) -> list[Entry]:
    from sqlalchemy import select
    from .db import Session
    async with Session() as s:
        return list((await s.scalars(select(Entry).where(Entry.user_id == uid, Entry.batch == batch,
                                                         Entry.deleted_at.is_(None)).order_by(Entry.id))).all())


async def cb_pay(c: CallbackQuery):
    """💵 / 💳 buttons: set the payment method for every entry of the message.

    pay:<batch>:cash|card, or pay:<batch>:<account id>. With several cards, 💳 first shows the list of cards."""
    user = await _user(c)
    _, batch, target = c.data.split(":")
    accs = await svc.accounts(user.id)
    if target == "card":
        cards = [a for a in accs if a.kind == "card"]
        if len(cards) > 1:
            rows = [[(f"💳 {svc.account_label(a, user.lang)}" + (" ⭐" if a.is_default else ""), f"pay:{batch}:{a.id}")]
                    for a in cards]
            rows.append([back_button(user.lang, batch)])
            await c.message.edit_reply_markup(reply_markup=inline(rows))
            await c.answer(t("choose_account", user.lang))
            return
        acc = cards[0] if cards else None
    elif target == "cash":
        acc = next((a for a in accs if a.kind == "cash"), None)
    else:
        acc = next((a for a in accs if str(a.id) == target), None)
    entries = await _batch_entries(user.id, batch)
    if not acc or not entries:
        await c.answer()
        return
    from sqlalchemy import update
    from .db import Session
    async with Session() as s:  # one query for the whole message instead of one per record
        await s.execute(update(Entry).where(Entry.user_id == user.id, Entry.batch == batch, Entry.deleted_at.is_(None))
                        .values(account_id=acc.id))
        await s.commit()
    for e in entries:
        e.account_id = acc.id
    first = (c.message.text or "").split("\n", 1)[0]
    transcript = first[1:].strip() if first.startswith("🎤") else ""
    await c.message.edit_text(await entries_text(user.id, entries, user.lang, transcript),
                              reply_markup=entry_keyboard(entries, user.lang))
    await c.answer("✅ " + svc.account_label(acc, user.lang))


# ---------- free-form input ----------

async def cmd_ask(m: Message):
    user = await _user(m)
    q = (m.text or "").split(maxsplit=1)[1].strip() if len((m.text or "").split(maxsplit=1)) > 1 else ""
    if not q:
        await m.answer(t("adv_ask_hint", user.lang))
        return
    await _advisor_answer(m, user, q)


async def _advisor_answer(m: Message, user, q: str):
    from . import advisor
    if not pro.is_pro(user):
        await m.answer(t("adv_pro", user.lang), reply_markup=pro_keyboard(user.lang, user.id, trial=pro.trial_available(user)))
        return
    status = await m.answer(t("adv_thinking", user.lang))
    try:
        text = await advisor.ask(user.id, user.lang, q)
    except AIError:
        text = ""
    await status.edit_text(text or t("adv_fail", user.lang), reply_markup=advisor_keyboard(user.lang, user.id))


async def cmd_advice(m: Message):
    from . import advisor
    user = await _user(m)
    if not pro.is_pro(user):
        await m.answer(t("adv_pro", user.lang), reply_markup=pro_keyboard(user.lang, user.id, trial=pro.trial_available(user)))
        return
    status = await m.answer(t("adv_thinking", user.lang))
    text = await advisor.digest(user.id, user.lang)
    await status.edit_text(text or t("adv_empty", user.lang), reply_markup=advisor_keyboard(user.lang, user.id))


def _is_question(text: str) -> bool:
    """"сколько я потратил на такси?" is a question for the advisor; "обед 45к?" is still an entry."""
    from .ai import _AMOUNT_RE
    low = text.strip().lower()
    if _AMOUNT_RE.search(low) and not re.search(r"\b(20\d\d)\b", low):
        return False
    return low.endswith("?") or bool(re.match(r"(сколько|на что|на чём|на чем|где|когда|почему|как|какие|какая|какой|qancha|nimaga|qachon|qayer|nega|qanday)\b", low))


async def on_text(m: Message):
    user = await _user(m)
    from . import reply_edit, first_entry
    try:
        if await first_entry.handle(m, user):  # the amount after a tap on the first-record invitation
            return
    except Exception:
        log.exception("first entry failed")
    try:
        if await reply_edit.handle(m, user):  # a reply to "✅ saved": "45к", "кафе", "наличными", "удали"
            return
    except Exception:
        log.exception("reply edit failed")
    from . import smalltalk
    small = smalltalk.reply(m.text or "", user.lang)  # "привет", "как дела?", "rahmat", jokes, weather...
    if small:
        await m.answer(small)
        return
    if _is_question(m.text or ""):
        await _advisor_answer(m, user, m.text)
        return
    from . import goal_bot
    try:
        if await goal_bot.handle(m, user):
            return
    except Exception:
        log.exception("goal/debt phrase failed")
    status = await m.answer(t("thinking", user.lang))
    use_ai = await pro.consume(user.id, "ai")
    items = await parse_text(m.text, svc.local_today(), await custom_categories(user.id), user.lang, user.currency or "UZS",
                             use_ai=use_ai)
    note = "" if use_ai else t("limit_ai", user.lang, limit=settings.free_ai_daily)
    await _save_and_reply(m, status, user, items, "text", m.text, note)


async def _media_allowed(m: Message, user) -> bool:
    if await pro.consume(user.id, "media"):
        return True
    await m.answer(t("limit_media", user.lang, used=settings.free_media_daily, limit=settings.free_media_daily),
                   reply_markup=pro_keyboard(user.lang, user.id))
    return False


async def on_voice(m: Message):
    user = await _user(m)
    media = m.voice or m.audio or m.video_note
    if media.file_size and media.file_size > MAX_FILE:
        await m.answer(t("photo_too_big", user.lang))
        return
    if not await _media_allowed(m, user):
        return
    status = await m.answer(t("thinking", user.lang))
    mime = "video/mp4" if m.video_note else (getattr(media, "mime_type", None) or "audio/ogg")
    try:
        items = await parse_media(await m._bot.download(media.file_id), mime, svc.local_today(),
                                  await custom_categories(user.id), "voice", user.lang, user.currency or "UZS")
    except AIError as e:
        await pro.refund(user.id, "media")
        await status.edit_text(t("ai_error", user.lang, reason=html.escape(str(e))))
        return
    await _save_and_reply(m, status, user, items, "voice")


async def on_photo(m: Message):
    user = await _user(m)
    reply = m._d.get("reply_to_message")
    if reply and m.photo:
        pay = await pro.payment_for_reply(svc.real_of(user).id, reply.get("message_id"))
        if pay:
            await on_payment_proof(m, user, pay)
            return
    if m.photo:
        file_id, mime = m.photo[-1].file_id, "image/jpeg"
    else:
        if m.document.file_size and m.document.file_size > MAX_FILE:
            await m.answer(t("photo_too_big", user.lang))
            return
        file_id, mime = m.document.file_id, m.document.mime_type
    if not await _media_allowed(m, user):
        return
    status = await m.answer(t("thinking", user.lang))
    try:
        items = await parse_media(await m._bot.download(file_id), mime, svc.local_today(),
                                  await custom_categories(user.id), "photo", user.lang, user.currency or "UZS")
    except AIError as e:
        await pro.refund(user.id, "media")
        await status.edit_text(t("ai_error", user.lang, reason=html.escape(str(e))))
        return
    # A caption like "kartadan" or "kecha" refines the receipt.
    if m.caption:
        extra = await parse_text(m.caption + " 1", svc.local_today())
        if extra:
            for it in items:
                it.account = it.account or extra[0].account
                it.when = it.when or extra[0].when
    await _save_and_reply(m, status, user, items, "photo", m.caption)


# ---------- scheduled reports ----------

async def _once(key: str, value: str) -> bool:
    from .support import once
    return await once(key, value)


async def report_loop(bot: Bot):
    """Daily report at each user's own time (Profile → report time), weekly report on Sundays."""
    sent: dict[int, str] = {}  # user id -> date of the last report
    reminded_debts = pro_checked = rec_checked = adv_sent = first_checked = ""
    while True:
        now = svc.local_now()
        today = now.date().isoformat()
        minutes_now = now.hour * 60 + now.minute
        for user in await svc.all_users():
            if not (user.daily_report or user.weekly_report or user.reminders) or sent.get(user.id) == today:
                continue
            try:
                hh, mm = map(int, (user.report_time or settings.daily_report_time).split(":"))
            except ValueError:
                hh, mm = 21, 0
            # Send within 30 minutes after the chosen time (also covers a restart right after it).
            if not (0 <= minutes_now - (hh * 60 + mm) < 30):
                continue
            sent[user.id] = today
            if not await _once(f"rep:{user.id}", today):
                continue
            try:
                if user.daily_report and await svc.today_spent(svc.data_uid(user)):
                    await bot.send_message(user.id, await svc.report_text(svc.data_uid(user), user.lang, "day"))
                if user.reminders:
                    # Evening nudge: this person wrote nothing today, but was active in the last two weeks.
                    from . import streaks
                    st = await streaks.info(user.id, svc.data_uid(user))
                    if not st["today"] and st["last"] and (now.date() - st["last"]).days <= 14:
                        await bot.send_message(user.id, reminder_text(user.lang, now.date()) + streaks.keep_line(st["days"], user.lang),
                                               reminder_keyboard(user.lang, user.id))
                if user.weekly_report and now.weekday() == 6:
                    await bot.send_message(user.id, await svc.report_text(svc.data_uid(user), user.lang, "week"))
            except Exception as e:  # blocked bot, deleted account...
                log.info("report to %s failed: %s", user.id, e)
            await asyncio.sleep(0.05)
        # Each job runs once a day; the date is also kept in the database, so a restart does not repeat it.
        if now.weekday() == 0 and now.hour >= 10 and adv_sent != today:  # Monday: weekly review for Pro users
            adv_sent = today
            if await _once("loop:advisor", today):
                try:
                    from . import advisor
                    await advisor.weekly(bot)
                except Exception:
                    log.exception("weekly advisor failed")
        if now.hour >= 9 and first_checked != today:  # new people with no records yet: invite to the first one
            first_checked = today
            if await _once("loop:first", today):
                try:
                    from . import first_entry
                    await first_entry.run(bot)
                except Exception:
                    log.exception("first-entry invites failed")
        if now.hour >= 9 and rec_checked != today:  # regular payments: record today's, remind about tomorrow's
            rec_checked = today
            if await _once("loop:recurring", today):
                try:
                    from . import recurring
                    await recurring.run(bot)
                except Exception:
                    log.exception("recurring failed")
        if 10 <= now.hour < 21 and pro_checked != now.strftime("%Y-%m-%d %H"):  # Pro ends tomorrow / has ended
            pro_checked = now.strftime("%Y-%m-%d %H")
            try:
                await pro.pro_notices(bot)
            except Exception:
                log.exception("pro notices failed")
        if now.hour == 10 and reminded_debts != today:  # debts due tomorrow / today, once a day at 10:00
            reminded_debts = today
            if await _once("loop:debts", today):
                try:
                    from . import goals
                    await goals.remind_debts(bot)
                except Exception:
                    log.exception("debt reminders failed")
        await asyncio.sleep(30)


def create_bot() -> Bot:
    return Bot(settings.bot_token)


async def setup_bot(bot: Bot):
    global BOT_USERNAME_ANY
    await emoji.load()
    me = await bot.call("getMe")
    if isinstance(me, dict):
        BOT_USERNAME_ANY = me.get("username")
    cmds = [("start", "Boshlash / Начать"), ("today", "Bugun / Сегодня"), ("week", "Hafta / Неделя"),
            ("month", "Oy / Месяц"), ("balance", "Balans / Баланс"), ("undo", "Bekor qilish / Отменить"),
            ("ask", "AI'dan so'rash / Спросить ИИ"), ("advice", "Haftalik tahlil / Разбор недели"),
            ("quick", "Tez xarajatlar / Частые траты"), ("lang", "Til / Язык"), ("pro", "Pro"), ("support", "Yordam xizmati / Поддержка"), ("aicheck", "AI tekshiruvi / Проверка AI"), ("help", "Yordam / Помощь")]
    await bot.call("setMyCommands", commands=[{"command": c, "description": d} for c, d in cmds])
    if settings.webapp_url:
        await bot.call("setChatMenuButton", menu_button={"type": "web_app", "text": "Hisobot",
                                                         "web_app": {"url": settings.webapp_url}})


async def on_group_message(bot: Bot, raw: dict):
    """In groups the bot only helps set up the admin chat: it tells the group id, and /stats works in the admin group."""
    chat_id = raw["chat"]["id"]
    if admin.CHAT and raw.get("migrate_from_chat_id") in (admin.CHAT, settings.admin_chat_id):
        await admin.moved(chat_id)  # the admin group became a supergroup and got a new id
        await bot.send_message(chat_id, "🆔 Группа сменила ID. Обновите строку в .env:\n<code>ADMIN_CHAT_ID=%s</code>" % chat_id)
        return
    if admin.SUP and raw.get("migrate_from_chat_id") in (admin.SUP, admin.SUPPORT_CHAT_ID):
        await admin.sup_moved(chat_id)
        await bot.send_message(chat_id, "🆔 Группа поддержки сменила ID. Обновите строку в .env:\n<code>SUPPORT_CHAT_ID=%s</code>" % chat_id)
        return
    if raw.get("migrate_to_chat_id"):
        return
    if admin.SUP and chat_id == admin.SUP and chat_id != admin.CHAT:
        # the support group: only replies to tickets, and /id
        text = (raw.get("text") or "").strip()
        if raw.get("reply_to_message") and not text.startswith("/"):
            await on_admin_reply(bot, raw)
        elif text.startswith(("/id", "/chatid", "/start")):
            await bot.send_message(chat_id, "✅ Эта группа подключена для поддержки: сюда приходят обращения, "
                                            "ответьте на обращение (Reply), и ответ уйдёт человеку.")
        return
    frm = raw.get("from") or {}
    if admin.CHAT and chat_id != admin.CHAT and pro.is_owner(frm.get("id") or 0, frm.get("username")):
        # The owner writes from a group the bot does not know yet (for example the admin group got a new id
        # after becoming a supergroup): stay and tell the id instead of leaving.
        if (raw.get("text") or "").startswith(("/chatid", "/id", "/start")) or raw.get("new_chat_members"):
            await bot.send_message(chat_id, "🆔 ID этой группы: <code>%s</code>\nЧтобы сделать её админ-группой, поставьте в .env:\n<code>ADMIN_CHAT_ID=%s</code>\n"
                                            "Чтобы сюда приходили обращения в поддержку:\n<code>SUPPORT_CHAT_ID=%s</code>\nи нажмите Restart." % (chat_id, chat_id, chat_id))
        return
    if admin.CHAT and chat_id != admin.CHAT:
        # The bot works in one group only: the admin group. Any other group it leaves at once.
        try:
            await bot.call("leaveChat", chat_id=chat_id)
        except Exception as e:
            log.info("leaveChat %s failed: %s", chat_id, e)
        return
    text = (raw.get("text") or "").strip()
    if chat_id == admin.CHAT and raw.get("reply_to_message") and not text.startswith("/"):
        if await on_admin_reply(bot, raw):
            return
    cmd = text[1:].split()[0].split("@")[0].lower() if text.startswith("/") else ""
    me = BOT_USERNAME_ANY or ""
    added = any((u.get("username") or "").lower() == me.lower() for u in raw.get("new_chat_members") or []) if me else False
    if added or raw.get("group_chat_created") or cmd in ("chatid", "id") or (cmd == "stats" and chat_id != admin.CHAT):
        if chat_id == admin.CHAT:
            await bot.send_message(chat_id, "✅ Эта группа подключена для уведомлений. В других группах бот работать не будет.")
        else:
            await bot.send_message(chat_id, "🆔 ID этой группы:\n<code>ADMIN_CHAT_ID=%s</code>\n\n"
                                            "Скопируйте эту строку в файл .env на сервере и перезапустите бота." % chat_id)
    elif cmd and chat_id == admin.CHAT:
        arg = text.split(maxsplit=1)[1].strip() if len(text.split(maxsplit=1)) > 1 else ""
        if cmd == "panel":  # owner web panel: a private login link to the person who asked
            from . import panel, pro
            who = raw.get("from") or {}
            if not panel.is_panel_owner(who.get("id", 0), who.get("username")):
                await admin.send(bot, "⛔ Панель доступна только владельцу бота (OWNER_IDS в .env).\n"
                                      f"Ваш ID: <code>{who.get('id')}</code>")
            elif not settings.webapp_url:
                await admin.send(bot, "Для панели нужен WEBAPP_URL в .env.")
            else:
                try:
                    await bot.send_message(who["id"], "🖥 <b>Панель управления</b>\n\nОткройте ссылку на компьютере. "
                                                      "Она действует 12 часов, никому её не пересылайте.\n\n" + panel.link(who["id"]))
                    await admin.send(bot, "🖥 Ссылку на панель отправил вам в личные сообщения.")
                except Exception:
                    await admin.send(bot, "Не смог написать вам в личку. Откройте бота, нажмите /start и повторите /panel.")
            return
        await admin.handle_command(bot, cmd, arg)


# ---------- Pro ----------

async def cmd_pro(m: Message):
    user = await _user(m)
    ru = user.lang == "ru"
    prices = "\n".join(f"• {t('plan_' + p['id'], user.lang)} — {money(p['uzs'], user.lang)}"
                       + (f" ({money(p['per_month'], user.lang)} / {'мес' if ru else 'oy'}, −{p['save']}%)" if p["save"] else "")
                       for p in pro.plans())
    lim = pro.limits()
    extra = (f", {lim['accounts']} {'счёта' if ru else 'ta hisob'}" if lim["accounts"] else "") + \
            (f", {lim['goals']} {'цель' if ru else 'ta maqsad'}" if lim["goals"] else "")
    text = t("pro_info", user.lang, ai=settings.free_ai_daily, media=settings.free_media_daily, prices=prices, limits=extra)
    if settings.pay_stars:
        text += "\n\n⭐ " + ("Можно оплатить и через Telegram Stars." if user.lang == "ru" else "Telegram Stars orqali ham to'lash mumkin.")
    if pro.is_owner(svc.real_of(user).id, user.username):
        text = t("pro_owner", user.lang) + "\n\n" + text
    elif pro.is_pro(user):
        text = t("pro_active", user.lang, until=pro.until_text(user.pro_until)) + "\n\n" + text
    await m.answer(text, reply_markup=pro_keyboard(user.lang, user.id, trial=pro.trial_available(user)))


async def cb_recurring(c: CallbackQuery):
    """"✅ Да, записать" under a manual regular payment."""
    from datetime import date
    from . import recurring
    user = await _user(c)
    _, rid, day = c.data.split(":")
    r = await recurring.get(user.id, int(rid))
    await c.answer()
    if not r:
        return
    e = await recurring.record(r, date.fromisoformat(day))
    await c.message.edit_text(t("rec_done", user.lang) + " · " + html.escape(c.message.text or ""), reply_markup=entry_keyboard([e], user.lang))


async def cb_trial(c: CallbackQuery):
    user = await _user(c)
    until = await pro.start_trial(svc.real_of(user).id)
    if until:
        await svc.set_user(svc.real_of(user).id, pro_notice="gift")
    await c.answer()
    await c.message.answer(t("trial_started", user.lang, until=pro.until_text(until)) if until else t("trial_used", user.lang))


async def send_card_request(bot: Bot, user, pay) -> None:
    """Bot message with the card number or payment link; the payer answers it with a screenshot of the payment."""
    link = pro.pay_link(pay.plan, pay.amount)
    uid = svc.real_of(user).id
    if link:
        click = pro.is_click(link)
        ussd = pro.click_ussd(link, pay.amount)
        await bot.send_message(uid, t("pay_link_click" if click else "pay_link", user.lang, plan=t("plan_" + pay.plan, user.lang),
                                          amount=money(pay.amount, user.lang))
                               + (t("pay_ussd", user.lang, code=html.escape(ussd)) if ussd else ""),
                               reply_markup={"inline_keyboard": [[{"text": t("pay_btn_click" if click else "pay_btn", user.lang,
                                                                              amount=money(pay.amount, user.lang)), "url": link}]]})
        msg = await bot.send_message(uid, t("pay_link_proof", user.lang),
                                     reply_markup={"force_reply": True, "input_field_placeholder": "📎 скриншот / skrinshot"})
        await pro.update_payment(pay.id, prompt_msg_id=msg.message_id)
        return
    holder = f"\n{html.escape(settings.pay_card_name)}" if settings.pay_card_name else ""
    msg = await bot.send_message(uid, t("pay_card", user.lang, plan=t("plan_" + pay.plan, user.lang),
                                            amount=money(pay.amount, user.lang), card=html.escape(settings.pay_card),
                                            holder=holder),
                                 reply_markup={"force_reply": True, "input_field_placeholder": "📎 скриншот / skrinshot"})
    await pro.update_payment(pay.id, prompt_msg_id=msg.message_id)


async def on_payment_proof(m: Message, user, pay):
    await pro.update_payment(pay.id, status="proof")
    await m.answer(t("pay_proof_got", user.lang))
    if not admin.CHAT:
        log.warning("payment %s has a receipt but ADMIN_CHAT_ID is not set", pay.id)
        return
    who = admin._who(user.first_name, user.username, user.id)
    try:
        await m._bot.call("copyMessage", chat_id=admin.CHAT, from_chat_id=m.chat_id, message_id=m.message_id)
        await m._bot.send_message(
            admin.CHAT, f"💳 <b>Оплата Pro переводом</b>\n\n👤 {who}\n🆔 <code>{user.id}</code>\n"
                        f"📦 {t('plan_' + pay.plan, 'ru')} — {money(pay.amount, 'ru')}\n\nПроверьте поступление на карту.",
            reply_markup=inline([[("✅ Подтвердить", f"pp:ok:{pay.id}"), ("✖️ Отклонить", f"pp:no:{pay.id}")]]))
    except Exception as e:
        log.warning("payment proof to admin failed: %s", e)


async def cb_payment_review(c: CallbackQuery):
    if c.message.chat_id != admin.CHAT:
        await c.answer()
        return
    _, action, pid = (c.data.split(":") + ["", ""])[:3]
    pay = await pro.get_payment(int(pid)) if pid.isdigit() else None
    if not pay or pay.status in ("paid", "rejected"):
        await c.answer("Уже обработано")
        return
    user = await svc.get_user(pay.user_id)
    lang = user.lang if user else "ru"
    by = html.escape(c.from_user.first_name or "")
    if action == "ok":
        until = await pro.complete(pay.id)
        await c.message.edit_text(html.escape(c.message.text or "") + f"\n\n✅ Подтверждено ({by}). Pro до {pro.until_text(until)}.")
        try:
            await c._bot.send_message(pay.user_id, t("pay_ok", lang, until=pro.until_text(until)))
        except Exception:
            pass
    else:
        await pro.update_payment(pay.id, status="rejected")
        await c.message.edit_text(html.escape(c.message.text or "") + f"\n\n✖️ Отклонено ({by}).")
        try:
            await c._bot.send_message(pay.user_id, t("pay_rejected", lang))
        except Exception:
            pass
    await c.answer()


async def on_pre_checkout(bot: Bot, q: dict):
    payload = q.get("invoice_payload", "")
    ok = payload.startswith("pro:") and q.get("currency") == "XTR"
    pay = await pro.get_payment(int(payload.split(":")[1])) if ok and payload.split(":")[1].isdigit() else None
    ok = bool(pay and pay.status == "pending" and pay.user_id == q["from"]["id"] and pay.amount == q.get("total_amount"))
    await bot.call("answerPreCheckoutQuery", pre_checkout_query_id=q["id"], ok=ok,
                   error_message=None if ok else "Payment expired, please try again")


async def on_successful_payment(m: Message):
    sp = m._d["successful_payment"]
    payload = sp.get("invoice_payload", "")
    user = await _user(m)
    if not payload.startswith("pro:"):
        return
    pay_id = int(payload.split(":")[1])
    until = await pro.complete(pay_id, sp.get("telegram_payment_charge_id"))
    if until:
        await m.answer(t("pay_ok", user.lang, until=pro.until_text(until)))
        if admin.CHAT:
            pay = await pro.get_payment(pay_id)
            try:
                await admin.send(m._bot, f"⭐ <b>Оплата Pro через Stars</b>\n\n👤 {admin._who(user.first_name, user.username, user.id)}\n"
                                         f"📦 {t('plan_' + pay.plan, 'ru')} — {pay.amount} ⭐\nPro до {pro.until_text(until)}")
            except Exception:
                pass


async def _cb_inactive(c):
    from .admin_extra import cb_inactive
    await cb_inactive(c)


# ---------- routing ----------

_EMOJI_WAIT: dict[int, float] = {}  # owner id -> until (time.time())


async def cmd_emoji(m: Message):
    """Owner only: '/emoji' + premium emoji -> use these animated emoji in bot messages and buttons."""
    if not pro.is_owner(m.from_user.id, m.from_user.username):
        return
    text = m.text or ""
    if text.split()[1:2] == ["reset"]:
        await emoji.save({})
        await m.answer("Анимированные эмодзи выключены.")
        return
    ents = [e for e in (m.entities or []) if e.type == "custom_emoji"]
    if not ents:
        import time
        _EMOJI_WAIT[m.from_user.id] = time.time() + 600
        known = " ".join(f'<tg-emoji emoji-id="{v}">{k}</tg-emoji>' for k, v in emoji.MAP.items()) or "—"
        await m.answer("Пришлите <code>/emoji</code> и затем premium-эмодзи из любого набора, например:\n"
                       "<code>/emoji ✅🗑📊🎯🤝💵💳🗂</code> (каждое — анимированное).\n"
                       "Или просто пришлите их следующим сообщением (в течение 10 минут).\n"
                       "Бот запомнит их и будет показывать в сообщениях и на кнопках. Нужен Telegram Premium у владельца.\n"
                       "<code>/emoji reset</code> — выключить.\n\nСейчас: " + known)
        return
    import time
    _EMOJI_WAIT[m.from_user.id] = time.time() + 600  # keep listening: more emoji can follow one by one
    ids = [e.custom_emoji_id for e in ents]
    stickers = await m._bot.call("getCustomEmojiStickers", custom_emoji_ids=ids) or []
    new = dict(emoji.MAP)
    for st in stickers:
        if st.get("emoji") and st.get("custom_emoji_id"):
            new[st["emoji"]] = st["custom_emoji_id"]
            new[st["emoji"].replace("\ufe0f", "")] = st["custom_emoji_id"]
    await emoji.save(new)
    used = set(emoji.ANIMATED)
    lines = []
    for st in stickers:
        e, cid = st.get("emoji"), st.get("custom_emoji_id")
        if not (e and cid):
            continue
        anim = f'<tg-emoji emoji-id="{cid}">{e}</tg-emoji>'
        ok = e in used or e.replace("\ufe0f", "") in used
        lines.append(f"{anim} → {e}" + ("" if ok else "  (бот такой значок не использует)"))
    missing = [u for u in sorted(used) if u not in emoji.MAP]
    await m.answer("✅ Запомнил:\n" + "\n".join(lines) +
                   ("\n\nЕщё можно прислать: " + " ".join(missing) if missing else "\n\nВсе значки готовы 🎉") +
                   "\n\nПрисылайте следующие (по одному или пачкой) ещё 10 минут.")


COMMANDS = {"start": cmd_start, "lang": cmd_lang, "help": cmd_help, "today": cmd_today, "week": cmd_week,
            "month": cmd_month, "ask": cmd_ask, "advice": cmd_advice, "balance": cmd_balance, "aicheck": cmd_aicheck, "undo": cmd_undo,
            "resetpin": cmd_resetpin, "pro": cmd_pro, "support": cmd_support, "emoji": cmd_emoji,
            "quick": cmd_quick}
BUTTONS = {t(k, lang): fn for k, fn in (("btn_today", cmd_today), ("btn_month", cmd_month),
                                         ("btn_balance", cmd_balance), ("btn_help", cmd_help))
           for lang in ("uz", "ru")}
FAST_CALLBACKS = {"back:", "pay:", "delb:", "del:", "setcat:", "cat:", "setacc:", "acc:"}
async def cb_first(c: CallbackQuery):
    from . import first_entry
    await first_entry.cb(c)


CALLBACKS = [("first:", cb_first), ("back:", cb_back), ("rec:", cb_recurring), ("trial:", cb_trial), ("sup:", cb_support), ("vid:", cb_tutorial), ("fam:", cb_family), ("bc:", admin.cb_broadcast), ("inact:", _cb_inactive), ("gp:", admin.cb_give_pro), ("pp:", cb_payment_review), ("pay:", cb_pay), ("lang:", cb_lang), ("delb:", cb_delete_batch), ("del:", cb_delete), ("setcat:", cb_set_category),
             ("cat:", cb_category_menu), ("setacc:", cb_set_account), ("acc:", cb_account_menu)]


async def handle_update(bot: Bot, update: dict):
    try:
        if "callback_query" in update:
            c = CallbackQuery(bot, update["callback_query"])
            for prefix, fn in CALLBACKS:
                if (c.data or "").startswith(prefix):
                    if prefix in FAST_CALLBACKS:  # stop the spinner first, the message updates right after
                        await c.answer()
                    await fn(c)
                    return
            await c.answer()
            return
        if "pre_checkout_query" in update:
            await on_pre_checkout(bot, update["pre_checkout_query"])
            return
        raw = update.get("message")
        if raw and raw.get("successful_payment") and raw.get("chat", {}).get("type") == "private":
            await on_successful_payment(Message(bot, raw))
            return
        if raw and raw.get("chat", {}).get("type") in ("group", "supergroup"):
            await on_group_message(bot, raw)
            return
        if not raw or raw.get("chat", {}).get("type") != "private" or "from" not in raw:
            return
        m = Message(bot, raw)
        if m.from_user.id in _EMOJI_WAIT and any(e.type == "custom_emoji" for e in (m.entities or [])):
            import time
            if _EMOJI_WAIT[m.from_user.id] > time.time():
                await cmd_emoji(m)
                return
            _EMOJI_WAIT.pop(m.from_user.id, None)
        if _waiting_support(m.from_user.id) and not (m.text or "").startswith("/") and m.text not in BUTTONS and (m.text or m.photo or m.document or m.voice):
            await on_support_message(m, await _user(m))
            return
        if m.text:
            if m.text.startswith("/"):
                cmd = m.text[1:].split()[0].split("@")[0].lower()
                if cmd in COMMANDS:
                    await COMMANDS[cmd](m)
                return
            if m.text in BUTTONS:
                await BUTTONS[m.text](m)
                return
            await on_text(m)
        elif m.voice or m.audio or m.video_note:
            await on_voice(m)
        elif m.photo or (m.document and (m.document.mime_type or "").startswith("image/")):
            await on_photo(m)
    except Exception:
        log.exception("update failed")
