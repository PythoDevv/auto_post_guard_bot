import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from aiogram.dispatcher.event.bases import SkipHandler

from database.models import User
from handlers.users.contact import relay_user_message


class TestUserContact(unittest.IsolatedAsyncioTestCase):
    async def test_relays_message_with_sender_details_and_username_fallback(self):
        user = User(
            telegram_id=222,
            full_name="Test User",
            username=None,
            is_admin=0,
        )
        user_result = MagicMock()
        user_result.scalars.return_value.first.return_value = user
        admins_result = MagicMock()
        admins_result.scalars.return_value.all.return_value = [111]

        session = SimpleNamespace(
            execute=AsyncMock(side_effect=[user_result, admins_result]),
            commit=AsyncMock(),
        )
        bot = SimpleNamespace(
            send_message=AsyncMock(),
            copy_message=AsyncMock(),
        )
        message = SimpleNamespace(
            from_user=SimpleNamespace(id=222, full_name="Test User", username=None),
            bot=bot,
            chat=SimpleNamespace(id=222),
            message_id=45,
            media_group_id=None,
            answer=AsyncMock(),
        )

        await relay_user_message(message, session)

        sent = bot.send_message.await_args.kwargs
        self.assertEqual(sent["chat_id"], 111)
        self.assertIn("Ism: Test User", sent["text"])
        self.assertIn("Username: -", sent["text"])
        self.assertIn("ID: 222", sent["text"])
        self.assertEqual(
            sent["reply_markup"].inline_keyboard[0][0].callback_data,
            "user_reply:222",
        )
        bot.copy_message.assert_awaited_once_with(
            chat_id=111,
            from_chat_id=222,
            message_id=45,
        )

    async def test_admin_message_is_not_intercepted_as_user_message(self):
        admin = User(
            telegram_id=222,
            full_name="Admin",
            is_admin=1,
        )
        result = MagicMock()
        result.scalars.return_value.first.return_value = admin
        session = SimpleNamespace(execute=AsyncMock(return_value=result))
        message = SimpleNamespace(
            from_user=SimpleNamespace(id=222, full_name="Admin", username=None),
        )

        with self.assertRaises(SkipHandler):
            await relay_user_message(message, session)

        session.execute.assert_awaited_once()

    async def test_user_is_told_when_no_admins_are_selected(self):
        user = User(
            telegram_id=222,
            full_name="Test User",
            is_admin=0,
        )
        user_result = MagicMock()
        user_result.scalars.return_value.first.return_value = user
        admins_result = MagicMock()
        admins_result.scalars.return_value.all.return_value = []
        session = SimpleNamespace(
            execute=AsyncMock(side_effect=[user_result, admins_result, admins_result]),
            commit=AsyncMock(),
        )
        bot = SimpleNamespace(
            send_message=AsyncMock(),
            copy_message=AsyncMock(),
        )
        message = SimpleNamespace(
            from_user=SimpleNamespace(id=222, full_name="Test User", username=None),
            bot=bot,
            chat=SimpleNamespace(id=222),
            message_id=45,
            answer=AsyncMock(),
        )

        await relay_user_message(message, session)

        message.answer.assert_awaited_once()
        bot.send_message.assert_not_awaited()
        bot.copy_message.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
