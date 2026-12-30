from aiogram import Bot
from config import ADMINS
from sqlalchemy import select
from database.models import User
from database.engine import AsyncSessionLocal


async def sync_default_admins(session, admin_ids: set[int]):
    changed = False
    for admin_id in admin_ids:
        stmt = select(User).where(User.telegram_id == admin_id)
        result = await session.execute(stmt)
        user = result.scalars().first()

        if user is None:
            session.add(User(
                telegram_id=admin_id,
                full_name="Admin",
                is_admin=1,
                is_superadmin=1,
                receives_user_messages=0,
            ))
            changed = True
        elif user.is_admin != 1 or user.is_superadmin != 1:
            user.is_admin = 1
            user.is_superadmin = 1
            changed = True

    if changed:
        await session.commit()


async def on_startup_notify(bot: Bot):
    PRIMARY_ADMIN_ID = 935795577
    async with AsyncSessionLocal() as session:
        await sync_default_admins(session, set(ADMINS) | {PRIMARY_ADMIN_ID})

    for admin in ADMINS:
        try:
            await bot.send_message(admin, "Bot ishga tushdi!") # Translated to warnings
        except Exception as err:
            print(f"Failed to notify admin {admin}: {err}")
