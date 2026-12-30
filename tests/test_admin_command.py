import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from handlers.admin.admin_handlers import cmd_admin


class TestAdminCommand(unittest.IsolatedAsyncioTestCase):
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


if __name__ == "__main__":
    unittest.main()
