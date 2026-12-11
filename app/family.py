"""Shared (family) budget: the owner invites people by a link, members write into and see the owner's data.
A member's own records stay in the database untouched and come back when they leave."""
import html
import logging
import secrets

from . import services as svc
from .db import User
from .texts import t

log = logging.getLogger(__name__)
MAX_MEMBERS = 5
TEXTS = {
    "fam_join_q": {"ru": "👨‍👩‍👧 <b>{name}</b> приглашает вас в общий бюджет.\n\nВы будете видеть и записывать общие траты, цели и долги. "
                         "Ваши нынешние записи никуда не денутся: они скроются, пока вы в общем бюджете, и вернутся, если выйдете.",
                   "uz": "👨‍👩‍👧 <b>{name}</b> sizni umumiy budjetga taklif qilmoqda.\n\nUmumiy xarajatlar, maqsadlar va qarzlarni ko'rasiz va yozasiz. "
                         "Hozirgi yozuvlaringiz yo'qolmaydi: umumiy budjetda turganingizda yashiriladi, chiqsangiz qaytadi."},
    "fam_join_btn": {"ru": "✅ Присоединиться", "uz": "✅ Qo'shilish"},
    "fam_no_btn": {"ru": "✖️ Не сейчас", "uz": "✖️ Hozir emas"},
    "fam_joined": {"ru": "🎉 Готово! Теперь вы в общем бюджете с <b>{name}</b>. Пишите траты как обычно — они попадут в общий бюджет.",
                   "uz": "🎉 Tayyor! Endi <b>{name}</b> bilan umumiy budjetdasiz. Xarajatlarni odatdagidek yozing — umumiy budjetga tushadi."},
    "fam_owner_new": {"ru": "👨‍👩‍👧 <b>{name}</b> теперь в вашем общем бюджете.",
                      "uz": "👨‍👩‍👧 <b>{name}</b> umumiy budjetingizga qo'shildi."},
    "fam_bad": {"ru": "Ссылка устарела или общий бюджет выключен. Попросите новую ссылку.",
                "uz": "Havola eskirgan yoki umumiy budjet o'chirilgan. Yangi havola so'rang."},
    "fam_self": {"ru": "Это ссылка на ваш собственный бюджет 🙂", "uz": "Bu o'zingizning budjetingiz havolasi 🙂"},
    "fam_already": {"ru": "Вы уже в этом общем бюджете.", "uz": "Siz allaqachon shu umumiy budjetdasiz."},
    "fam_is_owner": {"ru": "У вас уже есть свой общий бюджет с участниками. Сначала выключите его в Профиле → Общий бюджет.",
                     "uz": "Sizda allaqachon a'zolari bor umumiy budjet bor. Avval uni Profil → Umumiy budjet bo'limida o'chiring."},
    "fam_full": {"ru": "В этом общем бюджете уже максимум участников ({n}).", "uz": "Bu umumiy budjetda a'zolar soni maksimal ({n})."},
    "fam_no": {"ru": "Хорошо, ничего не изменилось.", "uz": "Yaxshi, hech narsa o'zgarmadi."},
    "fam_removed": {"ru": "👨‍👩‍👧 Вы больше не в общем бюджете. Снова видны ваши личные записи.",
                    "uz": "👨‍👩‍👧 Siz endi umumiy budjetda emassiz. Shaxsiy yozuvlaringiz yana ko'rinadi."},
}


def tx(key: str, lang: str, **kw) -> str:
    return TEXTS[key].get(lang, TEXTS[key]["ru"]).format(**kw)


def name_of(u: User) -> str:
    return u.first_name or (("@" + u.username) if u.username else str(u.id))


async def owner_by_token(token: str) -> User | None:
    from sqlalchemy import select
    from .db import Session
    async with Session() as s:
        return await s.scalar(select(User).where(User.family_token == token))


async def create(owner_id: int) -> str:
    owner = await svc.get_user(owner_id)
    if owner.family_token:
        return owner.family_token
    token = secrets.token_urlsafe(9)
    await svc.set_user(owner_id, family_token=token)
    return token


async def new_link(owner_id: int) -> str:
    token = secrets.token_urlsafe(9)
    await svc.set_user(owner_id, family_token=token)
    return token


async def _unprivate(owner_id: int, member_id: int | None = None) -> None:
    """A member is gone: their "only mine" cards in the shared budget become normal cards again."""
    from sqlalchemy import update
    from .db import Account, Session
    async with Session() as s:
        cond = [Account.user_id == owner_id, Account.private_to.is_not(None)]
        if member_id:
            cond.append(Account.private_to == member_id)
        await s.execute(update(Account).where(*cond).values(private_to=None))
        await s.commit()


async def stop(owner_id: int, bot=None) -> None:
    await _unprivate(owner_id)
    for m in await svc.family_members(owner_id):
        await svc.set_user(m.id, family_owner=None)
        await _tell(bot, m, "fam_removed")
    await svc.set_user(owner_id, family_token=None)


async def remove(owner_id: int, member_id: int, bot=None) -> bool:
    m = await svc.get_user(member_id)
    if not m or m.family_owner != owner_id:
        return False
    await svc.set_user(member_id, family_owner=None)
    await _unprivate(owner_id, member_id)
    await _tell(bot, m, "fam_removed")
    return True


async def leave(member_id: int) -> None:
    m = await svc.get_user(member_id)
    if m and m.family_owner:
        await _unprivate(m.family_owner, member_id)
    await svc.set_user(member_id, family_owner=None)


async def _tell(bot, u: User, key: str, **kw) -> None:
    if not bot:
        return
    try:
        await bot.send_message(u.id, tx(key, u.lang, **kw))
    except Exception as e:
        log.info("family notice to %s failed: %s", u.id, e)


async def check_join(user: User, token: str) -> tuple[str, User | None]:
    """('ok'|reason, owner)."""
    owner = await owner_by_token(token)
    if not owner or owner.family_owner:
        return "fam_bad", None
    if owner.id == user.id:
        return "fam_self", owner
    if user.family_owner == owner.id:
        return "fam_already", owner
    if user.family_token and await svc.family_members(user.id):
        return "fam_is_owner", owner
    if len(await svc.family_members(owner.id)) >= MAX_MEMBERS:
        return "fam_full", owner
    return "ok", owner


async def join(user: User, token: str, bot=None) -> tuple[str, User | None]:
    status, owner = await check_join(user, token)
    if status != "ok":
        return status, owner
    await svc.set_user(user.id, family_owner=owner.id, family_token=None)
    await _tell(bot, owner, "fam_owner_new", name=html.escape(name_of(user)))
    return "ok", owner


async def info(user) -> dict:
    """For the Mini App: who is in the budget, and the invite link for the owner."""
    from .bot import BOT_USERNAME_ANY
    real = svc.real_of(user)
    owner_id = user.id  # FamilyView.id is the owner's id
    owner = real if owner_id == real.id else await svc.get_user(owner_id)
    members = await svc.family_members(owner_id)
    people = [owner] + members
    role = "member" if real.family_owner else ("owner" if real.family_token else "none")
    link = f"https://t.me/{BOT_USERNAME_ANY}?start=fam_{owner.family_token}" if role == "owner" and BOT_USERNAME_ANY else None
    return {"role": role, "max": MAX_MEMBERS, "link": link, "owner_id": owner_id,
            "people": [{"id": p.id, "name": name_of(p), "username": p.username, "owner": p.id == owner_id, "me": p.id == real.id}
                       for p in people] if role != "none" else []}
