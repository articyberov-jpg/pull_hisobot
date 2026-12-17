"""Pulim Hisobot: Telegram bot + Mini App server in one process."""
import asyncio
import hashlib
import logging
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import router as api_router
from app.config import settings
from app.db import init_db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("pull_hisobot")
WEBAPP = Path(__file__).parent / "webapp"
# Secret for the webhook URL and header, derived from the token so nothing extra has to be configured.
WEBHOOK_SECRET = hashlib.sha256(("wh:" + settings.bot_token).encode()).hexdigest()[:40]
from app.runtime import STATE
_bg: set[asyncio.Task] = set()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    tasks = []
    if settings.bot_token:
        from app.bot import create_bot, handle_update, report_loop, setup_bot
        from app.tg import poll
        bot = create_bot()
        STATE.update(bot=bot, handle=handle_update)
        try:
            await setup_bot(bot)
        except Exception:
            log.exception("setup_bot failed (bad BOT_TOKEN or no network?)")
        if settings.bot_mode == "webhook" and settings.webapp_url:
            try:
                await bot.call("setWebhook", url=f"{settings.webapp_url}/tg/{WEBHOOK_SECRET}",
                               secret_token=WEBHOOK_SECRET, allowed_updates=["message", "callback_query", "pre_checkout_query"])
                log.info("Bot webhook set to %s/tg/…", settings.webapp_url)
            except Exception:
                log.exception("setWebhook failed")
        else:
            try:
                await bot.call("deleteWebhook", drop_pending_updates=False)
            except Exception:
                log.exception("deleteWebhook failed")
            tasks.append(asyncio.create_task(poll(bot, lambda u: handle_update(bot, u))))
            log.info("Bot polling started")
        tasks.append(asyncio.create_task(report_loop(bot)))
        from app import admin
        admin.setup(bot)
        from app import pro
        pro.setup(bot)
        tasks.append(asyncio.create_task(pro.owners_loop(bot)))
        tasks.append(asyncio.create_task(admin.setup_commands(bot)))
        tasks.append(asyncio.create_task(admin.startup_ping(bot)))
        tasks.append(asyncio.create_task(admin.weekly_loop(bot)))
    else:
        log.warning("BOT_TOKEN is not set: only the Mini App server is running")
    yield
    for task in tasks:
        task.cancel()
    if "bot" in STATE:
        await STATE["bot"].close()


app = FastAPI(title="Pulim Hisobot", lifespan=lifespan, docs_url=None, redoc_url=None)
app.include_router(api_router)
from app.panel import router as panel_router  # noqa: E402
app.include_router(panel_router)
app.mount("/static", StaticFiles(directory=WEBAPP), name="static")


@app.post("/tg/{secret}")
async def telegram_webhook(secret: str, request: Request,
                           x_telegram_bot_api_secret_token: str = Header(default="")):
    if secret != WEBHOOK_SECRET or x_telegram_bot_api_secret_token != WEBHOOK_SECRET or "bot" not in STATE:
        raise HTTPException(403)
    # Answer Telegram at once; AI parsing can take several seconds.
    task = asyncio.create_task(STATE["handle"](STATE["bot"], await request.json()))
    _bg.add(task)
    task.add_done_callback(_bg.discard)
    return {"ok": True}


@app.get("/")
async def index():
    return FileResponse(WEBAPP / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/panel")
async def panel_page():
    """Owner panel for a PC browser; the login link comes from /panel in the admin group."""
    return FileResponse(WEBAPP / "panel.html", headers={"Cache-Control": "no-cache", "X-Robots-Tag": "noindex",
                                                         "Referrer-Policy": "no-referrer"})


@app.get("/health")
async def health():
    return {"ok": True}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=settings.port, access_log=False)
