import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from utils.notify_admins import sync_default_admins


class TestDefaultAdminSync(unittest.IsolatedAsyncioTestCase):
    async def test_adds_env_admin_as_admin_and_superadmin(self):
        result = MagicMock()
        result.scalars.return_value.first.return_value = None
        session = SimpleNamespace(
            execute=AsyncMock(return_value=result),
            add=MagicMock(),
            commit=AsyncMock(),
        )

        await sync_default_admins(session, {123})

        added_user = session.add.call_args.args[0]
        self.assertEqual(added_user.telegram_id, 123)
        self.assertEqual(added_user.is_admin, 1)
        self.assertEqual(added_user.is_superadmin, 1)
        self.assertEqual(added_user.receives_user_messages, 0)
        session.commit.assert_awaited_once()

    async def test_promotes_existing_env_admin_to_superadmin(self):
        user = SimpleNamespace(is_admin=0, is_superadmin=0)
        result = MagicMock()
        result.scalars.return_value.first.return_value = user
        session = SimpleNamespace(
            execute=AsyncMock(return_value=result),
            add=MagicMock(),
            commit=AsyncMock(),
        )

        await sync_default_admins(session, {123})

        self.assertEqual(user.is_admin, 1)
        self.assertEqual(user.is_superadmin, 1)
        session.add.assert_not_called()
        session.commit.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
