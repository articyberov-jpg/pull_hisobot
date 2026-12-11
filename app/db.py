from datetime import datetime, timezone
import os

from sqlalchemy import BigInteger, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, inspect, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from .config import DB_CONNECT_ARGS, settings


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)  # Telegram user id
    first_name: Mapped[str] = mapped_column(String(128), default="")
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    lang: Mapped[str] = mapped_column(String(4), default="uz")
    daily_report: Mapped[bool] = mapped_column(Boolean, default=True)
    weekly_report: Mapped[bool] = mapped_column(Boolean, default=True)
    reminders: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    report_time: Mapped[str | None] = mapped_column(String(5), nullable=True)  # "21:00"; None = DAILY_REPORT_TIME
    theme: Mapped[str | None] = mapped_column(String(8), nullable=True)  # auto | light | dark
    currency: Mapped[str | None] = mapped_column(String(3), nullable=True)  # default currency of bare amounts
    pin_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    bio_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    family_owner: Mapped[int | None] = mapped_column(BigInteger, nullable=True)  # shared budget: whose data this user sees
    avatar: Mapped[str | None] = mapped_column(String(16), nullable=True)  # "" | m0..m7 | f0..f7 | tg | photo
    avatar_img: Mapped[str | None] = mapped_column(Text, nullable=True)  # own photo, small JPEG data URL
    family_token: Mapped[str | None] = mapped_column(String(24), nullable=True)  # owner's invite code; set = family is on  # fingerprint / Face ID unlock key (hash)
    referred_by: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    pro_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    usage_day: Mapped[str | None] = mapped_column(String(10), nullable=True)  # local date of the counters below
    usage_ai: Mapped[int | None] = mapped_column(Integer, nullable=True, default=0)  # AI text entries today
    usage_media: Mapped[int | None] = mapped_column(Integer, nullable=True, default=0)  # voice + receipt photos today
    ref_rewarded: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)  # inviter got the bonus
    trial_used: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)  # the free Pro trial was given
    pro_notice: Mapped[str | None] = mapped_column(String(48), nullable=True)  # last Pro notice sent ("1d:<until>", "end:<until>")
    subcats_seeded: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)


class Account(Base):
    __tablename__ = "accounts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(64))
    kind: Mapped[str] = mapped_column(String(16), default="cash")  # cash | card
    start_balance: Mapped[int] = mapped_column(BigInteger, default=0)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    currency: Mapped[str | None] = mapped_column(String(3), nullable=True, default="UZS")  # start_balance currency
    bank: Mapped[str | None] = mapped_column(String(32), nullable=True)  # bank key, e.g. "kapital" (colour in the app)
    network: Mapped[str | None] = mapped_column(String(16), nullable=True)  # humo | uzcard | visa | mastercard | unionpay
    private_to: Mapped[int | None] = mapped_column(BigInteger, nullable=True)  # shared budget: only this person sees the card
    color: Mapped[str | None] = mapped_column(String(7), nullable=True)  # own card colour, overrides the bank colour


class Payment(Base):
    __tablename__ = "payments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    plan: Mapped[str] = mapped_column(String(16))  # month | year
    method: Mapped[str] = mapped_column(String(16))  # stars | card | admin
    amount: Mapped[int] = mapped_column(BigInteger, default=0)  # so'm, or stars for method=stars
    status: Mapped[str] = mapped_column(String(16), default="pending")  # pending | proof | paid | rejected
    prompt_msg_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)  # bot message the receipt replies to
    charge_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Category(Base):
    __tablename__ = "categories"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(16))  # expense | income
    key: Mapped[str | None] = mapped_column(String(32), nullable=True)  # built-in key, None for custom
    name: Mapped[str] = mapped_column(String(64), default="")
    icon: Mapped[str] = mapped_column(String(16), default="📦")
    color: Mapped[str] = mapped_column(String(16), default="#8E8E93")
    sort: Mapped[int] = mapped_column(Integer, default=100)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)


class Subcategory(Base):
    __tablename__ = "subcategories"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id", ondelete="CASCADE"), index=True)
    key: Mapped[str | None] = mapped_column(String(48), nullable=True)  # built-in key, None for custom
    name: Mapped[str] = mapped_column(String(64), default="")
    sort: Mapped[int] = mapped_column(Integer, default=100)


class Entry(Base):
    __tablename__ = "entries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(16))  # expense | income
    amount: Mapped[int] = mapped_column(BigInteger)  # in so'm
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)
    subcategory_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    author_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)  # who wrote it, in a shared budget
    account_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id", ondelete="SET NULL"), nullable=True)
    description: Mapped[str] = mapped_column(Text, default="")
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    source: Mapped[str] = mapped_column(String(16), default="manual")  # text | voice | photo | manual | app
    batch: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    orig_currency: Mapped[str | None] = mapped_column(String(3), nullable=True)  # e.g. USD when entered in dollars
    orig_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    fx_rate: Mapped[float | None] = mapped_column(Float, nullable=True)  # so'm per unit, CBU rate used
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Goal(Base):
    """Savings goal. Money put aside moves from a card into the goal (see Move), it is not an expense."""
    __tablename__ = "goals"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(64), default="")
    icon: Mapped[str] = mapped_column(String(16), default="🎯")
    color: Mapped[str] = mapped_column(String(7), default="#6C47FF")
    target: Mapped[float] = mapped_column(Float, default=0)
    currency: Mapped[str] = mapped_column(String(3), default="UZS")
    deadline: Mapped[str | None] = mapped_column(String(10), nullable=True)  # YYYY-MM-DD
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Debt(Base):
    """direction: owe (I borrowed) | lent (someone owes me)."""
    __tablename__ = "debts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    direction: Mapped[str] = mapped_column(String(8), default="owe")
    person: Mapped[str] = mapped_column(String(64), default="")
    amount: Mapped[float] = mapped_column(Float, default=0)
    interest: Mapped[float] = mapped_column(Float, default=0)  # extra to pay back (commission / percent), in debt currency
    currency: Mapped[str] = mapped_column(String(3), default="UZS")
    account_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    due: Mapped[str | None] = mapped_column(String(10), nullable=True)  # YYYY-MM-DD
    note: Mapped[str] = mapped_column(String(300), default="")
    closed: Mapped[bool] = mapped_column(Boolean, default=False)
    reminded: Mapped[str | None] = mapped_column(String(10), nullable=True)  # date of the last due reminder
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Recurring(Base):
    """A regular payment or income (rent, internet, salary): recorded by itself on its day, reminded the day before."""
    __tablename__ = "recurring"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(16), default="expense")  # expense | income
    amount: Mapped[int] = mapped_column(BigInteger)
    category_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    subcategory_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    account_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    description: Mapped[str] = mapped_column(String(120), default="")
    period: Mapped[str] = mapped_column(String(8), default="month")  # month | week
    day: Mapped[int] = mapped_column(Integer, default=1)  # 1..31 for month, 0..6 (Mon..Sun) for week
    next_date: Mapped[str] = mapped_column(String(10))  # YYYY-MM-DD, the next time it is due
    auto: Mapped[bool] = mapped_column(Boolean, default=True)  # record by itself; False = only remind with a button
    remind: Mapped[bool] = mapped_column(Boolean, default=True)  # a notice the day before
    reminded_for: Mapped[str | None] = mapped_column(String(10), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Move(Base):
    """Money moving between a card and a goal or a debt. Changes card balances, never counts as income/expense.
    kind: goal | debt_open | debt_pay. amount is in the goal/debt currency (+ grows the goal / pays the debt);
    amount_uzs is the effect on the card in so'm (+ adds money to the card)."""
    __tablename__ = "moves"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(12))
    ref_id: Mapped[int] = mapped_column(Integer, index=True)
    account_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    amount: Mapped[float] = mapped_column(Float, default=0)
    amount_uzs: Mapped[int] = mapped_column(BigInteger, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Budget(Base):
    __tablename__ = "budgets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id", ondelete="CASCADE"), nullable=True)
    monthly_limit: Mapped[int] = mapped_column(BigInteger)


class SupportMsg(Base):
    """Support chat history (user <-> admin group), shown in the Mini App."""
    __tablename__ = "support_msgs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    from_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    text: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class KV(Base):
    """Small key-value store for bot-wide settings (e.g. animated emoji ids)."""
    __tablename__ = "kv"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text, default="")


if settings.database_url.startswith("sqlite"):
    os.makedirs("data", exist_ok=True)

engine = create_async_engine(settings.database_url, pool_pre_ping=True, connect_args=DB_CONNECT_ARGS)
Session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Light migration: add columns introduced after the first release.
        for table, cols in (("entries", (("orig_currency", "VARCHAR(3)"), ("orig_amount", "FLOAT"), ("fx_rate", "FLOAT"),
                                         ("subcategory_id", "INTEGER"), ("author_id", "BIGINT"))),
                            ("accounts", (("currency", "VARCHAR(3)"), ("bank", "VARCHAR(32)"), ("network", "VARCHAR(16)"),
                                          ("color", "VARCHAR(7)"), ("private_to", "BIGINT"))),
                            ("users", (("report_time", "VARCHAR(5)"), ("theme", "VARCHAR(8)"), ("currency", "VARCHAR(3)"),
                                       ("pin_hash", "VARCHAR(64)"), ("bio_hash", "VARCHAR(64)"), ("referred_by", "BIGINT"),
                                       ("pro_until", "TIMESTAMP WITH TIME ZONE" if engine.dialect.name == "postgresql" else "DATETIME"),
                                       ("usage_day", "VARCHAR(10)"), ("usage_ai", "INTEGER"), ("usage_media", "INTEGER"),
                                       ("ref_rewarded", "BOOLEAN"), ("subcats_seeded", "BOOLEAN"),
                                       ("trial_used", "BOOLEAN"), ("pro_notice", "VARCHAR(48)"),
                                       ("family_owner", "BIGINT"), ("family_token", "VARCHAR(24)"),
                                       ("avatar", "VARCHAR(16)"), ("avatar_img", "TEXT")))):
            existing = await conn.run_sync(lambda c, t=table: {col["name"] for col in inspect(c).get_columns(t)})
            for name, ddl in cols:
                if name not in existing:
                    await conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
