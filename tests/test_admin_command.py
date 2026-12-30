import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from aiogram import Bot, Dispatcher
from aiogram.types import Message, Update

from config import ADMINS, DEFAULT_ADMIN_IDS
from database.models import User
from handlers import admin_router, groups_router, users_router
from handlers.admin.admin_handlers import cmd_admin
from middlewares.spam_filter import SpamFilterMiddleware


class TestAdminCommand(unittest.IsolatedAsyncioTestCase):
    def test_requested_ids_are_always_default_admins(self):
        self.assertEqual(set(DEFAULT_ADMIN_IDS), {1710619856, 935795577})
        self.assertTrue(set(DEFAULT_ADMIN_IDS).issubset(ADMINS))

    async def test_env_admin_can_open_panel_without_existing_user_record(self):
        user_result = MagicMock()
        user_result.scalars.return_value.first.return_value = None
        groups_result = MagicMock()
        groups_result.scalars.return_value.all.return_value = []
        session = SimpleNamespace(
            execute=AsyncMock(side_effect=[user_result, groups_result]),
            add=MagicMock(),
            commit=AsyncMock(),
        )
        message = SimpleNamespace(
            from_user=SimpleNamespace(
                id=123,
                full_name="Configured Admin",
                username="configured_admin",
            ),
            answer=AsyncMock(),
        )
        state = SimpleNamespace(set_state=AsyncMock())

        with patch("handlers.admin.admin_handlers.ADMINS", [123]):
            await cmd_admin(message, session, state)

        added_user = session.add.call_args.args[0]
        self.assertEqual(added_user.telegram_id, 123)
        self.assertEqual(added_user.is_admin, 1)
        self.assertEqual(added_user.is_superadmin, 1)
        session.commit.assert_awaited_once()
        message.answer.assert_awaited_once()
        state.set_state.assert_awaited_once()

    async def test_admin_command_reaches_admin_router_before_private_inbox(self):
        bot = Bot(token="123456:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi")
        try:
            dispatcher = Dispatcher()
            dispatcher.message.middleware(SpamFilterMiddleware())
            dispatcher.include_router(admin_router)
            dispatcher.include_router(users_router)
            dispatcher.include_router(groups_router)

            admin_result = MagicMock()
            admin_result.scalars.return_value.first.return_value = None
            groups_result = MagicMock()
            groups_result.scalars.return_value.all.return_value = []
            session = SimpleNamespace(
                execute=AsyncMock(side_effect=[admin_result, groups_result]),
                add=MagicMock(),
                commit=AsyncMock(),
            )
            message = Message.model_validate(
                {
                    "message_id": 1,
                    "date": datetime.now(timezone.utc),
                    "chat": {"id": 935795577, "type": "private"},
                    "from": {
                        "id": 935795577,
                        "is_bot": False,
                        "first_name": "Default Admin",
                    },
                    "text": "/admin",
                    "entities": [
                        {"type": "bot_command", "offset": 0, "length": 6}
                    ],
                },
                context={"bot": bot},
            )
            update = Update(update_id=1, message=message)

            with patch.object(Bot, "__call__", new_callable=AsyncMock) as api_call:
                await dispatcher.feed_update(bot, update, session=session)

            self.assertEqual(session.execute.await_count, 2)
            admin = session.add.call_args.args[0]
            self.assertEqual(admin.telegram_id, 935795577)
            self.assertEqual(admin.is_admin, 1)
            self.assertEqual(admin.is_superadmin, 1)
            session.commit.assert_awaited_once()
            self.assertEqual(api_call.await_count, 1)
            self.assertIn("0 ta guruh", api_call.await_args.args[0].text)
        finally:
            await bot.session.close()


if __name__ == "__main__":
    unittest.main()
