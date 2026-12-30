import logging

from aiogram import F, Router, types
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from handlers.admin.admin_management import check_admin_permission
from handlers.admin.states import AdminStates

logger = logging.getLogger(__name__)
router = Router()


@router.callback_query(F.data.startswith("user_reply:"))
async def start_user_reply(
    callback: types.CallbackQuery,
    state: FSMContext,
    session: AsyncSession,
):
    if not await check_admin_permission(callback.from_user.id, session):
        await callback.answer("Ruxsat yo'q.", show_alert=True)
        return

    try:
        target_id = int(callback.data.split(":", 1)[1])
    except (AttributeError, ValueError):
        await callback.answer("Foydalanuvchi IDsi noto'g'ri.", show_alert=True)
        return

    await state.set_state(AdminStates.replying_to_user)
    await state.update_data(reply_target_id=target_id)
    await callback.answer()
    await callback.message.answer(
        f"Foydalanuvchi {target_id} ga yuboriladigan javobni yozing. "
        "Bekor qilish uchun /cancel yuboring."
    )


@router.message(AdminStates.replying_to_user, Command("cancel"))
async def cancel_user_reply(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("Javob yuborish bekor qilindi.")


@router.message(AdminStates.replying_to_user)
async def send_user_reply(
    message: types.Message,
    state: FSMContext,
    session: AsyncSession,
):
    if not await check_admin_permission(message.from_user.id, session):
        await state.clear()
        await message.answer("Ruxsat yo'q.")
        return

    data = await state.get_data()
    target_id = data.get("reply_target_id")
    if not isinstance(target_id, int):
        await state.clear()
        await message.answer("Javob yuborish uchun foydalanuvchi topilmadi.")
        return

    try:
        await message.bot.copy_message(
            chat_id=target_id,
            from_chat_id=message.chat.id,
            message_id=message.message_id,
        )
    except TelegramAPIError:
        logger.exception("Could not send admin reply to user %s", target_id)
        await message.answer(
            "Javob yuborilmadi. Foydalanuvchi botni bloklagan yoki unga xabar "
            "yuborib bo'lmaydi."
        )
        return

    await state.clear()
    await message.answer("Javob foydalanuvchiga yuborildi.")
