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
    groq_api_key: str = os.getenv("GROQ_API_KEY", "").strip()  # optional backup for text when Gemini is down
    groq_model: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    # Render sets RENDER_EXTERNAL_URL automatically, so WEBAPP_URL is optional there.
    webapp_url: str = (os.getenv("WEBAPP_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
    # webhook: Telegram calls us (works on hosts that sleep when idle, e.g. Render free).
    # polling: we call Telegram (simplest for local runs).
    bot_mode: str = os.getenv("BOT_MODE") or ("webhook" if os.getenv("RENDER_EXTERNAL_URL") else "polling")
    database_url: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./data/pull_hisobot.db")
    tz_name: str = os.getenv("TZ_NAME", "Asia/Tashkent")
    daily_report_time: str = os.getenv("DAILY_REPORT_TIME", "21:00")
    # fps.ms / Pterodactyl give SERVER_PORT, Render/Railway give PORT.
    port: int = int(os.getenv("SERVER_PORT") or os.getenv("PORT") or "8080")
    # Private Telegram group for admin notices (new users, weekly growth report). Empty = off.
    admin_chat_id: int | None = None  # filled below (tolerates spaces and quotes in .env)
    admin_report_time: str = os.getenv("ADMIN_REPORT_TIME", "10:00")  # weekly report, Mondays
    # Pro plan. Prices in so'm (card transfer) and Telegram Stars; limits for free users per day.
    pro_month_uzs: int = int(os.getenv("PRO_MONTH_UZS") or 24900)
    pro_year_uzs: int = int(os.getenv("PRO_YEAR_UZS") or 199000)
    pro_month_stars: int = int(os.getenv("PRO_MONTH_STARS") or 150)
    pro_year_stars: int = int(os.getenv("PRO_YEAR_STARS") or 1200)
    pro_3m_uzs: int = int(os.getenv("PRO_3M_UZS") or 64900)
    pro_6m_uzs: int = int(os.getenv("PRO_6M_UZS") or 119000)
    pro_3m_stars: int = int(os.getenv("PRO_3M_STARS") or 390)
    pro_6m_stars: int = int(os.getenv("PRO_6M_STARS") or 690)
    # Optional free plan limits on how many things a user can create (0 = no limit, the default). Pro has no limits.
    free_accounts: int = int(os.getenv("FREE_ACCOUNTS") or 0)
    free_goals: int = int(os.getenv("FREE_GOALS") or 0)
    free_cat_budgets: bool = (os.getenv("FREE_CAT_BUDGETS") or "1").lower() in ("1", "true", "yes", "on")
    free_ai_daily: int = int(os.getenv("FREE_AI_DAILY") or 10)
    trial_days: int = int(os.getenv("TRIAL_DAYS") or 7)  # free Pro for new users (0 = off)
    free_media_daily: int = int(os.getenv("FREE_MEDIA_DAILY") or 2)
    pay_card: str = os.getenv("PAY_CARD", "")  # card number for transfers, e.g. "8600 1234 5678 9012"
    pay_card_name: str = os.getenv("PAY_CARD_NAME", "")  # card holder shown to the payer
    # Payment links (Click Business / Payme invoice links, no IP needed for self-employed). Shown instead of the card number.
    pay_stars: bool = (os.getenv("PAY_STARS") or "").lower() in ("1", "true", "yes", "on")  # Telegram Stars
    pay_link: str = os.getenv("PAY_LINK") or os.getenv("PAY_CLICK_URL", "")  # payment page link (Click Business etc.)
    pay_link_month: str = os.getenv("PAY_LINK_MONTH", "")
    pay_link_year: str = os.getenv("PAY_LINK_YEAR", "")
    # Multicard (Rahmat / TayyorPay) payment page: Payme, Click, Uzum, Humo, Uzcard... Empty = off.
    multicard_app_id: str = os.getenv("MULTICARD_APP_ID", "")
    multicard_secret: str = os.getenv("MULTICARD_SECRET", "")
    multicard_store_id: str = os.getenv("MULTICARD_STORE_ID", "")
    multicard_url: str = (os.getenv("MULTICARD_URL") or "https://mesh.multicard.uz").rstrip("/")
    multicard_mxik: str = os.getenv("MULTICARD_MXIK", "")  # IKPU code for the fiscal receipt, if Multicard asks for it
    multicard_package_code: str = os.getenv("MULTICARD_PACKAGE_CODE", "")
    owner_ids: str = os.getenv("OWNER_IDS", "")  # comma-separated Telegram ids that are always Pro
    dev_user_id: int | None = int(os.getenv("DEV_USER_ID")) if os.getenv("DEV_USER_ID") else None

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.tz_name)


settings = Settings()

_admin = (os.getenv("ADMIN_CHAT_ID") or "").strip().strip("\"'").replace(" ", "")
if _admin.lstrip("-").isdigit():
    object.__setattr__(settings, "admin_chat_id", int(_admin))
# Optional separate group for support tickets; without it they go to the admin group.
_sup = (os.getenv("SUPPORT_CHAT_ID") or "").strip().strip("\"'").replace(" ", "")
SUPPORT_CHAT_ID: int | None = int(_sup) if _sup.lstrip("-").isdigit() else None

# Railway/Heroku give postgres:// URLs; SQLAlchemy async needs the asyncpg driver.
# Railway/Render/Neon give postgres:// URLs with libpq options; asyncpg needs its own driver name
# and takes SSL as a connect argument instead of ?sslmode=.
DB_CONNECT_ARGS: dict = {}
if settings.database_url.startswith(("postgres://", "postgresql://")):
    from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

    url = settings.database_url.replace("postgres://", "postgresql://", 1).replace("postgresql://", "postgresql+asyncpg://", 1)
    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query))
    sslmode = query.pop("sslmode", None)
    query.pop("channel_binding", None)
    if sslmode in ("require", "verify-ca", "verify-full"):
        DB_CONNECT_ARGS["ssl"] = True
    object.__setattr__(settings, "database_url", urlunsplit(parts._replace(query=urlencode(query))))
