import logging

from aiogram import F, Router, types
from aiogram.dispatcher.event.bases import SkipHandler
from aiogram.exceptions import TelegramAPIError
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import ADMINS
from database.models import User

logger = logging.getLogger(__name__)
router = Router()


async def get_admin_ids(session: AsyncSession) -> set[int]:
    """Tanlangan adminlar; hech kim tanlanmagan bo'lsa — barcha adminlar."""
    admins = select(User.telegram_id).where(
        (User.is_admin == 1) | (User.is_superadmin == 1)
    )
    result = await session.execute(admins.where(User.receives_user_messages == 1))
    selected = set(result.scalars().all())
    if selected:
        return selected
    result = await session.execute(admins)
    return set(result.scalars().all())


@router.message(F.chat.type == "private", ~F.text.startswith("/"))
async def relay_user_message(message: types.Message, session: AsyncSession):
    sender = message.from_user
    if sender is None:
        return

    user_result = await session.execute(
        select(User).where(User.telegram_id == sender.id)
    )
    user = user_result.scalars().first()

    if sender.id in ADMINS or (user and (user.is_admin == 1 or user.is_superadmin == 1)):
        raise SkipHandler

    if user is None:
        user = User(
            telegram_id=sender.id,
            full_name=sender.full_name,
            username=sender.username,
            is_admin=0,
        )
        session.add(user)
    elif user.full_name != sender.full_name or user.username != sender.username:
        user.full_name = sender.full_name
        user.username = sender.username
    await session.commit()

    admin_ids = await get_admin_ids(session)
    if not admin_ids:
        await message.answer(
            "Hozircha xabar qabul qiladigan admin yo'q. "
            "Iltimos, keyinroq qayta urinib ko'ring."
        )
        return

    username = f"@{sender.username}" if sender.username else "-"
    reply_markup = InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(
                text="Javob berish",
                callback_data=f"user_reply:{sender.id}",
            )
        ]]
    )
    delivered = False
    for admin_id in admin_ids:
        try:
            await message.bot.send_message(
                chat_id=admin_id,
                text=(
                    "📩 Yangi xabar\n"
                    f"Ism: {sender.full_name}\n"
                    f"Username: {username}\n"
                    f"ID: {sender.id}"
                ),
                reply_markup=reply_markup,
            )
        except TelegramAPIError:
            logger.exception(
                "Could not notify admin %s about a message from user %s",
                admin_id,
                sender.id,
            )
            continue

        try:
            await message.bot.copy_message(
                chat_id=admin_id,
                from_chat_id=message.chat.id,
                message_id=message.message_id,
            )
            delivered = True
        except TelegramAPIError:
            logger.exception(
                "Could not copy message %s from user %s to admin %s",
                message.message_id,
                sender.id,
                admin_id,
            )
            try:
                await message.bot.send_message(
                    chat_id=admin_id,
                    text="Foydalanuvchining xabar mazmunini yetkazib bo'lmadi.",
                )
            except TelegramAPIError:
                logger.exception("Could not report relay failure to admin %s", admin_id)

    # Albomda har bir rasm uchun alohida javob yubormaymiz
    if message.media_group_id:
        return
    if delivered:
        await message.answer("✅ Xabaringiz adminga yuborildi.")
    else:
        await message.answer("Xabar yuborilmadi. Iltimos, keyinroq qayta urinib ko'ring.")
