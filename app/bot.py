import asyncio
import html
import io
import logging
from datetime import datetime, timedelta

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import (BotCommand, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup,
                           KeyboardButton, MenuButtonWebApp, Message, ReplyKeyboardMarkup, WebAppInfo)

from . import services as svc
from .ai import AIError, check as ai_check, parse_media, parse_text
from .config import settings
from .db import Entry
from .texts import category_name, money, t

log = logging.getLogger(__name__)
router = Router()

MAX_FILE = 20 * 1024 * 1024  # Telegram Bot API download limit


async def _user(m: Message | CallbackQuery):
    u = m.from_user
    user, _ = await svc.get_or_create_user(u.id, u.first_name or "", u.username, u.language_code)
    return user


def main_keyboard(lang: str) -> ReplyKeyboardMarkup:
    rows = [[KeyboardButton(text=t("btn_today", lang)), KeyboardButton(text=t("btn_month", lang))],
            [KeyboardButton(text=t("btn_balance", lang)), KeyboardButton(text=t("btn_help", lang))]]
    if settings.webapp_url:
        rows.insert(0, [KeyboardButton(text=t("open_app", lang), web_app=WebAppInfo(url=settings.webapp_url))])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True, input_field_placeholder="tushlik 45k")


def lang_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🇺🇿 O'zbekcha", callback_data="lang:uz"),
        InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang:ru")]])


def entry_keyboard(entries: list[Entry], lang: str) -> InlineKeyboardMarkup:
    if len(entries) == 1:
        eid = entries[0].id
        rows = [[InlineKeyboardButton(text=t("btn_category", lang), callback_data=f"cat:{eid}"),
                 InlineKeyboardButton(text=t("btn_account", lang), callback_data=f"acc:{eid}")],
                [InlineKeyboardButton(text=t("btn_delete", lang), callback_data=f"del:{eid}")]]
    else:
        ids = ",".join(str(e.id) for e in entries)
        rows = [[InlineKeyboardButton(text=t("btn_delete", lang), callback_data=f"delb:{entries[0].batch}")]]
    if settings.webapp_url:
        rows.append([InlineKeyboardButton(text=t("open_app", lang), web_app=WebAppInfo(url=settings.webapp_url))])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def entry_line(e: Entry, cats: dict, accs: dict, lang: str) -> str:
    """✅ −30 000 so'm · Питание (Обед) · Наличные · 09.12"""
    c = cats.get(e.category_id)
    sign = "+" if e.kind == "income" else "−"
    name = category_name(c, lang)
    desc = (e.description or "").strip()
    label = f"{name} ({html.escape(desc)})" if desc and desc.lower() != name.lower() else name
    parts = [f"<b>{sign}{money(e.amount, lang)}</b>", label]
    acc = accs.get(e.account_id)
    if acc:
        parts.append(svc.account_label(acc, lang))
    parts.append(svc.as_utc(e.occurred_at).astimezone(svc.TZ).strftime("%d.%m"))
    return " · ".join(parts)


async def entries_text(uid: int, entries: list[Entry], lang: str, transcript: str = "") -> str:
    cats = {c.id: c for c in await svc.categories(uid, include_archived=True)}
    accs = {a.id: a for a in await svc.accounts(uid)}
    lines = [f"🎤 <i>{html.escape(transcript)}</i>", ""] if transcript else []
    if len(entries) == 1:
        lines.append("✅ " + entry_line(entries[0], cats, accs, lang))
        return "\n".join(lines)
    lines.append(t("saved_many", lang, n=len(entries)))
    for e in entries[:40]:
        c = cats.get(e.category_id)
        lines.append(f"{c.icon if c else '📦'} " + entry_line(e, cats, accs, lang))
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


async def _save_and_reply(m: Message, status: Message, user, items, source: str):
    transcript = getattr(items, "transcript", "")
    if not items:
        heard = f"🎤 <i>{html.escape(transcript)}</i>\n\n" if transcript else ""
        await status.edit_text(heard + t("not_understood", user.lang))
        return
    entries = await svc.save_parsed(user.id, items, source)
    await status.edit_text(await entries_text(user.id, entries, user.lang, transcript),
                           reply_markup=entry_keyboard(entries, user.lang))


# ---------- commands ----------

@router.message(CommandStart())
async def cmd_start(m: Message):
    u = m.from_user
    user, created = await svc.get_or_create_user(u.id, u.first_name or "", u.username, u.language_code)
    await m.answer(t("welcome", user.lang, name=u.first_name or ""), reply_markup=main_keyboard(user.lang))
    if created:
        await m.answer(t("choose_lang", user.lang), reply_markup=lang_keyboard())


@router.message(Command("lang"))
async def cmd_lang(m: Message):
    user = await _user(m)
    await m.answer(t("choose_lang", user.lang), reply_markup=lang_keyboard())


@router.callback_query(F.data.startswith("lang:"))
async def cb_lang(c: CallbackQuery):
    lang = c.data.split(":")[1]
    await _user(c)
    await svc.set_user(c.from_user.id, lang=lang)
    await c.message.edit_text(t("lang_set", lang))
    await c.message.answer(t("help", lang), reply_markup=main_keyboard(lang))
    await c.answer()


@router.message(Command("help"))
async def cmd_help(m: Message):
    user = await _user(m)
    await m.answer(t("help", user.lang), reply_markup=main_keyboard(user.lang))


@router.message(Command("today"))
async def cmd_today(m: Message):
    user = await _user(m)
    await m.answer(await svc.report_text(user.id, user.lang, "day"))


@router.message(Command("week"))
async def cmd_week(m: Message):
    user = await _user(m)
    await m.answer(await svc.report_text(user.id, user.lang, "week"))


@router.message(Command("month"))
async def cmd_month(m: Message):
    user = await _user(m)
    await m.answer(await svc.report_text(user.id, user.lang, "month"))


@router.message(Command("balance"))
async def cmd_balance(m: Message):
    user = await _user(m)
    bal = await svc.balance(user.id)
    accs = await svc.accounts(user.id)
    lines = [t("balance", user.lang, amount=money(sum(bal.values()), user.lang)), ""]
    for a in accs:
        lines.append(f"{'💵' if a.kind == 'cash' else '💳'} {svc.account_label(a, user.lang)}: {money(bal.get(a.id, 0), user.lang)}")
    await m.answer("\n".join(lines))


@router.message(Command("aicheck"))
async def cmd_aicheck(m: Message):
    await _user(m)
    status = await m.answer("⏳")
    await status.edit_text("🤖 Gemini: " + html.escape(await ai_check()))


@router.message(Command("undo"))
async def cmd_undo(m: Message):
    user = await _user(m)
    batch = await svc.last_batch(user.id)
    if not batch:
        await m.answer(t("nothing_to_undo", user.lang))
        return
    await svc.delete_entries(user.id, [e.id for e in batch])
    total = sum(e.amount for e in batch)
    await m.answer(f"{t('deleted', user.lang)}: {len(batch)} · {money(total, user.lang)}")


# Reply-keyboard buttons in both languages
def _btn(key):
    return F.text.in_({t(key, "uz"), t(key, "ru")})


router.message.register(cmd_today, _btn("btn_today"))
router.message.register(cmd_month, _btn("btn_month"))
router.message.register(cmd_balance, _btn("btn_balance"))
router.message.register(cmd_help, _btn("btn_help"))


# ---------- entry callbacks ----------

@router.callback_query(F.data.startswith("del:"))
async def cb_delete(c: CallbackQuery):
    user = await _user(c)
    eid = int(c.data.split(":")[1])
    await svc.delete_entries(user.id, [eid])
    await c.message.edit_text(c.message.html_text + f"\n\n<b>{t('deleted', user.lang)}</b>")
    await c.answer(t("deleted", user.lang))


@router.callback_query(F.data.startswith("delb:"))
async def cb_delete_batch(c: CallbackQuery):
    user = await _user(c)
    batch = c.data.split(":")[1]
    from sqlalchemy import select
    from .db import Session
    async with Session() as s:
        ids = list((await s.scalars(select(Entry.id).where(Entry.user_id == user.id, Entry.batch == batch))).all())
    await svc.delete_entries(user.id, ids)
    await c.message.edit_text(c.message.html_text + f"\n\n<b>{t('deleted', user.lang)}</b>")
    await c.answer(t("deleted", user.lang))


@router.callback_query(F.data.startswith("cat:"))
async def cb_category_menu(c: CallbackQuery):
    user = await _user(c)
    eid = int(c.data.split(":")[1])
    e = await svc.get_entry(user.id, eid)
    if not e:
        await c.answer()
        return
    cats = await svc.categories(user.id, e.kind)
    buttons = [InlineKeyboardButton(text=f"{x.icon} {category_name(x, user.lang)}", callback_data=f"setcat:{eid}:{x.id}")
               for x in cats]
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    await c.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await c.answer(t("choose_category", user.lang))


@router.callback_query(F.data.startswith("setcat:"))
async def cb_set_category(c: CallbackQuery):
    user = await _user(c)
    _, eid, cid = c.data.split(":")
    e = await svc.update_entry(user.id, int(eid), category_id=int(cid))
    if e:
        await c.message.edit_text(await entries_text(user.id, [e], user.lang), reply_markup=entry_keyboard([e], user.lang))
    await c.answer(t("category_changed", user.lang))


@router.callback_query(F.data.startswith("acc:"))
async def cb_account_menu(c: CallbackQuery):
    user = await _user(c)
    eid = int(c.data.split(":")[1])
    accs = await svc.accounts(user.id)
    rows = [[InlineKeyboardButton(text=("💵 " if a.kind == "cash" else "💳 ") + svc.account_label(a, user.lang),
                                  callback_data=f"setacc:{eid}:{a.id}")] for a in accs]
    await c.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await c.answer(t("choose_account", user.lang))


@router.callback_query(F.data.startswith("setacc:"))
async def cb_set_account(c: CallbackQuery):
    user = await _user(c)
    _, eid, aid = c.data.split(":")
    e = await svc.update_entry(user.id, int(eid), account_id=int(aid))
    if e:
        await c.message.edit_text(await entries_text(user.id, [e], user.lang), reply_markup=entry_keyboard([e], user.lang))
    await c.answer("✅")


# ---------- free-form input ----------

@router.message(F.text & ~F.text.startswith("/"))
async def on_text(m: Message):
    user = await _user(m)
    status = await m.answer(t("thinking", user.lang))
    items = await parse_text(m.text, svc.local_today(), await custom_categories(user.id), user.lang)
    await _save_and_reply(m, status, user, items, "text")


async def _download(bot: Bot, file_id: str) -> bytes:
    buf = io.BytesIO()
    await bot.download(file_id, destination=buf)
    return buf.getvalue()


@router.message(F.voice | F.audio | F.video_note)
async def on_voice(m: Message, bot: Bot):
    user = await _user(m)
    media = m.voice or m.audio or m.video_note
    if media.file_size and media.file_size > MAX_FILE:
        await m.answer(t("photo_too_big", user.lang))
        return
    status = await m.answer(t("thinking", user.lang))
    mime = "video/mp4" if m.video_note else (getattr(media, "mime_type", None) or "audio/ogg")
    try:
        items = await parse_media(await _download(bot, media.file_id), mime, svc.local_today(),
                                  await custom_categories(user.id), "voice", user.lang)
    except AIError as e:
        await status.edit_text(t("ai_error", user.lang, reason=html.escape(str(e))))
        return
    await _save_and_reply(m, status, user, items, "voice")


@router.message(F.photo | (F.document & F.document.mime_type.startswith("image/")))
async def on_photo(m: Message, bot: Bot):
    user = await _user(m)
    if m.photo:
        file_id, mime = m.photo[-1].file_id, "image/jpeg"
    else:
        if m.document.file_size and m.document.file_size > MAX_FILE:
            await m.answer(t("photo_too_big", user.lang))
            return
        file_id, mime = m.document.file_id, m.document.mime_type
    status = await m.answer(t("thinking", user.lang))
    try:
        items = await parse_media(await _download(bot, file_id), mime, svc.local_today(),
                                  await custom_categories(user.id), "photo", user.lang)
    except AIError as e:
        await status.edit_text(t("ai_error", user.lang, reason=html.escape(str(e))))
        return
    # A caption like "kartadan" or "kecha" refines the receipt.
    if m.caption:
        extra = await parse_text(m.caption + " 1", svc.local_today())
        if extra:
            for it in items:
                it.account = it.account or extra[0].account
                it.when = it.when or extra[0].when
    await _save_and_reply(m, status, user, items, "photo")


# ---------- scheduled reports ----------

async def report_loop(bot: Bot):
    hh, mm = map(int, settings.daily_report_time.split(":"))
    sent_for: set[str] = set()
    while True:
        now = svc.local_now()
        key = now.date().isoformat()
        if now.hour == hh and now.minute >= mm and key not in sent_for:
            sent_for.add(key)
            for user in await svc.all_users():
                try:
                    if user.daily_report:
                        spent = await svc.today_spent(user.id)
                        if spent:
                            await bot.send_message(user.id, await svc.report_text(user.id, user.lang, "day"))
                        elif user.reminders:
                            await bot.send_message(user.id, t("daily_reminder", user.lang))
                    if user.weekly_report and now.weekday() == 6:
                        await bot.send_message(user.id, await svc.report_text(user.id, user.lang, "week"))
                except Exception as e:  # blocked bot, deleted account...
                    log.info("report to %s failed: %s", user.id, e)
                await asyncio.sleep(0.05)
        await asyncio.sleep(30)


def create_bot() -> tuple[Bot, Dispatcher]:
    bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(router)
    return bot, dp


async def setup_bot(bot: Bot):
    await bot.set_my_commands([
        BotCommand(command="start", description="Boshlash / Начать"),
        BotCommand(command="today", description="Bugun / Сегодня"),
        BotCommand(command="week", description="Hafta / Неделя"),
        BotCommand(command="month", description="Oy / Месяц"),
        BotCommand(command="balance", description="Balans / Баланс"),
        BotCommand(command="undo", description="Bekor qilish / Отменить"),
        BotCommand(command="lang", description="Til / Язык"),
        BotCommand(command="aicheck", description="AI tekshiruvi / Проверка AI"),
        BotCommand(command="help", description="Yordam / Помощь"),
    ])
    if settings.webapp_url:
        await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="Hisobot", web_app=WebAppInfo(url=settings.webapp_url)))
