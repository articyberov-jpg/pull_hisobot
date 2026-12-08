"""Pull Hisobot: Telegram bot + Mini App server in one process."""
import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import router as api_router
from app.config import settings
from app.db import init_db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("pull_hisobot")
WEBAPP = Path(__file__).parent / "webapp"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    tasks = []
    if settings.bot_token:
        from app.bot import create_bot, report_loop, setup_bot
        bot, dp = create_bot()
        await setup_bot(bot)
        await bot.delete_webhook(drop_pending_updates=False)
        tasks.append(asyncio.create_task(dp.start_polling(bot, handle_signals=False)))
        tasks.append(asyncio.create_task(report_loop(bot)))
        log.info("Bot polling started")
    else:
        log.warning("BOT_TOKEN is not set: only the Mini App server is running")
    yield
    for task in tasks:
        task.cancel()


app = FastAPI(title="Pull Hisobot", lifespan=lifespan, docs_url=None, redoc_url=None)
app.include_router(api_router)
app.mount("/static", StaticFiles(directory=WEBAPP), name="static")


@app.get("/")
async def index():
    return FileResponse(WEBAPP / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/health")
async def health():
    return {"ok": True}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=settings.port)
