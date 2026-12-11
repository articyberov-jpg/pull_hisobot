"""A tiny Telegram Bot API client on aiohttp.

Replaces aiogram, which needs ~165 MB of RAM on its own; free hosting plans often give 128 MB.
Objects mimic the attribute names of aiogram so the handlers read naturally.
"""
import asyncio
import json
import os
import logging

import aiohttp

log = logging.getLogger(__name__)
API = os.getenv("TELEGRAM_API_URL", "https://api.telegram.org")


class TGError(Exception):
    def __init__(self, msg: str, params: dict | None = None):
        super().__init__(msg)
        self.params = params or {}


class Obj:
    """Read-only attribute view of a Telegram JSON object; missing fields are None."""

    def __init__(self, data: dict | None):
        self._d = data or {}

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        v = self._d.get("from" if name == "from_user" else name)
        if isinstance(v, dict):
            return Obj(v)
        if isinstance(v, list):
            return [Obj(x) if isinstance(x, dict) else x for x in v]
        return v

    def __bool__(self):
        return bool(self._d)


class Bot:
    def __init__(self, token: str):
        self.token = token
        self._session: aiohttp.ClientSession | None = None

    @property
    def session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=70))
        return self._session

    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()

    async def call(self, method: str, **params):
        payload = {k: v for k, v in params.items() if v is not None}
        async with self.session.post(f"{API}/bot{self.token}/{method}", json=payload) as r:
            data = await r.json(content_type=None)
        if not data.get("ok"):
            desc = data.get("description", "")
            if "message is not modified" in desc:
                return None
            raise TGError(f"{method}: {desc}", data.get("parameters"))
        return data["result"]

    async def send_message(self, chat_id: int, text: str, reply_markup: dict | None = None) -> "Message":
        res = await self.call("sendMessage", chat_id=chat_id, text=text, parse_mode="HTML",
                              reply_markup=reply_markup, link_preview_options={"is_disabled": True})
        return Message(self, res)

    async def send_document(self, chat_id: int, data: bytes, filename: str, caption: str = "") -> dict:
        form = aiohttp.FormData()
        form.add_field("chat_id", str(chat_id))
        if caption:
            form.add_field("caption", caption)
        form.add_field("document", data, filename=filename,
                       content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        async with self.session.post(f"{API}/bot{self.token}/sendDocument", data=form) as r:
            res = await r.json(content_type=None)
        if not res.get("ok"):
            raise TGError(f"sendDocument: {res.get('description', '')}", res.get("parameters"))
        return res["result"]

    async def download(self, file_id: str) -> bytes:
        f = await self.call("getFile", file_id=file_id)
        async with self.session.get(f"{API}/file/bot{self.token}/{f['file_path']}") as r:
            r.raise_for_status()
            return await r.read()


class Message(Obj):
    def __init__(self, bot: Bot, data: dict | None):
        super().__init__(data)
        self._bot = bot

    @property
    def chat_id(self) -> int:
        return self._d["chat"]["id"]

    async def answer(self, text: str, reply_markup: dict | None = None) -> "Message":
        return await self._bot.send_message(self.chat_id, text, reply_markup)

    async def edit_text(self, text: str, reply_markup: dict | None = None):
        await self._bot.call("editMessageText", chat_id=self.chat_id, message_id=self._d["message_id"], text=text,
                             parse_mode="HTML", reply_markup=reply_markup, link_preview_options={"is_disabled": True})
        self._d["text"] = text

    async def edit_reply_markup(self, reply_markup: dict | None = None):
        await self._bot.call("editMessageReplyMarkup", chat_id=self.chat_id, message_id=self._d["message_id"],
                             reply_markup=reply_markup)


class CallbackQuery(Obj):
    def __init__(self, bot: Bot, data: dict):
        super().__init__(data)
        self._bot = bot
        self.message = Message(bot, data.get("message"))

    async def answer(self, text: str | None = None):
        try:
            await self._bot.call("answerCallbackQuery", callback_query_id=self._d["id"], text=text)
        except TGError:
            pass  # query too old


# ---------- keyboards ----------

def inline(rows: list[list[tuple]]) -> dict:
    """rows of (text, callback_data) or (text, {"web_app": {...}})."""
    out = []
    for row in rows:
        btns = []
        for text, action in row:
            b = {"text": text}
            if isinstance(action, dict):
                b.update(action)
            else:
                b["callback_data"] = action
            btns.append(b)
        out.append(btns)
    return {"inline_keyboard": out}


def web_app(url: str) -> dict:
    return {"web_app": {"url": url}}


# ---------- polling ----------

_tasks: set = set()

async def poll(bot: Bot, handle):
    offset = None
    while True:
        try:
            updates = await bot.call("getUpdates", offset=offset, timeout=50,
                                     allowed_updates=["message", "callback_query", "pre_checkout_query"])
        except asyncio.CancelledError:
            raise
        except Exception as e:
            log.warning("getUpdates failed: %s", e)
            await asyncio.sleep(3)
            continue
        for u in updates or []:
            offset = u["update_id"] + 1
            task = asyncio.create_task(handle(u))
            _tasks.add(task)
            task.add_done_callback(_tasks.discard)
