"""Pull Hisobot: Telegram bot + Mini App server in one process."""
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
STATE: dict = {}
_bg: set[asyncio.Task] = set()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    tasks = []
    if settings.bot_token:
        from app.bot import create_bot, report_loop, setup_bot
        bot, dp = create_bot()
        STATE.update(bot=bot, dp=dp)
        await setup_bot(bot)
        if settings.bot_mode == "webhook" and settings.webapp_url:
            await bot.set_webhook(f"{settings.webapp_url}/tg/{WEBHOOK_SECRET}", secret_token=WEBHOOK_SECRET,
                                  allowed_updates=dp.resolve_used_update_types())
            log.info("Bot webhook set to %s/tg/…", settings.webapp_url)
        else:
            await bot.delete_webhook(drop_pending_updates=False)
            tasks.append(asyncio.create_task(dp.start_polling(bot, handle_signals=False)))
            log.info("Bot polling started")
        tasks.append(asyncio.create_task(report_loop(bot)))
    else:
        log.warning("BOT_TOKEN is not set: only the Mini App server is running")
    yield
    for task in tasks:
        task.cancel()
    if "bot" in STATE:
        await STATE["bot"].session.close()


app = FastAPI(title="Pull Hisobot", lifespan=lifespan, docs_url=None, redoc_url=None)
app.include_router(api_router)
app.mount("/static", StaticFiles(directory=WEBAPP), name="static")


@app.post("/tg/{secret}")
async def telegram_webhook(secret: str, request: Request,
                           x_telegram_bot_api_secret_token: str = Header(default="")):
    if secret != WEBHOOK_SECRET or x_telegram_bot_api_secret_token != WEBHOOK_SECRET or "bot" not in STATE:
        raise HTTPException(403)
    from aiogram.types import Update
    bot, dp = STATE["bot"], STATE["dp"]
    update = Update.model_validate(await request.json(), context={"bot": bot})
    # Answer Telegram at once; AI parsing can take several seconds.
    task = asyncio.create_task(dp.feed_update(bot, update))
    _bg.add(task)
    task.add_done_callback(_bg.discard)
    return {"ok": True}


@app.get("/")
async def index():
    return FileResponse(WEBAPP / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/health")
async def health():
    return {"ok": True}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=settings.port)
