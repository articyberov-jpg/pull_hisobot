import os
from dataclasses import dataclass
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    bot_token: str = os.getenv("BOT_TOKEN", "")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    webapp_url: str = os.getenv("WEBAPP_URL", "").rstrip("/")
    database_url: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./data/pull_hisobot.db")
    tz_name: str = os.getenv("TZ_NAME", "Asia/Tashkent")
    daily_report_time: str = os.getenv("DAILY_REPORT_TIME", "21:00")
    port: int = int(os.getenv("PORT", "8080"))
    dev_user_id: int | None = int(os.getenv("DEV_USER_ID")) if os.getenv("DEV_USER_ID") else None

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.tz_name)


settings = Settings()

# Railway/Heroku give postgres:// URLs; SQLAlchemy async needs the asyncpg driver.
if settings.database_url.startswith(("postgres://", "postgresql://")):
    url = settings.database_url.replace("postgres://", "postgresql://", 1)
    object.__setattr__(settings, "database_url", url.replace("postgresql://", "postgresql+asyncpg://", 1))
